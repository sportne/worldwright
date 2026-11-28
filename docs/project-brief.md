# What a Worldwright world is for

Worldbuilding is an end in itself. A successful seed should give someone a place they want to explore, draw, describe, or ask questions about. A gulf separating two fertile valleys or a settlement above a difficult pass can suggest a journey before anyone writes a quest.

## Established objectives

- Generate objective geography from a seed and a small set of meaningful controls. Start with physical geography and a read-only 2D atlas. A CLI and a configuration file are sufficient.
- Save a resolved world that other tools can inspect. Worldwright owns the course of a river. A consumer such as Wayscribe owns what a traveller has observed, how uncertain their survey is, and what they share. Other consumers might produce an encyclopedia, a tabletop setting, or a navigable landscape.
- Guide generation using geographic processes, placement heuristics, and reusable authored material. Separate hard validity checks from preferences. A route referring to a missing crossing is broken. A remote village may be exactly the place someone wants to visit.
- Make reproducibility a documented property of particular generator, configuration, and content versions. Preserve outputs and keep unrelated stages independently seeded. Ordinary generation must work offline without any language model.
- Derive local terrain detail from the world seed and world coordinates. With the same terrain settings and generator version in the supported environment, revisiting a location must reproduce its elevations. Adjoining patches must agree at shared coordinates whichever patch is generated first.

## From terrain to inhabited places

Physical geography may include relief, coasts, drainage, climate, vegetation, resources, and barriers to travel. Continental structure and the terrain under a walker's feet pose different sampling problems. The survey examines how they can agree at a river mouth, saddle, or shoreline.

Worldwright should preserve the biome distinctions its geography supports, including tropical rainforest where warmth and moisture permit it. The resolved world should retain each area's biome identity and the climate values used to assign it. A game can map hot desert and cold desert to one desert biome and share an asset set across them. An atlas of the same world can distinguish the two, and a survival system can still use their different temperatures. Each consumer chooses its own grouping. The five land classes in the first temperate trial are a starting point for that setting.

Later placement should draw on those fields. A fishery needs access to suitable water, a mine to a resource, and a bridge to viable approaches on both banks. A fort might overlook a pass. Treat local fertility, connectivity, and preferred spacing as setting-dependent influences. A settlement's economic role, location, and history should survive a renderer choosing a different collection of buildings.

| Concept | Example | What a consumer can rely on |
| --- | --- | --- |
| Entity or point | Village, shrine, trailhead | Identity and location, with a footprint when known |
| Continuous feature | River, road, mountain trail | Ordered geographic course. Traversability depends on the feature and mode of travel. |
| Area | Watershed, forest, cultural territory | Spatial extent, possibly overlapping other areas |
| Discrete link | Portal or abstracted ferry journey | Connected endpoints, possibly in separate spaces. Intermediate terrain traversal is optional. |
| Route | A commercial itinerary | Ordered, oriented uses of physical paths and discrete links. Several routes may share one road. |

## From places to lore

The next inhabited-world experiments start a history from the landscape, resources and an initial population. Over time the history should determine where settlements form, which grow into towns or cities, which lose people, and what abandoned sites remain to explore. Local productivity, migration, investment, trade and occasional shocks should be able to alter those outcomes. The four-phase atlas provides a comparison. The duration of a history, its economic rules and the criteria for a town or city remain experimental.

A reusable settlement layout might host a refugee community, a former mining village, or a declining religious center. Select identities and events by their requirements, bind them to existing people and places, and record their consequences. A shared founder or disputed crossing can connect several locations. Preserve an event separately from a chronicle, rumor, or belief about it, including who makes the claim when known.

Begin future lore work with curated, prepackaged modules and structured compatibility rules. Development-time AI assistance can produce material for human review. Optional local model generation could later supply occasional names and inscriptions or, at higher settings, larger histories. It would receive relevant facts, satisfy the same requirements, fall back to the library, and save the accepted result. Its setting should have no effect on mountains and rivers.

## Working hypotheses and sequence

Python is the expected starting language. Native kernels, another language's generator, a raster, a mesh, and a mixture of representations are all candidates. Extent, land fraction, ruggedness, and climate are potential physical controls. Civilization density, historical change, and supernatural prevalence belong to later experiments. Keep a parameter only if its effect is legible across seeds.

| Milestone | Intended outcome |
| --- | --- |
| 0 — Establishment | Research, visual evidence, open decisions, and a proposed comparison |
| 1 — Physical geography | Seeded physical worlds that can be inspected in a readable atlas |
| 2 — Entities and infrastructure | Contextual placement of places, resources, and connections |
| 3 — Modular lore | Compatible identities, shared histories, and attributed accounts |
| 4 — 3D realization | A downstream compiler realizes selected world data as explorable terrain |

The sequence is provisional. Interactive editing, feature locking, selective regeneration, more extensive historical simulation, multiple spaces, and optional local models remain future possibilities. The offline regional atlas includes relief, ordinary water, annual climate and detailed or grouped biomes. Compact adventure-scale terrain remains a separate research preset. See the [milestone review and proposed next increment](milestone-1.md#after-the-compact-world-trials).
