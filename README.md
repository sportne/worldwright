# Worldwright

Worldwright is a standalone project for creating fictional worlds worth mapping and exploring. The intended experience is to choose a seed, set a few parameters, generate a world offline, and open a read-only atlas. The same resolved geography should be useful to a cartographer, a tabletop campaign, or a future 3D game.

**The first read-only regional atlas is ready.** Generate a 512 km region from a seed, inspect its annual climate and detailed or grouped biomes, and follow rainfall-fed rivers into natural lakes. See the [atlas commands, setup and review cases](docs/regional-atlas.md).

After setup, run `python -m worldwright generate --seed 42` from the repository root to save the region and open its atlas.

## Python development

With the Python 3.12 virtual environment active, run these commands from the repository root. GitHub Actions runs the same checks on pushes and pull requests.

```sh
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python -m unittest discover -s tests -v
```

Use `python -m ruff format .` to apply formatting and `python -m ruff check --fix .` to apply safe lint fixes.

## Project documents

- [Project objectives](docs/project-brief.md) and [open questions](docs/open-questions.md)
- [Atlas milestone](docs/milestone-1.md), [regional review](docs/regional-atlas.md#what-drew-the-creator-to-explore) and [water specification](docs/water-generation-v1.md)
- [Research record](docs/research-plan.md), [prior-art survey](docs/research/survey.md), [scale and architecture](docs/research/architecture.md) and [third-party reuse notes](docs/research/reuse.md)

The repository tracks the generator, tests and lasting design decisions. Experimental runs, review galleries and working scripts stay in the research workspace. References marked as workspace material in the technical notes identify that local evidence.

Worldwright is available under the [MIT License](LICENSE). Dependencies retain their [upstream licenses](docs/research/reuse.md).
