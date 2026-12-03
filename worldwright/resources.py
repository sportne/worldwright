"""Regional resource and travel inputs derived from the resolved geography."""

import numpy as np
from scipy import ndimage as ndi

from .climate import ACTS_AS

CARD = ndi.generate_binary_structure(2, 1)
# Grazing gives this much food a cell where moisture reaches PASTURE_MOISTURE, and less in
# proportion on dry pasture down to DRY_PASTURE_MOISTURE. Land below RANGE_C that is neither
# pasture nor cropland is range for herding and hunting at RANGE_FOOD a cell.
PASTURE_FOOD, PASTURE_MOISTURE, DRY_PASTURE_MOISTURE = 0.32, 0.5, 0.15
RANGE_FOOD, RANGE_C = 0.02, 2
# Tropical rainforest is farmed by swidden, cleared like other woodland, with a long fallow
# that leaves each field this share of a permanent field's yield.
RAINFOREST, SWIDDEN_YIELD = 17, 0.5


def settlement_fields(f, graph):
    height, width = f["water"].shape
    Y, X = np.indices((height, width))
    z = f["elevation_m"].astype(float)
    q = np.zeros(z.size)
    vy = np.zeros(z.size)
    vx = np.zeros(z.size)
    edges = np.zeros(z.size, int)
    for reach in graph["reaches"]:
        p = np.array(reach["cells"])
        np.maximum.at(q, p, reach["flow_m3s"])
        for a, b in zip(p[:-1], p[1:], strict=True):
            dy = b // width - a // width
            dx = b % width - a % width
            for c in (a, b):
                vy[c] += dy
                vx[c] += dx
                edges[c] += 1
    q = q.reshape(z.shape)
    dry = ~f["water"]
    sizes = np.zeros(z.size)
    for lake_info in graph["lakes"]:
        sizes[lake_info["cell"]] = lake_info["area_km2"]
    # Maximum absolute grade to a dry cardinal neighbour. Exclude underwater relief.
    grade = np.zeros(z.shape)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        yy = (Y + dy).clip(0, height - 1)
        xx = (X + dx).clip(0, width - 1)
        grade = np.maximum(grade, np.where(dry[yy, xx], abs(z - z[yy, xx]) / 1000, 0))
    return {
        **f,
        "z": z,
        "q": q,
        "vy": vy.reshape(z.shape),
        "vx": vx.reshape(z.shape),
        "edges": edges.reshape(z.shape),
        "sizes": sizes,
        "grade": grade,
    }


def step(mask, allowed, n):
    if not mask.any():
        return np.zeros_like(mask)
    return ndi.binary_dilation(mask, structure=CARD, iterations=n, mask=allowed)


def food_resources(f, hydro):
    water = f["water"]
    sea = f["ocean"]
    lake = f["lake_id"] >= 0
    channel = (f["q"] > 0) & ~water
    ground = ~(water | channel)
    source = lake | channel
    fresh = np.full(water.shape, 3, np.uint8)
    for n in (2, 1):
        fresh[step(source, ~sea, n)] = n
    fresh[source] = 0
    fresh[sea] = 255
    bio = ACTS_AS[f["biome_id"]]
    slope = f["grade"]
    t = f["temperature_c"]
    m = f["moisture_ratio"]
    # Marsh grazes and swamp gives timber; neither is ever cropland.
    timber = ground & np.isin(bio, [2, 3, 6, 7, 9, 10, 12])
    crop = ground & np.isin(bio, [1, 2, 9]) & (slope <= 0.08) & (t >= 7) & (m >= 0.85)
    graze = ground & np.isin(bio, [0, 1, 4, 5]) & (slope <= 0.18) & (t >= 2) & (m >= 0.50)
    graze |= ground & (bio == 11)
    # Open land within 1 km of a river or lake is farmed from it however dry, like a floodplain.
    river_farm = ground & np.isin(bio, [0, 1, 5]) & (slope <= 0.08) & (t >= 7) & (fresh <= 1)
    crop |= river_farm
    # Flat rainforest is farmed by swidden, at SWIDDEN_YIELD of a field's yield.
    swidden = ground & (f["biome_id"] == RAINFOREST) & (slope <= 0.08) & (t >= 7)
    crop |= swidden
    # Herds graze drier pasture, which feeds them in proportion to its moisture.
    dry_pasture = (
        ground
        & np.isin(bio, [0, 1, 4, 5])
        & (slope <= 0.18)
        & (t >= 2)
        & (m >= DRY_PASTURE_MOISTURE)
        & ~graze
    )
    graze_value = np.where(graze, PASTURE_FOOD, 0.0)
    graze_value[dry_pasture] = PASTURE_FOOD * m[dry_pasture] / PASTURE_MOISTURE
    graze |= dry_pasture
    # Cold open land and forest is range for herding and hunting.
    northern = ground & np.isin(bio, [0, 3, 4, 5]) & (t < RANGE_C) & ~graze
    # Fish indicator bits remain independent of landing selection.
    mouths = np.zeros_like(sea)
    for node in hydro["nodes"]:
        if node["terminal"] == "ocean":
            mouths.flat[node["cell"]] = True
    mouths = sea & ndi.binary_dilation(mouths, CARD)
    marine_shallow = sea & (f["z"] >= -30)
    marine_mouth = step(mouths, sea, 4)
    stages = np.zeros(sea.size)
    for rec in hydro["lakes"]:
        stages[rec["cell"]] = rec["level_m"]
    depth = stages[f["lake_id"]] - f["z"]
    lake_shallow = lake & (depth <= 5)
    lake_extent = lake & (f["sizes"][f["lake_id"]] >= 8)
    fish = np.zeros(sea.shape, np.uint8)
    for b in (
        marine_shallow,
        marine_mouth,
        lake_shallow,
        lake_extent,
        channel,
        channel & (f["q"] >= 4),
    ):
        fish += b
    fish = np.where(sea, 0.5 + 0.25 * fish, fish == 2)
    # Wetland is fishing and fowling ground, worth a good shallow lake cell.
    fish = np.where(np.isin(bio, [11, 12]), np.maximum(fish, 1.0), fish)
    return {
        "fresh": fresh,
        "crop": crop,
        "swidden": swidden,
        "graze": graze,
        "graze_value": graze_value,
        "range": northern,
        "timber": timber,
        "fish": fish,
    }


def mineral_deposits(seed, f, res):
    """Sample hypothetical regional occurrences before placing any people."""
    z = f["z"]
    dry = ~f["water"] & (f["q"] == 0)
    # A broad seeded host-rock field allows copper occurrences to cluster.
    rng = np.random.default_rng(np.random.SeedSequence([seed, 894]))
    host = ndi.gaussian_filter(rng.standard_normal(z.shape), sigma=12)
    copper = (host > 0) & (z > 80) & (f["grade"] >= 0.01)
    bog_iron = (
        (z < 300) & (f["moisture_ratio"] >= 1.2) & (f["grade"] <= 0.045) & (res["fresh"] <= 2)
    )
    deposits = []
    # A second set drawn from the same ground stays hidden until prospectors find it.
    hidden_draw = np.random.default_rng(np.random.SeedSequence([seed, 895]))
    for hidden, draw in ((False, rng), (True, hidden_draw)):
        for name, habitat in [("copper", copper), ("bog iron", bog_iron)]:
            eligible = dry & habitat
            eligible[:4] = eligible[-4:] = False
            eligible[:, :4] = eligible[:, -4:] = False
            for y in range(0, z.shape[0], 32):
                for x in range(0, z.shape[1], 32):
                    cells = np.argwhere(eligible[y : y + 32, x : x + 32])
                    if len(cells) and draw.random() < 0.7:
                        dy, dx = cells[draw.integers(len(cells))]
                        cell = int((y + dy) * z.shape[1] + x + dx)
                        deposits.append({"mineral": name, "cell": cell, "hidden": hidden})
    return deposits
