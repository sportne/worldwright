# Next session · Letting kingdoms mature

Every region runs a 1,500-year history. Overland scouts, woodland pioneers and well villages fill most land, and every place records the peoples it descends from and identifies with. Crowded frontier villages raid places of other peoples, seize hamlets and drive small places to flee, raided places avenge raids or settle them, and abandoned sites can be settled again after 20 years. Epidemics travel with trade and people, each history has one great plague with recurrences, and heavy traffic wears roads between towns. A world takes about 40–70 seconds to generate. [Research record](research/record.md#settlement-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> Ore no longer simply runs out, and epidemics are fevers or a pox that becomes endemic in large linked populations (`ore_changes` in `worldwright/history/core.py`, `outbreaks` in `worldwright/history/disease.py`, and the ore, immunity and disease kinds trials in the research record). The trial seeds with wetlands are in `runs/people-groups/wet`. Roads are recorded from each history's traffic and drawn in the atlas, without changing travel costs (`worldwright/history/roads.py`, and designs 27 and 28 in the research record). Raided places hold grievances that end in revenge, settlement or a polity's peace (`feuds` in `worldwright/history/conflict.py`, and the feuds trial in the research record). Continue with alliances between polities.

## Where to start

`worldwright/history/polities.py` holds polities, built on disease in `disease.py`, raids in `conflict.py`, peoples in `peoples.py` and the founding history in `founding.py`. `worldwright/atlas-history.js` draws the history in the atlas. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds.
