import unittest
from collections import defaultdict
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from worldwright.history.core import History
from worldwright.history.peoples import assimilate
from worldwright.history.polities import PolityHistory
from worldwright.history.rules import CLEAR_WOODLAND, CLEAR_WOODLAND_WORK, COHORT, WELL_COST
from worldwright.history.terrain import Candidate, Terrain


class TerrainStub(SimpleNamespace):
    """A terrain of only the fields a test sets, drawing from the world seed."""

    stage_seeds = {}
    rng = Terrain.rng
    wild = {}
    salt_sources = ()
    livelihoods = frozenset()


def village_history(households, routes, vacant=()):
    cells = sorted(set(households) | set(vacant))
    width = height = 64
    size = width * height
    terrain = TerrainStub(
        seed=7,
        width=width,
        height=height,
        size=size,
        founders=list(households),
        cells=np.array(cells),
        candidates={c: Candidate(c, (), (), {}, {}, (), 20.0) for c in cells},
        field_yield=np.zeros(size),
        timber=np.zeros(size, dtype=bool),
        ocean=np.zeros((height, width), dtype=bool),
        biome=np.zeros(size, dtype=int),
        marginal=np.zeros(size, dtype=bool),
        deposits={},
        shocks=[],
        shocks_by_year=defaultdict(list),
        connections=lambda c: routes.get(c, {}),
    )
    history = PolityHistory(terrain)
    history.year = 500
    history.ledger.clear()
    history.ague[:] = False
    for cell, size in households.items():
        history.people[cell].households = size
    return history


class HistoryRepairsTests(unittest.TestCase):
    def test_abandonment_migrants_carry_their_recent_arrivals_onward(self):
        neighbors = {0: {10: 40}, 10: {0: 40, 20: 40}, 20: {10: 40}}
        history = village_history({0: 30, 10: 5, 20: 25}, neighbors)
        history.immune.update({0: 0.8, 10: 0.4, 20: 0.1})
        for site in history.people.values():
            site.stocks = 0.0
        history.people[10].weak = 1
        rows = History.base_provisions(
            history, history.people, defaultdict(lambda: 1.0), defaultdict(list)
        )
        for cell, food, jobs in ((0, 0, 100), (10, 7, 7), (20, 100, 100)):
            rows[cell].update(food=food, primary_capacity=jobs)

        history.population(history.people, rows, neighbors, {})

        moves = [event["details"] for event in history.ledger if event["type"] == "migration"]
        self.assertEqual([move["destination"] for move in moves], [10, 20])
        self.assertTrue(history.people[10].abandoned)
        first, onward = (move["households"] for move in moves)
        final = history.people[20].households
        original = final - onward
        ancestry = np.array([first, onward - first, original]) / final
        np.testing.assert_allclose(history.descent[20], ancestry)
        np.testing.assert_allclose(history.identity[20], assimilate(ancestry))
        self.assertAlmostEqual(history.immune[20], ancestry @ [0.8, 0.4, 0.1])

    def test_immunity_follows_replacement_settlers_and_joins_an_existing_refuge(self):
        history = village_history({0: 100, 10: 13, 20: 50}, {10: {0: 10, 20: 10}})
        history.identity[20] = history.identity[10].copy()
        history.immune.update({0: 0.0, 10: 0.9, 20: 0.2})

        history.raid(0, 10, SimpleNamespace(random=lambda: 0.0))

        raid = history.ledger[-1]["details"]
        self.assertEqual((raid["outcome"], raid["refuge"]), ("seized", 20))
        self.assertEqual((history.people[10].households, history.immune[10]), (COHORT, 0.0))
        self.assertAlmostEqual(
            history.immune[20], (50 * 0.2 + raid["fled"] * 0.9) / (50 + raid["fled"])
        )

    def test_refuge_avoids_the_seized_site_and_inherits_fleeing_households_immunity(self):
        routes = {0: {10: 20, 20: 40, 34: 60}, 10: {0: 20, 20: 20, 34: 40}}
        history = village_history({0: 100, 10: 13}, routes, vacant=(20, 34))
        history.terrain.marginal[34] = True
        history.immune[10] = 0.9
        self.assertEqual(history.refuge_site(10), 20)

        history.raid(0, 10, SimpleNamespace(random=lambda: 0.0))

        self.assertEqual(history.ledger[-1]["details"]["refuge"], 34)
        self.assertIn(history.majority(34), history.refuge_born)
        self.assertEqual(history.immune[34], 0.9)

    def test_refugees_without_stores_dig_their_well_and_pay_with_a_lean_first_decade(self):
        routes = {0: {10: 20, 20: 40, 34: 60}, 10: {0: 20, 20: 20, 34: 40}}
        history = village_history({0: 100, 10: 13}, routes, vacant=(20, 34))
        history.terrain.candidates[34] = Candidate(34, (), (), {}, {}, (), 20.0, "well")
        history.people[10].stocks = 0.0

        history.raid(0, 10, SimpleNamespace(random=lambda: 0.0))

        self.assertEqual(history.ledger[-1]["details"]["refuge"], 34)
        founding = next(e for e in history.ledger if e["type"] == "settlement_founded")
        self.assertEqual((founding["site"], founding["details"]["dug_well"]), (34, True))
        self.assertNotIn("setup_cost", founding["details"])
        self.assertEqual(history.well_debts, {34: WELL_COST})
        self.assertIsNone(history.digging)

        refuge = history.people[34]
        row = {
            "food": 0.0,
            "imports": 0.0,
            "exports": 0.0,
            "labor": 20.0,
            "clearance_cost": 0.0,
            "clearance_work": 0.0,
        }
        history.expand_fields({34: refuge}, {34: row})
        work = WELL_COST * CLEAR_WOODLAND_WORK / CLEAR_WOODLAND
        self.assertEqual((row["clearance_cost"], row["clearance_work"]), (WELL_COST, work))
        self.assertAlmostEqual(row["labor"], 20.0 - work)
        self.assertEqual(history.well_debts, {})
        self.assertEqual(history.ledger[-1]["type"], "well_dug")

    def test_settlement_preserves_the_feud_id_and_can_repay_part_of_the_plunder(self):
        history = village_history({0: 100, 10: 40}, {10: {0: 10}})
        history.raid(0, 10, SimpleNamespace(random=lambda: 0.0))
        raid = history.ledger[-1]["details"]
        history.year += 10
        history.people[0].stocks = 2.0
        with patch(
            "worldwright.history.terrain.rng", return_value=SimpleNamespace(random=lambda: 0.1)
        ):
            history.feuds()

        settlement = history.ledger[-1]
        self.assertEqual(settlement["type"], "feud_settled")
        self.assertEqual(settlement["details"], {"raider": 0, "feud": raid["feud"], "paid": 2.0})
        self.assertAlmostEqual(history.people[0].stocks, 0.0)
        self.assertEqual(history.grievances, {})

    def test_plague_wave_counts_realized_losses_after_another_epidemic(self):
        history = village_history({0: 100, 10: 100}, {0: {10: 10}, 10: {0: 10}})
        history.great_year = history.year
        history.coastal[0] = True
        history.service_before = {(0, 10)}
        fever = {
            "id": "s1",
            "year": history.year,
            "cell": 0,
            "radius_km": 10,
            "type": "epidemic",
            "disease": "fever",
            "strength": 0.6,
        }
        history.terrain.shocks_by_year[history.year] = [(fever, 1.0)]
        draw = SimpleNamespace(
            random=lambda: 0.0, uniform=lambda a, b: (a + b) / 2, choice=lambda *_args, **_kwargs: 0
        )

        with patch("worldwright.history.terrain.rng", return_value=draw):
            history.base_provisions(history.people, defaultdict(lambda: 1.0), {})

        disease_events = [e["details"] for e in history.ledger if e["type"] == "shock_impact"]
        plague_loss = sum(e["households_lost"] for e in disease_events if e["hazard"] == "plague")
        self.assertEqual(history.waves[-1]["places"], 2)
        self.assertAlmostEqual(history.waves[-1]["households_lost"], plague_loss)
        self.assertAlmostEqual(history.waves[-1]["share"], plague_loss / 200)
        self.assertLess(plague_loss, 200 * 0.45)

    def test_single_place_beyond_district_reach_is_not_kept_as_a_vassal(self):
        routes = {0: {10: 25, 20: 50}, 10: {0: 25, 20: 25}, 20: {0: 50, 10: 25}}
        history = village_history({0: 200, 10: 20, 20: 10}, routes)
        history.make(0, [0, 10])
        history.settle(0)
        with patch(
            "worldwright.history.terrain.rng", return_value=SimpleNamespace(random=lambda: 0.0)
        ):
            history.war(0, blocked=set())

        # A single place is never a vassal seat; it falls outside the district and stays free.
        self.assertNotIn(20, history.vassals.get(0, set()))
        self.assertEqual(history.pid[20], 20)
        self.assertNotIn("submission", [e["type"] for e in history.ledger])

    def test_territorial_submission_counts_places_the_winner_actually_keeps(self):
        routes = {
            0: {10: 25, 20: 45, 50: 40, 70: 70},
            10: {0: 25, 20: 25, 50: 65, 70: 50},
            20: {0: 45, 10: 25, 50: 85, 70: 25},
            50: {0: 40, 10: 65, 20: 85},
            70: {0: 70, 10: 50, 20: 25},
        }
        history = village_history({0: 200, 10: 20, 20: 20, 50: 150, 70: 20}, routes)
        history.make(0, [0, 10, 50])
        history.make(70, [70, 20])
        for capital in (0, 70):
            history.settle(capital)
        with patch(
            "worldwright.history.terrain.rng", return_value=SimpleNamespace(random=lambda: 0.0)
        ):
            history.war(0, blocked=set())

        transfer = history.ledger[-1]
        self.assertEqual((transfer["type"], transfer["site"]), ("territorial_submission", 70))
        self.assertEqual(transfer["details"], {"overlord": 0, "places": 1})
        self.assertEqual((history.pid[20], history.pid[70]), (0, 70))
