# Next session · How far villages look

Every new region runs a thousand-year history. Each decade, a crowded village stays, settles within 57 travel units, or funds a longer trip of up to 171 units to any landmass, under the same rules everywhere. On the seed 9022 trial, long mainland trips filled the empty highlands first, and the island was settled only once the mainland within reach was full. The 171-unit reach and the lack of a protected reserve shaped that result. [Research record](research/record.md#thousand-year-histories) · [Atlas rules](regional-atlas.md#how-a-region-is-made)

## Copy-ready prompt

> Test how sensitive the founding choice is to what villages know and keep. Use the current generator's history as the baseline on three seeds chosen before generation. Run matched variants that change one setting each: a 114-unit reach, a 0.25-per-household protected reserve after departure, and a reach limited to places along routes the village has used. Freeze the variants before running them, and keep their code in the untracked `experiments/` folder. For each variant, report the first decade that differs, when the mainland within reach fills, and whether and when anyone settles an island, and why. Show the maps side by side with the baseline. Record what was learned and decided in `docs/research/record.md`.

## Where to start

`worldwright/history/founding.py` holds the founding choice. `ChoiceHistory.options` evaluates every known site for each sponsor, and `allocate` picks the departures. `regional_history` in `worldwright/history/__init__.py` runs a region's history from its in-memory layers. A region saved by `python -m worldwright generate` contains everything needed, including `history.json.gz` with every decision and its alternatives.
