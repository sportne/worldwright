# Next session · Reviewing the living atlas

Every region runs a thousand-year history. Overland scouts, woodland pioneers and well villages fill most land, and every place records the peoples it descends from and identifies with. Crowded frontier villages raid places of other peoples, seize hamlets and drive small places to flee, and abandoned sites can be settled again after 20 years. Epidemics travel with trade and people, and each history has one great plague with recurrences. A world takes about 28–45 seconds to generate. [Research record](research/record.md#thousand-year-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> Generate fresh atlases for review seeds 2129, 26319 and 48504 and ask the creator what draws them, the priority 1 open question. The history now has peoples, raids, resettlement, epidemics along routes and a great plague, none of which the creator has reviewed in an atlas. Note what the atlas cannot yet show, such as raids, plague waves and peoples over time, and ask which to add. Then pick up the creator's next priority from the open questions and backlog: new peoples, feuds and alliances, plague that leaves lasting marks, or generation time.

## Where to start

`worldwright/history/disease.py` holds epidemics and plague, built on raids in `conflict.py`, peoples in `peoples.py` and the founding history in `founding.py`. `worldwright/atlas-history.js` draws the history in the atlas. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds.
