"""Bounded priority flood and D8 drainage on the regional grid."""

import heapq

import numpy as np
from scipy import ndimage as ndi


def drainage(height, land):
    # Pad with visited walls. All real water and the outer frame are terminal.
    z = np.pad(height, 1, constant_values=np.inf)
    dry = np.pad(land, 1)
    frame = np.ones_like(land)
    frame[1:-1, 1:-1] = False
    starts = (frame & land) | (~land & ndi.binary_dilation(land, structure=np.ones((3, 3))))
    cells = np.flatnonzero(np.pad(starts, 1))
    seen = ~dry
    seen.flat[cells] = True
    shape = z.shape
    width = shape[1]
    steps = [dy * width + dx for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
    distance = [np.hypot(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
    level = z.ravel().copy()
    seen = seen.ravel()
    parent = np.arange(z.size)
    queue = [(level[c], i, c) for i, c in enumerate(cells)]
    heapq.heapify(queue)
    serial = len(queue)
    order = []
    while queue:
        head, _, cell = heapq.heappop(queue)
        order.append(cell)
        for step in steps:
            neighbor = cell + step
            if not seen[neighbor]:
                seen[neighbor] = True
                parent[neighbor] = cell
                level[neighbor] = max(head, level[neighbor])
                heapq.heappush(queue, (level[neighbor], serial, neighbor))
                serial += 1

    # Steepest strictly lower neighbor on the filled surface. Flats use the
    # flood predecessor, which was visited earlier. Both rules are acyclic.
    level2d = level.reshape(shape)
    receiver = parent.reshape(shape)
    best = np.zeros(shape)
    active = np.pad(land & ~frame, 1)
    ids = np.arange(z.size).reshape(shape)
    for step, length in zip(steps, distance, strict=True):
        neighbor = np.clip(ids + step, 0, z.size - 1)
        with np.errstate(invalid="ignore"):
            slope = (level2d - level[neighbor]) / length
        take = active & (slope > best)
        receiver[take] = neighbor[take]
        best[take] = slope[take]
    receiver = receiver.ravel()
    q = dry.ravel().astype(np.int32)
    for cell in reversed(order):
        if receiver[cell] != cell:
            q[receiver[cell]] += q[cell]
    assert q[receiver == ids.ravel()].sum() == land.sum()

    basin = np.full(z.size, -1, np.int32)
    for cell in order:
        if dry.flat[cell]:
            down = receiver[cell]
            basin[cell] = cell if down == cell or not dry.flat[down] else basin[down]
            assert basin[cell] >= 0
    interior = np.s_[1:-1, 1:-1]
    dest = receiver.reshape(shape)[interior]
    row, col = np.divmod(dest, width)
    receivers = ((row - 1) * height.shape[1] + col - 1).astype(np.int32)
    return (
        q.reshape(shape)[interior],
        basin.reshape(shape)[interior],
        level2d[interior] - height,
        receivers,
    )
