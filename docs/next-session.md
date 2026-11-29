# Next session · Letting kingdoms mature

Every region runs a 1,500-year history. Overland scouts, woodland pioneers and well villages fill most land, and every place records the peoples it descends from and identifies with. Crowded frontier villages raid places of other peoples, seize hamlets and drive small places to flee, and abandoned sites can be settled again after 20 years. Epidemics travel with trade and people, and each history has one great plague with recurrences. A world takes about 28–45 seconds to generate. [Research record](research/record.md#thousand-year-histories) · [Open questions](open-questions.md) · [Backlog](backlog.md)

## Copy-ready prompt

> The history now runs 1,500 years, and polities include squared battle odds, submission, vassal seats and longer reach in kingdoms (`worldwright/history/polities.py`). By year 1500 the benchmark seeds hold 25–34 kingdoms and empires, with the largest polity at 128–136 places. Generate fresh atlases for review seeds 2129, 26319 and 48504 and review them with the creator. Generation takes 45–68 seconds and history files reach about 37 MB, so ask whether either needs work.

## Where to start

`worldwright/history/polities.py` holds polities, built on disease in `disease.py`, raids in `conflict.py`, peoples in `peoples.py` and the founding history in `founding.py`. `worldwright/atlas-history.js` draws the history in the atlas. `tests/benchmark.py` times generation and summarises outcomes on fixed seeds.
