"""Reduce a saved settlement history to what the atlas draws for each decade."""

from collections import defaultdict
from math import isclose

from .founding import NEAR_LIMIT
from .roads import GOODS, road_edge_spans
from .rulers import recorded
from .rules import WELL_HOUSEHOLDS

STAGES = [
    {"name": "hamlet", "min_households": 0},
    {"name": "village", "min_households": 13},
    {"name": "large village", "min_households": 35},
    {"name": "town", "min_households": 125},
    {"name": "city", "min_households": 500},
]
ROLE_BITS = {
    "market": 1,
    "town": 2,
    "city": 4,
    "mine": 8,
    "workshop": 16,
    "abandoned": 32,
    "salt": 64,
    "quarry": 128,
}
SERIES = ("households", "crop", "grazing", "fishing", "imports", "exports", "stocks")
# Generator 16 records food from hunting and gathering.
WILD_SERIES = "hunting"
SITE_EVENTS = {
    "settlement_founded",
    "settlement_abandoned",
    "market_opened",
    "market_lost",
    "town_emerged",
    "town_lost",
    "city_emerged",
    "city_lost",
    "mine_opened",
    "mine_closed",
    "workshop_opened",
    "workshop_closed",
    "salt_works_opened",
    "salt_works_closed",
    "quarry_opened",
    "quarry_closed",
    "population_loss",
    "population_growth",
    "shock_impact",
    "exploring_voyage",
    "raid",
    "feud_settled",
    "war",
    "rebellion",
    "succession_crisis",
    "submission",
    "territorial_submission",
}
POLITY_KINDS = ["chiefdom", "city-state", "kingdom", "empire"]
POLITY_ROLES = {"place": 0, "seat": 1, "capital": 2, "vassal": 3}
REIGN_BEGAN = ["founded", "heir", "contested", "breakaway", "rebellion", "restored"]
REIGN_ENDED = [None, "died", "conquered", "submitted", "fell", "diminished"]


def tenth(value):
    return round(float(value or 0.0), 1)


def percent(shares):
    """Shares over peoples as whole percentages, or None where none were recorded."""
    return None if shares is None else [round(100 * s) for s in shares]


def history_view(record):
    """Return per-decade series, routes and site events small enough to embed in the atlas."""
    years = [snapshot["year"] for snapshot in record["snapshots"]]
    series = SERIES
    if any(WILD_SERIES in row for row in record["snapshots"][0]["sites"]):
        series = (*SERIES, WILD_SERIES)
    if "quarries" in record["snapshots"][0]:
        series = (*series, "querns_used")
    choice = record.get("founding_choice", {})
    departures = {
        (decision["year"], d["sponsor"], d["destination"]): d
        for decision in choice.get("decisions", [])
        for d in decision["departures"]
    }
    trade = sorted(record["routes"], key=lambda route: route["id"])
    expeditions = sorted(choice.get("expedition_routes", []), key=lambda route: route["id"])
    routes = trade + expeditions
    trade_index = {route["id"]: i for i, route in enumerate(trade)}
    expedition_index = {route["id"]: i for i, route in enumerate(expeditions, len(trade))}

    # Households leaving a seized or fleeing place may found a refuge that decade.
    flights = {}
    for e in record["events"]:
        details = e.get("details", {})
        if e["type"] == "raid" and details.get("outcome") in ("seized", "fled"):
            flights.setdefault((details.get("refuge"), e["year"]), e)

    sites = []
    position = {}
    for entry in record["sites"]:
        cell = entry["id"]
        site = {"id": cell, "founded": entry["founded"], "parent": entry["parent"]}
        departure = departures.get((site["founded"], site["parent"], cell))
        if entry["kind"] != "open":
            site["kind"] = entry["kind"]
        if entry["kind"] == "well":
            site["well_households"] = WELL_HOUSEHOLDS
        if entry.get("resettlements"):
            site["resettlements"] = [[r["year"], r["parent"]] for r in entry["resettlements"]]
        if entry.get("marginal"):
            site["marginal"] = True
        flight = flights.get((cell, entry["founded"]))
        if entry["parent"] is None:
            site["cause"] = "founding group"
        elif flight is not None and flight["site"] == entry["parent"]:
            site["cause"] = "refuge"
            site["raider"] = flight["details"]["raider"]
            site["outcome"] = flight["details"]["outcome"]
        elif departure is None:
            site["cause"] = "nearby daughter village"
        elif departure.get("band") == "drift":
            # Survivors of a vessel that went astray on this trade route.
            site["cause"] = "drift landing"
            site["by_boat"] = True
            site["survivors"] = departure["households_before"] - departure["households_after"]
            if departure["route"] in trade_index:
                site["journey"] = trade_index[departure["route"]]
        else:
            longer = departure["cost"] > NEAR_LIMIT
            site["cause"] = "longer expedition" if longer else "nearby daughter village"
            site["journey_cost"] = departure["cost"]
            key = departure.get("route")
            if key is None and (longer or departure["island"]):
                # Older histories keyed these paths only by the pair of places.
                a, b = sorted((cell, departure["sponsor"]))
                key = f"{a}-{b}"
            if key in expedition_index:
                journey = expedition_index[key]
                route = routes[journey]
                # A legacy entry may have been overwritten by a journey in the opposite direction.
                if (route["a"], route["b"]) == (departure["sponsor"], cell) and isclose(
                    route["cost"], departure["cost"]
                ):
                    site["journey"] = journey
                    site["by_boat"] = bool(route["boat"])
        if departure is not None:
            site["island"] = departure["island"]
            if "landmass" in departure:
                site["landmass"] = departure["landmass"]
        site.update(
            {name: [] for name in series},
            roles=[],
            identity=[],
            descent=[],
            polity=[],
            polity_role=[],
        )
        position[cell] = len(sites)
        sites.append(site)

    active, polities = [], []
    quern_shipments = defaultdict(list)
    worked, salted, quarried = defaultdict(list), defaultdict(list), defaultdict(list)
    for snapshot in record["snapshots"]:
        for deposit, miner in snapshot.get("mines", []):
            worked[deposit].append([snapshot["year"], miner])
        for source, maker, _ in snapshot.get("salt", []):
            salted[source].append([snapshot["year"], maker])
        for source, maker, amount in snapshot.get("quarries", []):
            quarried[source].append([snapshot["year"], maker, round(amount, 2)])
        for flow in snapshot["routes"]:
            if flow.get("querns"):
                quern_shipments[trade_index[flow["id"]]].append(
                    [snapshot["year"], flow["to"], round(flow["querns"], 2)]
                )
        present = set()
        for row in snapshot["sites"]:
            site = sites[position[row["id"]]]
            present.add(row["id"])
            for name in series:
                site[name].append(tenth(row.get(name)))
            site["roles"].append(sum(bit for name, bit in ROLE_BITS.items() if row.get(name)))
            for name in ("identity", "descent"):
                site[name].append(percent(row.get(name)))
            site["polity"].append(row.get("polity"))
            site["polity_role"].append(POLITY_ROLES.get(row.get("polity_role")))
        for site in sites:
            if site["id"] not in present:
                for name in (*series, "roles", "identity", "descent", "polity", "polity_role"):
                    site[name].append(None)
        polities.append(
            [
                [p["capital"], POLITY_KINDS.index(p["kind"]), p["places"]]
                for p in snapshot["polities"]
            ]
        )
        active.append(
            sorted(
                {
                    trade_index[flow["id"]]
                    for flow in snapshot["routes"]
                    if flow["id"] in trade_index and any(flow.get(good, 0.0) > 0 for good in GOODS)
                }
            )
        )
    events = [
        {**{k: e[k] for k in ("id", "year", "site", "type") if k in e}, **brief(e)}
        for e in record["events"]
        if e["type"] in SITE_EVENTS and "site" in e
    ]
    # Reigns from generator 15 on, in record order: capital, house number, start, end, how it
    # began and ended.
    reigns = [
        [
            r["polity"],
            int(r["house"][1:]),
            r["start"],
            r["end"],
            REIGN_BEGAN.index(r["began"]),
            REIGN_ENDED.index(r["ended"]),
        ]
        for r in recorded(record)["reigns"]
    ]
    geography = record.get("geography", {})
    roads = record.get("roads", [])
    edges = record.get("road_edges")
    if edges is None:
        edges = road_edge_spans(record) if roads else []
    return {
        "version": 4,
        "kind": "living",
        "years": years,
        "stages": STAGES,
        "role_bits": ROLE_BITS,
        "sites": sites,
        "routes": [
            {
                key: route[key]
                for key in ("id", "a", "b", "cost", "path", "boat", "transfers", "crossings")
            }
            for route in routes
        ],
        "active_routes": active,
        **({"quern_shipments": quern_shipments} if quern_shipments else {}),
        "roads": roads,
        "road_edges": edges,
        "events": events,
        "deposits": deposits(record["events"], geography.get("deposits", []), worked)
        + salt_sources(geography.get("salt_sources", []), salted)
        + [
            {
                "cell": s["cell"],
                "mineral": s["kind"] + " outcrop",
                "quern": True,
                "worked": quarried[s["cell"]],
            }
            for s in geography.get("quarry_sources", [])
        ],
        "peoples": record["peoples"],
        "polity_kinds": POLITY_KINDS,
        "polities": polities,
        "reigns": reigns,
        "reign_began": REIGN_BEGAN,
        "reign_ended": REIGN_ENDED,
    }


def deposits(events, occurrences, worked):
    """Known deposits, with dates of discoveries, deep workings and extraction."""
    found = {
        e["details"]["deposit"]: (e["year"], e["details"]["finder"])
        for e in events
        if e["type"] == "ore_found"
    }
    deep = {
        e["details"]["deposit"]: e["year"] for e in events if e["type"] == "deep_workings_opened"
    }
    shown = []
    for d in occurrences:
        cell = d["cell"]
        hidden = d.get("hidden", False)
        if hidden and cell not in found:
            continue
        item = {"cell": cell, "mineral": d["mineral"]}
        if "trace" in d:
            item["trace"] = d["trace"]
        if hidden:
            item["found"], item["finder"] = found[cell]
        if cell in deep:
            item["deep"] = deep[cell]
        if cell in worked:
            item["worked"] = worked[cell]
        shown.append(item)
    return shown


def salt_sources(sources, salted):
    """Salt sources, from generator 16, with the places that worked each and when."""
    shown = []
    for source in sources:
        item = {"cell": source["cell"], "mineral": source["kind"], "salt": True}
        if source["cell"] in salted:
            item["worked"] = salted[source["cell"]]
        shown.append(item)
    return shown


def brief(event):
    details = event.get("details", {})
    if event["type"] == "shock_impact":
        if "disease" in details:
            return {"hazard": details["disease"] + "_" + details["hazard"]}
        return {"hazard": details.get("hazard")}
    if event["type"] == "settlement_founded":
        return {"parent": details.get("parent"), "cause": details.get("cause")}
    if event["type"] == "raid":
        item = {"outcome": details.get("outcome"), "raider": details.get("raider")}
        if details.get("revenge"):
            item["revenge"] = True
        return item
    if event["type"] == "feud_settled":
        return {"raider": details.get("raider"), "paid": tenth(details.get("paid"))}
    if event["type"] == "war":
        return {"attacker": details.get("attacker"), "taken": details.get("places_taken")}
    if event["type"] == "rebellion":
        return {"polity": details.get("polity"), "succeeded": details.get("succeeded")}
    if event["type"] in ("submission", "territorial_submission"):
        return {"overlord": details.get("overlord"), "places": details.get("places")}
    if event["type"] == "succession_crisis":
        return {"lost": len(details.get("broke_away", []))}
    return {}
