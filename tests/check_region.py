"""Check the geography and settlement history in a saved region."""

import argparse
import gzip
import json
from collections import defaultdict
from itertools import pairwise
from math import isclose
from pathlib import Path

import numpy as np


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


def check_settlements(history, water, rivers):
    sites = {s["id"]: s for s in history["sites"]}
    phases = [p["id"] for p in history["phases"]]
    dry = ~water.ravel()
    for reach in rivers["reaches"]:
        dry[reach["cells"]] = False
    users = defaultdict(set)
    opened = {}
    for route in history["routes"]:
        start, end = sites[route["a"]], sites[route["b"]]
        path = route["path"]
        assert (path[0], path[-1]) == (start["cell"], end["cell"])
        assert max(start["phase"], end["phase"]) <= route["phase"]
        assert route["id"] not in opened
        opened[route["id"]] = route["phase"]
        for a, b in pairwise(path):
            if dry[a] and dry[b]:
                users[tuple(sorted((a, b)))].add(route["id"])
        costs = route["service_costs"]
        assert [c["phase"] for c in costs] == [p for p in phases if p >= route["phase"]]
        assert isclose(route["cost"], costs[0]["cost"])
        assert all(b["cost"] <= a["cost"] + 1e-8 for a, b in pairwise(costs))

    assert len(history["segments"]) == len(users)
    for segment in history["segments"]:
        key = tuple(sorted(segment["cells"]))
        assert set(segment["journeys"]) == users.pop(key)
        first = min(opened[r] for r in segment["journeys"])
        road_phases = [
            p for p in phases if p > first and sum(opened[r] <= p for r in segment["journeys"]) >= 3
        ]
        assert segment["trail_phase"] == first
        assert segment["road_phase"] == min(road_phases, default=None)
    for site in sites.values():
        assert [h["phase"] for h in site["history"]] == [p for p in phases if p >= site["phase"]]
    assert [flow["phase"] for flow in history["food_flows"]] == phases
    for flow in history["food_flows"]:
        phase = flow["phase"]
        imports, exports = defaultdict(float), defaultdict(float)
        for cargo in flow["shipments"]:
            assert opened[cargo["route"]] <= phase and cargo["food_households"] >= 0
            imports[cargo["to"]] += cargo["food_households"]
            exports[cargo["from"]] += cargo["food_households"]
        for site in sites.values():
            if site["phase"] > phase:
                continue
            state = site["history"][phase - site["phase"]]
            assert isclose(imports[site["id"]], state["imported_food_households"], abs_tol=1e-8)
            assert isclose(exports[site["id"]], state["exported_food_households"], abs_tol=1e-8)
            assert 0 <= state["households"] <= round(state["net_food_households"])


def check_living(record, ocean):
    """Check lineage, census continuity, route ends and every founding departure."""
    width = ocean.shape[1]
    sites = {s["id"]: s for s in record["sites"]}
    years = [snap["year"] for snap in record["snapshots"]]
    assert years == list(range(0, 1001, 10))
    for site in sites.values():
        assert not ocean.flat[site["id"]]
        parent = sites.get(site["parent"])
        assert site["parent"] is None or parent["founded"] < site["founded"]
    for route in record["routes"] + record["founding_choice"]["expedition_routes"]:
        assert (route["path"][0], route["path"][-1]) in (
            (route["a"], route["b"]),
            (route["b"], route["a"]),
        )
        for a, b in pairwise(route["path"]):
            (ay, ax), (by, bx) = divmod(a, width), divmod(b, width)
            assert max(abs(ay - by), abs(ax - bx)) <= 2
    census = {}
    for snap in record["snapshots"]:
        rows = {row["id"]: row for row in snap["sites"]}
        assert set(rows) == {c for c, s in sites.items() if s["founded"] <= snap["year"]}
        for row in rows.values():
            assert row["households"] >= 0 and row["stocks"] >= -1e-9
            assert row["households"] == 0 or not row["abandoned"] or row["households"] < 1e-6
        census[snap["year"]] = rows
    departures = 0
    for decision in record["founding_choice"]["decisions"]:
        for d in decision["departures"]:
            sponsor, village = (
                census[decision["year"]][d["sponsor"]],
                census[decision["year"]][d["destination"]],
            )
            assert sites[d["destination"]]["parent"] == d["sponsor"]
            assert isclose(sponsor["households"], d["households_after"], abs_tol=1e-6)
            assert village["starter_households"] == d["households_before"] - d["households_after"]
            assert isclose(
                d["stores_before"] - d["charge"] - d["spoiled_after_departure"],
                d["stores_after"],
                abs_tol=1e-9,
            )
            departures += 1
    assert departures == sum(s["parent"] is not None for s in sites.values())
    final = [r for r in census[1000].values() if not r["abandoned"]]
    print(
        f"Seed {record['seed']} | {len(sites)} places founded | {len(final)} occupied in year 1000 | "
        f"{sum(r['households'] for r in final):,.0f} households"
    )


def check(region):
    world = json.loads((region / "world.json").read_text())
    graph = json.loads((region / "rivers.json").read_text())
    with np.load(region / "layers.npz") as layers:
        if world["schema_version"] == 4:
            history = json.loads((region / "settlements.json").read_text())
            if history["version"] == 2:
                check_settlements(history, layers["water"], graph)
        if world["schema_version"] == 5:
            with gzip.open(region / "history.json.gz", "rt", encoding="utf-8") as saved:
                check_living(json.load(saved), layers["ocean"])
        if world["schema_version"] in (3, 4, 5):
            codes = layers["biome_id"]
            wet = layers["water"]
            climate = world["climate"]
            np.testing.assert_array_equal(codes == climate["water_code"], wet)
            assert (codes[~wet] < len(climate["biomes"])).all()
            for key in ("temperature_c", "precipitation_mm_year", "moisture_ratio"):
                assert layers[key].shape == wet.shape and np.isfinite(layers[key]).all()
        if world["schema_version"] in (2, 3, 4, 5):
            return check_ordinary(world, graph, layers)
        width = layers["water"].shape[1]
        land = ~layers["water"].ravel()
        down = layers["receiver"].ravel()
        area = layers["contributing_km2"].ravel()
        conditioned = layers["drainage_elevation_m"].ravel()
        fill = conditioned - layers["elevation_m"].ravel()
        basin = layers["basin"].ravel()
    cells = np.arange(len(land))
    assert (fill >= 0).all()
    assert (conditioned[land] >= conditioned[down[land]]).all()
    assert area[cells == down].sum() == land.sum()
    reaches = {r["id"]: r for r in graph["reaches"]}
    nodes = {n["cell"]: n for n in graph["nodes"]}
    assert len(nodes) == len(graph["nodes"]) and len(reaches) == len(graph["reaches"])
    active = land & (area >= world["river_threshold_km2"])
    expected = set(cells[active & land[down] & (cells != down)].tolist())
    inspected = set()
    for reach in reaches.values():
        path = np.asarray(reach["cells"])
        start, end = nodes[reach["start"]], nodes[reach["end"]]
        assert start["cell"] == path[0] and end["cell"] == path[-1]
        assert start["downstream"] == reach["id"] and reach["id"] in end["upstream"]
        np.testing.assert_array_equal(down[path[:-1]], path[1:])
        assert inspected.isdisjoint(path[:-1])
        inspected.update(path[:-1])
    assert inspected == expected
    for node in nodes.values():
        seen = set()
        cursor = node
        while cursor["downstream"]:
            assert cursor["cell"] not in seen
            seen.add(cursor["cell"])
            cursor = nodes[reaches[cursor["downstream"]]["end"]]
        c = cursor["cell"]
        assert c == basin[node["cell"]]
        if cursor["terminal"] == "water":
            assert not land[down[c]]
        else:
            row, col = divmod(c, width)
            assert cursor["terminal"] == "frame" and down[c] == c
            assert row in (0, world["shape"][0] - 1) or col in (0, width - 1)
    row, col = divmod(int(fill.argmax()), width)
    print(
        f"Seed {world['seed']} | {len(reaches)} reaches | "
        f"{sum(len(n['upstream']) >= 2 for n in nodes.values())} junctions | "
        f"max fill {fill.max():.1f} m at ({col + 0.5}, {row + 0.5}) km"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region", nargs="+", type=Path)
    for path in parser.parse_args().region:
        check(path)
