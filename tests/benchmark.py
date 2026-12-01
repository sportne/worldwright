"""Time region generation on fixed seeds and summarise what each history produced.

Usage: python tests/benchmark.py --out bench.json [--seeds 9022 9001 41] [--baseline old.json]
Regions are generated into a temporary folder and deleted afterwards.
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from worldwright.atlas import render  # noqa: E402
from worldwright.history import load_history  # noqa: E402
from worldwright.region import generate  # noqa: E402

SUMMARY = (
    "places_founded",
    "occupied_end",
    "households_end",
    "town_size_end",
    "city_size_end",
    "abandoned_end",
    "first_longer_expedition",
    "first_island_founding",
    "island_villages_end",
    "longer_foundings",
    "nearby_foundings",
    "drift_landings",
    "raids",
    "revenge_raids",
    "feud_settlements",
    "places_seized",
    "resettlements",
    "great_plague_year",
    "plague_deaths",
    "epidemic_deaths",
    "fen_fever_deaths",
    "pox_deaths",
    "endemic_households_end",
    "wars",
    "submissions",
    "kingdoms_end",
    "largest_polity_end",
    "mines_end",
    "workshops_end",
    "ore_found",
    "deep_workings",
    "road_cells_end",
)


def summarise(record):
    def deaths(hazard):
        return sum(
            e["details"]["households_lost"]
            for e in record["events"]
            if e["type"] == "shock_impact" and e["details"].get("hazard") == hazard
        )

    final = record["snapshots"][-1]
    live = [r for r in final["sites"] if not r["abandoned"]]
    departures = [
        {**d, "year": x["year"]}
        for x in record["founding_choice"]["decisions"]
        for d in x["departures"]
    ]
    island = {d["destination"] for d in departures if d["island"]}
    longer = [d["year"] for d in departures if d["band"] == "longer"]
    return {
        "places_founded": len(record["sites"]),
        "occupied_end": len(live),
        "households_end": round(sum(r["households"] for r in live)),
        "town_size_end": sum(125 <= r["households"] < 500 for r in live),
        "city_size_end": sum(r["households"] >= 500 for r in live),
        "abandoned_end": len(final["sites"]) - len(live),
        "first_longer_expedition": min(longer, default=None),
        "first_island_founding": min((d["year"] for d in departures if d["island"]), default=None),
        "island_villages_end": sum(r["id"] in island for r in live),
        "longer_foundings": len(longer),
        "nearby_foundings": sum(d["band"] == "nearby" for d in departures),
        "drift_landings": sum(d["band"] == "drift" for d in departures),
        "raids": sum(e["type"] == "raid" for e in record["events"]),
        "places_seized": sum(e["type"] == "place_seized" for e in record["events"]),
        "resettlements": sum(len(s.get("resettlements", [])) for s in record["sites"]),
        "great_plague_year": record["disease"]["great_plague_year"],
        "plague_deaths": round(deaths("plague")),
        "epidemic_deaths": round(deaths("epidemic")),
        "fen_fever_deaths": round(record["disease"]["fen_fever_deaths"]),
        "pox_deaths": round(
            sum(
                e["details"]["households_lost"]
                for e in record["events"]
                if e["type"] == "shock_impact" and e["details"].get("disease") == "pox"
            )
        ),
        "endemic_households_end": round(record["disease"]["endemic_households"][-1]["households"]),
        "road_cells_end": sum(ended is None for _, _, ended in record.get("roads", [])),
        "revenge_raids": sum(
            e["type"] == "raid" and e["details"]["revenge"] for e in record["events"]
        ),
        "feud_settlements": sum(e["type"] == "feud_settled" for e in record["events"]),
        "wars": sum(e["type"] == "war" for e in record["events"]),
        "submissions": sum(e["type"] == "submission" for e in record["events"]),
        "kingdoms_end": sum(p["kind"] in ("kingdom", "empire") for p in final["polities"]),
        "largest_polity_end": max((p["places"] for p in final["polities"]), default=None),
        "mines_end": sum(r["mine"] for r in live),
        "workshops_end": sum(r["workshop"] for r in live),
        "ore_found": sum(e["type"] == "ore_found" for e in record["events"]),
        "deep_workings": sum(e["type"] == "deep_workings_opened" for e in record["events"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[9022, 9001, 41])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    results = {}
    for seed in args.seeds:
        with tempfile.TemporaryDirectory() as folder:
            region = Path(folder)
            start = time.perf_counter()
            timings = generate(seed, region)
            t = time.perf_counter()
            render(region)
            timings["render"] = time.perf_counter() - t
            timings["total"] = time.perf_counter() - start
            summary = summarise(load_history(region / "history.json.gz"))
        results[seed] = {
            "seconds": {k: round(v, 2) for k, v in timings.items()},
            "summary": summary,
        }
        print(seed, results[seed]["seconds"], flush=True)
        print(seed, summary, flush=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n")
    if args.baseline:
        old = json.loads(args.baseline.read_text())
        for seed, new in results.items():
            before = old.get(str(seed))
            if not before:
                continue
            a, b = before["seconds"]["total"], new["seconds"]["total"]
            print(f"\n{seed}: {a:.1f} s -> {b:.1f} s ({a / b:.1f}x)")
            for key in SUMMARY:
                x, y = before["summary"].get(key), new["summary"].get(key)
                print(f"  {key:26s} {x!s:>8} -> {y!s:>8}{'' if x == y else '  *'}")


if __name__ == "__main__":
    main()
