"""Land cells and links worn by the traffic of a finished history."""

from itertools import pairwise

import numpy as np

WINDOW = 5
# Set from seed 2129's traffic so that about 2% of land is road in year 1000, near the density
# of Roman Britain's trunk roads; the reversion level keeps a ratio of 1 to 4.
BUILD, DECAY = 50.0, 12.5
GOODS = ("food", "ore", "fuel", "metal", "salt", "querns")


def road_spans(record, size):
    """Each stretch of road as [cell, year built, year it went back to track or None]."""
    walking = {}
    for route in record["routes"]:
        boat = set(route["boat"])
        walking[route["id"]] = np.array([c for c in route["path"] if c not in boat], dtype=np.int64)
    return traffic_spans(record, walking, size)


def walking_edges(route):
    """Unoriented path segments, including river crossings and excluding boat approaches."""
    boat = set(route["boat"])
    return [tuple(sorted((a, b))) for a, b in pairwise(route["path"]) if not ({a, b} & boat)]


def road_edge_spans(record):
    """Each worn link as [cell, next cell, year built, year reverted to track or None]."""
    paths = {route["id"]: walking_edges(route) for route in record["routes"]}
    edges = sorted({edge for path in paths.values() for edge in path})
    index = {edge: i for i, edge in enumerate(edges)}
    walking = {
        key: np.array([index[edge] for edge in path], dtype=np.int64) for key, path in paths.items()
    }
    return [
        [*edges[i], built, ended] for i, built, ended in traffic_spans(record, walking, len(edges))
    ]


def traffic_spans(record, walking, size):
    """Accumulate cargo over five decades to build roads and ten decades to retire them."""
    traffic, windows = np.zeros(size), []
    road, built, spans = np.zeros(size, bool), {}, []
    for snapshot in record["snapshots"]:
        volume = {}
        for flow in snapshot["routes"]:
            moved = sum(flow.get(good, 0.0) for good in GOODS)
            volume[flow["id"]] = volume.get(flow["id"], 0.0) + moved
        for key, moved in volume.items():
            if moved > 0:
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
