# Next session · Conflict between peoples

Every region runs a thousand-year history. Overland scouts, woodland pioneers and well villages now fill most land, and every place records the peoples it descends from and identifies with. Peoples hold compact territories with sharp identity frontiers, and they change no decision yet. A world takes about 27–46 seconds to generate. The creator wants conflict, and later disease and plague, as drivers of migration and population loss. [Research record](research/record.md#thousand-year-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> Design a first conflict trial between peoples. Check prior work first: models of violence at poorly defined group boundaries (Lim, Metzler & Bar-Yam 2007, already in the record), cliodynamics and frontier theories, raiding and warfare in agent-based settlement models, and refugee movement. Propose a rule whose first effects are deaths, displacement and abandonment where peoples meet under land pressure, with refugees moving towards places of their own people. Freeze the design, then run it on seeds 3170, 40411 and 71853 against the current history, preserving failures. Keep disease and plague as the following step.

## Where to start

`worldwright/history/peoples.py` holds the people layer, built on the founding history in `founding.py`. `worldwright/history/core.py` holds the decade loop, migration and abandonment. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds. The people trial code in the untracked `experiments/people-groups/` subclasses the history and can host a conflict trial.
