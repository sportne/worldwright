# Next session · Founding choices on seed 9022

The regular regional atlas saves four settlement phases with livelihoods, households, trade, trails and roads. The decadal histories run separately as offline research. [Atlas commands and phase rules](regional-atlas.md#settlement-history)

In the funded expedition, village 139530 sent eight households to island cell 208810 in year 840. It paid 23.79 provision equivalents and kept its required reserve. The fishing settlement reached 10.3 households by year 890 without imports. The funding could only be spent on an island expedition, so this establishes that the voyage was affordable and the shore could sustain a settlement. [Funded trial and earlier coastal dispersal research](research/settlement-dynamics.md#funded-expedition-on-9022)

## Copy-ready prompt

> Work with a GPT-6.2 Sol subagent at high reasoning effort for the bulk of the work. Run a matched founding-choice experiment on seed 9022, using the nearby-service-demand history as the control and the funded island expedition as a benchmark. Let a village choose among staying, sending a group to a nearby site, and funding a longer expedition to any feasible destination. Give mainland and island sites the same eligibility and funding rules. Use only sites and prospects it could know at the time. Define how sites become known and freeze the decision rule before comparing the runs. Evaluate nearby and longer options in the same decision before committing settlers or provisions. Let staying win when the available options are weak or unaffordable.
>
> Keep the resolved geography, founders, hazard schedule and other economic rules fixed. Hold shipment and settlement survival rules constant after departure. Record what each sponsor knew, the stay/near/far alternatives and why the winner beat them. Check agreement with the control before the first changed decision and reconcile households, supplies and the retained reserve at departure. Show the control and choice maps side by side. Say whether anyone chooses the island. If they do, follow the sponsor and new village for 50 years. Otherwise show the island’s strongest bid and what won instead. Save the parameters, source and input hashes, ledger and a small map for review, including a declined or failed option if one occurs. Keep the change in the research experiment.

## Resume or reproduce

In the existing workspace, start from `runs/service-history/9022/new.json` and `runs/funded-expedition/9022/summary.json`. The latter includes the decision screen and budget. The sibling `design.md` records the trial rules and `expedition-map-comparison.png` shows the matched geography. The founding hook is `History.new_settlements` in `experiments/living_history.py`. The benchmark in `experiments/funded_expedition.py` runs that ordinary hook before it screens for a voyage.

From a fresh checkout, complete [terrain setup](regional-atlas.md#one-time-setup) and run from the repository root with the Python 3.12 environment active.

```powershell
python -m worldwright generate --seed 9022 --output runs/regional-clusters-input/9022 --no-open
python -m experiments.living_history --seeds 9022 --branches both
python -m experiments.service_history --seeds 9022 --modes new
python -m experiments.funded_expedition
```

Each step writes its local inputs or outputs under `runs/`. Regenerating the atlas in the review environment reproduced all 13 physical layers and the river file. Its `world.json` records a newer generator version, so use the manifests written by the fresh run for its input hashes.
