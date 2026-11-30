# Next session · Letting kingdoms mature

Every region runs a 1,500-year history. Overland scouts, woodland pioneers and well villages fill most land, and every place records the peoples it descends from and identifies with. Crowded frontier villages raid places of other peoples, seize hamlets and drive small places to flee, and abandoned sites can be settled again after 20 years. Epidemics travel with trade and people, and each history has one great plague with recurrences. A world takes about 35–55 seconds to generate. [Research record](research/record.md#settlement-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> Wetlands are adopted: marsh and swamp on floodplains, filled hollows and coastal levels, with fen fever (`worldwright/climate.py` `wetlands`, wetland trials 1 and 2 in the research record). Continue with the next backlog items the creator chose for depth: trails that become roads with traffic, then alliances and feuds between polities. Check prior work, then draft a frozen trial for roads, run it on seeds 3170, 40411 and 71853 against the current generator, and preserve failures.

## Where to start

`worldwright/history/polities.py` holds polities, built on disease in `disease.py`, raids in `conflict.py`, peoples in `peoples.py` and the founding history in `founding.py`. `worldwright/atlas-history.js` draws the history in the atlas. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds.
