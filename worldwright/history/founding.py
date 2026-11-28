"""Let crowded villages stay, settle nearby, or fund a longer expedition.

Island and mainland sites share one rule: the base founding screen and score, extended
past the 57-unit range with an outfitting charge that depends only on route cost.
Research protocol: runs/founding-choice/9022/design.md in the research workspace.
"""

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse.csgraph import dijkstra

from ..travel import itinerary
from .core import COHORT, FOUNDING_INTERVAL, MIN_DISTANCE, START_FIELDS, pair, rng, route_id
from .services import ServiceHistory

NEAR_LIMIT = 57
FAR_LIMIT = 3 * NEAR_LIMIT
MIN_COST = 9
MIN_FOOD = 13
FOOD_CAP = 34
DRAW_PASS = 1.09
SETUP = 0.6 * COHORT
BASE_CHARGE = 1.6 * COHORT


def charge(cost):
    """Provision equivalents a sponsor pays for one group; identical on every landmass."""
    return BASE_CHARGE + SETUP * max(0.0, cost - NEAR_LIMIT) / NEAR_LIMIT


class ChoiceHistory(ServiceHistory):
    def __init__(self, terrain):
        super().__init__(terrain, "new")
        land, _ = ndi.label(~terrain.ocean)
        self.land = land.ravel()
        self.main = int(self.land[terrain.founders[0]])
        self.reach = {}
        self.decisions = []
        self.first_changed = None
        self.expedition_routes = {}

    def known(self, origin):
        """Candidate sites within expedition reach, with control costs kept in ordinary range."""
        if origin not in self.reach:
            t = self.terrain
            cost = dijkstra(t.graph, indices=origin, limit=FAR_LIMIT)
            ends = np.minimum(cost[t.cells], cost[t.cells + 2 * t.size])
            reach = {
                int(c): float(v)
                for c, v in zip(t.cells, ends, strict=True)
                if 0 < v <= FAR_LIMIT and c != origin
            }
            reach.update(t.connections(origin))
            self.reach[origin] = reach
        return self.reach[origin]

    def route(self, origin, destination):
        t = self.terrain
        cost, parents = dijkstra(
            t.graph, indices=origin, limit=FAR_LIMIT + 1, return_predecessors=True
        )
        end = destination
        if cost[destination + 2 * t.size] < cost[destination]:
            end = destination + 2 * t.size
        path = itinerary(origin, end, parents, t.crossings, t.size)
        return {
            "id": route_id(pair(origin, destination)),
            "a": origin,
            "b": destination,
            "cost": float(cost[end]),
            **path,
        }

    def starter_food(self, cell, environment):
        c = self.terrain.candidates[cell]
        fields = [f for f in c.open_fields if f not in self.claims][:START_FIELDS]
        start = sum(self.terrain.field_yield[fields]) * environment[cell]
        start += sum(c.pasture.values()) + sum(c.fish.values())
        return float(start)

    def screened(self, site, row):
        if site.households < 28:
            return "fewer than 28 households"
        if site.stocks < BASE_CHARGE:
            return "stores below 12.8"
        if site.abandoned:
            return "abandoned"
        if self.year - site.last_foundation < FOUNDING_INTERVAL:
            return "founding cooldown"
        if row["inundated"]:
            return "inundated"
        if site.households - COHORT < 19:
            return "too few would remain"
        if site.households < 0.76 * row["jobs"] and site.households < 0.75 * row["net_food"]:
            return "ample food and work at home"
        return None

    def options(self, active, rows, environment, occupied):
        """Evaluate every known site for every sponsor under the control and choice rules."""
        control, choice, sponsors = [], [], {}
        screen_counts = {}
        for a, site in sorted(active.items()):
            row = rows[a]
            reason = self.screened(site, row)
            if reason:
                screen_counts[reason] = screen_counts.get(reason, 0) + 1
                continue
            home = row["net_food"] / site.households
            record = {
                "sponsor": a,
                "households": site.households,
                "stores": site.stocks,
                "net_food": row["net_food"],
                "jobs": row["jobs"],
                "home_food_per_household": home,
                "known_nearby": 0,
                "known_longer": 0,
                "known_island": 0,
                "rejections": {},
                "best_nearby": None,
                "best_longer": None,
                "best_island": None,
            }
            sponsors[a] = record
            near = self.terrain.connections(a)
            for b, cost in sorted(self.known(a).items()):
                band = "nearby" if cost <= NEAR_LIMIT else "longer"
                island = int(self.land[b]) != self.main
                record[f"known_{band}"] += 1
                record["known_island"] += island
                option = {"destination": b, "cost": cost, "band": band, "island": island}
                failed = None
                if cost < MIN_COST:
                    failed = "closer than 9 units"
                elif b in self.people:
                    failed = "occupied"
                elif any(self.terrain.dist(b, o) < MIN_DISTANCE for o in occupied):
                    failed = "too close to an occupied place"
                if failed is None:
                    food = self.starter_food(b, environment)
                    option["starter_food"] = food
                    if food < MIN_FOOD:
                        failed = "starter food below 13"
                if failed is None:
                    draw = float(
                        rng(self.terrain.seed, "founding", self.year, a, b).uniform(0.65, 1.35)
                    )
                    fit = min(food, FOOD_CAP) * draw / (11 + cost)
                    option.update(
                        draw=draw,
                        score=fit,
                        charge=charge(cost),
                        settler_food_per_household=min(food, FOOD_CAP) / COHORT,
                    )
                    if draw < DRAW_PASS:
                        failed = "founding draw below 1.09"
                    elif b in near and cost <= NEAR_LIMIT:
                        # The archived control rule, evaluated on the same state.
                        control.append((-fit, a, b, cost))
                    if failed is None and site.stocks < option["charge"]:
                        failed = "cannot fund the journey"
                    elif failed is None and option["settler_food_per_household"] <= home:
                        failed = "no better than staying"
                option["status"] = failed or "qualifies"
                if failed:
                    record["rejections"][failed] = record["rejections"].get(failed, 0) + 1
                else:
                    choice.append((-option["score"], a, b, cost))
                    key = f"best_{band}"
                    if record[key] is None or option["score"] > record[key]["score"]:
                        record[key] = option
                if island and "score" in option:
                    best = record["best_island"]
                    if best is None or option["score"] > best.get("score", -1):
                        record["best_island"] = option
                elif island and record["best_island"] is None:
                    record["best_island"] = option
        return control, choice, sponsors, screen_counts

    def allocate(self, proposals):
        sent, newly, chosen = set(), [], []
        for _, a, b, cost in sorted(proposals):
            if (
                a in sent
                or b in self.people
                or b in newly
                or any(self.terrain.dist(b, other) < MIN_DISTANCE for other in newly)
            ):
                continue
            newly.append(b)
            sent.add(a)
            chosen.append((a, b, cost))
        return chosen

    def new_settlements(self, active, rows, environment):
        occupied = tuple(s for s, place in self.people.items() if not place.abandoned)
        control, choice, sponsors, screen_counts = self.options(active, rows, environment, occupied)
        control_pick = self.allocate(control)
        choice_pick = self.allocate(choice)
        changed = [(a, b) for a, b, _ in control_pick] != [(a, b) for a, b, _ in choice_pick]
        if changed and self.first_changed is None:
            self.first_changed = self.year
        winners = {a: (b, cost) for a, b, cost in choice_pick}
        for a, record in sponsors.items():
            if a in winners:
                b, cost = winners[a]
                band = "nearby" if cost <= NEAR_LIMIT else "longer"
                record["choice"] = band
                record["destination"] = b
                record["why"] = (
                    "highest-scoring qualifying pair still available after higher-ranked "
                    "departures that decade"
                )
            else:
                record["choice"] = "stay"
                qualifying = record["best_nearby"] or record["best_longer"]
                record["why"] = (
                    "every qualifying site was taken or too close to a site founded earlier "
                    "this decade"
                    if qualifying
                    else "no known site passed all tests"
                )
        self.decisions.append(
            {
                "year": self.year,
                "screen_failures": screen_counts,
                "sponsors": list(sponsors.values()),
                "control_rule_departures": [list(p) for p in control_pick],
                "choice_departures": [list(p) for p in choice_pick],
                "changed": changed,
            }
        )

        newly = []
        departures = []
        for a, b, cost in choice_pick:
            site, row = self.people[a], rows[a]
            debit = charge(cost)
            before = {"households": site.households, "stores": site.stocks}
            site.households -= COHORT
            site.stocks -= debit
            site.last_foundation = self.year
            row["founders_out"] += COHORT
            row["foundation_cost"] += debit
            spoiled = 0.0
            if site.stocks > 0.64 * site.households:
                spoiled = site.stocks - 0.64 * site.households
                row["food_spoiled"] += spoiled
                site.stocks = 0.64 * site.households
            self.found(b, a, COHORT, COHORT)
            newly.append(b)
            if cost > NEAR_LIMIT or int(self.land[b]) != self.main:
                route = self.route(a, b)
                self.expedition_routes[route["id"]] = route
                self.ledger[-1]["details"].update(
                    cause="funded longer expedition" if cost > NEAR_LIMIT else "nearby island",
                    route=route["id"],
                    route_cost=cost,
                )
            departures.append(
                {
                    "sponsor": a,
                    "destination": b,
                    "cost": cost,
                    "band": "nearby" if cost <= NEAR_LIMIT else "longer",
                    "island": int(self.land[b]) != self.main,
                    "households_before": before["households"],
                    "stores_before": before["stores"],
                    "charge": debit,
                    "landing_provisions": float(COHORT),
                    "setup_and_outfitting": debit - COHORT,
                    "spoiled_after_departure": spoiled,
                    "households_after": site.households,
                    "stores_after": site.stocks,
                }
            )
        self.decisions[-1]["departures"] = departures
        return newly

    def run(self):
        record = super().run()
        record["founding_choice"] = {
            "mainland_landmass": self.main,
            "first_changed_decision": self.first_changed,
            "decisions": self.decisions,
            "expedition_routes": [
                self.expedition_routes[k] for k in sorted(self.expedition_routes)
            ],
        }
        return record
