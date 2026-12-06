"""Generate an offline regional atlas or reopen the saved geography."""

import argparse
import sys
import tempfile
import webbrowser
from pathlib import Path

from .atlas import render
from .region import STAGES, generate


def seed_number(value):
    seed = int(value)
    if not 0 <= seed <= 2147483647:
        raise argparse.ArgumentTypeError("use a seed between 0 and 2147483647")
    return seed


def stage_seed(value):
    name, _, seed = value.partition("=")
    if name not in STAGES:
        raise argparse.ArgumentTypeError(f"use one of {', '.join(STAGES)}")
    return name, seed_number(seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("generate", help="generate a region and open its atlas")
    new.add_argument("--seed", required=True, type=seed_number)
    new.add_argument(
        "--geology-trial",
        choices=("copper", "quarry", "legacy"),
        help="quarry (default) includes mapped copper and querns, copper skips quarrying, "
        "legacy replays the older copper placement without quarries",
    )
    new.add_argument("--output", type=Path, help="new region directory (default runs/atlas/SEED)")
    new.add_argument(
        "--stage-seed",
        action="append",
        default=[],
        type=stage_seed,
        metavar="STAGE=SEED",
        help="give one stage its own seed, such as founders=7; the others keep --seed",
    )
    saved = commands.add_parser("render", help="rebuild an atlas from a saved region")
    saved.add_argument("region", type=Path)
    for command in [new, saved]:
        command.add_argument(
            "--no-open", action="store_true", help="write the atlas without opening a browser"
        )
    args = parser.parse_args()
    try:
        if args.command == "generate":
            region = (args.output or Path("runs/atlas") / str(args.seed)).absolute()
            if region.exists():
                raise ValueError(
                    f"{region} already exists. Use render to reopen it or choose a new --output."
                )
            region.parent.mkdir(exist_ok=True, parents=True)
            with tempfile.TemporaryDirectory(dir=region.parent) as scratch:
                stage = Path(scratch) / "region"
                stage.mkdir()
                generate(args.seed, stage, dict(args.stage_seed), geology_trial=args.geology_trial)
                render(stage)
                stage.rename(region)
        else:
            region = args.region.absolute()
            render(region)
        atlas = region / "atlas.html"
        print(atlas)
        if not args.no_open and not webbrowser.open(atlas.as_uri()):
            print("Open the atlas at the path above.", file=sys.stderr)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"worldwright: {exc}\n")


if __name__ == "__main__":
    main()
