"""The reviewed annual regional climate preset and its land-cover catalogue."""

import hashlib

import numpy as np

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
)
FAMILIES = (("Open country", "#d3c37a"), ("Forest", "#6b976a"), ("Alpine", "#a79db3"))
WATER = 255


def climate_settings(seed):
    digest = hashlib.sha256(f"worldwright/climate/v1/{seed}".encode()).digest()
    rng = np.random.Generator(np.random.PCG64(int.from_bytes(digest[:16], "little")))
    return {
        "preset": "temperate-annual-v1",
        "central_sea_level_c": float(rng.uniform(10, 18)),
        "wind_angle_deg": float(rng.uniform(0, 360)),
        "latitude_multiplier": 5,
        "moisture_supply_factor": 1,
        "water_code": WATER,
        "biomes": [
            {"label": name, "color": color, "family": family} for name, color, family in BIOMES
        ],
        "families": [{"label": name, "color": color} for name, color in FAMILIES],
    }


def regional_climate(settings, elevation, precipitation, water):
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
