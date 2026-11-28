# Milestone 1 — Generate a regional atlas

The first offline increment is available. [Commands, resolved data and evidence for the three review regions](regional-atlas.md). The original rationale and review criteria follow.

The first useful release should let someone enter a seed, open a map, and find a place they want to explore. The first working increment should do that from one offline command. Start with elevation, coastlines, drainage basins and connected rivers. Keep the atlas read-only.

## First increment

1. Use the pinned Mapgen4 relief source for the first offline generation command. Keep Noise as a comparison during development. Keep the existing regional extent and one documented preset for the first run. Expose the seed and output directory. Add further controls once their effects can be demonstrated across seeds.
2. Write a resolved region with the effective settings, generator version, bounds, horizontal and vertical units, elevation and water layers, and directed river reaches with consistent junction and outlet identifiers. A small manifest, numeric arrays and a reach table are sufficient for the first version.
3. Render an atlas from those saved files. A reader should be able to find a divide, follow two tributaries to their junction and see where the combined river drains. Keep the raw relief and drainage-conditioned elevations distinguishable so a large artificial fill remains visible in the measurements.

## Why start here?

The original three-way rankings imply three preferences for Noise, three for Mapgen4 and two ties between them. In the fresh blind eye-level review, the creator chose Mapgen4 on all three tested seeds (601–603). Pair 1 initially leaned toward Noise overhead. The intended experience includes exploring the terrain on foot, so the ground preference warrants starting with Mapgen4. Pairs 4–8 are unscored. Noise offers a short Python implementation. Mapgen4 supplies a mesh, mountain constraints, rainfall and a native river network. A common atlas can compare their relief while hiding differences in those other capabilities. Avoid making raster-derived rivers mandatory for every future source. Keep the awkward seed-41 Noise trench as a regression case whichever source starts the atlas. Original ballot (workspace `experiments/regional/README.md`) · Dedicated finalist ballot (workspace `docs/research/finalists-review/README.md`) · Moving the confluence (workspace `docs/research/local-terrain/seed-41/README.md`)

A raster supplies a simple elevation field and a readable atlas. A small directed network preserves river identity across renderings. Those two representations answer the immediate need. A native mesh could earn its place later if it consistently gives better river and valley geometry. The current 512 km extent is a comparison default. World size and terrain exaggeration can be revisited when a concrete use case calls for them.

## How to judge the milestone

- **Reproduction.** In the pinned environment, regenerating the same seed and effective settings produces the same numeric layers and reach identities. Rendering the saved region a second time requires no generation step.
- **Water.** Every directed reach connects to its recorded downstream reach or a declared terminal. Exercise a simple bowl with an outlet and retain at least one real-seed case with substantial depression filling. Inspect what the atlas depicts at each before deciding how much lake behavior to include.
- **Creative review.** Use seed 41 as a known case and two previously unseen seeds selected before generation. Can the creator point to places worth exploring and explain what in the geography drew them there? Preserve one unconvincing region alongside the favorites. A navigable pass can be subtle. Recognizability from a single viewpoint is a separate quality.

After the first increment, use the new atlases to decide which addition would most improve the worlds: better relief and valleys, explicit lakes and spillways, or climate and biomes. The walk previews remain available when an atlas raises a question about a particular place. The creator found movement and familiar-sized rocks helpful for depth, though the tested saddle still did not stand out. Walking review (workspace `docs/research/local-terrain/seed-41/walk-review/reveal.md`)

## After the compact-world trials

**Available in the generator.** One offline command produces a seeded 512 km regional atlas with saved relief, coasts, ordinary-flow rivers, lake storage and spill connections. The same files reopen in a separate rendering step. Islands, passes, a depression and a mountain-ringed valley drew interest in the three-region review.

**Demonstrated in research runs.** On seed 9001 the creator preferred the 5× latitude gradient and warm coastal forest. Moisture and classification experiments moved habitat boundaries, including distinctions a consumer could group under one forest type. Compact worlds with a 20 km diameter showed how a different catchment and local bed geometry affect journeys. A downstream compiler could use those resolved dimensions, while its own movement and presentation determine how the crossing feels. The compact generator and local terrain previews remain separate from the regional CLI.

On compact seed 20001, the earlier valley cut lowered a hillside by 99.2 m. Applying just the needed river-floor displacement to neighbouring ground preserved that hillside but left the original headwater in a closed lake at ordinary flow. Keeping two 39 m cells of the earlier terrain on either side of the river guide restored the route to the same sea outlet, with all five original lateral tributaries joining. This version lowered terrain by up to 43.7 m and changed 7.64 km², compared with 3.35 km² in the earlier cut. The creator selected the protected channel as the default for deliberate valley shaping after this single-seed trial. The working default for the next atlas increment is to follow existing drainage.

**Delivered regional climate increment.** The CLI saves the seeded annual climate, 11-class biome catalogue and detailed biome IDs. The atlas displays temperature, moisture, detailed biomes and three broad families. Seed 9001 reproduces the reviewed 5× climate, warm forests, full moisture field and water mask. Seeds 9003 and 9004 were selected before viewing. Ordinary water and habitats both use the seeded wind-driven rainfall. A repeat 9001 run produced identical resolved files and atlas. The remaining creative question is which habitat transitions suggest a journey. [Atlas controls and comparison](regional-atlas.md#annual-climate-and-biome-maps)

**First inhabited-world experiment.** Use the saved fields to place two settlements with different geographic reasons to exist, then look for a plausible continuous route between them. Begin with the settlement and route work in the [prior-art survey](research/survey.md#settlement-connections-and-lore). Review the sites, approaches and intervening terrain on the atlas before choosing placement rules for the engine. Local ground checks become useful where a proposed crossing, pass or settlement footprint depends on them.
