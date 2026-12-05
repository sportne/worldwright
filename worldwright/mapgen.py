"""Mapgen4-style relief and rainfall, implemented in Python for the regional atlas.

This follows the published design of Mapgen4 by Red Blob Games
(https://www.redblobgames.com/maps/mapgen4/, Apache-2.0), revision
c1d8cb018a11a8b9e17d59233c36c176429d37eb. The design covers the land-shape grid,
Poisson-disc mesh with mountain peaks, distance-to-peak mountains, simplex hills,
upwind humidity with orographic rain, priority-flood drainage with valley carving,
and ridge/valley folding of the rendered surface. The code here is an independent
implementation using NumPy and SciPy. It aims to match that behaviour, not reproduce
Mapgen4's output bit for bit. The seeded hash generator follows @redblobgames/prng
and hash-int, and the 2D simplex noise follows the simplex-noise package
(Jonas Wagner, MIT) so that a seed draws the same noise.
"""

import heapq
import math
import os
import tempfile
from functools import cache
from pathlib import Path
from zipfile import BadZipFile

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import Delaunay

MESH_SEED = 12345
SPACING = 2.25
MOUNTAIN_SPACING = 35
EXTENT = 1000.0
GRID = 128
ELEVATION = {
    "island": 0.5,
    "noisy_coastlines": 0.01,
    "hill_height": 0.02,
    "mountain_sharpness": 9.8,
    "mountain_folds": 0.05,
    "ocean_depth": 1.4,
}
MOUNTAIN_SLOPE = 16
RAIN = {"raininess": 0.9, "rain_shadow": 0.5, "evaporation": 0.5}
RIVER_FLOW = 0.2
MASK = 0xFFFFFFFF
RASTER = 512
# Bump when the mesh construction changes so stale caches are ignored.
MESH_CACHE = f"mesh-v1-{MESH_SEED}-{SPACING}-{MOUNTAIN_SPACING}-{RASTER}.npz"
CACHED = (
    "points",
    "triangles",
    "neighbors",
    "region_start",
    "region_neighbors",
    "boundary_t",
    "peaks",
    "peak_hops",
    "pixel_triangles",
)


def hash_int(x):
    a = x & MASK
    a = (a - (a << 6)) & MASK
    a ^= a >> 17
    a = (a - (a << 9)) & MASK
    a ^= (a << 4) & MASK
    a = (a - (a << 3)) & MASK
    a ^= (a << 10) & MASK
    a ^= a >> 15
    return a


def rand_float(seed):
    """Seeded uniform floats in [0, 1), drawn from successive integer hashes."""
    state = {"i": 0}

    def draw():
        state["i"] += 1
        return (hash_int(seed + state["i"]) % 0x10000000) / 0x10000000

    return draw


F2 = 0.5 * (math.sqrt(3.0) - 1.0)
G2 = (3.0 - math.sqrt(3.0)) / 6.0
GRAD2 = np.array(
    [[1, 1], [-1, 1], [1, -1], [-1, -1], [1, 0], [-1, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]
    + [[0, 1], [0, -1]],
    dtype=float,
)


def simplex2(random):
    """Return a vectorized 2D simplex noise function seeded by a float generator."""
    perm = np.arange(256, dtype=np.int64)
    for i in range(255):
        r = i + int(random() * (256 - i))
        perm[i], perm[r] = perm[r], perm[i]
    perm = np.concatenate([perm, perm])
    grad = GRAD2[perm % 12]

    def noise(x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        s = (x + y) * F2
        i = np.floor(x + s).astype(np.int64)
        j = np.floor(y + s).astype(np.int64)
        t = (i + j) * G2
        x0, y0 = x - (i - t), y - (j - t)
        i1 = (x0 > y0).astype(np.int64)
        j1 = 1 - i1
        corners = (
            (x0, y0, 0, 0),
            (x0 - i1 + G2, y0 - j1 + G2, i1, j1),
            (x0 - 1 + 2 * G2, y0 - 1 + 2 * G2, 1, 1),
        )
        ii, jj = i & 255, j & 255
        total = np.zeros_like(x)
        for dx, dy, di, dj in corners:
            weight = 0.5 - dx * dx - dy * dy
            g = grad[ii + di + perm[jj + dj]]
            contribution = weight**4 * (g[..., 0] * dx + g[..., 1] * dy)
            total += np.where(weight >= 0, contribution, 0.0)
        return 70.0 * total

    return noise


def land_shape(seed, island=ELEVATION["island"]):
    """The 128 x 128 constraint grid: fractal coastline plus folded mountain ranges."""
    noise = simplex2(rand_float(seed))
    y, x = np.indices((GRID, GRID), dtype=float)
    nx, ny = 2 * x / GRID - 1, 2 * y / GRID - 1
    amplitudes = [0.5**octave for octave in range(5)]
    fbm = sum(a * noise(nx * 2**o, ny * 2**o) for o, a in enumerate(amplitudes)) / sum(amplitudes)
    distance = np.maximum(abs(nx), abs(ny))
    e = np.clip(0.5 * (fbm + island * (0.75 - 2 * distance * distance)), -1.0, 1.0)
    m = 0.5 * noise(nx + 30, ny + 50) + 0.5 * noise(2 * nx + 33, 2 * ny + 55)
    ridge = np.minimum(1.0, e * 5.0) * (1 - abs(m) / 0.5)
    lifted = np.maximum(e, np.minimum(e * 3, ridge))
    return np.where((e > 0) & (ridge > 0), lifted, e).astype("f4")


def boundary_points(spacing):
    """Points just inside and just outside the square edge, following Mapgen4's layout."""
    curvature, epsilon = 1.0, 1e-4
    count = math.ceil((EXTENT - 2 * curvature) / spacing)
    inner, outer = [], []
    diagonal = spacing / math.sqrt(2)
    for q in range(count):
        t = q / count
        d = (EXTENT - 2 * curvature) * t
        bow = epsilon + curvature * 4 * (t - 0.5) ** 2
        inner += [
            (curvature + d, bow),
            (EXTENT - curvature - d, EXTENT - bow),
            (bow, EXTENT - curvature - d),
            (EXTENT - bow, curvature + d),
        ]
        d += spacing / 2
        outer += [
            (d, -diagonal),
            (EXTENT - d, EXTENT + diagonal),
            (-diagonal, EXTENT - d),
            (EXTENT + diagonal, d),
        ]
    outer += [(-diagonal, -diagonal), (EXTENT + diagonal, -diagonal)]
    outer += [(-diagonal, EXTENT + diagonal), (EXTENT + diagonal, EXTENT + diagonal)]
    return np.array(inner), np.array(outer)


def poisson_fill(fixed, radius, tries, random):
    """Poisson-disc sampling of the square around points that are already placed.

    Candidates sit on a circle just outside the radius, stepping around each active
    point, as in the fast-2d-poisson-disk-sampling package that Mapgen4 uses. This packs
    points more tightly than drawing them anywhere in the ring from r to 2r.
    """
    cell = radius / math.sqrt(2)
    size = math.ceil(EXTENT / cell)
    grid = np.full((size + 4, size + 4), -1, dtype=np.int64)
    step = 2 * math.pi / tries
    turn = math.pi / 3
    skip = math.ceil(turn / step)
    reach = radius * (1 + 1e-12)
    coords = np.zeros((len(fixed) + int(1.2 * (EXTENT / radius) ** 2), 2))
    points, state, active = [], [], []

    def place(x, y, angle):
        grid[int(y / cell) + 2, int(x / cell) + 2] = len(points)
        coords[len(points)] = (x, y)
        active.append(len(points))
        state.append([angle, 0])
        points.append((x, y))

    for x, y in fixed:
        place(x, y, 0.0)
    r2 = radius * radius
    while active:
        k = int(len(active) * random())
        current = active[k]
        px, py = points[current]
        angle, attempt = state[current]
        if attempt == 0:
            angle += (random() - 0.5) * turn * 4
        placed = False
        while attempt < tries:
            x, y = px + math.cos(angle) * reach, py + math.sin(angle) * reach
            if 0 <= x < EXTENT and 0 <= y < EXTENT:
                gx, gy = int(x / cell) + 2, int(y / cell) + 2
                near = grid[gy - 2 : gy + 3, gx - 2 : gx + 3]
                near = near[near >= 0]
                if not (near.size and (((coords[near] - (x, y)) ** 2).sum(axis=1) < r2).any()):
                    state[current] = [angle + turn + random() * step, attempt + skip]
                    place(x, y, angle)
                    placed = True
                    break
            angle += step
            attempt += 1
        if not placed:
            active[k] = active[-1]
            active.pop()
    return np.array(points)


class Mesh:
    """Delaunay regions and triangles with the neighbor arrays the algorithms need."""

    def __init__(self, points, exterior, mountains):
        self.points = points
        self.exterior = exterior
        tri = Delaunay(points)
        self.triangles = tri.simplices.astype(np.int64)
        self.neighbors = tri.neighbors.astype(np.int64)
        self.pixel_triangles = tri.find_simplex(pixel_centres(RASTER)).astype(np.int64)
        self._derived()
        n = len(points)
        corners = self.triangles.ravel()
        owners = np.repeat(np.arange(len(self.triangles)), 3)
        edges = np.concatenate([self.triangles[:, [0, 1]], self.triangles[:, [1, 2]]])
        edges = np.concatenate([edges, self.triangles[:, [2, 0]]])
        edges = np.unique(np.sort(edges, axis=1), axis=0)
        both = np.concatenate([edges, edges[:, ::-1]])
        order = np.lexsort((both[:, 1], both[:, 0]))
        both = both[order]
        self.region_start = np.searchsorted(both[:, 0], np.arange(n + 1))
        self.region_neighbors = both[:, 1]
        self.boundary_t = (self.triangles < exterior).any(axis=1)
        first = np.full(n, -1, dtype=np.int64)
        first[corners[::-1]] = owners[::-1]
        self.peaks = first[exterior + mountains[0] : exterior + mountains[1]]
        # Breadth-first hops from the nearest peak triangle, as in Mapgen4's mountain field.
        a, b = owners, self.neighbors.ravel()
        keep = b >= 0
        graph = coo_matrix(
            (np.ones(keep.sum()), (a[keep], b[keep])), shape=(len(self.triangles),) * 2
        )
        self.peak_hops = dijkstra(graph.tocsr(), indices=self.peaks, unweighted=True, min_only=True)

    def _derived(self):
        self.centroids = self.points[self.triangles].mean(axis=1)
        corners = self.triangles.ravel()
        owners = np.repeat(np.arange(len(self.triangles)), 3)
        self.region_triangles = coo_matrix(
            (np.ones(corners.size), (corners, owners)),
            shape=(len(self.points), len(self.triangles)),
        ).tocsr()

    def locate(self, size):
        if size == RASTER:
            return self.pixel_triangles
        return Delaunay(self.points).find_simplex(pixel_centres(size)).astype(np.int64)

    def save(self, path):
        arrays = {name: getattr(self, name) for name in CACHED}
        fd, temp = tempfile.mkstemp(dir=path.parent, suffix=".npz")
        os.close(fd)
        try:
            np.savez(temp, exterior=self.exterior, **arrays)
            os.replace(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)

    @classmethod
    def load(cls, path):
        m = cls.__new__(cls)
        with path.open("rb") as stream, np.load(stream, allow_pickle=False) as saved:
            for name in CACHED:
                setattr(m, name, saved[name])
            m.exterior = int(saved["exterior"])
        m._derived()
        return m


def pixel_centres(size):
    y, x = np.indices((size, size))
    return np.stack(((x + 0.5) * EXTENT / size, (y + 0.5) * EXTENT / size), axis=-1).reshape(-1, 2)


def cache_dir():
    root = os.environ.get("WORLDWRIGHT_CACHE")
    return Path(root) if root else Path.home() / ".cache" / "worldwright"


@cache
def mesh():
    """The shared mesh used by every seed, built once and then read from the local cache."""
    path = cache_dir() / MESH_CACHE
    if path.is_file():
        try:
            return Mesh.load(path)
        except (OSError, KeyError, ValueError, BadZipFile, EOFError):
            pass
    m = build_mesh()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        m.save(path)
    except OSError:
        pass
    return m


def build_mesh():
    """Boundary, mountain peak and fill points on the fixed mesh seed."""
    random = rand_float(MESH_SEED)
    inner, outer = boundary_points(SPACING * math.sqrt(2))
    mountains = poisson_fill(inner, MOUNTAIN_SPACING, 30, random)
    fill = poisson_fill(mountains, SPACING, 6, rand_float(MESH_SEED))
    points = np.concatenate([outer, fill])
    peak_range = (len(inner), len(mountains))
    return Mesh(points, len(outer), peak_range)


def sample_constraints(centroids, constraints):
    """Bilinearly sample the land-shape grid, extending its boundary outside the map."""
    rows, cols = constraints.shape
    x = np.clip(centroids[:, 0] / EXTENT * (cols - 1), 0, cols - 1)
    y = np.clip(centroids[:, 1] / EXTENT * (rows - 1), 0, rows - 1)
    xi, yi = x.astype(int), y.astype(int)
    xj, yj = np.minimum(xi + 1, cols - 1), np.minimum(yi + 1, rows - 1)
    xf, yf = x - xi, y - yi
    top = constraints[yi, xi] * (1 - xf) + constraints[yi, xj] * xf
    bottom = constraints[yj, xi] * (1 - xf) + constraints[yj, xj] * xf
    return top * (1 - yf) + bottom * yf


def triangle_elevation(m, seed, constraints):
    noise = simplex2(rand_float(seed))
    nx, ny = (m.centroids[:, 0] - 500) / 500, (m.centroids[:, 1] - 500) / 500
    n0 = noise(nx, ny)
    n1 = noise(2 * nx + 5, 2 * ny + 5)
    n2 = noise(4 * nx + 7, 4 * ny + 7)
    n4 = noise(16 * nx + 15, 16 * ny + 15)
    n5 = noise(32 * nx + 31, 32 * ny + 31)
    n6 = noise(64 * nx + 67, 64 * ny + 67)
    e = sample_constraints(m.centroids, constraints)
    p = ELEVATION
    e = e + p["noisy_coastlines"] * (1 - e**4) * (n4 + n5 / 2 + n6 / 4)

    # Hills meander gently. Mountains fall away steeply with distance from the nearest peak.
    # Mapgen4 seeds its search with -1 at the peaks, so distances run one unit short and the
    # peak triangles themselves are reached again from their neighbors.
    hops = m.peak_hops
    distance = np.where(hops == 0, 2 * SPACING - 1, hops * SPACING - 1)
    noisiness = 1.0 - 0.5 * (1 + n0)
    hills = np.maximum(0.01, (1 + noisiness * n4 + (1 - noisiness) * n2) * p["hill_height"])
    peaks = np.maximum(0.01, 1 - MOUNTAIN_SLOPE / 2 ** p["mountain_sharpness"] * distance)
    land = (1 - e * e) * hills + e * e * peaks
    sea = e * (p["ocean_depth"] + n1)
    return np.clip(np.where(e > 0, land, sea), -1.0, 1.0).astype("f4")


def region_elevation(m, elevation_t):
    counts = np.diff(m.region_triangles.indptr)
    mean = (m.region_triangles @ elevation_t.astype(float)) / np.maximum(counts, 1)
    wet = (m.region_triangles @ (elevation_t < 0).astype(float)) > 0
    return np.where(wet & (mean >= 0), -0.001, mean).astype("f4")


def rainfall(m, elevation_r, wind_angle_deg):
    """Carry humidity downwind, raining where air is forced over higher ground."""
    angle = math.radians(wind_angle_deg)
    upwind = (m.points[:, 0] * math.cos(angle) + m.points[:, 1] * math.sin(angle)).astype("f4")
    order = np.argsort(upwind, kind="stable")
    humidity = np.zeros(len(m.points))
    rain = np.zeros(len(m.points), dtype="f4")
    start, neighbors = m.region_start, m.region_neighbors.tolist()
    starts = start.tolist()
    up = upwind.tolist()
    elevation = elevation_r.astype(float).tolist()
    exterior = m.exterior
    raininess, shadow, evaporation = RAIN["raininess"], RAIN["rain_shadow"], RAIN["evaporation"]
    wet = humidity.tolist()
    for r in order.tolist():
        here = up[r]
        upstream = [wet[n] for n in neighbors[starts[r] : starts[r + 1]] if up[n] < here]
        h = sum(upstream) / len(upstream) if upstream else 0.0
        fall = raininess * h if upstream else 0.0
        if r < exterior:
            h = 1.0
        e = elevation[r]
        if e < 0:
            h += evaporation * -e
        if h > 1.0 - e:
            lifted = shadow * (h - (1.0 - e))
            fall += raininess * lifted
            h -= lifted
        rain[r] = fall
        wet[r] = h
    return rain


def drainage(m, elevation_t, rain):
    """Route flow from the deep sea up into the land, carving trunks to their tributaries."""
    elevation = elevation_t.astype(float).copy()
    count = len(elevation)
    receiver = np.full(count, -2, dtype=np.int64)
    neighbors = m.neighbors.tolist()
    order = []
    queue = []
    deep = np.flatnonzero(elevation < -0.1)
    lowest = m.neighbors.copy()
    lowest_e = np.where(lowest >= 0, elevation[np.maximum(lowest, 0)], np.inf)
    best = lowest_e.argmin(axis=1)
    for t in deep.tolist():
        b = int(best[t])
        receiver[t] = lowest[t, b] if lowest_e[t, b] < elevation[t] else -1
        order.append(t)
        queue.append((elevation[t], t))
    heapq.heapify(queue)
    values = elevation.tolist()
    while queue:
        _, t = heapq.heappop(queue)
        for n in neighbors[t]:
            if n >= 0 and receiver[n] == -2:
                receiver[n] = t
                order.append(n)
                heapq.heappush(queue, (values[n], n))
    moisture = rain[m.triangles].astype(float).sum(axis=1) / 3
    flow = np.where(elevation >= 0, RIVER_FLOW * moisture * moisture, 0.0).tolist()
    channel = np.zeros(count, dtype=bool)
    for t in reversed(order):
        trunk = int(receiver[t])
        if trunk < 0:
            continue
        flow[trunk] += flow[t]
        channel[t] = flow[t] > 0
        if values[trunk] > values[t] >= 0.0:
            values[trunk] = values[t]
    return np.array(values, dtype="f4"), receiver, channel


def height_raster(m, elevation_r, elevation_t, receiver, channel, size=512):
    """Sample the folded ridge-and-valley surface at the centre of each 1 km cell."""
    folds = ELEVATION["mountain_folds"]
    folded = (1.0 - folds * np.sqrt(np.maximum(0, elevation_t.astype(float)))) * elevation_t
    pixel = pixel_centres(size)
    t = m.locate(size)
    if (t < 0).any():
        raise ValueError("Mesh does not cover the raster")
    a, b, c = (m.points[m.triangles[t, k]] for k in range(3))
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    w0 = (
        (b[:, 1] - c[:, 1]) * (pixel[:, 0] - c[:, 0])
        + (c[:, 0] - b[:, 0]) * (pixel[:, 1] - c[:, 1])
    ) / det
    w1 = (
        (c[:, 1] - a[:, 1]) * (pixel[:, 0] - c[:, 0])
        + (a[:, 0] - c[:, 0]) * (pixel[:, 1] - c[:, 1])
    ) / det
    bary = np.column_stack([w0, w1, 1 - w0 - w1])
    opposite = bary.argmin(axis=1)
    rows = np.arange(len(t))
    corner = m.triangles[t]
    u = corner[rows, (opposite + 1) % 3]
    v = corner[rows, (opposite + 2) % 3]
    across = m.neighbors[t, opposite]
    flows = (
        np.where(across >= 0, receiver[np.maximum(across, 0)] == t, False)
        & channel[np.maximum(across, 0)]
    )
    flows |= (receiver[t] == across) & channel[t]
    valley = (elevation_r[u] < 0) | (elevation_r[v] < 0) | flows
    valley &= across >= 0
    valley &= ~m.boundary_t[t] & ~m.boundary_t[np.maximum(across, 0)]
    g1 = m.centroids[t]
    g2 = m.centroids[np.maximum(across, 0)]
    pu, pv = m.points[u], m.points[v]

    def side(a, b, p):
        return (b[:, 0] - a[:, 0]) * (p[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (p[:, 0] - a[:, 0])

    near_u = np.sign(side(g1, g2, pixel)) == np.sign(side(g1, g2, pu))
    first = np.where(valley[:, None], np.where(near_u[:, None], pu, pv), pu)
    second = np.where(valley[:, None], g2, pv)
    first_value = np.where(valley, np.where(near_u, elevation_r[u], elevation_r[v]), elevation_r[u])
    second_value = np.where(valley, folded[np.maximum(across, 0)], elevation_r[v])
    third_value = folded[t]
    heights = interpolate(pixel, first, second, g1, first_value, second_value, third_value)
    return heights.reshape(size, size).astype("<f4")


def interpolate(p, a, b, c, va, vb, vc):
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    det = np.where(abs(det) < 1e-12, 1e-12, det)
    wa = (
        (b[:, 1] - c[:, 1]) * (p[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (p[:, 1] - c[:, 1])
    ) / det
    wb = (
        (c[:, 1] - a[:, 1]) * (p[:, 0] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (p[:, 1] - c[:, 1])
    ) / det
    return wa * va + wb * vb + (1 - wa - wb) * vc


def relief(seed, wind_angle_deg, size=512):
    """Return the regional height raster, mesh rainfall, site positions in km, and settings."""
    m = mesh()
    constraints = land_shape(seed)
    elevation_t = triangle_elevation(m, seed, constraints)
    elevation_r = region_elevation(m, elevation_t)
    rain = rainfall(m, elevation_r, wind_angle_deg)
    carved, receiver, channel = drainage(m, elevation_t, rain)
    height = height_raster(m, elevation_r, carved, receiver, channel, size)
    settings = {
        "algorithm": "Mapgen4-style relief and rainfall in Python (worldwright.mapgen)",
        "mapgen4_reference_revision": "c1d8cb018a11a8b9e17d59233c36c176429d37eb",
        "elevation": {"seed": seed, **ELEVATION, "mountain_slope": MOUNTAIN_SLOPE},
        "rain": {"wind_angle_deg": wind_angle_deg, **RAIN},
        "river_flow": RIVER_FLOW,
        "mesh": {
            "seed": MESH_SEED,
            "spacing": SPACING,
            "mountain_spacing": MOUNTAIN_SPACING,
            "regions": len(m.points),
            "triangles": len(m.triangles),
            "mountain_peaks": len(m.peaks),
        },
    }
    # Callers accumulate rainfall over whole catchments, so hand it over in double precision.
    return height, rain.astype(float), m.points * (size / EXTENT), settings
