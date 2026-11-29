"""Bounded travel searches for the history, run in background processes when possible.

Each candidate site needs one search over the travel graph, and each search is
independent. Worker processes start early, read the graph from shared memory, and hand
back compact results, so most searches finish before the history asks for them.
"""

import os
import threading
import uuid
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import shared_memory

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from ..travel import itinerary

MAX_WORKERS = 8
_pool = None
_attached = {}


def compact(graph, cells, size, deposit_cells):
    """Drop graph nodes without edges and index the search targets in the smaller graph.

    Most nodes of the three-layer travel graph are water in a land layer or land in the
    boat layer. A search spends a fixed time per node of the graph it is given, so
    removing them makes every search cheaper. Index -1 marks a target outside the graph.
    """
    used = np.flatnonzero(
        (np.diff(graph.indptr) > 0) | (np.bincount(graph.indices, minlength=graph.shape[0]) > 0)
    )
    remap = np.full(graph.shape[0], -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    small = graph[used][:, used].tocsr()
    cells = np.asarray(cells, dtype=np.int64)
    targets = np.stack([remap[cells], remap[cells + 2 * size]])
    return small, used, targets, remap[np.asarray(deposit_cells, dtype=np.int64)]


def _costs(cost, index):
    # Cost at each indexed node, with unreachable or absent nodes at infinity.
    return np.where(index >= 0, cost[np.maximum(index, 0)], np.inf)


def search(inputs, cell):
    """One bounded search from a site: its reach, trade routes and nearby ore.

    A trade route's path is traced from its lower-numbered end only, so either end's
    search can supply it and each pair is traced once.
    """
    graph, crossings, cells, size, deposit_cells, limit, trade_limit, used, targets, ore_at = inputs
    k = int(np.searchsorted(cells, cell))
    source = int(targets[0, k])
    assert source >= 0, f"site {cell} has no travel edges"
    cost, parent = dijkstra(graph, indices=source, limit=limit, return_predecessors=True)
    land, landed = _costs(cost, targets[0]), _costs(cost, targets[1])
    mixed = landed < land
    price_to = np.where(mixed, landed, land)
    ends = np.where(mixed, targets[1], targets[0])
    within = (price_to > 0) & np.isfinite(price_to) & (cells != cell)
    reachable, paths = {}, {}
    for i in np.flatnonzero(within & (price_to <= trade_limit)).tolist():
        other = int(cells[i])
        reachable[other] = float(price_to[i])
        if other > cell:
            paths[other] = itinerary(source, int(ends[i]), parent, crossings, size, used)
    dry_ore = _costs(cost, ore_at)
    ore = {int(deposit_cells[i]): float(dry_ore[i]) for i in np.flatnonzero(dry_ore <= 15)}
    return cell, (cells[within], price_to[within]), reachable, paths, ore


def trace(inputs, origin, destination, known_cost):
    """A journey's cheapest path, searching only as far as its known cost."""
    graph, crossings, cells, size, _, _, _, used, targets, _ = inputs
    a_k, b_k = np.searchsorted(cells, [origin, destination])
    source = int(targets[0, a_k])
    cost, parents = dijkstra(
        graph, indices=source, limit=known_cost + 1e-6, return_predecessors=True
    )
    land, landed = (_costs(cost, targets[j, b_k : b_k + 1])[0] for j in (0, 1))
    end, final = (int(targets[1, b_k]), landed) if landed < land else (int(targets[0, b_k]), land)
    path = itinerary(source, end, parents, crossings, size, used)
    a, b = min(origin, destination), max(origin, destination)
    return {"id": f"{a}-{b}", "a": origin, "b": destination, "cost": float(final), **path}


def start():
    """Launch the worker processes in the background. Returns True if this call did."""
    global _pool
    workers = int(os.environ.get("WORLDWRIGHT_WORKERS", 0)) or min(
        MAX_WORKERS, (os.cpu_count() or 1) - 2
    )
    if _pool is not None or workers < 2:
        return False
    _pool = ProcessPoolExecutor(workers)
    # Submitting spawns the processes. Do that off the main thread so it never waits.
    threading.Thread(
        target=lambda: [_pool.submit(_ready) for _ in range(workers)], daemon=True
    ).start()
    return True


def stop():
    global _pool
    if _pool is not None:
        _pool.shutdown(cancel_futures=True)
        _pool = None


def pool():
    return _pool


class Shared:
    """Search inputs placed in shared memory so every worker reads one copy."""

    def __init__(
        self,
        graph,
        crossings,
        cells,
        size,
        deposit_cells,
        limit,
        trade_limit,
        used,
        targets,
        ore_at,
    ):
        keys = np.array(list(crossings), dtype=np.int64).reshape(-1, 2)
        arrays = {
            "used": used,
            "targets": targets,
            "ore_at": ore_at,
            "data": graph.data,
            "indices": graph.indices,
            "indptr": graph.indptr,
            "crossing_keys": keys,
            "crossing_cells": np.array(list(crossings.values()), dtype=np.int64),
            "cells": np.asarray(cells),
            "deposits": np.asarray(deposit_cells),
        }
        self.memory = []
        layout = {}
        for name, array in arrays.items():
            block = shared_memory.SharedMemory(create=True, size=max(1, array.nbytes))
            np.ndarray(array.shape, array.dtype, buffer=block.buf)[...] = array
            self.memory.append(block)
            layout[name] = (block.name, array.shape, array.dtype.str)
        self.spec = (uuid.uuid4().hex, layout, graph.shape, size, limit, trade_limit)

    def close(self):
        for block in self.memory:
            block.close()
            block.unlink()
        self.memory = []


def _inputs(spec):
    token, layout, shape, size, limit, trade_limit = spec
    if token not in _attached:
        for old in _attached.values():
            for block in old[1]:
                block.close()
        _attached.clear()
        blocks, views = [], {}
        for name, (block_name, array_shape, dtype) in layout.items():
            block = shared_memory.SharedMemory(name=block_name)
            blocks.append(block)
            views[name] = np.ndarray(array_shape, np.dtype(dtype), buffer=block.buf)
        graph = csr_matrix((views["data"], views["indices"], views["indptr"]), shape=shape)
        crossings = {
            (int(a), int(b)): int(c)
            for (a, b), c in zip(
                views["crossing_keys"].tolist(), views["crossing_cells"].tolist(), strict=True
            )
        }
        inputs = (
            graph,
            crossings,
            views["cells"],
            size,
            views["deposits"],
            limit,
            trade_limit,
            views["used"],
            views["targets"],
            views["ore_at"],
        )
        _attached[token] = (inputs, blocks)
    return _attached[token][0]


def _ready():
    return True


def search_task(spec, cell):
    return search(_inputs(spec), cell)


def trace_task(spec, origin, destination, known_cost):
    return trace(_inputs(spec), origin, destination, known_cost)
