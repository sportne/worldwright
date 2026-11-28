"""Estimate how much food and work each settlement can support through the phases."""

from collections import defaultdict
from math import fsum

import numpy as np

from .resources import CROP_DISCOUNT, food_catchment

LOCAL_FOOD_YIELD = {"crop": 1.6, "graze": 0.9, "fish": 3.5}
CROP_SHARE_ON_DUAL_USE_CELLS = 2 / 3
MAX_LOCAL_EXPORT_SHARE = 0.30
MAX_TRADE_FOOD_PER_GOOD = 16
TRADE_FRICTION_LIMIT = 150
LOCAL_LIVELIHOOD_SHARE = 0.50
TRADE_LIVELIHOOD_PER_JOURNEY = 10
WAYSIDE_SHARE = 0.50
FOUNDING_HOUSEHOLD_LIMIT = 8
GROWTH_RESPONSE = 0.65

STAGES = [
    {"name": "hamlet", "min_households": 0},
    {"name": "village", "min_households": 13},
    {"name": "large village", "min_households": 35},
]


def food_catchments(sites, fields, resources):
    dry = ~fields["water"] & (fields["q"] == 0)
    ids = np.arange(dry.size).reshape(dry.shape)
    catchments = {}
    for site in sites:
        window, use, bank = food_catchment(site["cell"], dry)
        crop = use & resources["crop"][window]
        graze = use & resources["graze"][window]
        crop_quality = np.where(resources["timber"][window], CROP_DISCOUNT, 1.0)
        yields = {
            "crop": crop * crop_quality * np.where(graze, CROP_SHARE_ON_DUAL_USE_CELLS, 1.0),
            "graze": graze * np.where(crop, 1 - CROP_SHARE_ON_DUAL_USE_CELLS, 1.0),
            "fish": bank * resources["fish"][window],
        }
        catchments[site["id"]] = {}
        for good, values in yields.items():
            useful = values > 0
            catchments[site["id"]][good] = (
                ids[window][useful],
                values[useful] * LOCAL_FOOD_YIELD[good],
            )
    return catchments


def local_food(active, catchments, cell_count):
    # Share each accessible cell's yield between the settlements using it in this phase.
    claims = {good: np.zeros(cell_count, int) for good in LOCAL_FOOD_YIELD}
    for site in active:
        for good, (cells, _) in catchments[site["id"]].items():
            claims[good][cells] += 1
    return {
        site["id"]: {
            good: float(np.sum(yield_ / claims[good][cells]))
            for good, (cells, yield_) in catchments[site["id"]].items()
        }
        for site in active
    }


def food_trade(active, routes, yields, phase):
    requests = defaultdict(list)
    opportunity = defaultdict(dict)
    for route in routes:
        if route["phase"] > phase:
            continue
        cost = route["service_costs"][phase - route["phase"]]["cost"]
        ease = max(0, 1 - cost / TRADE_FRICTION_LIMIT)
        dry_intermediate = set(route["path"][1:-1]) - set(route["boat"]) - set(route["crossings"])
        for site in active:
            if site["id"] in (route["a"], route["b"]):
                opportunity[site["id"]][route["id"]] = ease
            elif site["cell"] in dry_intermediate:
                opportunity[site["id"]][route["id"]] = ease * WAYSIDE_SHARE
        for cargo in route["goods"]:
            if cargo["good"] in LOCAL_FOOD_YIELD:
                demand = ease * MAX_TRADE_FOOD_PER_GOOD
                requests[cargo["from"], cargo["good"]].append((route["id"], cargo["to"], demand))

    incoming = defaultdict(float)
    outgoing = defaultdict(float)
    shipments = []
    for (source, good), orders in sorted(requests.items()):
        budget = MAX_LOCAL_EXPORT_SHARE * yields[source][good]
        demand = fsum(quantity for _, _, quantity in orders)
        fill = min(1.0, budget / demand) if demand else 0.0
        for route, destination, quantity in orders:
            delivered = quantity * fill
            if delivered > 0:
                incoming[destination] += delivered
                outgoing[source] += delivered
                shipments.append(
                    {
                        "route": route,
                        "from": source,
                        "to": destination,
                        "good": good,
                        "food_households": delivered,
                    }
                )
    return incoming, outgoing, opportunity, shipments


def develop_population(sites, routes, phases, fields, resources):
    catchments = food_catchments(sites, fields, resources)
    previous = {}
    flows = []
    for site in sites:
        site["history"] = []
    for phase in phases:
        active = [site for site in sites if site["phase"] <= phase]
        yields = local_food(active, catchments, fields["water"].size)
        incoming, outgoing, opportunity, shipments = food_trade(active, routes, yields, phase)
        flows.append({"phase": phase, "shipments": shipments})
        for site in active:
            sid = site["id"]
            local = fsum(yields[sid].values())
            net_food = local + incoming[sid] - outgoing[sid]
            local_work = local * LOCAL_LIVELIHOOD_SHARE
            trade_work = fsum(opportunity[sid].values()) * TRADE_LIVELIHOOD_PER_JOURNEY
            target = min(net_food, local_work + trade_work)
            before = previous.get(sid, min(FOUNDING_HOUSEHOLD_LIMIT, local_work))
            after = min(net_food, before + (target - before) * GROWTH_RESPONSE)
            previous[sid] = after
            households = round(after)
            stage = next(s["name"] for s in reversed(STAGES) if households >= s["min_households"])
            site["history"].append(
                {
                    "phase": phase,
                    "households": households,
                    "stage": stage,
                    "local_food_households": local,
                    "local_food_by_good_households": yields[sid],
                    "imported_food_households": incoming[sid],
                    "exported_food_households": outgoing[sid],
                    "net_food_households": net_food,
                    "trade_households": trade_work,
                    "target_households": target,
                    "limiting_factor": "food"
                    if net_food < local_work + trade_work
                    else "livelihoods",
                    "trade_routes": sorted(opportunity[sid]),
                }
            )
    return flows
