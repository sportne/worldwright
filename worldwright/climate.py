"""Regional climates and their land-cover catalogue.

A seed picks one of four climates with equal chance. Temperate is the reviewed preset.
Arid and tropical worlds warm southward from a temperate northern edge, and cold worlds
cool northward from a temperate southern edge, steeply near the north.
"""

import hashlib

import numpy as np
from scipy import ndimage as ndi

# Codes index this table in saved worlds. Water uses code 255.
BIOMES = (
    ("Dry steppe", "#c9985d", 0),
    ("Grassland", "#d3c37a", 0),
    ("Mixed forest", "#6b976a", 1),
    ("Cool upland forest", "#3e726c", 1),
    ("Alpine heath", "#a79db3", 2),
    ("Sparse steppe", "#c07749", 0),
    ("Humid mixed forest", "#296e46", 1),
    ("Humid upland forest", "#2c5063", 1),
    ("Sparse alpine", "#dcd3dc", 2),
    ("Warm forest", "#afc24f", 1),
    ("Humid warm forest", "#749529", 1),
    ("Marsh", "#7a9660", 3),
    ("Swamp", "#345c48", 3),
    ("Hot desert", "#e6c27f", 4),
    ("Cold desert", "#c9b89c", 4),
    ("Savanna", "#c8b04f", 0),
    ("Tropical seasonal forest", "#6d9a34", 1),
    ("Tropical rainforest", "#1d5b2b", 1),
    ("Taiga", "#3d6657", 1),
    ("Tundra", "#a9b5a3", 5),
    ("Polar desert", "#f1f2f4", 5),
)
FAMILIES = (
    ("Open country", "#d3c37a"),
    ("Forest", "#6b976a"),
    ("Alpine", "#a79db3"),
    ("Wetland", "#4f7a5e"),
    ("Desert", "#e6c27f"),
    ("Tundra", "#a9b5a3"),
)
WATER = 255
MARSH, SWAMP = 11, 12
FOREST = (2, 3, 6, 7, 9, 10)
# Resources, travel and wetland read each newer biome as the reviewed one it acts as:
# deserts as sparse steppe, savanna as grassland, tropical seasonal forest and rainforest
# as warm and humid warm forest, taiga as cool upland forest, tundra as alpine heath and
# polar desert as sparse alpine.
ACTS_AS = np.arange(256, dtype=np.uint8)
ACTS_AS[13:21] = (5, 5, 1, 9, 10, 3, 4, 8)
CLIMATES = ("temperate", "arid", "tropical", "cold")
# Moisture demand per degree beyond the preset's 3-18 °C, after Holdridge.
HOLDRIDGE_MM = 58.93
# Cold sea-level temperature by share of the region's height from the south edge.
COLD_PROFILE = ((0.0, 0.6, 0.85, 1.0), (12.0, 4.0, -8.0, -20.0))
# Wetland on flat, moist ground: floodplains within FLOOD_M of a lake or river level
# within FLOOD_CELLS, filled depressions at least FEN_M deep, and coastal levels at most
# LEVEL_M high. Patches smaller than MIN_PATCH cells stay dry.
WET_MOISTURE = 1.2
FLOOD_CELLS, FLOOD_M, FLOOD_GRADE = 5, 5.0, 0.02
FEN_M = 1.0
LEVEL_M, LEVEL_GRADE = 15.0, 0.01
MIN_PATCH = 4


def climate_settings(seed, kind=None):
    digest = hashlib.sha256(f"worldwright/climate/v1/{seed}".encode()).digest()
    rng = np.random.Generator(np.random.PCG64(int.from_bytes(digest[:16], "little")))
    if kind is None:
        draw = hashlib.sha256(f"worldwright/climate-kind/v1/{seed}".encode()).digest()
        kind = CLIMATES[int.from_bytes(draw[:8], "little") % len(CLIMATES)]
    settings = {
        "preset": "temperate-annual-v1",
        "kind": kind,
        "central_sea_level_c": float(rng.uniform(10, 18)),
        "wind_angle_deg": float(rng.uniform(0, 360)),
        "latitude_multiplier": 5,
        "moisture_supply_factor": 1,
        "rain_gradient": None,
        "water_code": WATER,
        "biomes": [
            {"label": name, "color": color, "family": family} for name, color, family in BIOMES
        ],
        "families": [{"label": name, "color": color} for name, color in FAMILIES],
    }
    if kind == "arid":
        settings.update(
            preset="arid-window-v1",
            central_sea_level_c=22.0,
            rain_gradient={"temperate_edge": "north", "far_edge_factor": 0.2},
        )
    elif kind == "tropical":
        settings.update(
            preset="tropical-window-v1",
            central_sea_level_c=22.0,
            rain_gradient={"temperate_edge": "north", "far_edge_factor": 2.5},
        )
    elif kind == "cold":
        settings.update(
            preset="cold-steep-v1",
            central_sea_level_c=None,
            latitude_multiplier=None,
            sea_level_profile_c=[list(v) for v in COLD_PROFILE],
            rain_gradient={"temperate_edge": "south", "far_edge_factor": 0.5},
        )
    return settings


def rain_factor(settings, rows):
    """Rain multiplier by row, 1 at the temperate edge and changing evenly to the far edge."""
    gradient = settings.get("rain_gradient")
    if gradient is None:
        return np.ones(rows)
    k = np.arange(rows) / (rows - 1)  # 0 at the north edge
    far = gradient["far_edge_factor"]
    return 1 + (far - 1) * (k if gradient["temperate_edge"] == "north" else 1 - k)


def regional_climate(settings, elevation, precipitation, water):
    if settings.get("kind", "temperate") != "temperate":
        return wide_climate(settings, elevation, precipitation, water)
    land_height = np.maximum(elevation.astype(float), 0)
    north_km = elevation.shape[0] / 2 - np.arange(elevation.shape[0]) - 0.5
    temperature = (
        settings["central_sea_level_c"]
        - 0.006 * land_height
        - (settings["latitude_multiplier"] * 0.73 * north_km / 111.2)[:, None]
    )
    moisture = (
        settings["moisture_supply_factor"]
        * precipitation
        / np.clip(650 - 0.18 * land_height, 180, 850)
    )
    biome = np.select(
        [
            water,
            temperature < 0,
            temperature < 4,
            moisture < 0.60,
            moisture < 0.80,
            moisture < 1.35,
            (temperature < 8) & (moisture >= 2),
            temperature < 8,
            (temperature >= 18) & (moisture >= 2),
            temperature >= 18,
            moisture >= 2,
        ],
        [WATER, 8, 4, 5, 0, 1, 7, 3, 10, 9, 6],
        default=2,
    ).astype(np.uint8)
    return temperature, moisture, biome


def wide_climate(settings, elevation, precipitation, water):
    """Arid, tropical and cold climates. Moisture demand is the preset's at 3-18 °C and
    changes by HOLDRIDGE_MM per degree beyond, so temperate land is classed as the preset
    classes it."""
    land_height = np.maximum(elevation.astype(float), 0)
    if settings["kind"] == "cold":
        rows = elevation.shape[0]
        k = 1 - np.arange(rows) / (rows - 1)  # 0 at the south edge
        t = np.interp(k, *settings["sea_level_profile_c"])[:, None] - 0.006 * land_height
    else:
        north_km = elevation.shape[0] / 2 - np.arange(elevation.shape[0]) - 0.5
        t = (
            settings["central_sea_level_c"]
            - 0.006 * land_height
            - (settings["latitude_multiplier"] * 0.73 * north_km / 111.2)[:, None]
        )
    preset = np.clip(650 - 0.18 * land_height, 180, 850)
    demand = (
        preset + HOLDRIDGE_MM * (np.clip(t, 18, 30) - 18) - HOLDRIDGE_MM * (3 - np.clip(t, None, 3))
    )
    m = precipitation / np.maximum(demand, 180)
    high = land_height >= 1000
    biome = np.select(
        [
            water,
            high & (t < 0),
            high & (t < 4),
            t < -15,
            t < -8,
            (m < 0.25) & (t >= 18),
            m < 0.25,
            (t < 3) & (m < 0.6),
            (t < 3) & (m < 0.8),
            t < 3,
            (t >= 20) & (m < 1),
            (t >= 20) & (m < 2),
            t >= 20,
            m < 0.60,
            m < 0.80,
            m < 1.35,
            (t < 8) & (m >= 2),
            t < 8,
            (t >= 18) & (m >= 2),
            t >= 18,
            m >= 2,
        ],
        [WATER, 8, 4, 20, 19, 13, 14, 5, 0, 18, 15, 16, 17, 5, 0, 1, 7, 3, 10, 9, 6],
        default=2,
    ).astype(np.uint8)
    return t, m, biome


def wetlands(fields, hydro, filled):
    """Marsh and swamp from region-scale landforms; returns the biome codes with wetland."""
    z = fields["z"]
    channel = fields["q"] > 0
    lake = fields["lake_id"] >= 0
    ok = (
        ~fields["water"]
        & ~channel
        & (fields["temperature_c"] >= 0)
        & (fields["moisture_ratio"] >= WET_MOISTURE)
    )
    stages = np.zeros(z.size)
    for item in hydro["lakes"]:
        stages[item["cell"]] = item["level_m"]
    level = np.where(lake, stages[fields["lake_id"]], np.where(channel, z, np.inf))
    level = np.where(fields["ocean"], np.inf, level)
    # A lower stream and a higher lake can share a window. Compare each stage
    # with the land itself, keeping the original five-cell square neighborhood.
    padded = np.pad(level, FLOOD_CELLS, constant_values=np.inf)
    rows, cols = z.shape
    floodplain = np.zeros(z.shape, dtype=bool)
    for row in range(2 * FLOOD_CELLS + 1):
        for col in range(2 * FLOOD_CELLS + 1):
            stage = padded[row : row + rows, col : col + cols]
            floodplain |= np.abs(z - stage) <= FLOOD_M
    floodplain &= fields["grade"] <= FLOOD_GRADE
    fen = filled - z >= FEN_M
    levels = (z <= LEVEL_M) & (fields["grade"] <= LEVEL_GRADE)
    wet = ok & (floodplain | fen | levels)
    labels, _ = ndi.label(wet)
    wet &= np.bincount(labels.ravel())[labels] >= MIN_PATCH
    biome = fields["biome_id"]
    forest = np.isin(ACTS_AS[biome], FOREST)
    return np.where(wet & forest, SWAMP, np.where(wet, MARSH, biome)).astype(np.uint8)
