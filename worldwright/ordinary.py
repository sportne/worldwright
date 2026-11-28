"""Ordinary water on the atlas grid. All storage calculations use metres per unit cell."""

from collections import deque
from heapq import heapify, heappop, heappush

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

YEAR = 31_557_600
CELL_AREA = 1_000_000
D8 = [(y, x) for y in (-1, 0, 1) for x in (-1, 0, 1) if y or x]


def rainfall_grid(points_file, rainfall, shape):
    # Mapgen4's points.data stores three counts then uint16 XY pairs in solid-region order.
    packed = np.fromfile(points_file, dtype="<u2")[3:].reshape(-1, 2)
    sites = (packed.astype(float) * (1200 / 65535) - 100).astype("f4").astype(float) * 0.512
    if len(rainfall) != len(sites) or not np.isfinite(rainfall).all():
        raise ValueError("Rainfall and solid mesh regions do not match")
    y, x = np.indices(shape)
    centres = np.stack((x + 0.5, y + 0.5), axis=-1)
    tree = cKDTree(sites)
    distance, ids = tree.query(centres, k=2)
    nearest = ids[..., 0].copy()
    for r, c in np.argwhere(distance[..., 0] == distance[..., 1]):
        candidates = tree.query_ball_point(centres[r, c], np.nextafter(distance[r, c, 0], np.inf))
        nearest[r, c] = min(candidates, key=lambda i: (np.sum((sites[i] - centres[r, c]) ** 2), i))
    return np.clip(180 + 1400 * np.maximum(rainfall[nearest], 0.0) ** 2, 180, 2500)


def runoff_from_rain(precipitation, terrain):
    demand = np.clip(650 - 0.18 * np.maximum(terrain, 0), 180, 850)
    return 0.7 * np.maximum(precipitation - 0.65 * demand, 0) / 31.5576 / 1000


def ordinary_runoff(points_file, rainfall, terrain):
    return runoff_from_rain(rainfall_grid(points_file, rainfall, terrain.shape), terrain)


def ocean_mask(terrain):
    below = terrain <= 0
    frame = below.copy()
    frame[1:-1, 1:-1] = False
    return ndimage.binary_propagation(frame, structure=np.ones((3, 3)), mask=below)


def adjacent(shape, dy, dx):
    """Matching slices; no wrap at the regional boundary."""
    h, w = shape
    rows = slice(max(-dy, 0), min(h - dy, h))
    cols = slice(max(-dx, 0), min(w - dx, w))
    return (rows, cols), (
        slice(rows.start + dy, rows.stop + dy),
        slice(cols.start + dx, cols.stop + dx),
    )


def downhill(z, exterior):
    ids = np.arange(z.size, dtype=np.int32).reshape(z.shape)
    receiver = ids.copy()
    best = np.zeros(z.shape)
    flat = np.zeros(z.shape, bool)
    for dy, dx in D8:
        a, b = adjacent(z.shape, dy, dx)
        slope = (z[a] - z[b]) / np.hypot(dy, dx)
        take = ~exterior[a] & (slope > best[a])
        receiver[a][take] = ids[b][take]
        best[a][take] = slope[take]
        flat[a] |= z[a] == z[b]
    # Drain equal-height cells toward an available exit first. A flat with no exit
    # has one pit at its least cell ID. This changes flow directions only.
    pending = (flat & ~exterior & (receiver == ids)).ravel()
    if pending.any():
        h, w = z.shape
        heights = z.ravel()

        def spread(queue):
            while queue:
                cell = queue.popleft()
                y, x = divmod(cell, w)
                for dy, dx in D8:
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w:
                        i = ny * w + nx
                        if pending[i] and heights[i] == heights[cell]:
                            receiver.flat[i] = cell
                            pending[i] = False
                            queue.append(i)

        spread(deque(np.flatnonzero(flat.ravel() & ~pending).tolist()))
        for cell in np.flatnonzero(pending):
            if pending[cell]:
                pending[cell] = False
                spread(deque([int(cell)]))
    return receiver.ravel()


def topological(receiver, included):
    cells = np.flatnonzero(included)
    edges = cells[receiver[cells] != cells]
    degree = np.bincount(receiver[edges], minlength=len(receiver))
    queue = deque(cells[degree[cells] == 0].tolist())
    order = []
    while queue:
        cell = queue.popleft()
        order.append(cell)
        target = receiver[cell]
        if target != cell:
            degree[target] -= 1
            if degree[target] == 0:
                queue.append(int(target))
    if len(order) != len(cells):
        raise ValueError("Cycle in ordinary drainage")
    return order


class Pool:
    def __init__(self, cells, heights, edges):
        self.cells = cells
        self.edges = edges
        self.storage = 0.0
        self.outlet = None
        self.z = np.sort(heights[cells])
        self.total = np.r_[0.0, self.z.cumsum()]

    def capacity(self, level):
        n = self.z.searchsorted(level)
        return n * level - self.total[n]

    def stage(self):
        n = (self.z * np.arange(len(self.z)) - self.total[:-1]).searchsorted(self.storage)
        n = max(1, n)
        return (self.storage + self.total[n]) / n


def natural_water(terrain, ocean, runoff):
    """Pour catchment supply into natural pits; merge only after both sides fill."""
    if terrain.shape != ocean.shape or terrain.shape != runoff.shape:
        raise ValueError("Terrain, ocean and runoff grids must match")
    if not (np.isfinite(terrain).all() and np.isfinite(runoff).all()) or (runoff < 0).any():
        raise ValueError("Expected finite terrain and nonnegative ordinary runoff")
    z = terrain.ravel().astype(float)
    height = z.reshape(terrain.shape)
    exterior = ocean.copy()
    exterior[[0, -1], :] = exterior[:, [0, -1]] = True
    down = downhill(height, exterior)
    cells = np.arange(len(z), dtype=np.int32)
    pit = np.where(exterior.ravel(), -1, cells).astype(np.int32)
    for i in reversed(topological(down, np.ones(len(z), bool))):
        if down[i] != i:
            pit[i] = pit[down[i]]

    # The least saddle between two catchments is enough. Equal passes use the
    # same undirected edge key from either side, including after a merger.
    labels = pit.reshape(height.shape)
    grid = cells.reshape(height.shape)
    passes = {}
    for dy, dx in [(0, 1), (1, -1), (1, 0), (1, 1)]:
        a, b = adjacent(height.shape, dy, dx)
        diff = labels[a] != labels[b]
        for i, j in zip(grid[a][diff].tolist(), grid[b][diff].tolist(), strict=True):
            pair = tuple(sorted((int(pit[i]), int(pit[j]))))
            edge = (max(z[i], z[j]), i, j)
            if pair not in passes or edge < passes[pair]:
                passes[pair] = edge
    heaps = {}
    for pair, edge in passes.items():
        for p in pair:
            if p >= 0:
                heaps.setdefault(p, []).append(edge)
    parents = {}
    pools = {}
    interior = cells[pit >= 0]
    sorted_cells = interior[np.argsort(pit[interior], kind="stable")]
    for group in np.split(sorted_cells, np.flatnonzero(np.diff(pit[sorted_cells])) + 1):
        if group.size:
            p = int(pit[group[0]])
            parents[p] = p
            heapify(heaps[p])
            pools[p] = Pool(group, z, heaps[p])

    def root(p):
        while p >= 0 and parents[p] != p:
            parents[p] = parents[parents[p]]
            p = parents[p]
        return p

    def spill(p):
        heap = pools[p].edges
        while heap:
            level, i, j = heap[0]
            left, right = root(pit[i]), root(pit[j])
            if left != right:
                return (level, i, j), (right if left == p else left)
            heappop(heap)
        raise ValueError("Basin has no exterior pass")

    def merge(p, q):
        if len(pools[p].cells) < len(pools[q].cells):
            p, q = q, p
        first, second = pools[p], pools.pop(q)
        for edge in second.edges:
            heappush(first.edges, edge)
        merged = Pool(np.r_[first.cells, second.cells], z, first.edges)
        merged.storage = first.storage + second.storage
        parents[q] = p
        pools[p] = merged
        return p

    supply = np.where(ocean, 0.0, runoff).ravel()
    parcels = [(p, supply[pool.cells].sum() * YEAR / CELL_AREA) for p, pool in pools.items()]
    for origin, amount in parcels:
        p = root(origin)
        while p >= 0 and amount > 0:
            edge, other = spill(p)
            space = max(0.0, pools[p].capacity(edge[0]) - pools[p].storage)
            added = min(amount, space)
            pools[p].storage += added
            amount -= added
            # Ignore a floating-point remainder at an exactly full saddle.
            if amount <= 1e-13:
                break
            pools[p].outlet = edge
            if other >= 0 and spill(other)[0] == edge:
                # The sibling receives the spill before a higher shared surface forms.
                room = max(0.0, pools[other].capacity(edge[0]) - pools[other].storage)
                added = min(amount, room)
                pools[other].storage += added
                amount -= added
                if amount > 1e-13:
                    p = merge(p, other)
                else:
                    break
            else:
                p = other

    lake_id = np.full(len(z), -1, np.int32)
    lakes = {}
    outlets = {}
    losses = np.zeros(len(z))
    for p, pool in pools.items():
        if pool.storage <= 0:
            continue
        level = pool.stage()
        if pool.outlet:
            level = pool.outlet[0]
        wet = pool.cells[z[pool.cells] < level]
        if not wet.size:
            continue
        key = int(wet.min())
        lake_id[wet] = key
        losses[key] = (level - z[wet]).sum() * CELL_AREA / YEAR
        lakes[key] = {"cell": key, "level_m": float(level), "area_km2": len(wet)}
        if pool.outlet:
            _, i, j = pool.outlet
            if root(pit[i]) != p:
                i, j = j, i
            # Follow the actual pass back to its wet shore, including level saddles.
            path = [int(i)]
            while lake_id[path[-1]] != key and down[path[-1]] != path[-1]:
                path.append(int(down[path[-1]]))
            if lake_id[path[-1]] != key:
                raise ValueError("Spill does not meet its lake")
            path.reverse()
            path.append(int(j))
            outlets[key] = path

    # Contract each level pool to one network vertex. Rain falling on the pool
    # contributes once, and the regional storage loss is subtracted there once.
    owner = np.where(lake_id >= 0, lake_id, cells)
    receiver = owner[down].copy()
    for key, lake in lakes.items():
        path = outlets.get(key)
        receiver[key] = owner[path[-1]] if path else key
        lake["outlet_cells"] = path or []
    included = owner == cells
    order = topological(receiver, included)
    flow = np.bincount(owner, weights=supply, minlength=len(z))
    area = np.bincount(owner, weights=~ocean.ravel(), minlength=len(z)).astype(np.int32)
    for i in order:
        flow[i] -= losses[i]
        if flow[i] < -1e-8:
            raise ValueError(f"Negative ordinary discharge at {i}: {flow[i]}")
        flow[i] = max(flow[i], 0.0)
        if i in lakes:
            if receiver[i] == i and flow[i] > 1e-8:
                raise ValueError("Closed lake with unaccounted surplus")
            if receiver[i] == i:
                flow[i] = 0.0
            lakes[i]["outflow_m3s"] = float(flow[i])
        if receiver[i] != i:
            flow[receiver[i]] += flow[i]
            area[receiver[i]] += area[i]
    exported = flow[included & (receiver == cells)].sum()
    if not np.isclose(supply.sum(), losses.sum() + exported, rtol=1e-8, atol=1e-8):
        raise ValueError("Ordinary regional water budget failed")
    return {
        "lake_id": lake_id.reshape(terrain.shape),
        "lakes": lakes,
        "down": down,
        "receiver": receiver,
        "order": order,
        "flow": flow,
        "area": area,
        "outlets": outlets,
    }
