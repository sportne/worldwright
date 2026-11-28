"""Generate and save a resolved region with the reviewed Mapgen4 preset."""

import hashlib
import json
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import scipy

from .climate import climate_settings, regional_climate
from .history import regional_history, save_history
from .hydrology import drainage
from .ordinary import natural_water, ocean_mask, rainfall_grid, runoff_from_rain
from .rivers import ordinary_network

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "runs" / "atlas-tools"
REVISION = "c1d8cb018a11a8b9e17d59233c36c176429d37eb"
POINTS_HASH = "825e9c8611f24d023ef4da629ffa79c786f96f6a438ea4f0963d420431d13874"
WIDTH = 512
CHANNEL_AREA = 128


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def generate(seed, dest):
    node = shutil.which("node")
    bundle = TOOLS / "headless.mjs"
    points = TOOLS / "points.data"
    if not (node and bundle.is_file() and points.is_file()):
        raise ValueError("Install the offline terrain tools first. See docs/regional-atlas.md.")
    if sha256(points) != POINTS_HASH:
        raise ValueError("Unexpected Mapgen4 mesh input. Repeat terrain tool setup.")
    climate = climate_settings(seed)
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        scratch = Path(scratch)
        shutil.copyfile(points, scratch / points.name)
        subprocess.run(
            [node, bundle, "generate", scratch, str(seed), str(climate["wind_angle_deg"])],
            check=True,
        )
        native = scratch / f"mapgen4-{seed}"
        raw = np.fromfile(native / "height.f32-or-i32", dtype="<f4").reshape(WIDTH, WIDTH)
        settings = json.loads((native / "mesh.json").read_text())
        if settings["biomes"]["wind_angle_deg"] != climate["wind_angle_deg"]:
            raise ValueError(
                "Refresh the offline adapter with tools/setup_terrain.py --refresh. See docs/regional-atlas.md."
            )
        rain = np.fromfile(native / "rainfall_r.f32-or-i32", dtype="<f4")[
            : settings["solidRegions"]
        ].astype(float)
    if not np.isfinite(raw).all():
        raise ValueError("Incomplete relief raster")
    heights = raw.astype(np.float64)
    sea = float(np.quantile(heights, 0.6))
    land = heights > sea
    if not land.any() or land.all():
        raise ValueError("Regional preset needs both land and water")
    unit = float(np.quantile(heights[land], 0.98) - sea)
    if unit <= 0:
        raise ValueError("Insufficient vertical relief")
    metres_per_unit = 1500 / unit
    terrain = ((heights - sea) * metres_per_unit).astype("<f4")
    ocean = ocean_mask(terrain)
    land = ~ocean
    area, padded_basin, delta, receivers = drainage(heights, land)
    row, col = np.divmod(padded_basin[land], WIDTH + 2)
    basin = np.full(land.shape, -1, dtype=np.int32)
    basin[land] = (row - 1) * WIDTH + col - 1
    conditioned = ((heights + delta - sea) * metres_per_unit).astype("<f4")
    precipitation = rainfall_grid(points, rain, terrain.shape)
    runoff = runoff_from_rain(precipitation, terrain)
    water = natural_water(terrain, ocean, runoff)
    graph = ordinary_network(water, ocean, CHANNEL_AREA)
    wet = ocean | (water["lake_id"] >= 0)
    temperature, moisture, biome = regional_climate(climate, terrain, precipitation, wet)
    np.savez_compressed(
        dest / "layers.npz",
        native_relief=raw,
        elevation_m=terrain,
        drainage_elevation_m=conditioned,
        water=wet,
        temperature_c=temperature,
        precipitation_mm_year=precipitation,
        moisture_ratio=moisture,
        biome_id=biome,
        ocean=ocean,
        lake_id=water["lake_id"],
        receiver=receivers,
        contributing_km2=area,
        basin=basin,
    )
    geography = {
        "elevation_m": terrain,
        "water": wet,
        "ocean": ocean,
        "lake_id": water["lake_id"],
        "temperature_c": temperature,
        "moisture_ratio": moisture,
        "biome_id": biome,
    }
    # The thousand-year history reads the same in-memory layers that were just saved.
    save_history(dest / "history.json.gz", regional_history(seed, geography, graph))
    write_json(dest / "rivers.json", graph)
    write_json(
        dest / "world.json",
        {
            "schema_version": 5,
            "generator": "worldwright-regional/6",
            "seed": seed,
            "preset": "regional-512-v1",
            "climate": climate,
            "bounds_km": [0, 0, WIDTH, WIDTH],
            "shape": list(raw.shape),
            "cell_size_km": 1,
            "coordinates": "Cell centers. Origin northwest. Columns east, rows south. Cell ID = row * width + column.",
            "sea_quantile": 0.6,
            "sea_native": sea,
            "land_height_quantile": 0.98,
            "land_quantile_height_m": 1500,
            "metres_per_native_unit": metres_per_unit,
            "river_threshold_km2": CHANNEL_AREA,
            "water_preset": "ordinary-atlas-1km-v1",
            "settlement_history": "Decadal founding-choice history, years 0-1000. history.json.gz holds every census, route, event and founding decision.",
            "drainage": "Ordinary runoff on terrain D8 catchments with nested natural lake storage and spill. Filled drainage layers describe potential flow to the exterior.",
            "mapgen4": {
                "revision": REVISION,
                "bundle_sha256": sha256(bundle),
                "points_sha256": POINTS_HASH,
                "parameters": settings,
            },
            "runtime": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "scipy": scipy.__version__,
                "node": subprocess.check_output([node, "--version"], text=True).strip(),
            },
        },
    )
