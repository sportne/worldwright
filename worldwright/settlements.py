"""Resolve regional settlement history from the terrain, food and exchange opportunities."""

import numpy as np
from scipy.sparse.csgraph import dijkstra

from .population import STAGES, develop_population
from .resources import CROP_DISCOUNT as CROP_DISCOUNT
from .resources import DISK as DISK
from .resources import food_catchment, food_resources, mineral_deposits, settlement_fields
from .travel import TrailNetwork, itinerary, travel_graph

ABUNDANT = {"crop": 20, "graze": 20, "fish": 4}
SCARCE = {"crop": 8, "graze": 8, "fish": 1}
COST_LIMIT = 100
GOODS = tuple(ABUNDANT)
NAMES = {"crop": "farming", "graze": "herding", "fish": "fishing"}


def local_inventory(cell, dry, res):
    sl, use, bank = food_catchment(cell, dry)
    crop = use & res["crop"][sl]
    wood = res["timber"][sl]
    values = [
        float((crop & ~wood).sum() + CROP_DISCOUNT * (crop & wood).sum()),
        float((use & res["graze"][sl]).sum()),
        float(res["fish"][sl][bank].sum()),
    ]
    return values


def candidates(seed, f, res):
    dry = ~f["water"] & (f["q"] == 0)
    eligible = dry & (res["fresh"] <= 2) & (f["grade"] <= 0.055)
    eligible[:4] = eligible[-4:] = False
    eligible[:, :4] = eligible[:, -4:] = False
    rows = []
    scores = []
    stocks = []
    for cell in np.flatnonzero(eligible):
        values = local_inventory(cell, dry, res)
        strength = np.array(values) / list(ABUNDANT.values())
        if strength.max() < 1:
            continue
        # Saturate after a strong first livelihood. Secondary activities can help.
        fit = (
            0.7 * min(1.5, strength.max())
            + 0.2 * min(1, np.sort(strength)[-2])
            + 0.1 * (1 - f["grade"].flat[cell] / 0.055)
        )
        rows.append(cell)
        scores.append(fit)
        stocks.append(values)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 301]))
    # Exponential races choose viable sites without quotas; local scores weight the draws.
    return np.array(rows, dtype=int), np.array(stocks), np.array(scores), rng


def site(idx, cell, stocks, phase, cause):
    roles = [NAMES[g] for g, val in zip(GOODS, stocks, strict=True) if val >= ABUNDANT[g]]
    return {
        "id": idx,
        "cell": int(cell),
        "phase": phase,
        "cause": cause,
        "founding_roles": roles,
        "local": dict(zip(GOODS, map(float, stocks), strict=True)),
    }


def dist2(cells, p, width):
    return (cells // width - p // width) ** 2 + (cells % width - p % width) ** 2


def food_routes(graph, cross, sites, phase, existing=()):
    K = graph.shape[0] // 3
    known = {(r["a"], r["b"]) for r in existing}
    pairs = []
    for i, s in enumerate(sites):
        cost, prev = dijkstra(graph, indices=s["cell"], limit=COST_LIMIT, return_predecessors=True)
        for t in sites[i + 1 :]:
            if (s["id"], t["id"]) in known:
                continue
            goods = [
                {"from": v["id"], "to": w["id"], "good": g}
                for v, w in [(s, t), (t, s)]
                for g in GOODS
                if v["local"][g] >= ABUNDANT[g] and w["local"][g] <= SCARCE[g]
            ]
            if not goods:
                continue
            cell = t["cell"]
            end = min([cell, 2 * K + cell], key=lambda k: cost[k])
            if not np.isfinite(cost[end]):
                continue
            pairs.append(
                {
                    "a": s["id"],
                    "b": t["id"],
                    "phase": phase,
                    "goods": goods,
                    "cost": float(cost[end]),
                    **itinerary(s["cell"], end, prev, cross, K),
                }
            )
    return pairs


PHASES = [
    {"id": 1, "name": "Founding", "minerals": []},
    {"id": 2, "name": "Food trade", "minerals": []},
    {"id": 3, "name": "Expansion and copper working", "minerals": ["copper"]},
    {"id": 4, "name": "Regional exchange and ironworking", "minerals": ["copper", "bog iron"]},
]


def develop_mines(phase, deposits, sites, routes, previous, f, res, graph, cross):
    """Open a deposit only if a prior food exporter can provision its settlement."""
    dry = ~f["water"] & (f["q"] == 0)
    size = dry.size
    width = dry.shape[1]
    exports = {}
    for route in previous:
        for cargo in route["goods"]:
            if cargo["good"] in GOODS:
                exports.setdefault(cargo["from"], set()).add(cargo["good"])
    if not exports:
        return
    options = {}
    for dep in deposits:
        cell = dep["cell"]
        if (
            dep["mineral"] not in PHASES[phase - 1]["minerals"]
            or "site" in dep
            or res["fresh"].flat[cell] > 2
            or f["grade"].flat[cell] > 0.055
            or any(dist2(cell, s["cell"], width) < 8**2 for s in sites)
        ):
            continue
        stocks = local_inventory(cell, dry, res)
        needs = {g for g, v in zip(GOODS, stocks, strict=True) if v <= SCARCE[g]}
        if needs:
            options[cell, dep["mineral"]] = (dep, stocks, needs)
    choices = []
    for source in sites:
        offered = exports.get(source["id"], set())
        eligible = [c for c, (_, _, needs) in options.items() if needs & offered]
        if not eligible:
            continue
        cost, parents = dijkstra(
            graph, indices=source["cell"], limit=COST_LIMIT, return_predecessors=True
        )
        # Keep only viable offers, with their exact path and direction of exchange.
        for key in eligible:
            cell, mineral = key
            end = min([cell, 2 * size + cell], key=lambda n: cost[n])
            if np.isfinite(cost[end]):
                supply = min(offered & options[key][2])
                choices.append(
                    (
                        float(cost[end]),
                        (cell, mineral),
                        source["id"],
                        supply,
                        itinerary(source["cell"], end, parents, cross, size),
                    )
                )
    opened = set()
    for cost, key, partner, supply, path in sorted(choices, key=lambda row: row[:4]):
        dep, stocks, _ = options[key]
        cell, mineral = key
        if mineral in opened or any(dist2(cell, s["cell"], width) < 8**2 for s in sites):
            continue
        mine = site(len(sites) + 1, cell, stocks, phase, "mineral exchange")
        mine["founding_roles"].append("mining")
        mine.update(mineral=mineral, partner=partner, provisions=supply)
        sites.append(mine)
        dep.update(site=mine["id"], opened_phase=phase)
        opened.add(mineral)
        routes.append(
            {
                "a": partner,
                "b": mine["id"],
                "phase": phase,
                "cost": cost,
                "goods": [
                    {"from": partner, "to": mine["id"], "good": supply},
                    {"from": mine["id"], "to": partner, "good": mineral},
                ],
                **path,
            }
        )


def promote_markets(sites, previous, events, phase):
    # Existing places can add a market when separate partners support distinct inward and outward goods.
    markets = {e["site"] for e in events if e["role"] == "market"}
    for s in sites:
        if s["id"] in markets:
            continue
        inward = [
            (g["from"], g["good"]) for r in previous for g in r["goods"] if g["to"] == s["id"]
        ]
        outward = [
            (g["to"], g["good"]) for r in previous for g in r["goods"] if g["from"] == s["id"]
        ]
        evidence = sorted(
            {(a, g, b, h) for a, g in inward for b, h in outward if a != b and g != h}
        )
        if evidence:
            events.append({"site": s["id"], "phase": phase, "role": "market", "reason": evidence})


def expand_villages(phase, budget, sites, previous, events, candidates, graph, width):
    cells, stocks, scores, rng = candidates
    # Each later opportunity admits *both* resource sites and service sites on established routes.
    # Ordinary founders can remain independent or favour access to existing homes.
    origin = [s["cell"] for s in sites]
    d = (
        dijkstra(graph, indices=origin, min_only=True, limit=COST_LIMIT)[: graph.shape[0] // 3]
        if origin
        else np.full(graph.shape[0] // 3, np.inf)
    )
    oldcost = d[cells]
    influence = 1 + 2 * np.maximum(0, 1 - oldcost / COST_LIMIT)
    old_scores = scores**4 * influence
    road_candidates = {}
    lookup = {int(k): i for i, k in enumerate(cells)}
    for r in previous:
        if r["service_costs"][-1]["cost"] < 40:
            continue
        wet = set(r["boat"]) | set(r["crossings"])
        for k in r["path"]:
            if k in wet or k not in lookup:
                continue
            if min(dist2(k, p, width) for p in origin) < 18**2:
                continue
            road_candidates.setdefault(k, []).append([r["a"], r["b"]])
    later_allowed = np.ones(len(cells), bool)
    for p in origin:
        later_allowed &= dist2(cells, p, width) >= 18**2
    # One candidate per traversed cell; a bounded service-site draw competes with a normal founding.
    for _ in range(budget):
        if not later_allowed.any():
            break
        service = [k for k in sorted(road_candidates) if later_allowed[lookup[k]]]
        if service and rng.random() < 0.45:
            w = np.array([len(road_candidates[k]) * scores[lookup[k]] for k in service])
            k = int(rng.choice(service, p=w / w.sum()))
            j = lookup[k]
            reason = "wayside"
            event = {"phase": phase, "role": "wayside", "routes": road_candidates[k]}
        else:
            j = int(
                np.where(
                    later_allowed, rng.exponential(size=cells.size) / old_scores, np.inf
                ).argmin()
            )
            reason = "local resources"
            event = None
        s = site(len(sites) + 1, cells[j], stocks[j], phase, reason)
        if event:
            events.append({"site": s["id"], **event})
        sites.append(s)
        later_allowed &= dist2(cells, s["cell"], width) >= 18**2


def settlement_history(seed, geography, hydro, *, additional_food_site=None):
    f = settlement_fields(geography, hydro)
    width = f["z"].shape[1]
    res = food_resources(f, hydro)
    deposits = mineral_deposits(seed, f, res)
    graph, cross = travel_graph(f, hydro)
    network = TrailNetwork(graph)
    graph = network.graph
    pool = candidates(seed, f, res)
    cells, stocks, scores, rng = pool
    initial_rank = rng.exponential(size=cells.size) / scores**4
    allowed = np.ones(cells.size, bool)
    sites = []
    for n in range(10):
        if not allowed.any():
            break
        j = int(np.where(allowed, initial_rank, np.inf).argmin())
        s = site(n + 1, cells[j], stocks[j], 1, "local resources")
        sites.append(s)
        allowed &= dist2(cells, s["cell"], width) >= 38**2
    network.finish_phase(2, food_routes(graph, cross, sites, 2))
    events = []
    for phase, budget in ((3, 4), (4, 1)):
        network.price_existing(phase)
        previous = list(network.routes)
        promote_markets(sites, previous, events, phase)
        expand_villages(phase, budget, sites, previous, events, pool, graph, width)
        if phase == 3 and additional_food_site is not None:
            j = additional_food_site(seed, pool, sites, previous, graph, width)
            if j is not None and all(dist2(cells[j], s["cell"], width) >= 18**2 for s in sites):
                sites.append(site(len(sites) + 1, cells[j], stocks[j], phase, "local resources"))
        latest = food_routes(graph, cross, sites, phase, previous)
        develop_mines(phase, deposits, sites, latest, previous, f, res, graph, cross)
        network.finish_phase(phase, latest)
    food_flows = develop_population(sites, network.routes, (p["id"] for p in PHASES), f, res)
    return {
        "version": 2,
        "phases": PHASES,
        "stages": STAGES,
        "sites": sites,
        "routes": network.routes,
        "segments": network.resolved_segments(),
        "food_flows": food_flows,
        "events": events,
        "deposits": deposits,
    }
