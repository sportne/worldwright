# Milestone 0 research record

**Decision to support.** Which two or three physical-geography approaches deserve a regional trial, what evidence would distinguish them, and what information must survive for a downstream consumer? Implementation language and licensing convenience alone cannot answer the creative question.

## Discovery and checks performed

| Pass | How the search widened | Evidence preserved |
| --- | --- | --- |
| Whole generators | Started with WorldEngine, Azgaar, Mapgen4, Here Dragons Abound, and the PCG textbook. Followed WorldEngine into PlaTec and its current binding, Mapgen4 into its dual mesh, predecessor and spherical experiment, and the cartography blog into path labeling and its separately published compass project. | [Generator assessments](research/survey.md) and [license evidence](research/reuse.md) |
| Terrain and GIS | Traced hydrology-first terrain and uplift/erosion papers to drainage routing, depression hierarchies, research implementations, Landlab and Fastscapelib. Compared those tools with cheap relief synthesis. Checked raster coordinate conventions and scale-dependent representations. | [Methods catalogue](research/survey.md) and [scale analysis](research/architecture.md) |
| Life on the map | Read climate classification, terrain-aware roads, settlement interest maps, contextual lore assembly, and expressive-range evaluation. Looked for methods with identifiable inputs that geography could supply later. | [Climate, placement and lore](research/survey.md) |
| Runtime and reuse | Followed repository histories, implementation files, public package metadata and license files. Checked a chunk-based game generator, clipmaps, and the published Landscape import constraints. | [Reuse notes](research/reuse.md) and [consumer tradeoffs](research/architecture.md) |
| Empirical check | Built a pinned whole-world CLI. Compared two raw terrain sources across three seeds, added a water-level control, reopened a serialized world, and repeated the generators in fresh processes. | Maps, measurements, commands and limitations (workspace `experiments/relief/README.md`) |

## Reading the evidence

**Observed** means an output, hash, metric, or visual property inspected in this workspace. **Source-inspected** means a particular implementation or license was read. **Reported** denotes a paper, manual, author demonstration, or package claim. **Proposed** denotes a design inference or experiment. Repository tip dates are observations on 2026-11-27, not guarantees of maintenance or compatibility.

The survey favors primary sources, specific revisions for implementation findings, and measured work where it could change a decision. The sample is purposive. It covers independent approaches and downstream needs without attempting a systematic literature review. Only WorldEngine, PyPlatec, and the noise control were executed. The other implementations' speed, aesthetic quality across seeds, and integration effort still need comparison. The experiments use public material and synthetic worlds.

## Handoff

The record above describes the initial discovery phase. The regional blind review and local terrain experiments followed it. The current checklist (workspace `docs/research/experiments.md`) tracks their results, outstanding experiments and the next creator decision.
