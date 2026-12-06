import json
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from scipy.sparse import block_diag, csr_matrix

from worldwright.atlas import render
from worldwright.history import (
    charge,
    history_view,
    load_history,
    road_spans,
    save_history,
    searches,
)
from worldwright.history.conflict import (
    KILLED_ON_SUCCESS,
    PARTY_KILLED_ON_FAILURE,
    PARTY_SHARE,
    ConflictHistory,
)
from worldwright.history.core import History, Settlement
from worldwright.history.disease import DiseaseHistory
from worldwright.history.founding import (
    DRAW_PASS,
    NEAR_LIMIT,
    RESETTLE_YEARS,
    SCOUT_CHANCE,
    ChoiceHistory,
)
from worldwright.history.peoples import (
    MARRIAGE_EXCHANGE,
    PeopleHistory,
    assimilate,
    blend,
    marriage_partners,
)
from worldwright.history.polities import PolityHistory
from worldwright.history.rulers import compact, expand
from worldwright.history.rules import (
    CLEAR_WOODLAND,
    COHORT,
    SALT_PER_HOUSEHOLD,
    SALT_WORKS,
    SHORE_FOOD,
    STORE_CAP,
    WELL_COST,
    WELL_HOUSEHOLDS,
    WILD_FOOD,
)
from worldwright.history.terrain import Candidate, Terrain, rng

WIDTH = 100


class TerrainStub(SimpleNamespace):
    """A terrain of only the fields a test sets, drawing from the world seed."""

    stage_seeds = {}
    rng = Terrain.rng
    wild = {}
    salt_sources = ()
    livelihoods = frozenset()


class Grid:
    """The parts of a region's terrain that the founding decision reads."""

    stage_seeds = {}
    rng = Terrain.rng
    salt_sources = ()
    livelihoods = frozenset()

    def __init__(self, sites, routes):
        self.seed = 7
        self.width = self.height = WIDTH
        self.size = WIDTH * WIDTH
        self.routes = routes
        self.candidates = {
            cell: Candidate(cell, (), (), {}, {cell: fish}, (), fish)
            for cell, fish in sites.items()
        }
        self.field_yield = np.zeros(WIDTH * WIDTH)
        self.timber = np.zeros(WIDTH * WIDTH, dtype=bool)
        self.marginal = np.zeros(WIDTH * WIDTH, dtype=bool)
        self.cells = np.array(sorted(sites), dtype=np.int64)

    def dist(self, a, b):
        (ay, ax), (by, bx) = divmod(a, WIDTH), divmod(b, WIDTH)
        return float(np.hypot(ay - by, ax - bx))

    def connections(self, cell):
        return {b: cost for b, cost in self.routes.get(cell, {}).items() if cost <= 90}


def decision(households, net_food, stores, sites, routes, island=(), heard_of=()):
    """Run one founding decision for a single crowded sponsor at cell 0.

    heard_of lists sites that a trading partner (cell 1) has within its ordinary range.
    """
    terrain = Grid(sites, routes)
    history = ChoiceHistory.__new__(ChoiceHistory)
    history.terrain = terrain
    history.used, history.service_routes_used = ({(0, 1)} if heard_of else set()), set()
    history.near = {1: np.isin(terrain.cells, list(heard_of))}
    history.partners, history.heard = {}, {}
    history.people = {0: Settlement(0, 0, None, households, stores)}
    history.claims = set()
    history.year = next(
        year
        for year in range(100, 100000, 10)
        if all(
            rng(terrain.seed, "founding", year, 0, b).uniform(0.65, 1.35) >= DRAW_PASS
            for b in sites
        )
    )
    history.main = 1
    history.land = np.ones(WIDTH * WIDTH, int)
    for cell in island:
        history.land[cell] = 2
    history.reach = {0: history.reach_arrays(dict(routes[0]))}
    rows = {0: {"inundated": False, "jobs": households, "net_food": net_food}}
    environment = dict.fromkeys(sites, 1.0)
    choice, sponsors, _ = history.options({0: history.people[0]}, rows, environment, occupied=(0,))
    return history.allocate(choice, rows, environment), sponsors[0]


class FoundingChoiceTests(unittest.TestCase):
    def test_charge_keeps_ordinary_cost_and_only_depends_on_distance(self):
        self.assertEqual(charge(9), 1.6 * COHORT)
        self.assertEqual(charge(NEAR_LIMIT), 1.6 * COHORT)
        self.assertAlmostEqual(charge(2 * NEAR_LIMIT), 1.6 * COHORT + 0.6 * COHORT)

    def test_nearby_site_beats_a_better_fed_but_distant_one(self):
        sites = {20: 20.0, 9050: 30.0}
        routes = {0: {20: 20.0, 9050: 120.0}}
        picked, record = decision(40, 40, 30, sites, routes, heard_of=(9050,))
        self.assertEqual(picked, [(0, 20, 20.0)])
        self.assertEqual(record["best_longer"]["destination"], 9050)

    def test_farther_site_with_a_higher_score_beats_a_qualifying_nearer_site(self):
        sites = {20: 13.1, 9050: 34.0}
        routes = {0: {20: 50.0, 9050: 60.0}}
        picked, record = decision(40, 40, 30, sites, routes, heard_of=(9050,))
        self.assertEqual(picked, [(0, 9050, 60.0)])
        self.assertEqual(record["best_nearby"]["destination"], 20)

    def test_known_island_can_win(self):
        sites = {9050: 16.0}
        routes = {0: {9050: 127.0}}
        picked, record = decision(40, 40, 30, sites, routes, island=(9050,), heard_of=(9050,))
        self.assertEqual(picked, [(0, 9050, 127.0)])
        self.assertTrue(record["best_island"]["island"])

    def test_village_stays_when_it_cannot_pay_for_the_voyage(self):
        sites = {9050: 16.0}
        routes = {0: {9050: 127.0}}
        picked, record = decision(40, 40, 15, sites, routes, island=(9050,), heard_of=(9050,))
        self.assertEqual(picked, [])
        self.assertEqual(record["rejections"], {"cannot fund the journey": 1})

    def test_distant_site_is_unknown_without_a_trading_partner_near_it(self):
        picked, record = decision(40, 40, 30, {9050: 30.0}, {0: {9050: 120.0}})
        self.assertEqual(picked, [])
        self.assertEqual((record["known_longer"], record["best_longer"]), (0, None))

    def test_village_stays_when_settlers_would_eat_no_better(self):
        # Home has 3.0 food per household; eight settlers would get 20 / 8 = 2.5.
        picked, record = decision(40, 120, 30, {20: 20.0}, {0: {20: 20.0}})
        self.assertEqual(picked, [])
        self.assertEqual(record["rejections"], {"no better than staying": 1})


class DriftLandingTests(unittest.TestCase):
    def test_survivors_can_resettle_the_nearest_island_after_the_cooldown(self):
        # Island sites 10 and 15 km from the boat leg along row 50; another lies 40 km away.
        boat = [50 * WIDTH + x for x in range(30, 41)]
        nearest, next_nearest = 60 * WIDTH + 35, 65 * WIDTH + 35
        sites = {nearest: 20.0, next_nearest: 20.0, 90 * WIDTH + 35: 20.0, 0: 0.0}
        terrain = Grid(sites, {})
        terrain.routes = {(0, 5): {"id": "0-5", "boat": boat, "cost": 40.0}}
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain = terrain
        history.people = {0: Settlement(0, 0, None, 60, 30)}
        history.claims, history.ledger, history.heard = set(), [], {}
        history.first, history.resettlements, history.starters = {nearest: (0, None)}, {}, {}
        history.main = 1
        history.land = np.ones(WIDTH * WIDTH, int)
        history.land[[nearest, next_nearest, 90 * WIDTH + 35]] = 2
        history.decade_flows = {(0, 5): {"food": 3.0}}
        history.year = next(
            y for y in range(10, 10**6, 10) if rng(terrain.seed, "drift", y, 0, 5).random() < 0.005
        )
        old = Settlement(nearest, 0, None, 0, 0, abandoned=True)
        history.people[nearest] = old
        old.abandoned_in = history.year - RESETTLE_YEARS + 1
        environment = dict.fromkeys(sites, 1.0)
        history._taken, history._blocked = history.availability((0,))
        self.assertEqual(history.drift_site(boat, [], environment, 30), next_nearest)
        old.abandoned_in -= 1
        history._taken, history._blocked = history.availability((0,))
        rows = {0: {"founders_out": 0.0, "foundation_cost": 0.0}}
        landed = history.drift_landings(rows, [], environment)
        self.assertEqual([d["destination"] for d in landed], [nearest])
        survivors = 60 - history.people[0].households
        self.assertTrue(3 <= survivors <= 8)
        self.assertEqual(landed[0]["landing_provisions"], survivors)
        self.assertEqual(history.ledger[-1]["details"]["cause"], "drift landing")
        self.assertEqual(history.heard, {0: {nearest}})
        self.assertEqual(history.resettlements, {nearest: [{"year": history.year, "parent": 0}]})
        self.assertFalse(history.people[nearest].abandoned)


class IslandNewsTests(unittest.TestCase):
    def test_news_travels_one_trade_link_per_decade(self):
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.used, history.service_routes_used = {(1, 2)}, {(2, 3)}
        history.people = dict.fromkeys((1, 2, 3))
        history.heard = {1: {99}}
        history.spread_news()
        self.assertEqual(history.heard, {1: {99}, 2: {99}})
        history.spread_news()
        self.assertEqual(history.heard[3], {99})

    def test_a_coastal_town_voyage_finds_the_nearest_unknown_island(self):
        terrain = Grid({0: 0.0, 20 * WIDTH + 5: 15.0, 90 * WIDTH + 5: 15.0}, {})
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.ledger, history.heard, history.voyages = terrain, [], {}, []
        history.coastal = np.ones(WIDTH * WIDTH, dtype=bool)
        history.island_sites = np.array([20 * WIDTH + 5, 90 * WIDTH + 5])
        town = Settlement(0, 0, None, 130, 10)
        history.year = next(
            y for y in range(10, 10**6, 10) if rng(terrain.seed, "explore", y, 0).random() < 0.02
        )
        history.explore({0: town})
        self.assertEqual(history.heard, {0: {20 * WIDTH + 5}})
        self.assertEqual(history.ledger[-1]["type"], "exploring_voyage")
        history.explore({0: Settlement(0, 0, None, 100, 10)})
        self.assertEqual(len(history.voyages), 1)  # villages below town size never sail


class OverlandScoutTests(unittest.TestCase):
    def test_a_scouting_party_learns_the_cheapest_free_site_it_did_not_know(self):
        # Site 20 is already known (within 57 units), 5050 could not feed settlers,
        # 7050 is settled, so the party learns of 9050.
        sites = {0: 0.0, 20: 20.0, 5050: 5.0, 7050: 20.0, 9050: 20.0}
        terrain = Grid(sites, {})
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.ledger, history.scouting = terrain, [], []
        history.people = {0: Settlement(0, 0, None, 40, 30), 7050: Settlement(7050, 0, 0, 20, 5)}
        history.claims, history.partners, history.heard, history.near = set(), {}, {}, {}
        history.main, history.land = 1, np.ones(WIDTH * WIDTH, int)
        history.reach = {0: history.reach_arrays({20: 30.0, 5050: 80.0, 7050: 90.0, 9050: 100.0})}
        history.year = next(
            y
            for y in range(10, 10**6, 10)
            if rng(terrain.seed, "scout", y, 0).random() < SCOUT_CHANCE
        )
        environment = dict.fromkeys(sites, 1.0)
        history.scout({0: history.people[0]}, environment, occupied=(0, 7050))
        self.assertEqual(history.heard, {0: {9050}})
        self.assertEqual(history.ledger[-1]["type"], "scouting_party")
        history.scout({0: Settlement(0, 0, None, 27, 30)}, environment, occupied=(0, 7050))
        self.assertEqual(len(history.scouting), 1)  # too small to scout

    def test_a_scouts_isolated_discovery_is_a_founding_option(self):
        destination = 9050
        terrain = Grid({0: 0.0, destination: 20.0}, {})
        graph = csr_matrix([[0.0, 100.0], [100.0, 0.0]])
        inputs = (
            graph,
            {},
            terrain.cells,
            terrain.size,
            [],
            171,
            90,
            terrain.cells,
            np.array([[0, 1], [-1, -1]]),
            np.array([], dtype=int),
        )
        terrain.far = {c: searches.search(inputs, c)[1] for c in (0, destination)}
        self.assertEqual(terrain.far[destination][0].tolist(), [0])
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.ledger, history.scouting = terrain, [], []
        history.people = {0: Settlement(0, 0, None, 40, 30)}
        history.claims, history.partners, history.heard, history.near = set(), {}, {}, {}
        history.used, history.service_routes_used, history.reach = set(), set(), {}
        history.main, history.land = 1, np.ones(terrain.size, int)
        history.year = next(
            y
            for y in range(100, 10**6, 10)
            if rng(terrain.seed, "scout", y, 0).random() < SCOUT_CHANCE
            and rng(terrain.seed, "founding", y, 0, destination).uniform(0.65, 1.35) >= DRAW_PASS
        )
        rows = {0: {"inundated": False, "jobs": 40, "net_food": 40}}
        environment = dict.fromkeys(terrain.cells, 1.0)
        self.assertEqual(history.known(0)[0].tolist(), [])
        history.scout(history.people, environment, occupied=(0,))
        choice, _, _ = history.options(history.people, rows, environment, occupied=(0,))
        self.assertEqual(history.allocate(choice, rows, environment), [(0, destination, 100.0)])


class PioneerAndWellTests(unittest.TestCase):
    def founding(self, kind, sponsor_stores, start=(1, 2, 3, 4), parent=0):
        terrain = Grid({}, {})
        terrain.candidates[9050] = Candidate(9050, start, start, {}, {}, (), 20.0, kind)
        terrain.timber[[1, 2]] = True
        history = History.__new__(History)
        history.terrain, history.ledger, history.claims = terrain, [], set()
        history.first, history.resettlements, history.starters = {}, {}, {}
        history.people = {0: Settlement(0, 0, None, 60, sponsor_stores)}
        history.year = 10
        site = history.found(9050, parent, COHORT, COHORT)
        return site, history.people[0], history.ledger[-1]["details"]

    def test_pioneer_settlers_clear_wooded_first_fields_and_sponsor_pays_first(self):
        site, sponsor, details = self.founding("pioneer", 5.0)
        self.assertEqual(site.fields, [1, 2, 3])
        self.assertAlmostEqual(details["setup_cost"], 2 * CLEAR_WOODLAND)
        self.assertEqual((sponsor.stocks, details["setup_paid_by_sponsor"]), (0.0, 5.0))
        self.assertAlmostEqual(site.stocks, COHORT - (2 * CLEAR_WOODLAND - 5.0))

    def test_well_settlers_also_dig_a_well(self):
        site, sponsor, details = self.founding("well", 30.0)
        self.assertAlmostEqual(details["setup_cost"], 2 * CLEAR_WOODLAND + WELL_COST)
        self.assertAlmostEqual(sponsor.stocks, 30.0 - details["setup_cost"])
        self.assertEqual((site.stocks, details["site_kind"]), (COHORT, "well"))

    def test_open_sites_with_open_fields_cost_nothing_extra(self):
        site, sponsor, details = self.founding("open", 30.0, start=(3, 4, 5))
        self.assertEqual((sponsor.stocks, site.stocks), (30.0, COHORT))
        self.assertNotIn("setup_cost", details)

    def test_founders_short_of_open_fields_clear_wooded_ones_from_their_own_stores(self):
        site, sponsor, details = self.founding("open", 30.0, start=(3, 4, 1), parent=None)
        self.assertEqual(site.fields, [3, 4, 1])
        self.assertAlmostEqual(details["setup_cost"], CLEAR_WOODLAND)
        self.assertEqual((sponsor.stocks, details["setup_paid_by_sponsor"]), (30.0, 0.0))
        self.assertAlmostEqual(site.stocks, COHORT - CLEAR_WOODLAND)

    def test_founders_only_clear_fields_they_can_pay_for(self):
        site, _, details = self.founding("open", 0.0, parent=None)
        self.assertEqual(site.fields, [1, 3, 4])
        self.assertAlmostEqual(details["setup_cost"], CLEAR_WOODLAND)
        self.assertAlmostEqual(details["setup_paid_by_settlers"], CLEAR_WOODLAND)
        self.assertAlmostEqual(site.stocks, COHORT - CLEAR_WOODLAND)

    def test_funded_well_needs_enough_provisions_left_after_travel(self):
        cell = 9050
        cost = 90.4
        terrain = Grid({0: 0.0, cell: 20.0}, {})
        terrain.trace = lambda a, b, _: {"path": [a, b], "boat": []}
        terrain.far = {cell: (np.array([0]), np.array([cost]))}
        terrain.candidates[cell] = Candidate(cell, (1, 2), (1, 2), {}, {cell: 20.0}, (), 20, "well")
        terrain.timber[[1, 2]] = True
        sponsor = Settlement(0, 0, None, 40, charge(cost))
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.ledger, history.scouting = terrain, [], []
        history.people = {0: sponsor}
        history.claims, history.partners, history.heard, history.near = set(), {}, {}, {}
        history.heard[0] = {cell}
        history.first, history.resettlements, history.starters = {0: (0, None)}, {}, {}
        history.used, history.service_routes_used, history.decade_flows = set(), set(), {}
        history.voyages, history.decisions = [], []
        history.expedition_routes = {}
        history.main, history.land = 1, np.ones(terrain.size, int)
        history.island_sites = np.array([], dtype=int)
        history.reach = {0: history.reach_arrays({cell: cost})}
        history.year = next(
            y
            for y in range(100, 10000, 10)
            if rng(terrain.seed, "founding", y, 0, cell).uniform(0.65, 1.35) >= DRAW_PASS
        )
        rows = {0: dict.fromkeys(("founders_out", "foundation_cost", "food_spoiled"), 0.0)}
        rows[0].update(inundated=False, jobs=40, net_food=40)
        environment = dict.fromkeys(terrain.cells, 1.0)
        active = {0: sponsor}

        self.assertEqual(history.new_settlements(active, rows, environment), [])
        self.assertEqual(
            history.decisions[-1]["sponsors"][0]["rejections"], {"cannot fund site setup": 1}
        )
        self.assertEqual((sponsor.households, sponsor.stocks), (40, charge(cost)))
        self.assertEqual(history.claims, set())

        setup = WELL_COST + 2 * CLEAR_WOODLAND
        sponsor.stocks = charge(cost) + setup - COHORT
        self.assertEqual(history.new_settlements(active, rows, environment), [cell])
        first_route = history.decisions[-1]["departures"][0]["route"]
        first = history.people[cell]
        self.assertEqual(first.fields, [1, 2])
        self.assertEqual(first.stocks, 0)
        self.assertAlmostEqual(sponsor.stocks, 0)

        first.abandoned, first.abandoned_in = True, history.year + 10
        history.claims.difference_update(first.fields)
        sponsor.households, sponsor.stocks = 40, charge(cost) + setup + 25
        rows[0]["foundation_cost"] = 0.0
        history.year = next(
            y
            for y in range(history.year + 30, 10000, 10)
            if rng(terrain.seed, "founding", y, 0, cell).uniform(0.65, 1.35) >= DRAW_PASS
        )
        self.assertEqual(history.new_settlements(active, rows, environment), [cell])
        details = history.ledger[-1]["details"]
        self.assertAlmostEqual(details["setup_paid_by_sponsor"], setup)
        self.assertAlmostEqual(details["setup_paid_by_settlers"], 0.0)
        self.assertAlmostEqual(rows[0]["foundation_cost"], charge(cost) + setup)
        # The village of 32 left behind keeps 20.48 of its stores; the rest spoils first.
        kept = STORE_CAP * (40 - COHORT)
        self.assertAlmostEqual(rows[0]["food_spoiled"], setup + 25 - kept)
        self.assertAlmostEqual(sponsor.stocks, kept - setup)
        self.assertEqual(history.people[cell].stocks, COHORT)
        second_route = history.decisions[-1]["departures"][0]["route"]
        self.assertEqual(details["route"], second_route)
        self.assertNotEqual(first_route, second_route)
        history.collect({})
        self.assertEqual(
            {route["id"] for route in history.expedition_routes.values()},
            {first_route, second_route},
        )

    def test_allocation_rechecks_setup_cost_after_a_shared_field_is_claimed(self):
        first, second = 9050, 9058
        terrain = Grid({first: 20.0, second: 20.0}, {})
        terrain.candidates[first] = Candidate(first, (1,), (1,), {}, {first: 20.0}, (), 20)
        fields = (1, 2, 3, 4)
        terrain.candidates[second] = Candidate(
            second, fields, fields, {}, {second: 20.0}, (), 20, "well"
        )
        terrain.timber[4] = True
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.claims = terrain, set()
        history.people = {0: Settlement(0, 0, None, 40, 30), 20: Settlement(20, 0, None, 40, 14)}
        proposals = [(-1.0, 0, first, 50), (-0.9, 20, second, 50)]
        rows = {0: {"net_food": 40}, 20: {"net_food": 40}}
        environment = dict.fromkeys(terrain.cells, 1.0)
        self.assertEqual(history.allocate(proposals[1:], rows, environment), [(20, second, 50)])
        self.assertEqual(history.allocate(proposals, rows, environment), [(0, first, 50)])

    def test_a_sponsor_cannot_fund_a_well_from_stores_that_spoil_when_its_founders_leave(self):
        cell = 9050
        terrain = Grid({cell: 20.0}, {})
        terrain.candidates[cell] = Candidate(
            cell, (1, 2, 3), (1, 2, 3), {}, {cell: 20.0}, (), 20, "well"
        )
        terrain.timber[1] = True
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.claims = terrain, set()
        proposals = [(-1.0, 0, cell, 50)]
        rows = {0: {"net_food": 0.0}}
        environment = dict.fromkeys(terrain.cells, 1.0)
        # The well and a wooded field cost 12.3; the settlers carry 8 and the sponsor has 10
        # to spare, but a village of 4 households left behind keeps only 2.56 of it.
        stores = charge(50) + 10.0
        history.people = {0: Settlement(0, 0, None, 12, stores)}
        self.assertEqual(history.allocate(proposals, rows, environment), [])
        history.people = {0: Settlement(0, 0, None, 40, stores)}
        self.assertEqual(history.allocate(proposals, rows, environment), [(0, cell, 50)])

    def test_a_well_village_sends_households_beyond_the_well_limit_away(self):
        terrain = Grid({}, {})
        terrain.candidates[1] = Candidate(1, (), (), {}, {}, (), 20.0, "well")
        terrain.candidates[2] = Candidate(2, (), (), {}, {}, (), 20.0, "open")
        history = History.__new__(History)
        history.terrain, history.ledger, history.year = terrain, [], 10
        active = {1: Settlement(1, 0, 0, 40, 0), 2: Settlement(2, 0, 0, 40, 0)}

        def row(h):
            zero = dict.fromkeys(
                "imports exports metal_imports metal_exports hauling mining charcoal metalworking "
                "clearance_cost migration_in migration_out disease_losses births deaths departed".split(),
                0.0,
            )
            plenty = {"food": 200.0, "primary_capacity": 200.0, "local": 0.71 * h, "labor": h}
            return {**zero, **plenty, "before": h, "inundated": False, "housing_capacity": None}

        rows = {1: row(40), 2: row(40)}
        history.population(active, rows, {1: {2: 10.0}, 2: {1: 10.0}}, {})
        self.assertAlmostEqual(active[1].households, WELL_HOUSEHOLDS)
        self.assertGreater(active[2].households, 40)  # the open site keeps growing
        moves = [e for e in history.ledger if e["type"] == "migration"]
        self.assertEqual([e["details"]["cause"] for e in moves], ["well water limit"])


class PeopleTests(unittest.TestCase):
    def test_a_ten_percent_minority_fades_while_an_even_split_holds(self):
        shares = np.array([0.9, 0.1, 0.0])
        for _ in range(8):
            shares = assimilate(shares)
        self.assertLess(shares[1], 0.01)
        self.assertAlmostEqual(shares.sum(), 1.0)
        np.testing.assert_allclose(assimilate(np.array([0.5, 0.5, 0.0])), [0.5, 0.5, 0.0])

    def test_migrants_blend_in_by_household_weight(self):
        # 30 households stayed and 10 arrived, all of people B.
        mixed = blend(np.array([1.0, 0.0]), 40.0, [(10.0, np.array([0.0, 1.0]))])
        np.testing.assert_allclose(mixed, [0.75, 0.25])

    def test_marriage_partners_are_live_places_within_30_units_weighted_by_size_over_cost(self):
        neighbors = {0: {1: 10.0, 2: 20.0, 3: 40.0, 4: 5.0}}
        households = {0: 50.0, 1: 40.0, 2: 40.0, 3: 99.0}
        marginal = np.zeros(10, dtype=bool)
        partners = dict(marriage_partners(0, neighbors, {0, 1, 2, 3}, households, marginal))
        self.assertEqual(set(partners), {1, 2})  # 3 is too far and 4 is not live
        self.assertAlmostEqual(partners[1], 2 / 3)
        history = PeopleHistory.__new__(PeopleHistory)
        history.terrain = SimpleNamespace(marginal=marginal)
        history.descent = {0: np.array([1.0, 0.0]), 1: np.array([0.0, 1.0])}
        history.identity = {c: d.copy() for c, d in history.descent.items()}
        active = {c: Settlement(c, 0, None, 30, 0) for c in (0, 1)}
        history.marry(active, {0: {1: 10.0}, 1: {0: 10.0}})
        np.testing.assert_allclose(history.descent[0], [1 - MARRIAGE_EXCHANGE, MARRIAGE_EXCHANGE])
        # Identity then takes one assimilation step towards the majority.
        np.testing.assert_allclose(
            history.identity[0], assimilate(np.array([1 - MARRIAGE_EXCHANGE, MARRIAGE_EXCHANGE]))
        )

    def test_places_on_marginal_ground_marry_only_each_other(self):
        neighbors = {0: {1: 10.0, 2: 20.0}, 1: {0: 10.0, 2: 15.0}}
        households = {0: 50.0, 1: 40.0, 2: 40.0}
        marginal = np.zeros(10, dtype=bool)
        marginal[[1, 2]] = True
        self.assertEqual(
            [b for b, _ in marriage_partners(0, neighbors, {0, 1, 2}, households, marginal)], []
        )
        self.assertEqual(
            [b for b, _ in marriage_partners(1, neighbors, {0, 1, 2}, households, marginal)], [2]
        )

    def test_founding_groups_start_peoples_and_daughters_copy_their_sponsor(self):
        terrain = Grid({}, {})
        terrain.founders = [5, 9]
        for cell in (5, 9, 12):
            terrain.candidates[cell] = Candidate(cell, (), (), {}, {}, (), 20.0)
        history = PeopleHistory.__new__(PeopleHistory)
        history.terrain, history.ledger, history.claims, history.year = terrain, [], set(), 0
        history.people, history.descent, history.identity, history.peoples = {}, {}, {}, 2
        history.first, history.resettlements, history.starters = {}, {}, {}
        history.found(9, None, 12, 10)
        history.identity[9] = np.array([0.2, 0.8])
        history.found(12, 9, COHORT, COHORT)
        np.testing.assert_allclose(history.descent[12], [0.0, 1.0])
        np.testing.assert_allclose(history.identity[12], [0.2, 0.8])


class Draw:
    """A seeded draw that always returns the same value."""

    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class ConflictTests(unittest.TestCase):
    def history(self, sizes, peoples):
        """Places 0, 10, 20... in a row, 10 travel units apart, with the given majorities."""
        cells = [10 * k for k in range(len(sizes))]
        routes = {a: {b: abs(a - b) * 1.0 for b in cells if b != a} for a in cells}
        terrain = Grid(dict.fromkeys(cells, 20.0), routes)
        history = ConflictHistory.__new__(ConflictHistory)
        history.terrain, history.ledger, history.claims, history.year = terrain, [], set(), 500
        history.won, history._majority = {}, {}
        history.grievances, history.feud_count = {}, 0
        history.people = {
            c: Settlement(c, 0, None, h, 10.0) for c, h in zip(cells, sizes, strict=True)
        }
        history.descent = {c: np.eye(2)[p] for c, p in zip(cells, peoples, strict=True)}
        history.identity = {c: d.copy() for c, d in history.descent.items()}
        history.peoples, history.refuges = 2, []
        history.refuge_peoples, history.refuge_born = [], set()
        history.first, history.resettlements, history.starters = {}, {}, {}
        return history

    def hills(self, history, sites):
        """Add vacant marginal sites, given as {cell: {place: travel cost}}."""
        for cell, costs in sites.items():
            history.terrain.candidates[cell] = Candidate(cell, (), (), {}, {}, (), 10.0)
            history.terrain.marginal[cell] = True
            history.terrain.routes[cell] = dict(costs)
            for place, cost in costs.items():
                history.terrain.routes.setdefault(place, {})[cell] = cost

    def test_a_seized_hamlet_flees_to_hills_beyond_raid_reach_and_starts_a_people(self):
        history = self.history([100, 13], [0, 1])
        # The raider at 0 reaches 2000 at 45 units, beyond RAID_COST, and 2050 at 25.
        self.hills(history, {2000: {10: 35.0, 0: 45.0}, 2050: {10: 30.0, 0: 25.0}})
        history.raid(0, 10, Draw(0.0))
        raid = history.ledger[-1]["details"]
        self.assertEqual((raid["outcome"], raid["refuge"]), ("seized", 2000))
        self.assertAlmostEqual(history.people[2000].households, 13 * (1 - KILLED_ON_SUCCESS))
        self.assertEqual(history.refuges, [2000])
        np.testing.assert_allclose(history.identity[2000], [0.0, 0.0, 1.0])
        np.testing.assert_allclose(history.descent[2000], [0.0, 1.0, 0.0])
        self.assertEqual(
            history.refuge_peoples,
            [{"id": 2, "founder": 2000, "year": 500, "fled_from": 10, "people_fled": 1}],
        )
        # Households of that people fleeing again, to a refuge within marriage reach of a
        # place of it, join it. Any other people's refuge there would be within its raid reach.
        self.hills(history, {4000: {2000: 20.0, 20: 40.0}})
        history.people[20] = Settlement(20, 0, None, 20.0, 5.0)
        history.descent[20] = history.identity[20] = np.eye(3)[2]
        self.assertEqual(history.flee(20, 20.0), 4000)
        np.testing.assert_allclose(history.identity[4000], [0.0, 0.0, 1.0])
        self.assertEqual(history.peoples, 3)

    def test_a_failed_raid_costs_the_party_not_the_whole_village(self):
        history = self.history([100, 40], [0, 1])
        history.raid(0, 10, Draw(0.99))
        self.assertAlmostEqual(
            history.people[0].households, 100 - PARTY_KILLED_ON_FAILURE * PARTY_SHARE * 100
        )
        self.assertEqual(history.ledger[-1]["details"]["outcome"], "repelled")

    def test_a_successful_raid_sends_refugees_to_their_own_people(self):
        history = self.history([100, 40, 50], [0, 1, 1])
        history.raid(0, 10, Draw(0.0))
        details = history.ledger[-1]["details"]
        self.assertEqual((details["outcome"], details["refuge"]), ("raided", 20))
        self.assertAlmostEqual(details["killed"], KILLED_ON_SUCCESS * 40)
        self.assertAlmostEqual(history.people[20].households, 50 + details["fled"])

    def test_a_raid_that_leaves_a_hamlet_seizes_it(self):
        history = self.history([100, 13, 50], [0, 1, 1])
        history.raid(0, 10, Draw(0.0))
        self.assertEqual(history.people[10].households, COHORT)
        self.assertEqual(history.majority(10), 0)
        self.assertEqual([e["type"] for e in history.ledger], ["place_seized", "raid"])

    def test_a_small_place_raided_twice_within_30_years_flees_to_a_larger_kin_place(self):
        history = self.history([100, 25, 10, 60], [0, 1, 1, 1])
        history.won[10] = [480]
        history.raid(0, 10, Draw(0.0))
        self.assertTrue(history.people[10].abandoned)
        self.assertEqual(history.people[10].abandoned_in, 500)
        abandoned, raid = history.ledger
        self.assertEqual(abandoned["details"]["cause"], "flight after repeated raids")
        self.assertEqual(raid["details"]["outcome"], "fled")
        self.assertGreater(history.people[30].households, 60)  # not the smaller place at 20

    def test_a_raided_place_avenges_the_raid_the_next_decade(self):
        history = self.history([100, 40], [0, 1])
        history.raid(0, 10, Draw(0.99))
        self.assertEqual(history.grievances, {10: {0: [500, 1, 0.0]}})
        history.year = 510
        # 0.17 neither settles (0.15) nor fails the revenge draw (0.2), and the raid succeeds.
        with patch("worldwright.history.terrain.rng", return_value=Draw(0.17)):
            history.feuds()
        revenge = history.ledger[-1]
        self.assertEqual((revenge["site"], revenge["details"]["raider"]), (0, 10))
        self.assertEqual((revenge["details"]["feud"], revenge["details"]["revenge"]), (1, True))
        held = {holder: items for holder, items in history.grievances.items() if items}
        self.assertEqual(held, {0: {10: [510, 1, 5.0]}})

    def test_a_settled_feud_pays_back_the_plunder(self):
        history = self.history([100, 40], [0, 1])
        history.raid(0, 10, Draw(0.0))
        history.year = 510
        with patch("worldwright.history.terrain.rng", return_value=Draw(0.1)):
            history.feuds()
        settled = history.ledger[-1]
        self.assertEqual((settled["type"], settled["site"]), ("feud_settled", 10))
        self.assertAlmostEqual(settled["details"]["paid"], 5.0)
        self.assertAlmostEqual(history.people[0].stocks, 10.0)
        self.assertEqual(history.grievances, {})

    def test_only_places_on_marginal_ground_know_marginal_sites(self):
        terrain = Grid(dict.fromkeys((0, 20, 7000, 9050), 20.0), {})
        terrain.marginal[[7000, 9050]] = True
        terrain.far = {
            0: (np.array([20, 9050]), np.array([20.0, 30.0])),
            7000: (np.array([20, 9050]), np.array([25.0, 15.0])),
        }
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.terrain, history.reach, history.partners, history.heard = terrain, {}, {}, {}
        history.land, history.main = np.ones(WIDTH * WIDTH, int), 1
        self.assertEqual(history.known(0)[0].tolist(), [20])
        self.assertEqual(history.known(7000)[0].tolist(), [20, 9050])

    def test_an_abandoned_site_reopens_after_twenty_years(self):
        history = ChoiceHistory.__new__(ChoiceHistory)
        history.people = {5: Settlement(5, 0, None, 0.0, 0.0, abandoned=True, abandoned_in=700)}
        history.year = 700 + RESETTLE_YEARS - 10
        self.assertFalse(history.reopened(5))
        history.year = 700 + RESETTLE_YEARS
        self.assertTrue(history.reopened(5))


class PolityTests(unittest.TestCase):
    def history(self, sizes, routes, peoples=None):
        """A polity of the given places with the first as its capital."""
        terrain = Grid(dict.fromkeys(sizes, 20.0), routes)
        history = PolityHistory.__new__(PolityHistory)
        history.terrain = terrain
        history.people = {c: Settlement(c, 0, None, h, 0.0) for c, h in sizes.items()}
        history.parent, history.children, history.seats = {}, defaultdict(list), {}
        history.pid, history.members_of, history._majority, history.vassals = {}, {}, {}, {}
        history.reigns, history.houses, history.reign = [], [], {}
        history.last_reign, history.vassal_house, history.waiting = {}, {}, {}
        history.identity = {c: np.eye(2)[(peoples or {}).get(c, 0)] for c in sizes}
        capital = next(iter(sizes))
        history.make(capital, list(sizes))
        return history, capital

    def test_a_town_capital_rules_other_towns_as_seats_and_each_centre_a_district(self):
        # Capital 0 and town 50 are 40 units apart; place 60 is 40 from the town, within a
        # kingdom's longer reach; 90 is 50 from the town, out of reach.
        routes = {
            0: {50: 40.0, 60: 70.0, 90: 89.0},
            50: {0: 40.0, 60: 40.0, 90: 50.0},
            60: {0: 70.0, 50: 40.0},
            90: {0: 89.0, 50: 50.0},
        }
        history, capital = self.history({0: 200, 50: 150, 60: 20, 90: 20}, routes)
        broke = history.rebuild(capital)
        self.assertEqual(history.seats[0], {50})
        self.assertEqual((history.parent[50], history.parent[60]), (0, 50))
        self.assertEqual(broke, [[90]])
        self.assertEqual(history.kind(0), "kingdom")

    def test_a_taken_capital_becomes_a_vassal_seat_whatever_its_size(self):
        # Village capital 0 takes the whole polity of village 50, which holds place 60.
        routes = {0: {50: 40.0}, 50: {0: 40.0, 60: 20.0}, 60: {50: 20.0}}
        history, capital = self.history({0: 60, 50: 40, 60: 20}, routes)
        history.make(50, [50, 60])
        history.absorb(0, [50, 60])
        broke = history.rebuild(0)
        self.assertEqual((history.vassals[0], history.seats[0], broke), ({50}, {50}, []))
        self.assertEqual(
            (history.role(50), history.parent[60], history.kind(0)), ("vassal", 50, "kingdom")
        )

    def test_a_vassal_seat_that_throws_off_its_overlord_restores_its_house(self):
        # Village 50 rules place 60 until village 0 takes them both, then rises in 510.
        routes = {0: {50: 40.0}, 50: {0: 40.0, 60: 20.0}, 60: {50: 20.0}}
        history, _ = self.history({50: 40, 60: 20, 0: 60}, routes)
        history.ledger, history.year = [], 500
        history.make(0, [0])
        history.rebuild(50)
        first = history.crown(50, "founded")
        history.absorb(0, [50, 60])
        history.members_of.pop(50)
        history.settle(0)
        history.taken(50, 0, "conquered", None)
        self.assertEqual((first["ended"], history.vassal_house), ("conquered", {50: "h1"}))
        history.year, history.total, history.total0 = 510, {}, {}
        history.totals(0)
        # The rising is attempted (0.0) and the overlord does not prevail (0.99).
        draws = iter([0.0, 0.99])
        with patch(
            "worldwright.history.terrain.rng",
            return_value=SimpleNamespace(random=lambda: next(draws)),
        ):
            history.secessions()
        rising, reign = history.ledger[-1], history.reigns[-1]
        self.assertTrue(rising["details"]["succeeded"])
        self.assertEqual(
            (reign["polity"], reign["house"], reign["began"], reign["predecessor"]),
            (50, "h1", "rebellion", "r1"),
        )
        self.assertEqual((reign["start_event"], len(history.houses)), (rising["id"], 1))
        # The saved record names the restored house and gives every reign back.
        saved = compact(history.reigns)
        self.assertEqual(saved["reigns"][-1]["house"], "h1")
        full = {"reigns": history.reigns, "houses": history.houses}
        self.assertEqual(expand(saved, history.ledger), full)

    def test_a_crisis_that_leaves_the_capital_alone_waits_and_restores_its_house(self):
        # Chief 0 rules only place 50; the chief dies (0.0) and 50 breaks away (0.0).
        history, capital = self.history({0: 60, 50: 20}, {0: {50: 20.0}, 50: {0: 20.0}})
        history.ledger, history.year = [], 500
        history.rebuild(capital)
        first = history.crown(capital, "founded")
        with patch(
            "worldwright.history.terrain.rng", return_value=SimpleNamespace(random=lambda: 0.0)
        ):
            history.successions()
        crisis = history.ledger[-1]
        self.assertEqual(
            (crisis["type"], crisis["details"]["broke_away"]), ("succession_crisis", [50])
        )
        self.assertEqual((first["ended"], first["end_event"]), ("died", crisis["id"]))
        self.assertEqual((history.reigns, history.reign), ([first], {}))
        self.assertEqual(history.waiting, {0: "h1"})
        # In 520, 0 rules 50 again and its house is restored; the chief lives (0.99).
        history.year = 520
        history.make(0, [0, 50])
        history.rebuild(0)
        with patch(
            "worldwright.history.terrain.rng", return_value=SimpleNamespace(random=lambda: 0.99)
        ):
            history.successions()
        back = history.reigns[-1]
        self.assertEqual(
            (back["began"], back["house"], back["start"], back["predecessor"]),
            ("restored", "h1", 520, "r1"),
        )
        self.assertEqual((history.waiting, len(history.houses)), ({}, 1))
        # The saved record keeps the event the ruler died in, and gives every reign back.
        saved = compact(history.reigns)
        self.assertEqual(saved["reigns"][0]["end_event"], crisis["id"])
        full = {"reigns": history.reigns, "houses": history.houses}
        self.assertEqual(expand(saved, history.ledger), full)

    def test_a_waiting_seat_taken_in_war_forgets_its_house(self):
        history, capital = self.history({0: 60, 50: 20}, {0: {50: 20.0}, 50: {0: 20.0}})
        history.waiting = {50: "h1"}
        history.make(0, [0, 50])
        history.taken(50, 0, "conquered", None)
        self.assertEqual((history.waiting, history.vassal_house), ({}, {}))

    def test_a_much_weaker_neighbour_submits_without_battle(self):
        terrain = Grid({0: 20.0, 50: 20.0}, {0: {50: 20.0}, 50: {0: 20.0}})
        history = PolityHistory.__new__(PolityHistory)
        history.terrain, history.ledger, history.year = terrain, [], 500
        history.people = {
            0: Settlement(0, 0, None, 200, 0.0, previous_peak=200),
            50: Settlement(50, 0, None, 20, 0.0),
        }
        history.parent, history.children, history.seats = {}, defaultdict(list), {}
        history.pid, history.members_of, history._majority, history.vassals = {}, {}, {}, {}
        history.reigns, history.houses, history.reign = [], [], {}
        history.last_reign, history.vassal_house, history.waiting = {}, {}, {}
        history.identity = {0: np.eye(2)[0], 50: np.eye(2)[1]}
        history.total, history.total0 = {}, {}
        for c in (0, 50):
            history.make(c, [c])
        history.year = next(
            y for y in range(500, 10**6, 10) if rng(terrain.seed, "polity", y, 0, 2).random() < 0.9
        )
        history.war(0, blocked={0})
        self.assertEqual(history.ledger[-1]["type"], "submission")
        self.assertEqual((history.pid[50], history.people[50].households), (0, 20))

    def test_a_village_capital_has_no_seats(self):
        routes = {0: {50: 40.0}, 50: {0: 40.0}}
        history, capital = self.history({0: 60, 50: 150}, routes)
        broke = history.rebuild(capital)
        self.assertEqual((history.seats[0], broke), (set(), [[50]]))
        self.assertEqual(history.kind(0), "chiefdom")

    def test_a_kingdom_of_two_peoples_is_an_empire_and_its_places_do_not_raid_each_other(self):
        routes = {0: {50: 40.0, 60: 20.0}, 50: {0: 40.0, 60: 30.0}, 60: {0: 20.0, 50: 30.0}}
        history, capital = self.history({0: 200, 50: 150, 60: 20}, routes, peoples={50: 1})
        history.rebuild(capital)
        self.assertEqual(history.kind(0), "empire")
        self.assertFalse(history.may_raid(60, 50))


class DiseaseTests(unittest.TestCase):
    def test_an_epidemic_follows_links_and_not_mere_nearness(self):
        history = DiseaseHistory.__new__(DiseaseHistory)
        adjacency = {1: {2}, 2: {1, 3}, 3: {2}}
        self.assertEqual(history.spread(1, adjacency, 0.4, Draw(0.0)), [1, 2, 3])
        self.assertEqual(history.spread(1, adjacency, 0.4, Draw(0.99)), [1])
        # A place with no links is safe from an epidemic, however close.
        self.assertEqual(history.spread(4, adjacency, 0.4, Draw(0.0)), [4])

    def test_plague_also_passes_to_unlinked_neighbours(self):
        history = DiseaseHistory.__new__(DiseaseHistory)
        near = {1: [5], 2: [], 5: []}
        infected = history.spread(1, {1: {2}, 2: {1}}, 0.8, Draw(0.0), near, 0.5)
        self.assertEqual(infected, [1, 2, 5])

    def test_a_pox_reaches_a_place_only_through_its_susceptible_share(self):
        history = DiseaseHistory.__new__(DiseaseHistory)
        adjacency = {1: {2}, 2: {1}}
        self.assertEqual(history.spread(1, adjacency, 0.4, Draw(0.1), immune={2: 1.0}), [1])
        self.assertEqual(history.spread(1, adjacency, 0.4, Draw(0.1), immune={2: 0.5}), [1, 2])

    def test_a_linked_group_of_fifty_thousand_households_has_the_pox_endemic(self):
        history = DiseaseHistory.__new__(DiseaseHistory)
        history.immune, history.endemic_households, history.year = {3: 0.2}, [], 10
        active = {c: SimpleNamespace(households=h) for c, h in ((1, 30e3), (2, 25e3), (3, 40e3))}
        history.endemic(active, {1: {2}, 2: {1}})
        self.assertEqual(history.immune, {1: 0.9, 2: 0.9, 3: 0.2})
        self.assertEqual(history.endemic_households, [{"year": 10, "households": 55e3}])

    def test_links_include_last_decades_migrants_raiders_and_refugees(self):
        history = DiseaseHistory.__new__(DiseaseHistory)
        history.service_before, history.service_flows = {(1, 2)}, [{"from": 3, "to": 4}]
        history._seen = 0
        history.ledger = [
            {"type": "migration", "site": 5, "details": {"destination": 6}},
            {"type": "raid", "site": 7, "details": {"raider": 8, "refuge": 9}},
        ]
        links = history.links(dict.fromkeys(range(1, 10)))
        self.assertEqual(
            {k: sorted(v) for k, v in links.items() if k in (1, 3, 5, 7)},
            {1: [2], 3: [4], 5: [6], 7: [8, 9]},
        )
        # The next decade sees only events after this one.
        history.service_before, history.service_flows = set(), []
        self.assertEqual(dict(history.links(dict.fromkeys(range(1, 10)))), {})


class RoadTests(unittest.TestCase):
    def test_busy_land_cells_become_road_and_go_back_to_track_when_traffic_stops(self):
        # Route 0-3 carries 60 a decade until year 50; route 3-5 carries 60 throughout, in
        # both directions, and crosses water at cell 4.
        routes = [
            {"id": "0-3", "path": [0, 1, 2, 3], "boat": []},
            {"id": "3-5", "path": [3, 4, 5], "boat": [4]},
        ]
        snapshots = []
        for year in range(0, 160, 10):
            flows = [] if year == 0 else [{"id": "3-5", "food": 30.0}, {"id": "3-5", "ore": 30.0}]
            if 0 < year <= 50:
                flows.append({"id": "0-3", "food": 40.0, "metal": 20.0})
            snapshots.append({"year": year, "routes": flows})
        spans = road_spans({"routes": routes, "snapshots": snapshots}, 6)
        self.assertEqual(
            spans, [[0, 50, 150], [1, 50, 150], [2, 50, 150], [3, 50, None], [5, 50, None]]
        )


class OreTests(unittest.TestCase):
    def history(self, **deposits):
        history = History.__new__(History)
        history.terrain = TerrainStub(
            seed=1,
            deposits={c: {"mineral": m, "stock": 100.0} for c, m in deposits.items()},
            ore_access={},
        )
        history.reserves = dict.fromkeys(deposits, 0.0)
        history.ore_yield = dict.fromkeys(deposits, 1.0)
        history.unfound, history.deepened = set(), set()
        history.people, history.ledger, history.year = {}, [], 10
        return history

    def test_bog_iron_regrows_to_its_stock_and_copper_is_followed_deeper_once(self):
        history = self.history(**{"1": "bog iron", "2": "copper"})
        history.reserves["1"] = 97.0
        history.ore_changes()
        self.assertEqual(history.reserves["1"], 100.0)
        self.assertEqual(history.reserves["2"], 200.0)
        self.assertEqual(history.ore_yield["2"], 0.5)
        history.reserves["2"] = 0.0
        history.ore_changes()
        self.assertEqual((history.reserves["2"], history.ore_yield["2"]), (0.0, 0.5))

    def test_hidden_ore_is_found_only_by_a_place_of_ten_households_within_reach(self):
        history = self.history(**{"1": "copper", "2": "copper"})
        history.unfound = {"1", "2"}
        history.people = {
            7: SimpleNamespace(abandoned=False, households=12.0),
            8: SimpleNamespace(abandoned=False, households=9.0),
        }
        history.terrain.ore_access = {7: {"1": 4.0}, 8: {"2": 1.0}}
        with patch("worldwright.history.terrain.rng", lambda *keys: Draw(0.0)):
            history.ore_changes()
        self.assertEqual(history.unfound, {"2"})
        self.assertEqual(history.reserves, {"1": 100.0, "2": 0.0})
        self.assertEqual(history.ledger[-1]["details"]["finder"], 7)


class LivelihoodTests(unittest.TestCase):
    def history(self, places, wild=None, sources=(), near=None):
        history = History.__new__(History)
        history.terrain = TerrainStub(
            size=100, wild=wild or {}, salt_sources=list(sources), salt_near=near or {}
        )
        history.claims, history.ledger, history.year = set(), [], 10
        history.people = places
        return history

    def test_wild_food_is_shared_among_places_and_lost_to_cleared_fields(self):
        # Places 1 and 2 both reach woodland cell 5; place 2 alone reaches 6 and shore 7.
        wild = {
            1: (np.array([5]), np.array([WILD_FOOD])),
            2: (np.array([5, 6, 107]), np.array([WILD_FOOD, WILD_FOOD, SHORE_FOOD])),
            3: (np.zeros(0, dtype=np.int64), np.zeros(0)),
        }
        history = self.history({}, wild)
        active = dict.fromkeys([1, 2, 3])
        food = history.wild_capacity(active)
        self.assertAlmostEqual(food[1], WILD_FOOD / 2)
        self.assertAlmostEqual(food[2], WILD_FOOD / 2 + WILD_FOOD + SHORE_FOOD)
        self.assertNotIn(3, food)
        # A field on cell 7 clears woodland there but leaves the strand, keyed apart.
        history.claims = {5, 7}
        food = history.wild_capacity(active)
        self.assertNotIn(1, [c for c, v in food.items() if v])
        self.assertAlmostEqual(food[2], WILD_FOOD + SHORE_FOOD)

    def salt_rows(self, places):
        def row(labor):
            return {
                "labor": labor,
                "grazing": 0.0,
                "fishing": 0.0,
                "hunting": 0.0,
                "salting": 0.0,
                "hauling": 0.0,
                "salt": 0.0,
                "salt_imports": 0.0,
                "salt_exports": 0.0,
            }

        return {cell: row(labor) for cell, labor in places.items()}

    def test_salt_is_made_by_the_nearest_place_of_ten_households_for_itself_first(self):
        sites = {
            1: Settlement(1, 0, None, 9.0, 0.0),
            2: Settlement(2, 0, None, 100.0, 0.0),
            3: Settlement(3, 0, None, 300.0, 0.0, fuel=10.0),
            4: Settlement(4, 0, None, 50.0, 0.0),
        }
        sources = [{"cell": 50, "kind": "solar pan"}, {"cell": 60, "kind": "boiled pan"}]
        near = {50: [(1.0, 1), (2.0, 2)], 60: [(3.0, 3)]}
        history = self.history(sites, sources=sources, near=near)
        rows = self.salt_rows({1: 0.0, 2: 5.0, 3: 0.5, 4: 0.0})
        neighbors = {1: {}, 2: {3: 11.0, 4: 5.0}, 3: {2: 11.0}, 4: {2: 5.0}}
        capacity = {(2, 3): 0.6, (2, 4): 1.0}
        flows = defaultdict(lambda: defaultdict(float))
        flows[3, 2]["food"] = 1.0
        worked = history.salt_trade(sites, rows, neighbors, capacity, flows)
        # Place 1 is too small, so place 2 works the solar pan. Place 3 boils salt for itself
        # until its labor runs out, and buys the rest from 2, up to the link's capacity.
        # Place 4 is nearer to 2 but traded nothing with it this decade, so it gets no salt.
        self.assertNotIn((2, 4), flows)
        self.assertEqual(rows[4]["salt_imports"], 0.0)
        self.assertEqual({source: place for source, (place, _) in worked.items()}, {50: 2, 60: 3})
        self.assertAlmostEqual(rows[2]["salt"], SALT_PER_HOUSEHOLD * 100 + 0.6)
        self.assertAlmostEqual(rows[3]["salt"], 0.5 / 0.8)
        self.assertAlmostEqual(sites[3].fuel, 10.0 - 0.5 / 0.8)
        self.assertAlmostEqual(flows[2, 3]["salt"], 0.6)
        self.assertAlmostEqual(capacity[2, 3], 0.0)
        self.assertAlmostEqual(rows[2]["hauling"], 0.6 * 11.0 / 110)
        self.assertGreater(rows[2]["salt"], SALT_WORKS)

    def test_market_towns_pass_salt_on_only_along_links_already_used(self):
        # Place 2 makes salt. Market town 5 trades with 2 and with 6, so salt reaches 6 in
        # two legs. Place 7 also trades with 2 and with 8, but 7 is no market, so 8 gets none.
        sites = {
            2: Settlement(2, 0, None, 100.0, 0.0),
            5: Settlement(5, 0, None, 50.0, 0.0, market=True),
            6: Settlement(6, 0, None, 50.0, 0.0),
            7: Settlement(7, 0, None, 50.0, 0.0),
            8: Settlement(8, 0, None, 50.0, 0.0),
        }
        history = self.history(
            sites, sources=[{"cell": 50, "kind": "solar pan"}], near={50: [(1.0, 2)]}
        )
        rows = self.salt_rows({2: 5.0, 5: 1.0, 6: 0.0, 7: 1.0, 8: 0.0})
        links = {(2, 5): 22.0, (5, 6): 11.0, (2, 7): 11.0, (7, 8): 11.0}
        neighbors = defaultdict(dict)
        for (a, b), cost in links.items():
            neighbors[a][b] = neighbors[b][a] = cost
        capacity = dict.fromkeys(links, 10.0)
        flows = defaultdict(lambda: defaultdict(float))
        for a, b in links:
            flows[a, b]["food"] = 1.0
        history.salt_trade(sites, rows, neighbors, capacity, flows)
        want = SALT_PER_HOUSEHOLD * 50
        self.assertAlmostEqual(flows[5, 6]["salt"], want)
        self.assertAlmostEqual(flows[2, 5]["salt"], 2 * want)
        self.assertAlmostEqual(rows[5]["salt_imports"], 2 * want)
        self.assertAlmostEqual(rows[5]["salt_exports"], want)
        self.assertAlmostEqual(rows[5]["hauling"], want * 11.0 / 110)
        self.assertAlmostEqual(rows[8]["salt_imports"], 0.0)
        self.assertNotIn("salt", flows[7, 8])
        self.assertEqual(set(flows), set(links))

    def test_salt_makers_buy_fuel_along_used_links_and_then_food_for_their_work(self):
        # Place 2 boils brine with no wood of its own. Place 3, linked to it by food trade,
        # cuts and sells the fuel; place 4 has wood but no link to 2 and sells none.
        sites = {
            2: Settlement(2, 0, None, 100.0, 0.0),
            3: Settlement(3, 0, None, 100.0, 0.0, fuel=10.0),
            4: Settlement(4, 0, None, 100.0, 0.0, fuel=10.0),
        }
        history = self.history(
            sites, sources=[{"cell": 50, "kind": "brine spring"}], near={50: [(1.0, 2)]}
        )
        rows = self.salt_rows({2: 5.0, 3: 5.0, 4: 5.0})
        for row in rows.values():
            row.update(
                fuel=0.0,
                charcoal=0.0,
                fuel_imports=0.0,
                fuel_exports=0.0,
                food=110.0,
                imports=0.0,
                exports=0.0,
                metalworking=0.0,
                mining=0.0,
            )
        rows[3]["food"] = 200.0
        neighbors = {2: {3: 8.0, 4: 4.0}, 3: {2: 8.0}, 4: {2: 4.0}}
        capacity = {(2, 3): 10.0, (2, 4): 10.0}
        flows = defaultdict(lambda: defaultdict(float))
        flows[3, 2]["food"] = 0.1
        history.salt_trade(sites, rows, neighbors, capacity, flows)
        # 2 makes salt for itself and for 3, which it trades with, but not for 4.
        made = SALT_PER_HOUSEHOLD * 200
        self.assertAlmostEqual(rows[2]["salt"], made)
        self.assertAlmostEqual(flows[3, 2]["fuel"], 0.6 * made)
        self.assertAlmostEqual(sites[3].fuel, 10.0 - 0.6 * made)
        self.assertAlmostEqual(rows[3]["charcoal"], 0.38 * 0.6 * made)
        self.assertAlmostEqual(rows[3]["labor"], 5.0 - (0.38 + 8.0 / 80) * 0.6 * made)
        self.assertEqual(sites[4].fuel, 10.0)
        # The salt work, 0.6 a unit, earns food at 0.85 a unit of work from 3's surplus.
        peers = defaultdict(dict)
        history.salt_provisions(sites, rows, neighbors, capacity, flows, peers)
        self.assertAlmostEqual(rows[2]["imports"], 0.85 * 0.6 * made)
        self.assertAlmostEqual(peers[2][3], 0.85 * 0.6 * made)

    def test_the_view_shows_hunting_only_when_recorded_and_salt_sources_with_their_makers(self):
        record = tiny_record()
        self.assertNotIn("hunting", history_view(record)["sites"][0])
        for snapshot in record["snapshots"]:
            for row in snapshot["sites"]:
                row.update(hunting=2.0, salt=row["id"] == 0)
        record["snapshots"][1]["salt"] = [[8, 0, 1.5]]
        record["geography"]["salt_sources"] = [{"cell": 8, "kind": "salt lake"}]
        view = history_view(record)
        founder = view["sites"][0]
        self.assertEqual(founder["hunting"], [2.0, 2.0])
        self.assertEqual(founder["roles"][1] & view["role_bits"]["salt"], view["role_bits"]["salt"])
        self.assertEqual(
            view["deposits"][-1],
            {"cell": 8, "mineral": "salt lake", "salt": True, "worked": [[10, 0]]},
        )

    def test_a_trial_can_switch_livelihoods_off(self):
        from worldwright.region import livelihoods_setting

        for value, expected in (
            ("none", ()),
            ("salt", ("salt",)),
            ("wild, salt", ("salt", "wild")),
        ):
            with patch.dict("os.environ", {"WORLDWRIGHT_LIVELIHOODS": value}):
                self.assertEqual(livelihoods_setting(), expected)
        with patch.dict("os.environ", {"WORLDWRIGHT_LIVELIHOODS": "quarry"}):
            with self.assertRaisesRegex(ValueError, "unknown livelihood quarry"):
                livelihoods_setting()


def tiny_record():
    route = {
        "id": "0-9050",
        "a": 0,
        "b": 9050,
        "cost": 127.0,
        "path": [0, 1, 9050],
        "boat": [1],
        "transfers": [[0, 1], [1, 9050]],
        "crossings": [],
    }

    def row(cell, households, **roles):
        return {"id": cell, "households": households, "fishing": 15.0, "abandoned": False, **roles}

    return {
        "sites": [
            {"id": 0, "founded": 0, "parent": None, "kind": "open"},
            {"id": 9050, "founded": 10, "parent": 0, "kind": "open"},
        ],
        "routes": [{**route, "path": [0, 2, 9050], "boat": [2], "transfers": [[0, 2], [2, 9050]]}],
        "snapshots": [
            {"year": 0, "sites": [row(0, 12)], "routes": [], "polities": []},
            {
                "year": 10,
                "sites": [row(0, 30, market=True), row(9050, 8)],
                "routes": [{"id": "0-9050", "from": 0, "to": 9050, "food": 1.0}],
                "polities": [],
                "mines": [[5, 0]],
            },
        ],
        "peoples": [],
        "events": [
            {"year": 10, "site": 9050, "type": "settlement_founded", "details": {}},
            {"year": 10, "type": "deep_workings_opened", "details": {"deposit": 5}},
            {"year": 10, "type": "ore_found", "details": {"deposit": 6, "finder": 0}},
        ],
        "founding_choice": {
            "decisions": [
                {
                    "year": 10,
                    "departures": [
                        {"sponsor": 0, "destination": 9050, "cost": 127.0, "island": True}
                    ],
                }
            ],
            "expedition_routes": [route],
        },
        "geography": {
            "deposits": [
                {"cell": 5, "mineral": "copper", "stock": 1.0},
                {"cell": 6, "mineral": "bog iron", "stock": 1.0, "hidden": True},
                {"cell": 7, "mineral": "copper", "stock": 1.0, "hidden": True},
            ]
        },
    }


class HistoryViewTests(unittest.TestCase):
    def test_view_aligns_each_place_with_every_decade(self):
        view = history_view(tiny_record())
        founder, island = view["sites"]
        self.assertEqual(view["years"], [0, 10])
        self.assertEqual(founder["households"], [12, 30])
        self.assertEqual(founder["roles"], [0, view["role_bits"]["market"]])
        self.assertEqual(island["households"], [None, 8])
        self.assertEqual(island["cause"], "longer expedition")
        self.assertTrue(island["island"])
        self.assertEqual(view["routes"][island["journey"]]["id"], "0-9050")
        self.assertEqual(view["active_routes"], [[], [0]])
        self.assertEqual(view["routes"][0]["path"], [0, 2, 9050])
        self.assertEqual(view["routes"][island["journey"]]["path"], [0, 1, 9050])
        # A hidden deposit appears once found; one never found stays off the atlas.
        self.assertEqual(
            view["deposits"],
            [
                {"cell": 5, "mineral": "copper", "deep": 10, "worked": [[10, 0]]},
                {"cell": 6, "mineral": "bog iron", "found": 10, "finder": 0},
            ],
        )

    def test_saved_history_is_byte_identical_and_renders_safely_inline(self):
        with tempfile.TemporaryDirectory() as folder:
            region = Path(folder)
            save_history(region / "history.json.gz", tiny_record())
            first = (region / "history.json.gz").read_bytes()
            save_history(region / "history.json.gz", tiny_record())
            self.assertEqual(first, (region / "history.json.gz").read_bytes())
            self.assertEqual(load_history(region / "history.json.gz"), tiny_record())
            manifest = {"schema_version": 5, "seed": 3, "sea_native": 0}
            manifest["climate"] = {
                "water_code": 0,
                "families": [{"label": "Land", "color": "#345678"}],
                "biomes": [{"label": "Land", "family": 0, "color": "#123456"}],
            }
            (region / "world.json").write_text(json.dumps(manifest), encoding="utf-8")
            graph = {"nodes": [], "reaches": [], "label": "elevation < 10 m"}
            (region / "rivers.json").write_text(json.dumps(graph), encoding="utf-8")
            z = np.arange(9).reshape(3, 3)
            zeros = np.zeros_like(z)
            np.savez(
                region / "layers.npz",
                ocean=z == 0,
                lake_id=np.full_like(z, -1),
                native_relief=z,
                elevation_m=z,
                drainage_elevation_m=z,
                basin=zeros,
                biome_id=zeros,
                temperature_c=zeros,
                moisture_ratio=zeros,
                precipitation_mm_year=zeros,
            )
            html = render(region).read_text(encoding="utf-8")
            encoded = html.split("const data = ", 1)[1]
            data, end = json.JSONDecoder().raw_decode(encoded)
            self.assertNotIn("<", encoded[:end])
            self.assertEqual(data["graph"], graph)
            self.assertEqual(data["living"], history_view(tiny_record()))
            self.assertIn("const living = data.living;", html)


class SearchTests(unittest.TestCase):
    def test_search_traces_each_route_once_and_reads_shared_inputs(self):
        # A walking line 0-1-2-3 with unit steps; layers 1 and 2 stay empty.
        land = np.zeros((4, 4))
        for a in range(3):
            land[a, a + 1] = land[a + 1, a] = 1.0
        graph = block_diag((csr_matrix(land), csr_matrix((4, 4)), csr_matrix((4, 4))), format="csr")
        cells, deposits = np.arange(4), np.array([3])
        compacted = searches.compact(graph, cells, 4, deposits)
        self.assertEqual(compacted[0].shape, (4, 4))  # only the walking layer has edges
        small, used, targets, ore_at = compacted
        inputs = (small, {}, cells, 4, deposits, 2.5, 1.5, used, targets, ore_at)
        cell, (far, costs), reachable, paths, ore = searches.search(inputs, 1)
        self.assertEqual((cell, far.tolist(), costs.tolist()), (1, [0, 2, 3], [1.0, 1.0, 2.0]))
        self.assertEqual(reachable, {0: 1.0, 2: 1.0})
        self.assertEqual(list(paths), [2])
        self.assertEqual(paths[2]["path"], [1, 2])
        self.assertEqual(ore, {3: 2.0})
        shared = searches.Shared(*inputs)
        try:
            again = searches.search_task(shared.spec, 1)
        finally:
            searches._attached.clear()
            shared.close()
        self.assertEqual(again[2:], (reachable, paths, ore))
        trip = searches.trace(inputs, 1, 3, 2.0)
        self.assertEqual((trip["id"], trip["path"], trip["cost"]), ("1-3", [1, 2, 3], 2.0))


if __name__ == "__main__":
    unittest.main()
