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


def search(inputs, cell):
    """One bounded search from a site: its reach, trade routes and nearby ore.

    A trade route's path is traced from its lower-numbered end only, so either end's
    search can supply it and each pair is traced once.
    """
    graph, crossings, cells, size, deposit_cells, limit, trade_limit = inputs
    cost, parent = dijkstra(graph, indices=cell, limit=limit, return_predecessors=True)
    mixed = cost[cells + 2 * size] < cost[cells]
    ends = cells + mixed * 2 * size
    price_to = cost[ends]
    within = (price_to > 0) & np.isfinite(price_to) & (cells != cell)
    reachable, paths = {}, {}
    for i in np.flatnonzero(within & (price_to <= trade_limit)).tolist():
        other = int(cells[i])
        reachable[other] = float(price_to[i])
        if other > cell:
            paths[other] = itinerary(cell, int(ends[i]), parent, crossings, size)
    dry_ore = cost[deposit_cells]
    ore = {int(deposit_cells[i]): float(dry_ore[i]) for i in np.flatnonzero(dry_ore <= 15)}
    return cell, (cells[within], price_to[within]), reachable, paths, ore


def trace(inputs, origin, destination, known_cost):
    """A journey's cheapest path, searching only as far as its known cost."""
    graph, crossings, _, size, _, _, _ = inputs
    cost, parents = dijkstra(
        graph, indices=origin, limit=known_cost + 1e-6, return_predecessors=True
    )
    end = destination
    if cost[destination + 2 * size] < cost[destination]:
        end = destination + 2 * size
    path = itinerary(origin, end, parents, crossings, size)
    a, b = min(origin, destination), max(origin, destination)
    return {"id": f"{a}-{b}", "a": origin, "b": destination, "cost": float(cost[end]), **path}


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

    def __init__(self, graph, crossings, cells, size, deposit_cells, limit, trade_limit):
        keys = np.array(list(crossings), dtype=np.int64).reshape(-1, 2)
        arrays = {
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
        inputs = (graph, crossings, views["cells"], size, views["deposits"], limit, trade_limit)
        _attached[token] = (inputs, blocks)
    return _attached[token][0]


def _ready():
    return True


def search_task(spec, cell):
    return search(_inputs(spec), cell)


def trace_task(spec, origin, destination, known_cost):
    return trace(_inputs(spec), origin, destination, known_cost)
