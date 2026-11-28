"""Turn contributing area and cell receivers into directed, contiguous reaches."""

import math
from itertools import pairwise

import numpy as np


def river_network(land, receiver, area, threshold):
    width = land.shape[1]
    dry = land.ravel()
    down = receiver.ravel()
    active = dry & (area.ravel() >= threshold)
    cells = np.flatnonzero(active)
    flowing = cells[(down[cells] != cells) & dry[down[cells]]]
    if not active[down[flowing]].all():
        raise ValueError("Contributing area decreased downstream")
    incoming = np.bincount(down[flowing], minlength=dry.size)
    terminal = (down[cells] == cells) | ~dry[down[cells]]
    endpoints = cells[(incoming[cells] != 1) | terminal]
    nodes = {}
    for cell in endpoints.tolist():
        outlet = None
        if down[cell] == cell:
            outlet = "frame"
        elif not dry[down[cell]]:
            outlet = "water"
        nodes[cell] = {
            "cell": cell,
            "terminal": outlet,
            "upstream": [],
            "downstream": None,
            "area_km2": int(area.flat[cell]),
        }

    reaches = []
    for start, node in nodes.items():
        if node["terminal"]:
            continue
        path = [start]
        length = 0.0
        while True:
            cell = int(down[path[-1]])
            step = abs(cell - path[-1])
            length += 1.0 if step in (1, width) else math.sqrt(2.0)
            path.append(cell)
            if cell in nodes:
                break
        reach_id = f"R{start}"
        node["downstream"] = reach_id
        nodes[cell]["upstream"].append(reach_id)
        reaches.append(
            {
                "id": reach_id,
                "start": start,
                "end": cell,
                "cells": path,
                "length_km": round(length, 3),
            }
        )
    if sum(len(r["cells"]) - 1 for r in reaches) != len(flowing):
        raise ValueError("River graph does not cover every channel edge")
    return {"nodes": list(nodes.values()), "reaches": reaches}


def ordinary_network(water, ocean, threshold):
    """Compress the wet ordinary-flow network, keeping lakes as named junctions."""
    receiver, physical = water["receiver"], water["down"]
    flow, area, lakes = water["flow"], water["area"], water["lakes"]
    width = ocean.shape[1]
    active = (area >= threshold) & (flow > 0) & ~ocean.ravel()
    incoming = np.zeros(len(receiver), dtype=np.int32)
    for cell in water["order"]:
        if cell in lakes and water["outlets"].get(cell) and flow[cell] > 0:
            active[cell] = True
        target = receiver[cell]
        if active[cell] and target != cell:
            active[target] = True
            incoming[target] += 1

    nodes = {}
    for cell in np.flatnonzero(active).tolist():
        stop = receiver[cell] == cell
        if cell not in lakes and incoming[cell] == 1 and not stop:
            continue
        terminal = None
        if stop:
            terminal = "lake" if cell in lakes else ("ocean" if ocean.flat[cell] else "frame")
        nodes[cell] = {
            "cell": cell,
            "terminal": terminal,
            "upstream": [],
            "downstream": None,
            "area_km2": int(area[cell]),
        }
    reaches = []
    for start, node in nodes.items():
        if receiver[start] == start:
            continue
        cursor = start
        path = []
        while True:
            # An inlet touches its own shoreline. A lake's outlet starts at its
            # other shore, so no fictitious channel crosses the standing water.
            segment = water["outlets"].get(cursor, [cursor, int(physical[cursor])])
            path.extend(segment if not path else segment[1:])
            end = int(receiver[cursor])
            if end in nodes:
                break
            cursor = end
        length = sum(
            math.hypot(b % width - a % width, b // width - a // width) for a, b in pairwise(path)
        )
        rid = f"R{start}"
        node["downstream"] = rid
        nodes[end]["upstream"].append(rid)
        reaches.append(
            {
                "id": rid,
                "start": start,
                "end": end,
                "cells": path,
                "length_km": round(length, 3),
                "flow_m3s": float(flow[cursor]),
                "area_km2": int(area[cursor]),
            }
        )
    return {
        "nodes": list(nodes.values()),
        "reaches": reaches,
        "lakes": sorted(lakes.values(), key=lambda lake: lake["cell"]),
    }
