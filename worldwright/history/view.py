"""Reduce a saved settlement history to what the atlas draws for each decade."""

from .core import WELL_HOUSEHOLDS
from .founding import NEAR_LIMIT

STAGES = [
    {"name": "hamlet", "min_households": 0},
    {"name": "village", "min_households": 13},
    {"name": "large village", "min_households": 35},
    {"name": "town", "min_households": 125},
    {"name": "city", "min_households": 500},
]
ROLE_BITS = {"market": 1, "town": 2, "city": 4, "mine": 8, "workshop": 16, "abandoned": 32}
SERIES = ("households", "crop", "grazing", "fishing", "imports", "exports", "stocks")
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
}
POLITY_KINDS = ["chiefdom", "city-state", "kingdom", "empire"]
POLITY_ROLES = {"place": 0, "seat": 1, "capital": 2, "vassal": 3}


def tenth(value):
    return round(float(value or 0.0), 1)


def percent(shares):
    """Shares over peoples as whole percentages, or None where none were recorded."""
    return None if shares is None else [round(100 * s) for s in shares]


def history_view(record):
    """Return per-decade series, routes and site events small enough to embed in the atlas."""
    years = [snapshot["year"] for snapshot in record["snapshots"]]
    choice = record.get("founding_choice", {})
    # A resettled site is described by the departure that first founded it.
    departures = {}
    for decision in choice.get("decisions", []):
        for d in decision["departures"]:
            departures.setdefault(d["destination"], {**d, "year": decision["year"]})
    routes = {route["id"]: route for route in record["routes"]}
    routes.update({route["id"]: route for route in choice.get("expedition_routes", [])})
    order = sorted(routes)
    index = {key: i for i, key in enumerate(order)}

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
        departure = departures.get(cell)
        site = {"id": cell, "founded": entry["founded"], "parent": entry["parent"]}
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
            site["island"] = True
            site["survivors"] = departure["households_before"] - departure["households_after"]
            if departure["route"] in index:
                site["journey"] = index[departure["route"]]
        else:
            longer = departure["cost"] > NEAR_LIMIT
            site["cause"] = "longer expedition" if longer else "nearby daughter village"
            site["journey_cost"] = departure["cost"]
            site["island"] = departure["island"]
            key = f"{min(cell, departure['sponsor'])}-{max(cell, departure['sponsor'])}"
            if key in index and (longer or departure["island"]):
                site["journey"] = index[key]
        site.update(
            {name: [] for name in SERIES},
            roles=[],
            identity=[],
            descent=[],
            polity=[],
            polity_role=[],
        )
        position[cell] = len(sites)
        sites.append(site)

    active, polities = [], []
    for snapshot in record["snapshots"]:
        present = set()
        for row in snapshot["sites"]:
            site = sites[position[row["id"]]]
            present.add(row["id"])
            for name in SERIES:
                site[name].append(tenth(row.get(name)))
            site["roles"].append(sum(bit for name, bit in ROLE_BITS.items() if row.get(name)))
            for name in ("identity", "descent"):
                site[name].append(percent(row.get(name)))
            site["polity"].append(row.get("polity"))
            site["polity_role"].append(POLITY_ROLES.get(row.get("polity_role")))
        for site in sites:
            if site["id"] not in present:
                for name in (*SERIES, "roles", "identity", "descent", "polity", "polity_role"):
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
                    index[flow["id"]]
                    for flow in snapshot["routes"]
                    if flow["id"] in index
                    and any(flow.get(good, 0.0) > 0 for good in ("food", "ore", "fuel", "metal"))
                }
            )
        )
    events = [
        {"year": e["year"], "site": e["site"], "type": e["type"], **brief(e)}
        for e in record["events"]
        if e["type"] in SITE_EVENTS and "site" in e
    ]
    geography = record.get("geography", {})
    return {
        "version": 3,
        "kind": "living",
        "years": years,
        "stages": STAGES,
        "role_bits": ROLE_BITS,
        "sites": sites,
        "routes": [
            {
                key: routes[k][key]
                for key in ("id", "a", "b", "cost", "path", "boat", "transfers", "crossings")
            }
            for k in order
        ],
        "active_routes": active,
        "roads": record.get("roads", []),
        "events": events,
        "deposits": deposits(record["events"], geography.get("deposits", [])),
        "peoples": record["peoples"],
        "polity_kinds": POLITY_KINDS,
        "polities": polities,
    }


def deposits(events, occurrences):
    """Known deposits, with the year a hidden one was found and deep workings opened."""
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
        if d["hidden"] and cell not in found:
            continue
        item = {"cell": cell, "mineral": d["mineral"]}
        if d["hidden"]:
            item["found"], item["finder"] = found[cell]
        if cell in deep:
            item["deep"] = deep[cell]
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
    if event["type"] == "submission":
        return {"overlord": details.get("overlord"), "places": details.get("places")}
    if event["type"] == "succession_crisis":
        return {"lost": len(details.get("broke_away", []))}
    return {}
