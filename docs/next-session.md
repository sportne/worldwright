# Next session · Disease and plague

Every region runs a thousand-year history. Overland scouts, woodland pioneers and well villages now fill most land, and every place records the peoples it descends from and identifies with. Peoples hold compact territories with sharp identity frontiers. Crowded frontier villages raid places of other peoples, seize hamlets and drive small places to flee, and abandoned sites can be settled again after 20 years. A world takes about 27–46 seconds to generate. The creator wants disease and plague, like conflict, as drivers of migration and population loss. [Research record](research/record.md#thousand-year-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> Design a first disease trial. Epidemics today are seeded local hazards that strike whatever places lie in their radius. Check prior work first: network models of plague and epidemics spreading along trade and travel routes (for example the Black Death in Europe), and pre-industrial mortality and recovery after epidemics. Propose a rule where disease reaches places along their active trade and service links, with rare plague waves that cross the region, and freeze it before running on seeds 3170, 40411 and 71853. Compare deaths, migration, abandonment and recovery with the current history, which now includes raids and resettlement, and preserve failures.

## Where to start

`worldwright/history/conflict.py` holds raids, built on the people layer in `peoples.py` and the founding history in `founding.py`. `worldwright/history/core.py` holds the decade loop, migration and abandonment. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds. The people and conflict trial code in the untracked `experiments/people-groups/` subclasses the history and can host a disease trial.
