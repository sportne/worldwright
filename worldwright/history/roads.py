"""Roads recorded from the traffic of a finished history.

Every WINDOW decades, each land cell on the path of a route that carried goods counts the food,
ore, fuel and metal that passed along it. A cell that averaged at least BUILD units a decade
becomes a road; a road that averaged under DECAY a decade over the last two windows goes back
to track. Boat legs are never roads. Roads are a record of traffic: they change no travel cost,
so the history is the same with or without them.
"""

import numpy as np

WINDOW = 5
# Set from seed 2129's traffic so that about 2% of land is road in year 1000, near the density
# of Roman Britain's trunk roads; the reversion level keeps a ratio of 1 to 4.
BUILD, DECAY = 50.0, 12.5
GOODS = ("food", "ore", "fuel", "metal")


def road_spans(record, size):
    """Each stretch of road as [cell, year built, year it went back to track or None]."""
    walking = {}
    for route in record["routes"]:
        boat = set(route["boat"])
        walking[route["id"]] = np.array([c for c in route["path"] if c not in boat], dtype=np.int64)
    traffic, windows = np.zeros(size), []
    road, built, spans = np.zeros(size, bool), {}, []
    for snapshot in record["snapshots"]:
        volume = {}
        for flow in snapshot["routes"]:
            moved = sum(flow.get(good, 0.0) for good in GOODS)
            volume[flow["id"]] = volume.get(flow["id"], 0.0) + moved
        for key, moved in volume.items():
            np.add.at(traffic, walking[key], moved)
        year = snapshot["year"]
        if not year or year % (10 * WINDOW):
            continue
        average = traffic / WINDOW
        windows = (windows + [average])[-2:]
        traffic = np.zeros(size)
        new = ~road & (average >= BUILD)
        old = road & (np.mean(windows, axis=0) < DECAY) if len(windows) == 2 else road & False
        for cell in np.flatnonzero(old).tolist():
            spans.append([cell, built.pop(cell), year])
        for cell in np.flatnonzero(new).tolist():
            built[cell] = year
        road = (road | new) & ~old
    spans.extend([cell, year, None] for cell, year in built.items())
    return sorted(spans, key=lambda s: (s[0], s[1]))
