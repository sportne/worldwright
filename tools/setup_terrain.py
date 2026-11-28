"""Build the offline Mapgen4 tools, using a locked checkout and local executables."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = "c1d8cb018a11a8b9e17d59233c36c176429d37eb"
POINTS = "825e9c8611f24d023ef4da629ffa79c786f96f6a438ea4f0963d420431d13874"


def executable(name):
    tool = shutil.which(name)
    if not tool:
        raise SystemExit(f"Missing {name}. See docs/regional-atlas.md for setup.")
    return tool


def output(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checkout", type=Path, help="existing pinned Mapgen4 checkout with dependencies installed"
    )
    parser.add_argument("--esbuild", default="esbuild", help="esbuild 0.25.12 executable")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/atlas-tools")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="refresh the adapter in an existing verified tool directory",
    )
    args = parser.parse_args()
    dest = args.output.absolute()
    if args.refresh:
        points = dest / "points.data"
        if not points.is_file() or hashlib.sha256(points.read_bytes()).hexdigest() != POINTS:
            parser.error("Refresh needs an existing directory with the verified points.data")
    elif dest.exists():
        parser.error(f"Tool directory already exists: {dest}")
    builder = (
        str(Path(args.esbuild).absolute())
        if Path(args.esbuild).is_file()
        else executable(args.esbuild)
    )
    if output([builder, "--version"]) != "0.25.12":
        parser.error("Use esbuild 0.25.12")
    git, node = executable("git"), executable("node")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, ignore_cleanup_errors=True) as folder:
        work = Path(folder)
        if args.checkout:
            source = args.checkout.absolute()
        else:
            pnpm = executable("pnpm")
            if output([pnpm, "--version"]) != "9.15.9":
                parser.error("Use pnpm 9.15.9")
            source = work / "mapgen4"
            subprocess.run(
                [git, "clone", "https://github.com/redblobgames/mapgen4.git", source], check=True
            )
            subprocess.run([git, "checkout", "--detach", PIN], cwd=source, check=True)
            subprocess.run(
                [pnpm, "install", "--frozen-lockfile", "--ignore-scripts"], cwd=source, check=True
            )
        if output([git, "rev-parse", "HEAD"], source) != PIN:
            parser.error("Unexpected Mapgen4 revision")
        subprocess.run([git, "diff", "--quiet", "HEAD", "--"], cwd=source, check=True)
        stage = work / "tools"
        stage.mkdir()
        bundle = stage / "headless.mjs"
        adapter = ROOT / "tools/mapgen-headless.ts"
        subprocess.run(
            [
                builder,
                "--loader=ts",
                "--sourcefile=mapgen-headless.ts",
                "--bundle",
                "--platform=node",
                "--format=esm",
                f"--outfile={bundle}",
            ],
            input=adapter.read_bytes(),
            cwd=source,
            check=True,
        )
        subprocess.run([node, bundle, "points", stage], check=True)
        if hashlib.sha256((stage / "points.data").read_bytes()).hexdigest() != POINTS:
            parser.error("Unexpected mesh fingerprint")
        if args.refresh:
            bundle.replace(dest / bundle.name)
        else:
            stage.rename(dest)
    print(dest)


if __name__ == "__main__":
    main()
