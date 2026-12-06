"""Generate and save a resolved region with the reviewed Mapgen4-style relief preset."""

import json
import os
import platform
import time

import numpy as np
import scipy

from . import geology
from .climate import climate_settings, rain_factor, regional_climate, wetlands
from .history import load_history, regional_history, save_history, searches
from .history.core import LIVELIHOODS, RNG_CHANNELS
from .hydrology import drainage
from .lore import document as lore_file
from .mapgen import relief
from .ordinary import natural_water, ocean_mask, rainfall_grid, runoff_from_rain
from .resources import settlement_fields
from .rivers import ordinary_network

GENERATOR = "worldwright-regional/19"
WIDTH = 512
CHANNEL_AREA = 128
# Stages whose randomness can take its own seed, so an experiment can vary one while the
# world seed holds the rest. By default every stage uses the world seed.
STAGES = ("climate", "relief", "geology", "minerals", *RNG_CHANNELS)


def check_stage_seeds(stage_seeds):
    unknown = sorted(set(stage_seeds) - set(STAGES))
    if unknown:
        raise ValueError(f"unknown stage {', '.join(unknown)}; stages are {', '.join(STAGES)}")
    return dict(sorted(stage_seeds.items()))


def livelihoods_setting():
    """Livelihoods a trial keeps, from WORLDWRIGHT_LIVELIHOODS: a comma-separated subset of
    LIVELIHOODS, or none. Unset, every livelihood runs."""
    value = os.environ.get("WORLDWRIGHT_LIVELIHOODS")
    if value is None:
        return LIVELIHOODS
    chosen = tuple(sorted(v for v in value.replace(" ", "").split(",") if v and v != "none"))
    unknown = sorted(set(chosen) - set(LIVELIHOODS))
    if unknown:
        raise ValueError(f"unknown livelihood {', '.join(unknown)}; use {', '.join(LIVELIHOODS)}")
    return chosen


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def generate(seed, dest, stage_seeds=None, *, geology_trial=None):
    """Generate a region into dest and return the seconds spent in each stage."""
    stage_seeds = check_stage_seeds(stage_seeds or {})
    if geology_trial not in (None, "copper", "quarry", "legacy"):
        raise ValueError("geology_trial must be copper, quarry, legacy or None")
    # The history's search workers start now and are ready by the time it begins.
    started = searches.start()
    try:
        return _generate(seed, dest, stage_seeds, geology_trial)
    finally:
        if started:
            searches.stop()


def _generate(seed, dest, stage_seeds=None, geology_trial=None):
    stage_seeds = stage_seeds or {}
    livelihoods = livelihoods_setting()
    timings = {}
    clock = [time.perf_counter()]

    def lap(stage):
        now = time.perf_counter()
        timings[stage] = now - clock[0]
        clock[0] = now

    climate = climate_settings(stage_seeds.get("climate", seed))
    raw, rain, sites, settings = relief(
        stage_seeds.get("relief", seed), climate["wind_angle_deg"], WIDTH
    )
    lap("relief")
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
    # A wide climate's rain changes across the region before it runs off.
    precipitation = rainfall_grid(sites, rain, terrain.shape)
    precipitation = precipitation * rain_factor(climate, terrain.shape[0])[:, None]
    runoff = runoff_from_rain(precipitation, terrain)
    water = natural_water(terrain, ocean, runoff)
    graph = ordinary_network(water, ocean, CHANNEL_AREA)
    lap("water")
    wet = ocean | (water["lake_id"] >= 0)
    temperature, moisture, biome = regional_climate(climate, terrain, precipitation, wet)
    cover = {
        "elevation_m": terrain,
        "water": wet,
        "ocean": ocean,
        "lake_id": water["lake_id"],
        "temperature_c": temperature,
        "moisture_ratio": moisture,
        "biome_id": biome,
    }
    fields = settlement_fields(cover, graph)
    biome = wetlands(fields, graph, conditioned.astype(float))
    lap("climate")
    rock = geology.bedrock(stage_seeds.get("geology", seed), terrain)
    exposure = geology.surface_exposure(fields, graph)
    lap("geology")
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
        bedrock_id=rock,
        exposure_id=exposure,
        ocean=ocean,
        lake_id=water["lake_id"],
        receiver=receivers,
        contributing_km2=area,
        basin=basin,
    )
    lap("layers")
    geography = {
        "elevation_m": terrain,
        "water": wet,
        "ocean": ocean,
        "lake_id": water["lake_id"],
        "temperature_c": temperature,
        "moisture_ratio": moisture,
        "biome_id": biome,
    }
    # The settlement history reads the same in-memory layers that were just saved.
    # Keep the previous control available for reproducing the geology trials.
    economy = None if geology_trial == "legacy" else geology_trial or "quarry"
    history_seeds = stage_seeds
    if economy:
        geography.update(bedrock_id=rock, exposure_id=exposure)
    else:
        history_seeds = {key: value for key, value in stage_seeds.items() if key != "geology"}
    record = regional_history(seed, geography, graph, history_seeds, livelihoods, economy)
    lap("history")
    save_history(dest / "history.json.gz", record)
    # Lore is told from the saved history, and place names from the saved layers too, so it can
    # be rebuilt from the files.
    header = {"generator": GENERATOR, "seed": seed, "climate": climate["kind"]}
    lore_file.save(
        dest / lore_file.FILE,
        lore_file.regional_lore(
            load_history(dest / "history.json.gz"), header, dest / "layers.npz"
        ),
    )
    lap("lore")
    write_json(dest / "rivers.json", graph)
    write_json(
        dest / "world.json",
        {
            "schema_version": 5,
            "generator": GENERATOR,
            "seed": seed,
            **({"stage_seeds": stage_seeds} if stage_seeds else {}),
            **({"livelihoods": list(livelihoods)} if set(livelihoods) != set(LIVELIHOODS) else {}),
            "preset": "regional-512-v1",
            "climate": climate,
            "geology": geology.settings(),
            "copper_model": "granite-contact-v1" if economy else "legacy-v16",
            **({"geology_trial": "quarry"} if economy == "quarry" else {}),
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
            "settlement_history": "Decadal settlement history, years 0-1500. history.json.gz holds censuses, trade routes, recorded events, funded departures, roads worn by traffic and the reigns and houses of rulers.",
            "lore": "lore.json.gz holds lore told in 1500 from the history: site identities, shared histories, located remnants, customs, figures and claims with their speakers and truth, and names for every place and people from a naming language per people, as schema worldwright-lore/1.",
            "drainage": "Ordinary runoff on terrain D8 catchments with nested natural lake storage and spill. Filled drainage layers describe potential flow to the exterior.",
            "relief": settings,
            "runtime": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "scipy": scipy.__version__,
            },
        },
    )
    lap("save")
    return timings
