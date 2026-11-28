"""Compare the archived nearby-demand history with one stock-funded overseas founding."""

import argparse
import math
import platform
import subprocess
from collections import Counter
from itertools import pairwise
from pathlib import Path

import numpy as np
import scipy
from scipy import ndimage as ndi
from scipy.sparse.csgraph import dijkstra

from experiments.living_history import (
    COHORT,
    FOUNDING_INTERVAL,
    MIN_DISTANCE,
    ROOT,
    ROUTE_LIMIT,
    START_FIELDS,
    Terrain,
    digest,
    pair,
    read,
    rng,
    route_id,
    write,
)
from experiments.service_history import OUTPUT as SERVICE_OUTPUT
from experiments.service_history import SERVICE_RANGE, ServiceHistory
from worldwright.travel import itinerary

SEED = 9022
OUTPUT = ROOT / "runs/funded-expedition/9022"
NORMAL_LIMIT = 57
VENTURE_LIMIT = 3 * NORMAL_LIMIT
FIRST_YEAR = 30
LAST_YEAR = 950
RESERVE_FRACTION = 0.25
SETUP = 0.6 * COHORT
LANDING_STOCK = COHORT
MIN_FOOD = 13


class ExpeditionHistory(ServiceHistory):
    def __init__(self, terrain):
        super().__init__(terrain, "new")
        land, _ = ndi.label(~terrain.ocean)
        self.ocean = terrain.ocean.ravel()
        self.land = land.ravel()
        self.main = self.land[terrain.founders[0]]
        self.destinations = terrain.cells[self.land[terrain.cells] != self.main]
        origins = terrain.cells[self.land[terrain.cells] == self.main]
        reverse = terrain.graph.transpose().tocsr()
        self.possible = {}
        self.structural = []
        for destination in map(int, self.destinations):
            costs = dijkstra(reverse, indices=destination + 2 * terrain.size)[origins]
            for origin, cost in zip(map(int, origins), map(float, costs), strict=True):
                if not math.isfinite(cost):
                    continue
                self.structural.append((cost, origin, destination))
                if NORMAL_LIMIT < cost <= VENTURE_LIMIT:
                    self.possible.setdefault(origin, {})[destination] = cost
        self.route_cache = {}
        self.expedition = {
            "status": "no_departure",
            "ordinary_founding_limit": NORMAL_LIMIT,
            "expedition_limit": VENTURE_LIMIT,
            "ordinary_freight_limit": ROUTE_LIMIT,
            "ordinary_service_limit": SERVICE_RANGE,
            "island_candidate_cells": self.destinations.tolist(),
            "mainland_landmass": int(self.main),
            "screened_decades": [],
        }

    def route(self, origin, destination):
        key = origin, destination
        if key not in self.route_cache:
            t = self.terrain
            end = destination + 2 * t.size
            costs, parents = dijkstra(
                t.graph, indices=origin, limit=VENTURE_LIMIT, return_predecessors=True
            )
            path = itinerary(origin, end, parents, t.crossings, t.size)
            embark, disembark = path["transfers"]
            launch = costs[embark[0]]
            coast = costs[disembark[1] + 2 * t.size] - launch
            finish = costs[end] - launch - coast
            self.route_cache[key] = {
                "id": route_id(pair(origin, destination)),
                "a": origin,
                "b": destination,
                "cost": float(costs[end]),
                "land_approach_cost": float(launch),
                "boat_and_transfer_cost": float(coast),
                "land_after_landing_cost": float(finish),
                "boat_km": sum(t.dist(a, b) for a, b in pairwise(path["boat"])),
                **path,
            }
        return self.route_cache[key]

    def local_prospect(self, cell, environment):
        c = self.terrain.candidates[cell]
        fields = [f for f in c.open_fields if f not in self.claims][:START_FIELDS]
        # Same starter-food screen as ordinary founding, plus the fisheries'
        # observation-period weather modifier used by the production model.
        pasture = sum(amount for f, amount in c.pasture.items() if f not in self.claims)
        fish = sum(c.fish.values()) * (0.86 + 0.14 * environment[cell])
        crop = float(sum(self.terrain.field_yield[fields]) * environment[cell])
        return {
            "open_fields": len(fields),
            "potential_fields_after_clearance": sum(f not in self.claims for f in c.fields),
            "crop": crop,
            "grazing": pasture,
            "fishing": fish,
            "total": crop + pasture + fish,
        }

    def mainland_choices(self, origin, environment, occupied):
        result = []
        for dest, price in self.terrain.connections(origin).items():
            if (
                not 9 <= price <= NORMAL_LIMIT
                or self.land[dest] != self.main
                or dest in self.people
                or any(self.terrain.dist(dest, other) < MIN_DISTANCE for other in occupied)
            ):
                continue
            candidate = self.terrain.candidates[dest]
            fields = [f for f in candidate.open_fields if f not in self.claims][:START_FIELDS]
            food = sum(self.terrain.field_yield[fields]) * environment[dest]
            food += sum(candidate.pasture.values()) + sum(candidate.fish.values())
            if food < MIN_FOOD:
                continue
            draw = float(rng(SEED, "founding", self.year, origin, dest).uniform(0.65, 1.35))
            result.append(
                {
                    "destination": dest,
                    "cost": price,
                    "reference_food": float(food),
                    "draw": draw,
                    "ordinary_draw_passed": draw >= 1.09,
                    "food_cost_score": min(float(food), 34) / (11 + price),
                }
            )
        return sorted(result, key=lambda r: (-r["food_cost_score"], r["destination"]))

    def flooded(self, dest, route):
        # Also disallow a new departure into the inherited flood recovery period.
        t = self.terrain
        for event in t.shocks:
            if event["type"] != "flood" or not event["year"] <= self.year < event["end"] + 10:
                continue
            strength = float(t.weight(np.array([dest]), event)[0])
            if strength * t.flood_exposure[dest] >= 0.46:
                return True
            crossings = route["crossings"]
            if crossings and self.year < event["end"]:
                if t.weight(np.array(crossings), event).max() >= 0.29:
                    return True
        return False

    def new_settlements(self, active, rows, environment):
        newly = super().new_settlements(active, rows, environment)
        if self.expedition["status"] == "founded" or not FIRST_YEAR <= self.year <= LAST_YEAR:
            return newly
        occupied = tuple(c for c, site in self.people.items() if not site.abandoned)
        choices = []
        check = {"year": self.year, "sponsors": []}
        self.expedition["screened_decades"].append(check)
        for origin in sorted(set(active) & self.possible.keys()):
            site, row = active[origin], rows[origin]
            reason = None
            if site.abandoned or row["inundated"]:
                reason = "sponsor unavailable"
            elif self.year - site.last_foundation < FOUNDING_INTERVAL:
                reason = "ordinary founding cooldown"
            elif site.households < 28:
                reason = "fewer than 28 households"
            elif site.households < 0.76 * row["jobs"] and site.households < 0.75 * row["net_food"]:
                reason = "ample food and work at home"
            site_check = {"sponsor": origin, "reason": reason, "targets": []}
            check["sponsors"].append(site_check)
            if reason:
                continue
            for dest, static_cost in self.possible[origin].items():
                target_check = {"destination": dest, "cost": static_cost}
                site_check["targets"].append(target_check)
                if dest in self.people or any(
                    self.terrain.dist(dest, other) < MIN_DISTANCE for other in occupied
                ):
                    target_check["reason"] = "occupied or too close to another place"
                    continue
                route = self.route(origin, dest)
                embark, disembark = route["transfers"]
                if self.land[embark[0]] == self.land[disembark[1]] or not all(
                    self.ocean[c] for c in route["boat"]
                ):
                    target_check["reason"] = "no cross-island sea leg"
                    continue
                if self.flooded(dest, route):
                    target_check["reason"] = "flood exposure"
                    continue
                prospect = self.local_prospect(dest, environment)
                target_check["prospect"] = prospect
                if prospect["total"] < MIN_FOOD:
                    target_check["reason"] = "insufficient starter food"
                    continue
                cost = route["cost"]
                voyage = SETUP * cost / NORMAL_LIMIT
                debit = LANDING_STOCK + SETUP + voyage
                target_check["stock_debit"] = debit
                remaining_min = RESERVE_FRACTION * (site.households - COHORT)
                if site.stocks - debit < remaining_min:
                    target_check["reason"] = "insufficient stocks after protected reserve"
                    continue
                score = min(34, prospect["total"]) / (11 + cost)
                target_check.update(reason="qualifies", food_cost_score=score)
                choices.append((-score, origin, dest, route, prospect, voyage, debit))
        if not choices:
            return newly

        _, origin, dest, route, prospect, voyage, debit = min(choices)
        site, row = active[origin], rows[origin]
        budget = {
            "households_before": site.households,
            "households_sent": COHORT,
            "households_after": site.households - COHORT,
            "stocks_before": site.stocks,
            "landing_stock": LANDING_STOCK,
            "setup_cost": SETUP,
            "voyage_cost": voyage,
            "stock_debit": debit,
            "stocks_after": site.stocks - debit,
            "minimum_retained_stocks": RESERVE_FRACTION * (site.households - COHORT),
        }
        motive = {
            "sponsor_net_food": row["net_food"],
            "sponsor_jobs": row["jobs"],
            "sponsor_opening_pressure": row["pressure"],
            "sponsor_migration_out": row["migration_out"],
            "sponsor_deaths": row["deaths"],
            "sponsor_departed": row["departed"],
            "near_job_capacity": site.households >= 0.76 * row["jobs"],
            "near_food_capacity": site.households >= 0.75 * row["net_food"],
            "destination_prospect": prospect,
            "mainland_choices": self.mainland_choices(origin, environment, occupied),
        }
        site.households -= COHORT
        site.stocks -= debit
        site.last_foundation = self.year
        row["founders_out"] += COHORT
        row["foundation_cost"] += debit
        self.expedition.update(
            status="founded",
            year=self.year,
            sponsor=origin,
            destination=dest,
            route=route,
            budget=budget,
            motivation=motive,
        )
        self.event("funded_expedition", dest, route=route["id"], sponsor=origin, **budget)
        self.found(dest, origin, COHORT, LANDING_STOCK)
        self.ledger[-1]["details"]["cause"] = "funded sea expedition"
        return [*newly, dest]

    def run(self):
        record = super().run()
        occupied_at = {site["id"]: site["founded"] for site in record["sites"]}
        self.expedition["cheapest_geographic_pair"] = list(min(self.structural))
        self.expedition["cheapest_occupied_pair"] = list(
            min(entry for entry in self.structural if entry[1] in occupied_at)
        )
        record["expedition"] = self.expedition
        return record


def row_at(snapshot, cell):
    return next((row for row in snapshot["sites"] if row["id"] == cell), None)


def verify(control, treated):
    exp = treated["expedition"]
    if exp["status"] == "no_departure":
        assert {k: v for k, v in treated.items() if k != "expedition"} == control
        return {"matched_entire_history": True}
    year = exp["year"]
    sponsor = exp["sponsor"]
    dest = exp["destination"]
    budget = exp["budget"]
    i = year // 10
    assert control["snapshots"][:i] == treated["snapshots"][:i]
    assert [e for e in control["events"] if e["year"] < year] == [
        e for e in treated["events"] if e["year"] < year
    ]
    before, after = control["snapshots"][i], treated["snapshots"][i]
    assert [r for r in before["sites"] if r["id"] != sponsor] == [
        r for r in after["sites"] if r["id"] not in (sponsor, dest)
    ]
    a, a0, b = row_at(after, sponsor), row_at(before, sponsor), row_at(after, dest)
    assert row_at(before, dest) is None
    assert b["households"] == b["starter_households"] == budget["households_sent"]
    assert b["stocks"] == b["starter_provisions"] == budget["landing_stock"]
    assert math.isclose(a0["households"] - a["households"], b["households"], abs_tol=1e-6)
    assert math.isclose(a0["stocks"] - a["stocks"], budget["stock_debit"], abs_tol=1e-6)
    assert math.isclose(a0["households"], budget["households_before"], abs_tol=1e-6)
    assert math.isclose(a["stocks"], budget["stocks_after"], abs_tol=1e-6)
    assert a["stocks"] >= budget["minimum_retained_stocks"]
    assert math.isclose(
        a["stocks_before"]
        + a["net_food"]
        - a["consumption"]
        - a["food_spoiled"]
        - a["clearance_cost"]
        - a["foundation_cost"],
        a["stocks"],
        abs_tol=1e-6,
    )
    assert math.isclose(
        a0["stocks"] - a["stocks"] - b["stocks"],
        budget["voyage_cost"] + budget["setup_cost"],
        abs_tol=1e-6,
    )
    assert math.isclose(before["totals"]["households"], after["totals"]["households"], abs_tol=1e-6)
    assert sum(e["type"] == "funded_expedition" for e in treated["events"]) == 1
    return {
        "exact_matching_snapshots_before_departure": i,
        "exact_event_prefix_before_departure": True,
        "other_sites_identical_at_departure": True,
        "sponsor_and_landing_food_and_households_reconciled": True,
        "regional_population_conserved_at_departure": True,
    }


def summarize(control, treated, history, verified):
    exp = treated["expedition"]
    result = {"expedition": exp, "verification": verified}
    if exp["status"] != "founded":
        return result
    year, sponsor, dest = (exp[k] for k in ("year", "sponsor", "destination"))
    landmass = history.land[dest]
    result["island_cells"] = [
        row["id"] for row in treated["sites"] if history.land[row["id"]] == landmass
    ]
    result["island_control_cells"] = [
        row["id"] for row in control["sites"] if history.land[row["id"]] == landmass
    ]
    columns = (
        "households",
        "stocks",
        "fields",
        "crop",
        "grazing",
        "fishing",
        "imports",
        "exports",
        "jobs",
        "births",
        "disease_losses",
        "deaths",
        "departed",
        "migration_in",
        "migration_out",
        "unmet",
        "abandoned",
        "founders_out",
    )
    observed = []
    for a, b in zip(
        control["snapshots"][year // 10 :], treated["snapshots"][year // 10 :], strict=True
    ):
        row = row_at(b, dest)
        a0, a1 = row_at(a, sponsor), row_at(b, sponsor)
        observed.append(
            {
                "year": b["year"],
                "age": b["year"] - year,
                "village": {k: row.get(k) for k in columns},
                "sponsor": {k: a1.get(k) for k in ("households", "stocks", "fields")},
                "sponsor_control": {k: a0.get(k) for k in ("households", "stocks", "fields")},
                "island_occupied": sum(
                    history.land[s["id"]] == landmass and not s["abandoned"] for s in b["sites"]
                ),
            }
        )
    result["first_50_years"] = observed[:6]
    result["first_two_crop_observations"] = [
        row for row in observed if (row["village"]["crop"] or 0) > 0
    ][:2]
    result["year_1000"] = observed[-1]
    result["village_events_first_50"] = [
        e for e in treated["events"] if e.get("site") == dest and year <= e["year"] <= year + 50
    ]
    result["control_hazard_types"] = dict(Counter(s["type"] for s in history.terrain.shocks))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    archive = SERVICE_OUTPUT / str(SEED)
    control = archive / "new.json"
    inherited = read(SERVICE_OUTPUT / "manifest.json")
    archived = inherited["seeds"][str(SEED)]
    assert digest(control) == archived["outputs"]["new"]
    terrain = Terrain(SEED)
    inputs = {p.relative_to(ROOT).as_posix(): digest(p) for p in terrain.files}
    assert inputs == archived["inputs"]
    assert terrain.shared_record() == read(archive / "geography.json")
    print("Verified shared terrain, founders and hazard schedule. Running experiment.", flush=True)
    history = ExpeditionHistory(terrain)
    treated = history.run()
    reference = read(control)
    verified = verify(reference, treated)
    verified["exact_control_terrain_founders_and_hazard_schedule"] = True
    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / "expedition.json"
    summary = args.out / "summary.json"
    write(output, treated)
    write(summary, summarize(reference, treated, history, verified), indent=2)
    write(
        args.out / "manifest.json",
        {
            "revision": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
            ).strip(),
            "inputs": inputs,
            "model": {
                path: digest(ROOT / path)
                for path in (
                    "worldwright/history/core.py",
                    "worldwright/history/services.py",
                    "worldwright/resources.py",
                    "worldwright/travel.py",
                    "experiments/funded_expedition.py",
                )
            },
            "runtime": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "scipy": scipy.__version__,
                "platform": platform.platform(),
            },
            "control_sha256": digest(control),
            "geography_sha256": digest(archive / "geography.json"),
            "treatment_sha256": digest(output),
            "summary_sha256": digest(summary),
        },
        indent=2,
    )
    print(f"Wrote {output} and {summary}", flush=True)


if __name__ == "__main__":
    main()
