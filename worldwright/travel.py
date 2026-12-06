"""Regional walking and boat journeys with explicit landings and channel crossings."""

from itertools import pairwise

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import bmat, coo_matrix

from .climate import ACTS_AS

STEPS = ((0, 1), (1, 0), (1, 1), (1, -1))


def land_graph(f):
    height, width = f["z"].shape
    Y, X = np.indices((height, width))
    z = f["z"]
    q = f["q"]
    free = (~f["water"]) & (q == 0)
    ids = np.arange(z.size).reshape(z.shape)
    # Marsh and swamp are slowest to cross, then alpine ground, then forest.
    bio = ACTS_AS[f["biome_id"]]
    friction = np.select(
        [
            bio == 11,
            bio == 12,
            np.isin(bio, [4, 8]),
            np.isin(bio, [2, 3, 6, 7, 9, 10]),
        ],
        [1.60, 1.80, 1.30, 1.10],
        default=1.0,
    )
    rows = []
    cols = []
    weights = []
    cross = {}
    for dy, dx in STEPS:
        for span in (1, 2):
            a = free.copy()
            yy = Y + dy * span
            xx = X + dx * span
            a &= (yy >= 0) & (xx >= 0) & (yy < height) & (xx < width)
            yy = yy.clip(0, height - 1)
            xx = xx.clip(0, width - 1)
            a &= free[yy, xx]
            if span == 1 and dy and dx:
                a &= free[Y, xx] & free[yy, X]
            if span == 2:
                # Only permit a two-bank crossing over one mapped channel cell, transverse
                # to local flow, away from confluences. Never skip standing water.
                my = (Y + dy).clip(0, height - 1)
                mx = (X + dx).clip(0, width - 1)
                stream = q[my, mx]
                a &= (
                    (~f["water"][my, mx]) & (stream > 0) & (stream <= 4) & (f["edges"][my, mx] == 2)
                )
                vy = f["vy"][my, mx]
                vx = f["vx"][my, mx]
                a &= (vy**2 + vx**2 > 0) & (
                    (dy * vy + dx * vx) ** 2 <= 0.5 * (dy**2 + dx**2) * (vy**2 + vx**2)
                )
                a &= np.maximum(abs(z - z[my, mx]), abs(z[yy, xx] - z[my, mx])) <= 60
                if dx and dy:
                    a &= free[Y, mx] & free[my, X] & free[my, xx] & free[yy, mx]
            dist = np.hypot(dx, dy) * span
            grade = abs(z[yy, xx] - z) / (dist * 1000)
            a &= grade <= 0.18
            src = ids[a]
            dst = ids[yy[a], xx[a]]
            costs = (dist * (friction + friction[yy, xx]) * 0.5 * (1 + 8 * grade + 80 * grade**2))[
                a
            ]
            if span == 2:
                costs += 4 + 1.5 * stream[a]
                for i, j, k in zip(src, dst, ids[my[a], mx[a]], strict=True):
                    cross[(int(i), int(j))] = cross[(int(j), int(i))] = int(k)
            rows.extend([src, dst])
            cols.extend([dst, src])
            weights.extend([costs, costs])
    mat = coo_matrix(
        (np.concatenate(weights), (np.concatenate(rows), np.concatenate(cols))),
        shape=(z.size, z.size),
    ).tocsr()
    return mat, cross


def travel_graph(f, hydro):
    height, width = f["z"].shape
    K = height * width
    Y, X = np.indices((height, width))
    land, cross = land_graph(f)
    ids = np.arange(K).reshape(height, width)
    lid = f["lake_id"]
    levels = np.zeros(K)
    for lake in hydro["lakes"]:
        levels[lake["cell"]] = lake["level_m"]
    stage = np.where(f["ocean"], 0, levels[lid])
    body = np.where(f["ocean"], -2, lid)
    wet = ((f["ocean"] & (ndi.distance_transform_edt(f["water"]) <= 8)) | (lid >= 0)) & (
        stage - f["z"] >= 0.5
    )
    dry = ~f["water"] & (f["q"] == 0) & (f["grade"] <= 0.1)
    rows = []
    cols = []
    weights = []
    dr = []
    wt = []
    for dy, dx in STEPS:
        yy = (Y + dy).clip(0, height - 1)
        xx = (X + dx).clip(0, width - 1)
        ok = (yy == Y + dy) & (xx == X + dx) & wet & wet[yy, xx] & (body == body[yy, xx])
        if dx and dy:
            ok &= wet[Y, xx] & wet[yy, X] & (body == body[Y, xx]) & (body == body[yy, X])
        a, b = ids[ok], ids[yy[ok], xx[ok]]
        rows.extend([a, b])
        cols.extend([b, a])
        w = np.full(a.size, 0.45 * np.hypot(dx, dy))
        weights.extend([w, w])
    for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
        yy = (Y + dy).clip(0, height - 1)
        xx = (X + dx).clip(0, width - 1)
        freeboard = f["z"] - stage[yy, xx]
        ok = (
            (yy == Y + dy)
            & (xx == X + dx)
            & dry
            & wet[yy, xx]
            & (freeboard >= 0)
            & (freeboard <= 5)
        )
        dr.append(ids[ok])
        wt.append(ids[yy[ok], xx[ok]])
    boats = coo_matrix(
        (np.concatenate(weights), (np.concatenate(rows), np.concatenate(cols))), shape=(K, K)
    ).tocsr()
    a, b = np.concatenate(dr), np.concatenate(wt)
    # Load and unload once per mixed journey, with the two half-cell approaches.
    transfer = coo_matrix((np.full(len(a), 3 + 0.5 + 0.225), (a, b)), shape=(K, K)).tocsr()
    return bmat(
        [[land, transfer, None], [None, boats, transfer.T], [None, None, land]], format="csr"
    ), cross


def itinerary(start, end, parents, cross, cell_count, node_ids=None):
    """Follow search predecessors back from end, then describe the journey.

    node_ids maps the search's node numbers to the full travel graph when the search
    ran on a compacted copy of it.
    """
    nodes = [end]
    while nodes[-1] != start:
        pred = int(parents[nodes[-1]])
        assert pred >= 0
        nodes.append(pred)
    nodes.reverse()
    if node_ids is not None:
        nodes = node_ids[nodes].tolist()
    path = [nodes[0]]
    boat = []
    transfers = []
    crossings = []
    for a, b in pairwise(nodes):
        la, ca = divmod(a, cell_count)
        lb, cb = divmod(b, cell_count)
        if la == lb and la != 1 and (ca, cb) in cross:
            crossing = cross[ca, cb]
            path.append(crossing)
            crossings.append(crossing)
        if lb == 1:
            boat.append(cb)
        if la != lb:
            transfers.append([ca, cb])
        path.append(cb)
    assert len(transfers) in (0, 2)
    return {"path": path, "boat": boat, "transfers": transfers, "crossings": crossings}


def pair(a, b):
    return min(a, b), max(a, b)


def route_id(key):
    return f"{key[0]}-{key[1]}"
