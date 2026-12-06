# Backlog

Things to look into later, in no fixed order. Each entry says what is open; what is done is in the [research record](research/record.md). When one is picked up, check prior work first.

## Climate and biomes

- **Wide climates.** Arid, tropical and cold worlds are adopted, each keeping a temperate edge. Open: whether the temperate preset should take Holdridge moisture demand, whether a seed should vary each climate's centre, and true polar desert, which the cold climate leaves mostly to the sea.
- **Wetlands.** Since the floodplain correction, wetland covers 8–11% of land on the benchmark worlds, mostly swamp along stream valleys. On the cold seed 41 swamp took a fifth of the farmable mixed forest and cut households in 1500 by 18% across ten founder draws. Draining wetland for farmland is open.
- **Tropical rainforest and jungle.** Swidden farming lets rainforest hold about 1.4–2.0 households per km². Humid mixed and humid warm forest still cannot be farmed, and founders now seldom start there. What makes a place feel like dense jungle at ground level is open.
- **Seasons.** Seasonal temperature, rainfall and freezing cycles.

## Settlement history

- **Island villages.** Why they stay small and few, and whether isolated places need their own draw or livelihoods beyond fishing.
- **Refuge peoples.** Refuges on marginal ground form peoples that marry among themselves and are adopted. Most stay single hamlets; test whether refuges near each other should share one people.
- **Alliances and disputes.** Alliances, defensive aggregation, tribute paid in food, and political, religious and economic disputes that change who controls land or crossings or interrupt trade. Feuds between places are adopted.
- **Innovation and economic change.** Techniques discovered and spreading between communities, and a once-ordinary resource becoming valuable as a result.
- **Plague and boom–bust histories.** Plague severe enough to empty a region for generations, and wider booms or prolonged declines across several connected towns.
- **Trails into roads.** Roads are recorded from traffic but change no travel cost. Open: roads that make travel cheaper and change who trades with whom, without slowing the history by a fifth or swinging polities.
- **Famine and changing harvests.** Harvest trouble in one place for a set time, land going out of use and coming back, and annual harvests with storage instead of decades.
- **Money, wealth and power.** What money reveals about a settlement's wealth and power, how it shapes migration and labour, and migrants arriving from outside the region.
- **A land that keeps changing.** Sites that change over time once the land is full, why places without wells grow when wells are added, and whether a site that failed should stay empty longer than 20 years.

## Lore and exploration

Lore follows the [modular lore notes](modular-lore.md). Elements in a proposed order:

- **First lore increment.** Situations sifted from the history, three site identities, one shared history and two contradictory claims about one raid, on the six trial worlds, with a consistency check and a name-swap check. Tried as design 41: consistent and checkable, but feud chains need far stronger selection and mining villages need competing modules. Design 42 added founding lineages, great dyings, hunger years, lost villages and ore finds, kept only notable situations, and drew modules from competing groups. Design 44 told great famines across the places a drought struck, and design 45 merged overlapping droughts and gave each famine a distinct name, ranked by what sets it apart (design 46). The creator steered these changes and read the latest samples without further comment. Generator 14 writes this lore beside every history.
- **Political and sacred memory.** Rulers, conquests, rebellions that threw off a lord, and holy places are what annals and traditions most often keep. Lore needs a usable record of polity membership and leaders, and belief from the claims layer. Proposed: reigns, houses and battles recorded without changing any outcome, and the lore they enable, in [political and sacred memory](political-memory.md).
- **Place-lore.** Stories that explain the names of landmarks such as hills, fords, springs and rocks, which need named features from the geography.
- **Lore file for downstream tools.** Generator 14 writes `lore.json.gz` with typed references and a declared vocabulary, and a standard-library reader recovers places, figures, entities and claims from it. Library 2 gives a gone refuge's claim to a people that still lives, or forgets it, and keeps lineages as their situations and each place's parent instead of as descent claims, which had been half of all claims. Library 3 names every place and people.
- **Claims that age.** Detail within living memory, origins kept and the middle forgotten, survival only through carriers such as a site, shrine, origin or feud, and mysteries where no claim survives or claims conflict.
- **Figures and slots.** Figures the history does not record, and slots for names, epithets, deities, agents, artifacts and wording, each with its own provider and seed so a consumer can swap the details along a path.
- **Naming languages.** Library 3's provider tongues-v1 gives each founding people a language from a seeded sound inventory, syllable shapes and spelling, and each refuge people a daughter of the language of the people it fled, by regular sound changes. It names every place in its founding people's language, every people and figure, and each famine after its worst-hit place, uniquely within a world. Each language has fixed words for 24 meanings, such as hill, river, hold, green and north, which a place name uses only where they are true of the place, from the layers and the history. Provider tongues-v2 ([design notes](languages.md)) dates it all: each language has separately seeded sounds, vocabulary and grammar, takes a sound change every two or three centuries and replaces about 2% of its words a century, and gains words for its first raid, war, overlord, famine, plague, mine, market and city, coined from its own words or borrowed from the other party. A place name is formed in its founding year and ages with its people's language until the place changes hands or is abandoned. A quality score of seven measures, including word endings and whether spelling reads back, picks the best of four sound systems. Sound changes keep words sayable, varied and distinct. Each grammar also has tense, pronouns and cases for "to" and "at", and `worldwright/lore/translate.py` translates simple curated English into any language. Open: whether names read well enough, a deep common ancestor for the founding peoples, and myth-driven words once claims age.
- **Supernatural levels.** None, magical realism and high, varying by place, and at high the reinterpretation of an event such as a plague, a hamlet dying out or a desert without changing its outcome.
- **Located entities.** Shrines, treaty stones, ruins, cairns and named landmarks, each placed where its requirements hold, at the regional scale and later under a walker's feet.
- **Customs and institutions.** Customs, beliefs and institutions derived from the history, such as in-marriage among refuge peoples, feud settlement, tribute and centres of worship.
- **Rendering.** Prose from authored text grammars keyed to claims and entities, with an optional model as a provider.
- **Ground-level exploration and 3D realization.** How different biomes feel to travel through, whether some terrain needs exaggeration, and how a downstream game turns the resolved world into an explorable landscape.
