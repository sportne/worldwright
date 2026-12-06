# Worldwright

Worldwright is a standalone project for creating fictional worlds worth mapping and exploring. The intended experience is to choose a seed, set a few parameters, generate a world offline, and open a read-only atlas. The same resolved geography should be useful to a cartographer, a tabletop campaign, or a future 3D game.

Generate a 512 km region from a seed and follow 1,500 years of its settlement history in a read-only atlas. Move through the decades to see where villages form and grow, which ones fail, and when crowded villages send settlers on longer expeditions, including to islands. The same map shows regional climate, biomes, rivers and lakes. Each region also saves lore told from its history, such as refuges, feuds, lost villages and famines, and who tells what about them, as structured data for other tools. [Atlas commands and rules](docs/regional-atlas.md)

After setup, run `python -m worldwright generate --seed 42` from the repository root to save the region and open its atlas.

The atlas includes bedrock and exposure maps. Copper deposits follow granite contacts, so some regions have few accessible deposits. Settlements can quarry exposed basalt and sandstone for querns, the grinding stones that farms use and trade. [Geology and quarry trials](docs/livelihoods.md#copper-and-quarry-trials-on-the-saved-geology)

## Python development

With the Python 3.12 virtual environment active, run these commands from the repository root. GitHub Actions runs the same checks on pushes and pull requests.

```sh
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python -m unittest discover -s tests -v
```

Use `python -m ruff format .` to apply formatting and `python -m ruff check --fix .` to apply safe lint fixes.

## Where the code lives

| Area | Entry points |
| --- | --- |
| Region generation | [Region pipeline](worldwright/region.py) runs relief, water, climate, geology, history and lore from one seed. |
| Settlement simulation | [Terrain](worldwright/history/terrain.py) supplies sites, resources and travel. [History](worldwright/history/core.py) advances decades, [trade](worldwright/history/trade.py) clears orders, and [rules](worldwright/history/rules.py) holds the shared parameters. |
| Lore | [Authored modules](worldwright/lore/modules.py) interpret the history. The [writer](worldwright/lore/document.py) uses the [vocabulary](worldwright/lore/vocabulary.py) to save typed references. The [reader](worldwright/lore/reader.py) uses only the Python standard library. |
| Offline atlas | The [renderer](worldwright/atlas.py) embeds the saved region, [map controls](worldwright/atlas-map.js) and [history controls](worldwright/atlas-history.js) in one HTML file. |

## Project documents

- [Project objectives](docs/project-brief.md) and [open questions](docs/open-questions.md)
- [Atlas commands and rules](docs/regional-atlas.md)
- [Experiments, findings and decisions](docs/research/record.md) and the [prior-work survey](docs/research/survey.md)
- [Next session](docs/next-session.md) and [backlog](docs/backlog.md)

The repository tracks the generator, its tests and the lasting record of decisions. Research runs and working scripts stay in the untracked `runs/` and `experiments/` folders.

Worldwright is available under the [MIT License](LICENSE). The relief module credits Mapgen4, whose design it follows.
