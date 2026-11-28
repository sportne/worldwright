"""Compare matched local and nearby service demand on the combined living histories.

The model lives in worldwright.history.services.
"""

import argparse
import platform
import subprocess
from pathlib import Path

import numpy as np
import scipy

from experiments.living_history import OUTPUT as BASELINE
from experiments.living_history import ROOT, Terrain, digest, read, write
from worldwright.history.services import (  # noqa: F401  (re-exported for research scripts)
    MAX_SPECIALIST_SHARE,
    MAX_UNFILLED_HIRING_SHARE,
    RESERVE_ACCESS,
    ROUTINE_RATE,
    SERVICE_FIELDS,
    SERVICE_RANGE,
    SETUP_COST,
    SETUP_SCALE,
    SPECIALIST_MIN_HOUSEHOLDS,
    SPECIALIST_RATE,
    ServiceHistory,
    size_rank,
)

OUTPUT = ROOT / "runs/service-history"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[9021, 9022])
    parser.add_argument(
        "--modes", nargs="+", choices=("new", "local-only"), default=["new", "local-only"]
    )
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    original = read(BASELINE / "manifest.json")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    manifest = {
        "revision": revision,
        "model": {
            path: digest(ROOT / path)
            for path in (
                "worldwright/history/core.py",
                "worldwright/history/services.py",
                "worldwright/resources.py",
                "worldwright/travel.py",
            )
        },
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "platform": platform.platform(),
        },
        "inherited_parameters": original["parameters"],
        "service_parameters": {
            key: globals()[key]
            for key in (
                "ROUTINE_RATE",
                "SPECIALIST_RATE",
                "RESERVE_ACCESS",
                "SERVICE_RANGE",
                "SPECIALIST_MIN_HOUSEHOLDS",
                "MAX_SPECIALIST_SHARE",
                "MAX_UNFILLED_HIRING_SHARE",
                "SETUP_COST",
                "SETUP_SCALE",
            )
        },
        "seeds": {},
    }
    for seed in args.seeds:
        print(f"{seed}: matching geography and founders", flush=True)
        terrain = Terrain(seed)
        key = str(seed)
        inputs = {path.relative_to(ROOT).as_posix(): digest(path) for path in terrain.files}
        if inputs != original["inputs"][key]:
            raise ValueError(f"{seed}: input geography differs from archived combined history")
        archived = BASELINE / key / "both.json"
        archived_hash = digest(archived)
        if archived_hash != original["outputs"][key]["both"]:
            raise ValueError(f"{seed}: archived combined history differs from its manifest")
        dest = args.out / key
        dest.mkdir(parents=True, exist_ok=True)
        geography = dest / "geography.json"
        write(geography, terrain.shared_record())
        geography_hash = digest(geography)
        if geography_hash != original["outputs"][key]["geography"]:
            raise ValueError(f"{seed}: derived geography differs from archived comparison")
        record = {
            "inputs": inputs,
            "archived_combined": archived_hash,
            "geography": geography_hash,
            "outputs": {},
        }
        manifest["seeds"][key] = record
        for mode in args.modes:
            print(f"{seed}: running {mode}", flush=True)
            result = ServiceHistory(terrain, mode).run()
            output = dest / f"{mode}.json"
            write(output, result)
            output_hash = digest(output)
            record["outputs"][mode] = output_hash
            peak = max(
                row["households"] for snapshot in result["snapshots"] for row in snapshot["sites"]
            )
            print(f"{seed} {mode}: {len(result['sites'])} sites; peak {peak:.1f} HH", flush=True)
    write(args.out / "manifest.json", manifest, indent=2)


if __name__ == "__main__":
    main()
