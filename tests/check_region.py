"""Check the geography and settlement history in a saved region."""

import argparse
import gzip
import json
from collections import defaultdict
from itertools import pairwise
from math import isclose
from pathlib import Path

import numpy as np
from check_lore import check as check_lore_file

from worldwright.history.polities import RULER_DEATH
from worldwright.history.rulers import recorded
from worldwright.history.rules import RNG_CHANNELS, SALT_KINDS, SALT_REACH


def check_ordinary(world, graph, layers):
    water, ocean, ids = layers["water"], layers["ocean"], layers["lake_id"]
    np.testing.assert_array_equal(water, ocean | (ids >= 0))
    assert not (ocean & (ids >= 0)).any()
    width = ids.shape[1]
    z = layers["elevation_m"]
    lakes = {lake["cell"]: lake for lake in graph["lakes"]}
    counts = dict(zip(*np.unique(ids[ids >= 0], return_counts=True), strict=True))
    assert set(lakes) == set(counts)
    nodes = {n["cell"]: n for n in graph["nodes"]}
    reaches = {r["id"]: r for r in graph["reaches"]}
    for key, lake in lakes.items():
        assert lake["area_km2"] == counts[key] and lake["level_m"] > z.flat[key]
        path = lake["outlet_cells"]
        if path:
            assert ids.flat[path[0]] == key and ids.flat[path[-1]] != key
            assert lake["outflow_m3s"] > 0 and nodes[key]["downstream"]
        else:
            assert lake["outflow_m3s"] == 0 and not nodes.get(key, {}).get("downstream")
    for r in reaches.values():
        path = np.array(r["cells"])
        a, b = nodes[r["start"]], nodes[r["end"]]
        assert a["downstream"] == r["id"] and r["id"] in b["upstream"]
        assert (ids.flat[path[0]] if r["start"] in lakes else path[0]) == r["start"]
        assert (ids.flat[path[-1]] if r["end"] in lakes else path[-1]) == r["end"]
        dy, dx = np.diff(np.divmod(path, width), axis=1)
        assert (np.maximum(abs(dx), abs(dy)) == 1).all()
        assert r["flow_m3s"] > 0
        if r["start"] in lakes:
            outlet = lakes[r["start"]]
            assert r["cells"][: len(outlet["outlet_cells"])] == outlet["outlet_cells"]
        seen = set()
        while b["downstream"]:
            assert b["cell"] not in seen
            seen.add(b["cell"])
            b = nodes[reaches[b["downstream"]]["end"]]
        if b["terminal"] == "lake":
            assert not lakes[b["cell"]]["outlet_cells"]
        elif b["terminal"] == "ocean":
            assert ocean.flat[b["cell"]]
        else:
            y, x = divmod(b["cell"], width)
            assert b["terminal"] == "frame" and (y in (0, ids.shape[0] - 1) or x in (0, width - 1))
    print(f"Seed {world['seed']} | {len(reaches)} ordinary reaches | {len(lakes)} lakes")


def check_living(record, ocean):
    """Check lineage, census continuity, route ends and every founding departure."""
    width = ocean.shape[1]
    sites = {s["id"]: s for s in record["sites"]}
    years = [snap["year"] for snap in record["snapshots"]]
    end = years[-1]
    assert years == list(range(0, end + 1, 10))
    for site in sites.values():
        assert not ocean.flat[site["id"]]
        parent = sites.get(site["parent"])
        # Raids follow founding within a decade, so a hamlet seized the decade it was founded
        # can send its households to a refuge founded that same decade.
        assert site["parent"] is None or parent["founded"] <= site["founded"]
    walked = set()
    links = set()
    for route in record["routes"]:
        land = set(route["path"]) - set(route["boat"])
        walked.update(land)
        links.update(tuple(sorted((a, b))) for a, b in pairwise(route["path"]) if {a, b} <= land)
    for cell, built, ended in record.get("roads", []):
        assert cell in walked and built % 50 == 0 and (ended is None or built < ended <= end)
    for a, b, built, ended in record.get("road_edges", []):
        assert (a, b) in links and built % 50 == 0 and (ended is None or built < ended <= end)
    voyages = record["founding_choice"]["expedition_routes"]
    expedition_routes = {route["id"]: route for route in voyages}
    trade_routes = {route["id"]: route for route in record["routes"]}
    assert len(expedition_routes) == len(voyages)
    for route in record["routes"] + voyages:
        assert (route["path"][0], route["path"][-1]) in (
            (route["a"], route["b"]),
            (route["b"], route["a"]),
        )
        for a, b in pairwise(route["path"]):
            (ay, ax), (by, bx) = divmod(a, width), divmod(b, width)
            assert max(abs(ay - by), abs(ax - bx)) <= 2
    census = {}
    deposits = {d["cell"] for d in record["geography"]["deposits"]}
    for snap in record["snapshots"]:
        rows = {row["id"]: row for row in snap["sites"]}
        assert set(rows) == {c for c, s in sites.items() if s["founded"] <= snap["year"]}
        for row in rows.values():
            assert row["households"] >= 0 and row["stocks"] >= -1e-9
            for shares in (row.get("descent"), row.get("identity")):
                assert shares is None or isclose(sum(shares), 1.0, abs_tol=1e-3)
            assert row["households"] == 0 or not row["abandoned"] or row["households"] < 1e-6
        worked = snap.get("mines", [])
        assert len({deposit for deposit, _ in worked}) == len(worked)
        assert all(deposit in deposits and place in rows for deposit, place in worked)
        census[snap["year"]] = rows
    # Raids and wars after founding can change a sponsor's households later in the decade.
    raided = {}
    founded = {}
    for e in record["events"]:
        if e["type"] == "settlement_founded":
            d = e["details"]
            founded[e["year"], e["site"]] = d
            if "setup_paid_by_settlers" in d:
                assert 0 <= d["setup_paid_by_settlers"] <= d["provisions"] + 1e-9
                assert d["setup_paid_by_sponsor"] >= 0
                assert isclose(
                    d["setup_paid_by_settlers"] + d["setup_paid_by_sponsor"],
                    d["setup_cost"],
                    abs_tol=1e-9,
                )
        if e["type"] in ("raid", "place_seized"):
            d = e["details"]
            raided.setdefault(e["year"], set()).update(
                {e["site"], d.get("raider"), d.get("refuge")}
            )
        if e["type"] in ("war", "rebellion"):
            raided.setdefault(e["year"], set()).update(e["details"]["struck"])
    departures, funded = 0, set()
    for decision in record["founding_choice"]["decisions"]:
        for d in decision["departures"]:
            sponsor, village = (
                census[decision["year"]][d["sponsor"]],
                census[decision["year"]][d["destination"]],
            )
            site = sites[d["destination"]]
            event = founded[decision["year"], d["destination"]]
            if "route" in d:
                assert event["route"] == d["route"]
                if d["band"] == "drift":
                    route = trade_routes[d["route"]]
                    assert route["boat"] and d["sponsor"] in (route["a"], route["b"])
                else:
                    route = expedition_routes[d["route"]]
                    assert (route["a"], route["b"]) == (d["sponsor"], d["destination"])
                    assert (route["path"][0], route["path"][-1]) == (route["a"], route["b"])
                assert isclose(route["cost"], d["cost"])
            if "landmass" in d:
                assert d["island"] == (
                    d["landmass"] != record["founding_choice"]["mainland_landmass"]
                )
            assert event["parent"] == d["sponsor"]
            assert event["provisions"] == d["landing_provisions"]
            assert event.get("setup_paid_by_sponsor", 0.0) == d.get("site_setup_paid", 0.0)
            assert site["parent"] == d["sponsor"] or {
                "year": decision["year"],
                "parent": d["sponsor"],
            } in site.get("resettlements", [])
            # A sponsor's census follows its last departure that decade.
            later = [x for x in decision["departures"] if x["sponsor"] == d["sponsor"]][-1]
            if d is later and d["sponsor"] not in raided.get(decision["year"], ()):
                assert isclose(sponsor["households"], d["households_after"], abs_tol=1e-6)
            assert village["starter_households"] == d["households_before"] - d["households_after"]
            assert isclose(
                d["stores_before"]
                - d["charge"]
                - d["spoiled_after_departure"]
                - d.get("site_setup_paid", 0.0),
                d["stores_after"],
                abs_tol=1e-9,
            )
            departures += 1
            funded.add((d["destination"], decision["year"], d["sponsor"]))
    # Households driven out by a raid may found a refuge, with no founding decision. Fleeing
    # to a place their own home founded that decade joins it and founds nothing.
    for e in record["events"]:
        d = e["details"] if e["type"] == "raid" else {}
        if d.get("outcome") in ("seized", "fled") and d.get("refuge") is not None:
            site = sites[d["refuge"]]
            founding = {"year": e["year"], "parent": e["site"]}
            if (d["refuge"], e["year"], e["site"]) in funded:
                continue
            if (site["founded"], site["parent"]) == (e["year"], e["site"]) or founding in site.get(
                "resettlements", []
            ):
                departures += 1
    assert departures == sum(
        (s["parent"] is not None) + len(s.get("resettlements", [])) for s in sites.values()
    )
    final = [r for r in census[end].values() if not r["abandoned"]]
    print(
        f"Seed {record['seed']} | {len(sites)} places founded | {len(final)} occupied in year {end} | "
        f"{sum(r['households'] for r in final):,.0f} households"
    )


def check_livelihoods(record, ocean):
    """Check generator 16's hunting food, salt sources, salt works and salt carried."""
    width = ocean.shape[1]
    sources = {s["cell"]: s["kind"] for s in record["geography"].get("salt_sources", [])}
    salt = "salt_sources" in record["geography"]
    assert set(sources.values()) <= set(SALT_KINDS)
    for cell in sources:
        assert not ocean.flat[cell]
    first = record["snapshots"][0]["sites"]
    wild = any("hunting" in row for row in first)
    markets = set()
    for snap in record["snapshots"]:
        rows = {row["id"]: row for row in snap["sites"]}
        for row in rows.values():
            assert ("hunting" in row) == wild and ("salt" in row) == salt
            assert row.get("hunting", 0.0) >= 0
        worked = snap.get("salt", [])
        assert ("salt" in snap) == salt
        assert len({source for source, _, _ in worked}) == len(worked)
        makers = {place for _, place, _ in worked}
        for source, place, made in worked:
            assert made > 0
            (sy, sx), (py, px) = divmod(source, width), divmod(place, width)
            assert source in sources and place in rows
            assert np.hypot(sy - py, sx - px) <= SALT_REACH + 1e-9
        # Salt leaves a maker, or a market town at the decade's start that received salt.
        received = {f["to"] for f in snap["routes"] if f.get("salt", 0.0) > 0}
        for flow in snap["routes"]:
            assert ("salt" in flow) == salt
            if flow.get("salt", 0.0) > 0:
                assert flow["from"] in makers or (
                    flow["from"] in markets and flow["from"] in received
                )
        markets = {r["id"] for r in rows.values() if r["market"]}
        # Salt works make at least SALT_WORKS a decade, so each one worked a source.
        assert {r["id"] for r in rows.values() if r.get("salt")} <= makers
    if salt:
        works = sum(len(s.get("salt", [])) > 0 for s in record["snapshots"])
        print(f"Seed {record['seed']} | {len(sources)} salt sources | salt made in {works} decades")


BEGAN = {"founded", "heir", "contested", "breakaway", "rebellion", "restored"}
# How a reign ended, and the event types that may end it (None: no event).
ENDED = {
    "died": {"succession_crisis", None},
    "conquered": {"war"},
    "submitted": {"submission", "territorial_submission", None},
    "fell": {"settlement_abandoned", "place_seized"},
    "diminished": {None},
    None: {None},
}
# Saved fields of a reign; the rest are derived (worldwright/history/rulers.py).
SAVED = {"polity", "began", "start", "start_event", "house", "ended", "end", "end_event"}


def check_geology_trial(record, layers):
    geography = record["geography"]
    rock = layers["bedrock_id"]
    surface = layers["exposure_id"]
    water = layers["water"]
    width = rock.shape[1]
    occupied = {d["cell"] for d in geography["deposits"] if d["mineral"] == "bog iron"}
    for deposit in geography["deposits"]:
        if deposit["mineral"] == "copper":
            trace = deposit["trace"]
            assert deposit["cell"] in trace and len(set(trace)) == len(trace)
            assert not occupied.intersection(trace)
            occupied.update(trace)
            assert np.isin(rock.flat[trace], [0, 1, 2, 5]).all()
            assert not water.flat[trace].any()
            for a, b in pairwise(trace):
                y, x = divmod(a, width)
                yy, xx = divmod(b, width)
                assert max(abs(yy - y), abs(xx - x)) == 1
    sources = {s["cell"]: s["kind"] for s in geography.get("quarry_sources", [])}
    hosts = {"basalt": (6,), "sandstone": (2, 5)}
    for cell, material in sources.items():
        assert surface.flat[cell] == 2
        assert rock.flat[cell] in hosts[material]
    for snap in record["snapshots"]:
        assert ("quarries" in snap) == (geography["geology_trial"] == "quarry")
        if "quarries" not in snap:
            continue
        used = {row["id"]: row.get("querns_used", 0) for row in snap["sites"]}
        balance = defaultdict(float)
        workings = snap["quarries"]
        assert len({cell for cell, _, _ in workings}) == len(workings)
        for cell, place, amount in workings:
            assert cell in sources and place in used and amount > 0
            y, x = divmod(cell, width)
            yy, xx = divmod(place, width)
            assert np.hypot(yy - y, xx - x) <= 7
            balance[place] += amount
        flows = {(f["from"], f["to"]): f for f in snap["routes"]}
        for (maker, buyer), flow in flows.items():
            if (amount := flow.get("querns", 0)) > 0:
                assert maker in used and buyer in used
                assert flows[buyer, maker]["food"] + 1e-8 >= amount
                balance[maker] -= amount
                balance[buyer] += amount
        assert all(
            amount >= 0 and isclose(balance[site], amount, abs_tol=1e-6)
            for site, amount in used.items()
        )


def check_rulers(record, seed):
    """Check the reigns and houses of generator 15 against the events and censuses, and replay
    every recorded death against the polity stream's draw. seed is the polity stream's seed."""
    assert all(set(row) <= SAVED for row in record["rulers"]["reigns"])
    rulers = recorded(record)
    reigns, houses = rulers["reigns"], {h["id"]: h for h in rulers["houses"]}
    events = {e["id"]: e for e in record["events"]}
    years = [snap["year"] for snap in record["snapshots"]]
    census = {
        snap["year"]: {row["capital"] for row in snap.get("polities", [])}
        for snap in record["snapshots"]
    }
    at = {}
    for r in reigns:
        assert r["began"] in BEGAN and r["ended"] in ENDED
        assert (r["end"] is None) == (r["ended"] is None) and (r["end"] or 1500) >= r["start"]
        ender = events.get(r["end_event"])
        assert (None if ender is None else ender["type"]) in ENDED[r["ended"]]
        assert ender is None or (ender["year"], ender["site"]) == (r["end"], r["polity"])
        starter = events.get(r["start_event"])
        assert (
            starter is None
            or (starter["year"], starter["site"]) == (r["start"], r["polity"])
            or (r["began"] == "breakaway")
        )
        if r["began"] == "rebellion":
            assert starter["type"] == "rebellion" and starter["details"]["succeeded"]
        if r["began"] == "breakaway":
            assert starter["type"] == "succession_crisis"
            assert r["polity"] in starter["details"]["broke_away"]
        # A succession is contested exactly when some place broke away.
        if r["began"] == "contested" or (r["began"] == "heir" and starter is not None):
            assert starter["type"] == "succession_crisis"
            assert bool(starter["details"]["broke_away"]) == (r["began"] == "contested")
        if r["ended"] == "died":
            draw = np.random.default_rng(
                np.random.SeedSequence([seed, RNG_CHANNELS["polity"], r["end"], r["polity"], 0])
            )
            assert draw.random() < RULER_DEATH, r["id"]
        # A reign is diminished at a census whose polities its capital does not head.
        if r["ended"] == "diminished":
            assert r["end"] in census and r["polity"] not in census[r["end"]], r["id"]
        at.setdefault(r["polity"], []).append(r)
    # A seat forgets the house it kept through a crisis if it falls, or may if it is taken.
    falls, takings = {}, {}
    for e in record["events"]:
        if e["type"] in ("settlement_abandoned", "place_seized"):
            falls.setdefault(e["site"], []).append(e["year"])
        elif e["type"] in ("submission", "territorial_submission") or (
            e["type"] == "war" and e["details"]["annexed"]
        ):
            takings.setdefault(e["site"], []).append(e["year"])
    for chain in at.values():
        for a, b in pairwise(chain):
            assert a["end"] is not None and a["end"] <= b["start"], (a["id"], b["id"])
            # After a crisis that crowned no one the house returns, unless the seat fell or was
            # taken in between, when a new house begins.
            waited = a["ended"] == "died" and b["start_event"] != a["end_event"]
            fell = any(a["end"] <= y <= b["start"] for y in falls.get(a["polity"], ()))
            taken = any(a["end"] <= y <= b["start"] for y in takings.get(a["polity"], ()))
            if b["began"] == "restored":
                assert waited and not fell, (a["id"], b["id"])
            elif waited and b["began"] == "founded":
                assert fell or taken, (a["id"], b["id"])
    died = {(r["polity"], r["end"]): r for r in reigns if r["ended"] == "died"}
    for e in record["events"]:
        if e["type"] == "succession_crisis":
            assert died[e["site"], e["year"]]["end_event"] == e["id"]
        if e["type"] == "war":
            assert e["details"]["battles"]
    # At every census, the places that reign are exactly the capitals of two or more places.
    for year in years:
        ruling = sorted(
            r["polity"]
            for r in reigns
            if r["start"] <= year and (r["end"] is None or r["end"] > year)
        )
        assert ruling == sorted(census[year]), year
    print(
        f"Seed {record['seed']} | {len(reigns)} reigns | {len(houses)} houses | "
        f"{sum(r['end'] is None for r in reigns)} open in 1500 | "
        f"{len(json.dumps(record['rulers'], separators=(',', ':'))) // 1024} KB saved"
    )


def check(region):
    world = json.loads((region / "world.json").read_text())
    if world["schema_version"] != 5:
        raise ValueError("The checker reads schema 5 regions")
    graph = json.loads((region / "rivers.json").read_text())
    with np.load(region / "layers.npz") as layers:
        with gzip.open(region / "history.json.gz", "rt", encoding="utf-8") as saved:
            record = json.load(saved)
        check_living(record, layers["ocean"])
        check_livelihoods(record, layers["ocean"])
        # Generator 15 records rulers.
        if "rulers" in record:
            check_rulers(record, world.get("stage_seeds", {}).get("polity", world["seed"]))
        codes = layers["biome_id"]
        wet = layers["water"]
        if "geology" in world:
            rock, surface = layers["bedrock_id"], layers["exposure_id"]
            catalogue = world["geology"]
            assert rock.shape == surface.shape == wet.shape
            assert rock.dtype == surface.dtype == np.uint8
            assert (rock < len(catalogue["bedrock"])).all()
            np.testing.assert_array_equal(surface == catalogue["submerged_code"], wet)
            assert (surface[~wet] < len(catalogue["exposure"])).all()
            if world.get("geology_trial") or world.get("copper_model") == "granite-contact-v1":
                assert record["geography"]["geology_trial"] == world.get("geology_trial", "copper")
                check_geology_trial(record, layers)
        climate = world["climate"]
        np.testing.assert_array_equal(codes == climate["water_code"], wet)
        assert (codes[~wet] < len(climate["biomes"])).all()
        for key in ("temperature_c", "precipitation_mm_year", "moisture_ratio"):
            assert layers[key].shape == wet.shape and np.isfinite(layers[key]).all()
        check_ordinary(world, graph, layers)
    # Regions from generator 14 on tell lore from their history.
    if (region / "lore.json.gz").exists():
        check_lore_file(region)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region", nargs="+", type=Path)
    for path in parser.parse_args().region:
        check(path)
