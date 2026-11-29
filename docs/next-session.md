# Next session · Adopting polities

Every region runs a thousand-year history. Overland scouts, woodland pioneers and well villages fill most land, and every place records the peoples it descends from and identifies with. Crowded frontier villages raid places of other peoples, seize hamlets and drive small places to flee, and abandoned sites can be settled again after 20 years. Epidemics travel with trade and people, and each history has one great plague with recurrences. A world takes about 28–45 seconds to generate. [Research record](research/record.md#thousand-year-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> Ask the creator whether to adopt polities into the generator: districts of half a day, provincial seats in towns, settled succession and war under pressure, with war charged to fighting places (polity trials 3 and 4, `experiments/people-groups/polity3.py` and `polity4.py`, designs 17 and 18). Kingdoms average about 60 years because small one-seat kingdoms flicker, but those with ten or more seats last about 140. Also undecided: coalitions and conquest from conflict trial 4. If polities are adopted, decide what the saved record and atlas show: polity membership by decade, capitals, seats and kinds, and whether to label only kingdoms with several seats.

## Where to start

`worldwright/history/disease.py` holds epidemics and plague, built on raids in `conflict.py`, peoples in `peoples.py` and the founding history in `founding.py`. `worldwright/atlas-history.js` draws the history in the atlas. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds.
