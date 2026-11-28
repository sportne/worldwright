# Next session · How far villages look on seed 9022

In the founding-choice experiment, every crowded village chose among staying, a nearby site, and a longer expedition of up to 171 travel units. The same rules applied to the island and the mainland. The history matched the control through year 340. From year 350, longer journeys settled the eastern highlands, which stayed empty in the control.

By 770 the mainland within the sponsor's reach was full. Village 130926 then sent eight households to island shore 208810. They lived by fishing and had grown to 10.3 households after 50 years. Three more island villages followed, and all four were still occupied in year 1000. The 171-unit reach and the lack of a protected reserve shaped that result. [Founding choice results](research/settlement-dynamics.md#founding-choice-on-9022)

The regular generator now runs this history on every new region. Its atlas moves through the history a decade at a time. The variants below stay in the research experiment until reviewed. [Atlas settlement history](regional-atlas.md#settlement-history)

## Copy-ready prompt

> Test how sensitive the seed 9022 founding-choice result is to what villages know and keep. Use the frozen founding-choice rule as the treated baseline and the nearby-service-demand history as the control. Run matched variants that change one setting each: a 114-unit reach, a 0.25-per-household protected reserve after departure, and a reach that only extends along routes the sponsor has used for trade or services. Freeze the variants before running them. For each, report the first changed decision, the year the mainland within reach fills, whether and when anyone chooses the island, and why. Show the maps side by side with the baseline. Keep the change in the research experiment.

## Resume or reproduce

In the existing workspace, start from `runs/founding-choice/9022/choice.json`, `summary.json` and `design.md`. The choice hook is `ChoiceHistory.new_settlements` in `worldwright/history/founding.py`. It evaluates the control rule on the same state every decade. The ledger records where the two rules first diverge.

The archived research histories use the Node-generated seed 9022 region in the workspace folder `runs/regional-clusters-input/9022`. Generator version 7 builds relief in Python, so a fresh `generate` makes a different 9022 terrain. Then the archive checks in these commands stop before running. To rebuild the archived inputs from a fresh checkout, check out revision `72465d1` or earlier and follow its terrain setup, which needs Node. Then run these commands from the repository root with the Python 3.12 environment active.

```powershell
python -m worldwright generate --seed 9022 --output runs/regional-clusters-input/9022 --no-open
python -m experiments.living_history --seeds 9022
python -m experiments.service_history --seeds 9022 --modes new
python -m experiments.founding_choice
```

Each step writes its local inputs or outputs under `runs/`. The founding-choice run takes about five minutes.

The history model lives in `worldwright/history/`, and the `experiments/` modules are thin research commands around it. After the move, the service-demand, funded-expedition and founding-choice histories reproduced their archived outputs byte for byte. The combined living history matched in every census. One event, a route opening in year 310, lists its two endpoints in the opposite order unless all four branches run in the same process. The original code behaves the same way. Omit `--branches` to reproduce the archived `both.json` exactly.
