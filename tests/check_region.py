"""Check the geography and settlement history in a saved region."""

import argparse
import gzip
import json
from itertools import pairwise
from math import isclose
from pathlib import Path

import numpy as np
from check_lore import check as check_lore_file

from worldwright.history.core import RNG_CHANNELS
from worldwright.history.polities import RULER_DEATH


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
    departures = 0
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
    # Households driven out by a raid may found a refuge, with no founding decision.
    for e in record["events"]:
        d = e["details"] if e["type"] == "raid" else {}
        if d.get("outcome") in ("seized", "fled") and d.get("refuge") is not None:
            site = sites[d["refuge"]]
            founding = {"year": e["year"], "parent": e["site"]}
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


BEGAN = {"founded", "heir", "contested", "breakaway", "rebellion"}
# How a reign ended, and the event types that may end it (None: no event).
ENDED = {
    "died": {"succession_crisis", None},
    "conquered": {"war"},
    "submitted": {"submission", "territorial_submission", None},
    "fell": {"settlement_abandoned", "place_seized"},
    None: {None},
}


def check_rulers(record, seed):
    """Check the reigns and houses of generator 15 against the events and censuses, and replay
    every recorded death against the polity stream's draw. seed is the polity stream's seed."""
    rulers = record["rulers"]
    reigns, houses = rulers["reigns"], {h["id"]: h for h in rulers["houses"]}
    events = {e["id"]: e for e in record["events"]}
    by_id = {r["id"]: r for r in reigns}
    assert [r["id"] for r in reigns] == [f"r{i + 1}" for i in range(len(reigns))]
    assert list(houses) == [f"h{i + 1}" for i in range(len(houses))]
    for h in houses.values():
        first = by_id[h["founder"]]
        assert first["house"] == h["id"] and first["polity"] == h["seat"]
        assert "cadet_of" not in h or h["cadet_of"] in houses
    at = {}
    for r in reigns:
        assert r["house"] in houses and r["began"] in BEGAN and r["ended"] in ENDED
        assert (r["end"] is None) == (r["ended"] is None) and (r["end"] or 1500) >= r["start"]
        ender = events.get(r["end_event"])
        assert (None if ender is None else ender["type"]) in ENDED[r["ended"]]
        assert ender is None or (ender["year"], ender["site"]) == (r["end"], r["polity"])
        if r["began"] in ("heir", "contested"):
            before = by_id[r["predecessor"]]
            assert before["house"] == r["house"] and before["ended"] == "died"
            assert before["end"] == r["start"] and before["polity"] == r["polity"]
        if r["began"] == "rebellion":
            e = events[r["start_event"]]
            assert e["type"] == "rebellion" and e["details"]["succeeded"]
            assert (e["year"], e["site"]) == (r["start"], r["polity"])
        if r["began"] == "breakaway":
            e = events[r["start_event"]]
            assert e["type"] == "succession_crisis" and r["polity"] in e["details"]["broke_away"]
        if r["ended"] == "died":
            draw = np.random.default_rng(
                np.random.SeedSequence([seed, RNG_CHANNELS["polity"], r["end"], r["polity"], 0])
            )
            assert draw.random() < RULER_DEATH, r["id"]
        at.setdefault(r["polity"], []).append(r)
    for chain in at.values():
        for a, b in pairwise(chain):
            assert a["end"] is not None and a["end"] <= b["start"], (a["id"], b["id"])
    died = {(r["polity"], r["end"]): r for r in reigns if r["ended"] == "died"}
    for e in record["events"]:
        if e["type"] == "succession_crisis":
            assert died[e["site"], e["year"]]["end_event"] == e["id"]
        if e["type"] == "war":
            assert e["details"]["battles"]
    for snap in record["snapshots"]:
        year = snap["year"]
        for row in snap.get("polities", []):
            ruling = [
                r
                for r in at.get(row["capital"], [])
                if r["start"] <= year and (r["end"] is None or r["end"] > year)
            ]
            assert len(ruling) == 1, (year, row["capital"], ruling)
    capitals = {
        r["id"]
        for r in record["snapshots"][-1]["sites"]
        if not r["abandoned"] and r.get("polity") == r["id"]
    }
    assert all(r["polity"] in capitals for r in reigns if r["end"] is None)
    print(
        f"Seed {record['seed']} | {len(reigns)} reigns | {len(houses)} houses | "
        f"{sum(r['end'] is None for r in reigns)} open in 1500"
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
        # Generator 15 records rulers.
        if "rulers" in record:
            check_rulers(record, world.get("stage_seeds", {}).get("polity", world["seed"]))
        codes = layers["biome_id"]
        wet = layers["water"]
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
