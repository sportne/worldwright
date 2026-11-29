# Next session · People groups and in-group ties

Every region runs a thousand-year history. Villages know the sites near themselves, their trading partners and the islands they have heard of. Islands are discovered by drift landings, exploring voyages and trade news, and are settled late and sparsely. The creator next wants people groups: in-group and out-group ties that can lead to conflict and make some groups choose isolated places on purpose. [Research record](research/record.md#thousand-year-histories) · [Backlog](backlog.md)

## Copy-ready prompt

> Start on people groups in the settlement history. Check prior work on how group identity is modelled in settlement and migration histories and how it relates to conflict and to people choosing isolated places. Then propose a minimal design that shows how strongly people identify with each group and how close groups feel to one another. A group could follow from descent from the five founding groups and from mixing when households migrate. Keep the design small, and treat conflict itself as a later step. Freeze the design before running it on three seeds chosen before generation. Report how groups spread and mix over 1,000 years and where they meet, and what the atlas could show. Record what was learned and decided in `docs/research/record.md`.

## Where to start

`worldwright/history/core.py` holds the decade loop, households, migration and abandonment. `worldwright/history/founding.py` holds founding and island discovery. Every place records which place founded it. Migrating households currently carry no identity. A region saved by `python -m worldwright generate` contains the full history in `history.json.gz`, and `tests/benchmark.py` times generation and summarises outcomes on fixed seeds.
