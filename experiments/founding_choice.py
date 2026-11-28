"""Let crowded villages stay, settle nearby, or fund a longer expedition on seed 9022.

The frozen protocol is runs/founding-choice/9022/design.md. The model now lives in
worldwright.history.founding; this module keeps the research command and its checks.
"""

import argparse
import math
import platform
import subprocess
from pathlib import Path

import numpy as np
import scipy

from experiments.living_history import COHORT, ROOT, Terrain, digest, read, write
from experiments.service_history import OUTPUT as SERVICE_OUTPUT
from worldwright.history.founding import (  # noqa: F401  (re-exported for research scripts)
    BASE_CHARGE,
    DRAW_PASS,
    FAR_LIMIT,
    FOOD_CAP,
    MIN_COST,
    MIN_FOOD,
    NEAR_LIMIT,
    SETUP,
    ChoiceHistory,
    charge,
)

SEED = 9022
OUTPUT = ROOT / "runs/founding-choice/9022"
MODEL = (
    "worldwright/history/core.py",
    "worldwright/history/services.py",
    "worldwright/history/founding.py",
    "worldwright/resources.py",
    "worldwright/travel.py",
)


def control_mismatch(control, treated, year):
    """Return the first snapshot or event that differs before the first changed decision."""
    stop = len(control["snapshots"]) if year is None else year // 10
    for i in range(stop):
        if control["snapshots"][i] != treated["snapshots"][i]:
            return f"snapshot {control['snapshots'][i]['year']}"
    limit = math.inf if year is None else year
    a = [e for e in control["events"] if e["year"] < limit]
    b = [e for e in treated["events"] if e["year"] < limit]
    return None if a == b else "event prefix"


def reconcile(treated):
    by_year = {s["year"]: {r["id"]: r for r in s["sites"]} for s in treated["snapshots"]}
    checked = 0
    for decision in treated["founding_choice"]["decisions"]:
        for d in decision["departures"]:
            rows = by_year[decision["year"]]
            sponsor, village = rows[d["sponsor"]], rows[d["destination"]]
            assert math.isclose(sponsor["households"], d["households_after"], abs_tol=1e-6)
            assert math.isclose(
                d["households_before"] - d["households_after"], village["households"], abs_tol=1e-9
            )
            assert village["starter_households"] == COHORT
            assert village["starter_provisions"] == d["landing_provisions"]
            assert math.isclose(
                d["stores_before"] - d["charge"] - d["spoiled_after_departure"],
                d["stores_after"],
                abs_tol=1e-9,
            )
            assert math.isclose(sponsor["stocks"], d["stores_after"], abs_tol=1e-6)
            assert math.isclose(d["charge"], charge(d["cost"]), abs_tol=1e-12)
            checked += 1
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    archive = SERVICE_OUTPUT / str(SEED)
    control_path = archive / "new.json"
    inherited = read(SERVICE_OUTPUT / "manifest.json")
    archived = inherited["seeds"][str(SEED)]
    assert digest(control_path) == archived["outputs"]["new"]
    terrain = Terrain(SEED)
    inputs = {p.relative_to(ROOT).as_posix(): digest(p) for p in terrain.files}
    assert inputs == archived["inputs"]
    assert terrain.shared_record() == read(archive / "geography.json")
    design = OUTPUT / "design.md"
    print("Verified terrain, founders, hazards and control. Running founding choice.", flush=True)
    history = ChoiceHistory(terrain)
    treated = history.run()
    control = read(control_path)
    first = treated["founding_choice"]["first_changed_decision"]
    mismatch = control_mismatch(control, {**treated}, first)
    departures = reconcile(treated)
    treated["founding_choice"]["verification"] = {
        "control_prefix_mismatch": mismatch,
        "first_changed_decision": first,
        "departures_reconciled": departures,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / "choice.json"
    write(output, treated)
    write(
        args.out / "manifest.json",
        {
            "revision": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
            ).strip(),
            "design_sha256": digest(design),
            "inputs": inputs,
            "model": {
                path: digest(ROOT / path) for path in (*MODEL, "experiments/founding_choice.py")
            },
            "parameters": {
                "near_limit": NEAR_LIMIT,
                "far_limit": FAR_LIMIT,
                "min_cost": MIN_COST,
                "min_food": MIN_FOOD,
                "food_cap": FOOD_CAP,
                "draw_pass": DRAW_PASS,
                "base_charge": BASE_CHARGE,
                "outfitting_per_57_units_beyond_range": SETUP,
            },
            "runtime": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "scipy": scipy.__version__,
                "platform": platform.platform(),
            },
            "control_sha256": digest(control_path),
            "geography_sha256": digest(archive / "geography.json"),
            "treatment_sha256": digest(output),
        },
        indent=2,
    )
    print(f"First changed decision: {first}; prefix mismatch: {mismatch}", flush=True)
    print(f"Reconciled {departures} departures. Wrote {output}", flush=True)


if __name__ == "__main__":
    main()
