"""Reproducible terrain-first settlement history experiment.

The model lives in worldwright.history.core. This module keeps the research command and
loads regions saved under runs/regional-clusters-input.
"""

import argparse
import platform
from pathlib import Path

import numpy as np
import scipy

from worldwright.history import core
from worldwright.history.core import (  # noqa: F401  (re-exported for research scripts)
    BASE_FIELDS,
    BRANCHES,
    CITY_HOUSEHOLDS,
    COHORT,
    FOOD_PER_FIELD,
    FOUNDER_DISTANCE,
    FOUNDING_INTERVAL,
    MIN_DISTANCE,
    MIN_SHIPMENT,
    MIN_VIABLE_HOUSEHOLDS,
    RADIUS,
    RNG_CHANNELS,
    ROUTE_LIMIT,
    START_FIELDS,
    TILE,
    TOWN_HOUSEHOLDS,
    YEARS,
    Candidate,
    History,
    Settlement,
    clipped,
    digest,
    pair,
    read,
    rng,
    route_id,
    write,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runs/regional-clusters-input"
OUTPUT = ROOT / "runs/living-history"
MODEL = ("worldwright/history/core.py", "worldwright/resources.py", "worldwright/travel.py")


def Terrain(seed):  # noqa: N802  (kept for the research scripts that call Terrain(seed))
    return core.Terrain.from_region(seed, SOURCE / str(seed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[9021, 9022])
    parser.add_argument("--branches", nargs="+", choices=tuple(BRANCHES), default=list(BRANCHES))
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = {path: digest(ROOT / path) for path in MODEL}
    manifest = {
        "model": source,
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "platform": platform.platform(),
        },
        "parameters": {
            name: globals()[name]
            for name in (
                "BRANCHES",
                "TILE",
                "RADIUS",
                "BASE_FIELDS",
                "START_FIELDS",
                "ROUTE_LIMIT",
                "MIN_DISTANCE",
                "FOUNDER_DISTANCE",
                "COHORT",
                "FOOD_PER_FIELD",
                "TOWN_HOUSEHOLDS",
                "CITY_HOUSEHOLDS",
                "RNG_CHANNELS",
                "FOUNDING_INTERVAL",
                "MIN_VIABLE_HOUSEHOLDS",
            )
        },
        "inputs": {},
        "outputs": {},
    }
    for seed in args.seeds:
        print(f"{seed}: preparing shared geography", flush=True)
        terrain = Terrain(seed)
        dest = args.out / str(seed)
        dest.mkdir(exist_ok=True)
        shared = dest / "geography.json"
        write(shared, terrain.shared_record())
        manifest["inputs"][seed] = {
            p.relative_to(ROOT).as_posix(): digest(p) for p in terrain.files
        }
        manifest["outputs"][seed] = {"geography": digest(shared)}
        for branch in args.branches:
            result = History(terrain, branch).run()
            output = dest / f"{branch}.json"
            write(output, result)
            manifest["outputs"][seed][branch] = digest(output)
            peak = max(s["households"] for year in result["snapshots"] for s in year["sites"])
            print(
                f"{seed} {branch}: {len(result['sites'])} sites, peak {peak:.1f} households, "
                f"final {result['snapshots'][-1]['totals']}",
                flush=True,
            )
    write(args.out / "manifest.json", manifest, indent=2)


if __name__ == "__main__":
    main()
