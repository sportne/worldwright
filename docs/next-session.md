# Next session · A fuller land, and how fast it must generate

Every region runs a thousand-year history. The generator now adds overland scouts, woodland pioneer sites cleared on arrival, and well villages of at most 30 households where no lake or river is within 2 km. Worlds found three to four times as many places, and most land lies within 10 km of one. Every region still fills its sites by about year 1000. A world now takes 27–42 seconds to generate, against 12.5–19 before, after exact speed-ups. People-group trials showed that peoples stay connected, mix by descent through marriage, and keep sharp identity frontiers. [Research record](research/record.md#thousand-year-histories) · [Performance](research/record.md#performance) · [Backlog](backlog.md)

## Copy-ready prompt

> Ask the creator whether 20 seconds a world is worth a structural change to the history. Candidates are cheaper travel searches (workers manage about 190 a second, and settlement through year 500 wants them faster), array-based decade steps for trade pairs, food trade and provisions, and a smaller census. A frontier-ordered search queue was tried and did not help. Profile seed 9022 in one process (`WORLDWRIGHT_WORKERS=1`) and with workers. Keep the saved history byte-identical unless the creator agrees otherwise. Then return to people groups: decide whether the generator records descent, identity and marriage mixing as a layer that changes no decisions.

## Where to start

`worldwright/history/core.py` chooses candidate sites in `Terrain.find_candidates` and holds the decade loop. `worldwright/history/founding.py` holds what each village knows, scouting, founding and island voyages. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds, and `--baseline` compares with an earlier run. The people-group trial code in the untracked `experiments/people-groups/` subclasses the founding history.
