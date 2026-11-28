"""Regional walking and boat journeys with explicit landings and channel crossings."""

from itertools import pairwise
from math import fsum

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import bmat, coo_matrix

STEPS = ((0, 1), (1, 0), (1, 1), (1, -1))
TRAIL_COST_FACTOR = 0.80
ROAD_COST_FACTOR = 0.60
ROAD_DISTINCT_JOURNEYS = 3


def land_graph(f):
    height, width = f["z"].shape
    Y, X = np.indices((height, width))
    z = f["z"]
    q = f["q"]
    free = (~f["water"]) & (q == 0)
    ids = np.arange(z.size).reshape(z.shape)
    friction = np.select(
        [np.isin(f["biome_id"], [4, 8]), np.isin(f["biome_id"], [2, 3, 6, 7, 9, 10])],
        [1.30, 1.10],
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


def itinerary(start, end, parents, cross, cell_count):
    nodes = [end]
    while nodes[-1] != start:
        pred = int(parents[nodes[-1]])
        assert pred >= 0
        nodes.append(pred)
    nodes.reverse()
    path = [start]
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


def dry_route_edges(route):
    wet = set(route["boat"]) | set(route["crossings"])
    return [
        (min(a, b), max(a, b)) for a, b in pairwise(route["path"]) if a not in wet and b not in wet
    ]


class TrailNetwork:
    """Price fixed journeys and improve their dry edges after each phase closes."""

    def __init__(self, graph):
        self.graph = graph.copy()
        self.graph.sort_indices()
        self.cell_count = graph.shape[0] // 3
        self.segments = {}
        self.routes = []
        self._route_edges = []
        self._edge_prices = {}

    def _dry_cost(self, edges):
        return fsum(self._edge_prices[edge][1] for edge in edges)

    def price_existing(self, phase):
        for route, (edges, opening_dry_cost) in zip(self.routes, self._route_edges, strict=True):
            cost = route["cost"] + (self._dry_cost(edges) - opening_dry_cost)
            route["service_costs"].append({"phase": phase, "cost": cost})

    def _set_factor(self, edge, factor):
        u, v = edge
        base, _ = self._edge_prices[edge]
        price = base * factor
        # Both dry layers refer to the same physical ground, before and after a boat leg.
        for offset in (0, 2 * self.cell_count):
            for a, b in ((u + offset, v + offset), (v + offset, u + offset)):
                start, stop = self.graph.indptr[a : a + 2]
                i = start + np.searchsorted(self.graph.indices[start:stop], b)
                assert i < stop and self.graph.indices[i] == b
                self.graph.data[i] = price
        self._edge_prices[edge] = (base, price)

    def finish_phase(self, phase, latest):
        for route in latest:
            route_id = len(self.routes) + 1
            route.update(id=route_id, service_costs=[{"phase": phase, "cost": route["cost"]}])
            edges = dry_route_edges(route)
            for edge in sorted(set(edges)):
                if edge not in self.segments:
                    price = float(self.graph[edge])
                    self._edge_prices[edge] = (price, price)
                    self.segments[edge] = {"trail_phase": phase, "road_phase": None, "journeys": []}
                self.segments[edge]["journeys"].append(route_id)
            self._route_edges.append((edges, self._dry_cost(edges)))
            self.routes.append(route)

        for edge, segment in self.segments.items():
            if segment["trail_phase"] == phase:
                self._set_factor(edge, TRAIL_COST_FACTOR)
            elif (
                segment["road_phase"] is None and len(segment["journeys"]) >= ROAD_DISTINCT_JOURNEYS
            ):
                segment["road_phase"] = phase
                self._set_factor(edge, ROAD_COST_FACTOR)

    def resolved_segments(self):
        return [{"cells": list(edge), **segment} for edge, segment in sorted(self.segments.items())]
