"""Check resolved river topology against the numeric layers. Run on a saved region."""

import argparse
import json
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


def check(region):
    world = json.loads((region / "world.json").read_text())
    graph = json.loads((region / "rivers.json").read_text())
    with np.load(region / "layers.npz") as layers:
        if world["schema_version"] == 3:
            codes = layers["biome_id"]
            wet = layers["water"]
            climate = world["climate"]
            np.testing.assert_array_equal(codes == climate["water_code"], wet)
            assert (codes[~wet] < len(climate["biomes"])).all()
            for key in ("temperature_c", "precipitation_mm_year", "moisture_ratio"):
                assert layers[key].shape == wet.shape and np.isfinite(layers[key]).all()
        if world["schema_version"] in (2, 3):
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
