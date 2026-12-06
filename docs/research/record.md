# Experiments, findings and decisions

A short record of the completed work. Each entry says what was tried, what it showed and what was decided. The detailed write-ups, scripts and run outputs are in the git history. Revision `a1acbc1` has the experiment code and notes up to the funded expedition. Revision `72465d1` adds the founding-choice trial and the last Node-based generator.

## Physical geography

**Terrain source.** Three sources were compared across several seeds: WorldEngine with PyPlatec plates, a short Python noise generator, and Mapgen4. In a blind eye-level review the creator chose Mapgen4 on all three seeds (601–603). *Decided:* use Mapgen4's relief and wind-driven rainfall for a 512 km region at 1 km cells. Store a raster plus a directed river network, and keep the raw relief separate from the drainage-filled surface.

**Relief in Python.** Mapgen4 first ran through Node. The same algorithms were then rebuilt in Python, without aiming for bit-identical output: land shape, Poisson-disc mesh, peak-distance mountains, upwind rain, drainage carving and the ridge/valley raster. The land-shape grid matched Mapgen4 exactly for seed 9001. On seven seeds, land and sea agreed on 98.5–99.9% of cells and rainfall on land correlated at 0.97–0.99. Individual peaks shifted. 32-bit rainfall upset a closed lake's water budget, so rainfall is kept in double precision. *Decided:* generator version 7 uses `worldwright.mapgen`, needs no Node, and gives new terrain for old seeds. The whole project stays under the MIT License. The module header credits Mapgen4, `@redblobgames/prng` and `simplex-noise`.

**Water.** Ordinary runoff from the rainfall fills natural pits by the Fill–Spill–Merge method, using the lowest pass between catchments, with one-year lake retention. Rivers are drawn from 128 km² of contributing area. The water budget is checked to close. Seed 41's depression held a 4 km² lake that the native mesh showed draining through a narrow channel the 1 km grid misses. A fuller preset was specified but not built: a 100 m grid, dry and wet states, and channel beds and banks. *Decided:* keep the 1 km ordinary lakes and follow natural drainage, with no artificial sills.

**Climate and biomes.** On seed 9001 the creator preferred a 5× north–south temperature gradient and warm forest from 18 °C. Moisture supply at 75%, 100% and 125% gave forest on 55%, 74% and 80% of land. Tuning cutoffs moved many detailed biome boundaries but few family boundaries. *Decided:* one temperate preset with fixed cutoffs, 11 detailed biomes and three families. The seed sets central temperature and wind direction.

**Wide climates.** The creator asked for wide variation across worlds and medium variation within one. Holdridge life zones set moisture demand at 58.93 mm a year per degree of biotemperature ([Holdridge life zones](https://en.wikipedia.org/wiki/Holdridge_life_zones)), 648 mm at 11 °C, close to the preset's 650. Whittaker's diagram puts desert below about 250 mm of rain, taiga and tundra below about 3 °C, and tropical rainforest at 20–30 °C with 2,500–4,500 mm ([summary](https://www.ebsco.com/research-starters/earth-and-atmospheric-sciences/biomes-definitions-and-determinants)). Treelines follow a growing-season mean of about 6.4 °C ([GMBA](https://www.gmba.unibe.ch/services/tools/treeline_definition)), which an annual mean cannot see, so the lowland treeline at −8 °C is an assumption. A frozen trial (design 30) regenerated seeds 3170, 40411 and 71853 from relief at 3457db1 under six climates: the generator, a temperate climate under the new rules, and arid (24 °C at the centre, rain × 0.25), tropical (27 °C, rain × 2.5, gradient × 2), cold (−4 °C, rain × 0.6) and polar (−12 °C, rain × 0.4). Rain was scaled before runoff, so rivers and lakes followed. New rules used Holdridge demand and added hot and cold desert, savanna, tropical seasonal forest, tropical rainforest, taiga, tundra and polar desert; mountains above 1,000 m kept the alpine rules. Livelihoods were unchanged, each new biome acting as its nearest existing one. Biome shares were previewed on 3170 before the design was frozen; the design was not changed.

- Each climate formed its biomes: desert on 73–82% of land in arid, savanna and tropical forest on 91–94% in tropical, taiga and tundra on 91–93% in cold, tundra and polar desert on 83–87% in polar. Within each world, land spanned 12–14 °C between the 5th and 95th percentiles, 8–9 °C in tropical worlds with their gentler gradient, and two or three biome families: medium variation, as asked.
- Arid worlds had no site a founding group could use, so no history began: crops need moisture 0.85 and grazing 0.5, and 95% of land was below 0.31. In cold and polar worlds the five founding groups lived on fishing alone and barely grew, 61–82 households in 1500, except 2,154 in 111 places on cold 71853. Of tundra and polar desert, 99–100% lay more than 8 km from any place.
- Tropical worlds held 7% to 14% fewer households than the generator on two seeds and 5% more on the third, after slower early growth. Tropical rainforest held 0.3–0.5 households per km², against 2.4–2.8 in seasonal forest, and drew 22–33% of its food from fishing.
- A failure: under the new rules the temperate climate changed the biome of 50–62% of land and cut households in 1500 by 15–21%, against at most 10% and 10% expected. Holdridge demand falls to its 180 mm floor in cold uplands and rises in the warm south, so moisture ranged 0.45–3.6 instead of 0.64–2.2.

*Learned:* the classification widens worlds as intended, but the livelihoods cannot use dry or cold land at all. Deserts need irrigated farming along rivers or herding on dry steppe; taiga and tundra need hunting, reindeer herding or trapping; without them those worlds stay empty. Holdridge demand also reshapes temperate worlds, so adopting it means revisiting the reviewed preset. Not adopted; awaiting the creator's review.

**Dry and cold livelihoods.** The creator chose livelihoods for both dry and cold land. Desert farming follows rivers: the Nile valley and delta each held roughly 8,000 km² of cultivable land on a floodplain up to about 10 km wide ([Butzer](https://isac.uchicago.edu/sites/default/files/uploads/shared/docs/early_hydraulic.pdf); [UNESCO](https://unesdoc.unesco.org/ark:/48223/pf0000382778)). Rangeland capacity is conventionally estimated from grass production, which rises roughly linearly with rain ([Namibia](https://journals.uair.arizona.edu/index.php/jrm/article/viewFile/8667/8279); [Inner Mongolia](https://agris.fao.org/search/en/records/65e00f594c5aef494fe7d634)). Finnish herding districts hold 0.8–3.3 reindeer per km² ([Rangifer](https://septentrio.uit.no/index.php/rangifer/article/download/840/803/3202)), and the North American subarctic may have held about 60,000 people ([Canadian Encyclopedia](https://www.thecanadianencyclopedia.ca/en/article/aboriginal-people-subarctic)), so northern herding and hunting feed roughly 0.002–0.03 households per km². A frozen trial (design 31) reran design 30's current, arid, tropical, cold and polar climates with three additions:
- river farming: cropland within 1 km of a river or lake on steppe, grassland or desert at 7 °C or more, whatever the moisture
- dry herding: pasture down to moisture 0.15, its food scaled by moisture over 0.5
- northern range: 0.02 food per km² on land below 2 °C, drawn from within 20 km

Before the run, a copy of the site finder with the additions turned off reproduced the generator's 1,526 sites on seed 3170.

- Arid worlds began a history on two of three seeds, with 4,012 and 965 households in 1500, 0.4–2.2% of current; seed 71853 still had no founding site. Against 10–60% expected, and 70% of households within 2 km of a river or lake, only 7–12% were. River farming opened 0.00–0.04% of land, because rain at a quarter left almost no rivers; dry herding opened 60–67% and fed most of the people. Desert stayed 90–100% empty, as expected.
- Cold worlds held 95, 179 and 2,309 households, and polar 89, 97 and 175, against at least 300 and 100 expected. Places peaked at 32–35 households on cold 3170 and 40411, and a place needs 28 households to found another, so camps at the edge of that size seldom spread. On those seeds taiga and tundra places took 74–88% of their food from herding and hunting; on cold 71853, where fishing villages had already spread, taiga places took 15%.
- The current climate gained land on 1.1–2.1% of its area, within the 3% expected, and households changed by −0.4%, −1.3% and +10.5%, one seed past the 10% expected. Tropical changed by −0.6%, +6.8% and +9.3% against design 30, past the 5% expected on two seeds, mostly from river farming in savanna.

*Learned:* the livelihoods work where they apply, but two other limits keep dry and cold worlds nearly empty. Cutting rain everywhere leaves deserts without rivers, whereas desert farming depends on rivers fed from wetter land. Founding needs a place of 28 households, more than a thin herding or hunting camp holds. The creator has since asked that every world keep some land like the temperate preset, which would give deserts such headwaters. Not adopted; awaiting the creator's review.

**Climate windows.** The creator asked that every world keep some land like the temperate preset, with polar worlds allowed a wider span. A frozen trial (design 32) slid each climate away from a temperate edge instead of shifting the whole region:
- arid and tropical worlds ran from about 13.5 °C at the north edge to 30.5 °C, with rain falling to a fifth or rising to 2.5 times towards the south
- cold worlds ran from 11.5 °C at the south edge to −5.5 °C, with rain falling to 0.6 times
- polar worlds took a gradient of 9 instead of 5, running from 11.3 °C to −19 °C, with rain falling to 0.4 times

Rain changed by row before runoff. Moisture demand stayed the preset's at 3–18 °C and followed Holdridge's 58.93 mm per degree only beyond, so temperate land is classed as the preset classes it; the blend is an assumption. Design 31's livelihoods were included.

- Every world held temperate land, at 4–18 °C with ordinary rain: 13–16% in arid worlds, 32–39% in tropical, 20–29% in cold and 7–8% in polar. Land spanned 13–14 °C between the 5th and 95th percentiles, and 21–22 °C in polar worlds, as expected.
- Every history began. In 1500 arid worlds held 130,000–163,000 households, 66–89% of current; tropical 106,000–122,000, 47–74%; cold 19,000–22,000, 8–14%; and polar 5,000–6,500, 3%. River farming opened 2.4–2.8% of arid land, and 89–92% of arid households lived within 2 km of a river or lake, though tropical worlds had 93–95%, so that share does not single out river farming.
- A failure: the worlds lost much of their character. Desert covered only 6–12% of arid worlds against 25% expected, and savanna 39–41%, because the blended demand at 26 °C is 1,120 mm against Holdridge's 1,530 and rain reaches a fifth only at the far edge. Savanna and tropical forest covered 45–50% of tropical worlds against 50%, with humid temperate forest on 24–33% of the wet north. Taiga and tundra covered 48–63% of cold worlds against 50%, and tundra and polar desert 34–40% of polar worlds against 40%, with polar desert at 7–8% against 10%.
- In cold and polar worlds taiga held 0.02–0.04 households per km², fed 23–46% by herding and hunting and the rest by fishing. Tundra and polar desert stayed 99–100% empty, while the temperate edge held most of the people.

*Learned:* a temperate edge gives every world rivers, a starting place and a farming population, and fixes design 31's empty deserts and northern lands. But with a medium span, the edge takes so much of each world that arid and polar worlds no longer look like deserts or polar lands. Stronger contrasts, such as Holdridge demand beyond 18 °C, a steeper rain gradient or a narrower temperate edge, remain untested. Not adopted; awaiting the creator's review.

**One steep cold climate.** Reviewing design 32, the creator accepted about 10% desert in arid worlds and about 10% tundra and polar desert in polar worlds. Cold and polar worlds needed more occupied places and need not be distinct, and temperature might change quickly near the cold land. A frozen trial (design 33) merged them. Sea-level temperature fell from 12 °C at the south edge to 4 °C three-fifths of the way north, then to −8 °C at 85% and −20 °C at the north edge, with rain halving northward; design 32's moisture rules and design 31's livelihoods applied. A second variant let a place whose crops gave under half its food found another with 20 households instead of 28, keeping 12 at home instead of 19. Northern hunting bands were about 25–30 people ([Canadian Encyclopedia](https://www.thecanadianencyclopedia.ca/en/article/aboriginal-people-subarctic)); the profile's shape has no published source.

- Tundra covered 6–8% of land, and taiga 28–36%. Polar desert did not form, because the coldest rows were mostly sea. Temperate land was 28–35%, short of the 30% expected on seed 3170.
- The world held 550–593 places and 39,000–43,000 households in 1500, 17–26% of current, against 600 places expected. That is 25–50% more places than design 32's cold worlds and two to three times its polar worlds, with twice their households.
- A failure: smaller camps changed almost nothing. They added 0.5–2.6% more places against 20% expected, and taiga places rose from 48–79 to 50–87 against twice as many. Of taiga land, 67–73% still lay more than 8 km from a place. Taiga places averaged 12–14 households, below even the smaller threshold, and fed 43–58% on herding and hunting and the rest on fishing.

*Learned:* a steep northern edge keeps most of a cold world habitable and gives about a tenth to tundra. But taiga stays thin because its food, 0.02 per km² at the top of the recorded densities, cannot feed a place large enough to found another; the founding size is not what limits it. Occupying the taiga would need more food from it than the recorded densities give. *Decided:* taiga keeps the recorded density, and the smaller camps rule is dropped.

**Wide climates adopted.** *Decided:* a seed picks temperate, arid, tropical or cold with equal chance. Temperate keeps the reviewed preset; arid and tropical follow design 32 and cold follows design 33's steep profile, each with design 31's river farming, dry herding and northern range, which also apply in temperate worlds. Newer biomes keep their own codes and act as their nearest reviewed biome for resources, travel and wetland. Generator version 8 reproduces all four trial climates exactly on seeds 3170, 40411 and 71853. On the benchmark seeds, which drew arid (9022), tropical (9001) and cold (41), households in 1500 fell from 185,000, 136,000 and 178,000 to 98,000, 78,000 and 50,000. Seed 9001 had no raids. The arid history took 153 s against 65 s; the metal-trade step took three-quarters of it, as in the arid trial worlds. Tropical and cold histories were faster.

**Rainforest swidden.** Seed 9001 had no raids because four of its five founders began in rainforest or humid mixed forest, which could not be farmed. They lived on fishing at 12–25 households, below the 28 needed to found a place, and one people settled 576 of 578 places. The creator asked that rainforest support communities large enough to grow. Shifting cultivation crops cleared forest for a few years and leaves it fallow for much longer; FAO's example of 5 years cropped in 20 gives a cropping share of 25% ([FAO](https://www.fao.org/4/r5265e/r5265e06.htm), [overview](https://en.wikipedia.org/wiki/Shifting_cultivation)). No agreed density per km² was found. Design 34 ran the tropical climate on seeds 3170, 40411, 71853 and 9001 with flat rainforest as wooded cropland at a quarter or a half of a field's yield. Design 35 added, to half yield, either clearing on arrival (a group at an open site with fewer than three open fields clears wooded ones to make three, founders paying from their own stores) or clearing from 8 households instead of 15, a minimum with no recorded source; it also ran the temperate climate on the first three seeds.

- Rainforest held 0.18–0.37 households per km² before, 0.53–0.77 at a quarter and 1.19–1.55 at half, against 2.9–3.3 in tropical seasonal forest. With clearing on arrival it held 1.4–2.0.
- A failure: with swidden alone, one rainforest founder on 9001 stayed at 9–12 households, because a place of 12 households at an open site has no fields to work and never reaches the 15 needed to clear one. Both clearing rules let it grow, to 372 and 472 households in 1000, and three peoples spread on 9001 instead of two.
- Founders in humid mixed and humid warm forest still stalled at 7–25 households under every rule, since those forests are not cropland.
- Tropical households in 1500 rose 18–25% on the trial seeds at half yield and a further 6–22% with clearing on arrival, beyond the 15% expected on two seeds. Temperate worlds kept their places within 1%.

*Decided:* the creator accepted that some environments are too hard for large peoples to grow from. Flat rainforest is swidden cropland at half a field's yield, settlers clear wooded first fields on arrival, and humid mixed and humid warm forest stay unfarmable.

**Founder draw.** Founders were drawn by a lottery over open sites weighted by the square root of starting food: three open fields, pasture, range and fish. A lakeside site in unfarmable forest could win on fish alone and never grow, because fish, pasture and range are fixed while farmland grows as it is cleared. A typical founder site has 500–700 of cropland food within reach, about 5 of fish and about 20 of pasture and range; the stalled forest founders had 16–32 of fish and no cropland. Farming spread from places where crops and herds fed growing villages, while foragers persisted, small, in hard places ([Neolithic Revolution](https://en.wikipedia.org/wiki/Neolithic_Revolution)). Design 36 weighted the draw by farming and herding alone, over the first three start fields or all cropland within reach, and design 37 by all cropland within reach plus pasture, range and fish. Both ran on seeds 3170, 40411 and 71853 in all four climates and 9001 in the tropical climate.

- Before, 7 of 65 founders began without cropland, pasture or range, all in tropical humid forest; every new weighting left none. Temperate and arid founders barely moved.
- Every tropical founder reached 28 households by 1000 and all five peoples spread on every tropical world. Tropical raids rose, from 201 to 574 on 3170.
- A failure: in cold worlds one or two founders on taiga, whose food beyond fish is northern range, stayed small or died out, as the creator accepted for taiga.
- Total potential chose the same founders as cropland within reach on 12 of 13 worlds, since cropland outweighs fish about a hundredfold. Households in 1500 changed by −1% to +14%.

*Decided:* founders are drawn by each open site's food potential, all cropland within reach plus pasture, range and fish. Generator version 9 reproduced design 35's clearing on arrival exactly, and version 10 reproduces design 37. Against version 8 on the benchmark seeds, households in 1500 rose from 98,000 to 101,000 on arid 9022, from 78,000 to 154,000 on tropical 9001 and from 50,000 to 66,000 on cold 41, and raids from 1,576, 0 and 32 to 1,899, 412 and 204. Seed 9001's history took 34 s instead of 20.

**What drew the creator.** On the first three atlases (41, 9001, 9002) islands drew attention first, and fewer islands seemed better. A ringed valley, a possible pass and an unusual depression also invited a journey. No region looked repetitive.

**Walking scale.** Local 2 m patches tested tile seams, terraced banks and river constraints. Sampling the regional mesh at 1 km instead of 500 m raised typical height errors two- to threefold, and even 500 m missed a narrow outlet. On compact 20 km worlds, a valley cut that protected the original channel kept the headwater connected. *Decided:* the regional atlas stays at 1 km. Local terrain, compact worlds and deliberate valley shaping are future work. If they return, use the protected-channel blend for shaped valleys.

## Resources and early settlements

**Mapped copper and quarrying adopted.** Generator 18 uses granite contacts to place copper. Mines and metal workshops persisted across four starts on all three landscapes, including two arid histories with no metal shipments. All twelve quarry histories traded querns. The original tropical increase in epidemic deaths reversed in all three repeat pairs. The arid repeats went the other way, with two exceeding the full control range. The creator adopted quarrying as the default in generator 19 after these trials. [Paired results and repeat instructions](../livelihoods.md#quarrying-with-different-founding-settlements)

**Bedrock in the atlas, copper and quarry trials.** Generator 17 saves bedrock and exposure for every cell. On three benchmark regions the standard economy reproduced generator 16's histories. Copper near granite contacts made 60 cross-unit traces across the three worlds, but more than halved the number of tropical and cold control settlements within mining reach. Both basalt and sandstone supplied querns. Mean shipment distances were 16–34 km, and many outcrops stayed idle. The copper and quarry economies are opt-in. [Comparisons and repeat instructions](../livelihoods.md#trial-settings-and-results)

**Geology on fixed relief.** On the three saved design 53d regions, a seeded bedrock map and an outcrop estimate gave continuous rock units across river valleys and districts whose farms lay far from exposed basalt, the trial's proxy for quern stone. Median straight-line distances from farms with a source on their landmass were 55.0, 73.7 and 70.5 km on seeds 9022, 9001 and 41. Changing only the geology draw gave 16.2, 31.4 and 190.4 km. The cold world's southern farms illustrate both the scope for trade and the risk of treating one material and one draw as representative. The maps are experimental. [Parameters, results and repeat instructions](../livelihoods.md#fixed-terrain-geology-trial-2026-12-06)

**Resource layers.** Fresh water, cultivable land, grazing, timber and fishing are mapped from geography before people arrive. Seeded copper and bog-iron occurrences follow rock and wetness proxies. On seed 9004 every farm and trail sat on cultivable woodland, which made clearing cost matter. A baseline marine fishery barely changed the trade options. *Decided:* these thresholds are working assumptions, not calibrated yields.

**Placement and four-phase atlas.** Trials on 9001–9004 and 9017–9018 placed farms, fisheries, waysides, markets and mines in four undated phases. Trails used by three routes became roads. Village sizes approached the smaller of food and work. A targeted extra founder could create a separate trading district on one seed but not the other. In a fixed-settlement millennium replay, no village reached 75 households. *Decided:* the four-phase atlas shipped as generator version 5 and was later replaced by the dated history. That history moves people between places as well as goods.

## Settlement histories

**Livelihoods.** Five founding groups grew over 1,000 years on seeds 9021 and 9022, compared in four variants. Expanding farmland and mining with smelting each supported far more households than a fixed seven-field limit. Only the two together produced places of city size, at 500 or more households. City-scale growth depended strongly on the assumed local service work. Cutting it from 0.71 to 0.60 jobs per household dropped the largest place from 712 to 498 households.

**Nearby services.** Routine services were tied to funded local demand, and specialists could sell within 45 travel units. External orders were under 1% of service work, and every city-sized place at year 1000 staffed its services locally. Allowing orders to travel still changed which places grew. *Decided:* keep the nearby-demand rule.

**Declines and islands.** Nearly half of mature places fell 20% from a peak at some point, most often in decades with an epidemic, while regional totals rose in 97–98 of 100 decades. Under the 57-unit founding limit, the small island on 9022 was never reachable.

**Funded expedition.** A grant that could only be spent on an island let village 139530 send eight households to fishing shore 208810 in year 840. The settlers lived by fishing alone and numbered 10.3 households 50 years later. That established that the voyage was affordable and the shore survivable, but not that settlers would choose it.

**Founding choice.** The decision rule was frozen before the run. Each crowded village stays, settles within 57 units, or funds a trip of up to 171 units under the same rules on every landmass. The charge grows with distance beyond 57 units, and a site must feed settlers better than home. The history matched the control until year 350. Then long mainland trips filled the empty highlands. The island won in year 770 only once every mainland site within reach was taken. Four island villages lasted to year 1000. *Decided:* generator version 6 runs this history on every region and the atlas steps through it by decade. Open: a shorter reach, a protected reserve after departure, and knowledge limited to known routes.

**Founding sensitivity.** Three variants were frozen before running and compared with the current rule on seeds 2129, 26319 and 48504, drawn before generation:

- a 114-unit reach instead of 171
- a reserve of 0.25 provision equivalents per remaining household that a sponsor must keep after paying
- knowledge limited to sites within 57 units of the village or of a place it had traded or bought services from

Each variant first changed a departure between years 170 and 440. All three delayed the last mainland founding:

| | 2129 | 26319 | 48504 |
| --- | ---: | ---: | ---: |
| Current rule | 570 | 740 | 660 |
| Reach 114 | 840 | 800 | 820 |
| Reserve | 820 | 830 | 710 |
| Known routes | 960 | 960 | 1000 |

Households in year 1000 stayed within 3% of the current rule, except under known routes on 48504, which had 15% fewer. Islands were still settled with the shorter reach and the reserve, up to 90 years later and with fewer villages on 2129 (18 and 20, against 32). Under known routes, long expeditions roughly halved, 2129 kept 3 island villages, and 48504 had none. On 26319 no run settled an island. Wherever an island was settled, its sponsor had no qualifying nearby site at the time. *Learned:* the island result holds up to reach and reserve but depends on what villages know. *Open:* whether to adopt route-limited knowledge, which makes islands discoveries made through trade contacts rather than places everyone can see.

**Island discovery.** The creator chose route-limited knowledge but did not want islands to stay rarely settled. Five frozen trials on the same seeds added ways to learn of islands. Island villages in year 1000 were:

| Trial | 2129 | 26319 | 48504 |
| --- | ---: | ---: | ---: |
| Every site within reach known (previous rule) | 32 | 0 | 13 |
| Route-limited knowledge alone | 3 | 0 | 0 |
| 1. Drift landing within 15 km of a boat route, 0.5% a decade | 3 | 0 | 0 |
| 2. Drift within 150 km | 4 | 2 | 11 |
| 3. Drift at 1%, and word reaches home even if the group dies | 5 | 4 | 13 |
| 4. Trial 3 plus exploring voyages from coastal towns | 6 | 4 | 13 |
| 5. Trial 4 plus news spreading one trade link per decade | 7 | 4 | 12 |

- **Trial 1:** failed because no trade route reached the islands. Every vessel that went astray was 100 km or more from an island site.
- **Trial 2:** also tested sighting islands within 60 km of a coast. It changed nothing, because these islands lie farther offshore.
- **Trial 3 on 48504:** a 3-household drift group in 670 died out, but its home village sent a planned expedition in 680, and others followed.
- **Trial 5:** news reached most places by year 750, yet few more islands were settled. Mainland sites stay available until about year 960 under route-limited knowledge, and the score favors them. Island fishing villages reach about 10 households, short of the 28 needed to found more.

Drift landings follow prior work: drift arrivals are rare but possible, and small accidental groups seldom persist. [Bradshaw et al., 2020](https://www.pubmed.gov/32645504/) *Decided:* adopt trial 5 as the generator default. Islands are discovered by accident, by voyage and through trade, and are settled late and sparsely.

**Why founding stops.** Run to year 3000 on seeds 3170, 40411 and 71853, founding nearly ended by year 1000. This was not a bug. Sites were chosen once, at most one per 8 km tile, and needed fresh water within 2 km and enough open farmland; only 28–33% of land tiles had one, because most cropland is wooded. The few free sites left lay beyond what any village knew.

**Filling the land.** Three frozen trials added overland scouts, pioneer sites in wooded tiles cleared on arrival, and well sites more than 2 km from water. Medieval clearing enlarged farmed land by about a third ([Landesausbau](https://en.wikipedia.org/wiki/Landesausbau)), and a hand-dug well serves about 300 people ([WaterAid 2013](https://www.pseau.org/outils/ouvrages/wateraid_hand_dug_wells_2013.pdf)); clearing and digging costs are assumptions. Scouts used up the free sites but barely changed empty land. Pioneers roughly doubled places, and wells brought land more than 10 km from a place from 53–59% down to 2–13%. Every region still filled its sites by about year 1000, and places without wells unexpectedly grew too. *Decided:* adopt all three, with wells capped at 30 households. Every site needs a travel edge, after the first well run crashed on an islet.

**People groups.** Four frozen trials tracked descent and identity shares over the five founding peoples. Daughters copy their sponsor, migrants blend in by household weight, and identity takes a conformist step towards the local majority each decade, so a 10% minority fades within about three generations ([Henrich & Boyd 1998](https://henrich.fas.harvard.edu/files/henrich/files/henrich_boyd_1998.pdf); [Alba et al. 2002](https://muse.jhu.edu/article/9389/pdf)). Peoples held compact territories with sharp frontiers. Marriage between places within 30 travel units, exchanging 10% of shares each decade, mixed descent into broad zones while identity stayed sharp. New peoples from 200 years of separation over marriage links formed dozens of single-village peoples, a failure; over all travel links they formed none. *Decided:* record descent, identity and marriage mixing for every place. *Open:* new peoples need real separation.

**Raids.** Once the land filled, most crowded villages could find no site to found. Frozen trials let such villages raid the nearest place of another people within 30 travel units. Harvest failure goes with war ([Zhang et al. 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3198350)), and war's share of deaths in small-scale societies runs from near zero to about 14% ([overview](https://ourworldindata.org/ethnographic-and-archaeological-evidence-on-violent-deaths)); raid sizes and losses are assumptions. Raids killed 2–6% of year-1000 households, but a first design charged losses to whole villages, and nothing moved frontiers. Raiding parties of a fifth of the village, seizure of hamlets and flight of small places raided twice in 30 years emptied 14–43 frontier places per seed into buffer zones, like those documented between warring groups ([Borck & Bremer](https://www.archaeologysouthwest.org/pdf/asw_29-1_Borck_No-Mans-Land.pdf)). Reopening abandoned sites after 20 years, the creator's choice, refilled about half of them. *Decided:* adopt raids with parties, seizure, flight and 20-year resettlement.

**Disease.** Epidemics had struck every place within a seeded radius. Three frozen trials spread them along last decade's trade and service links, then also along migrants, raiders and refugees, and added one great plague per history with recurrences. The Black Death followed trade routes and hit densely linked cities hardest ([Gómez & Verdú 2017](https://www.doi.org/10.1038/srep43467)), killed about 40% of Europe and advanced about 2 km a day overland. Along links, hubs were hit 8–13 times as often as isolated places. Plague stayed in the link cluster it entered until it could also pass between neighbours within 12 km; then it killed 37–40% of two regions, which took 50–70 years to recover, and fizzled at a remote port on the third. *Decided:* adopt the third trial's rules.

**Wetlands, a partial failure.** A frozen trial on seeds 3170, 40411 and 71853, to year 1500, made flat, moist land into marsh or swamp where the topographic wetness index ln(a / tan β) reached 8 or the ground lay within 3 m of a lake or river level within 3 cells ([Ågren et al. 2014](https://hess.copernicus.org/articles/18/3623/2014/hess-18-3623-2014.pdf)). Wetland could not hold a village or cropland, counted as pasture or timber and as fishing and fowling ground, and cost 1.6–1.8 times open ground to cross. A variant added fen fever: 1% of households died each decade in places within 2 km of wetland, after the medieval Fens' ague ([Fenlands](https://en.wikipedia.org/wiki/Fenlands)). Wetlands covered only 1.8–2.2% of land, almost all swamp, in about a thousand mostly single-cell patches: at 1 km cells upslope area gathers in the river channels themselves, and the wetness index is known to depend on resolution. Where wetland existed, places nearby grew 13–24% smaller per place and drew 6–9% of their food from fishing against 2–3%; with fen fever they were 29–37% smaller, and regional households fell 0–13%. Active trade routes crossed wetland half as often as its share of land. *Learned:* the effects behave as intended, but the rule finds too little wetland.

A second frozen trial drew wetland from region-scale landforms instead: floodplains within 5 m of a lake or river level within 5 cells, filled depressions at least 1 m deep, and flat coastal levels at most 15 m high, keeping patches of four or more cells. The thresholds were set from the seeds' terrain before any history ran; the terrain has few broad wet lowlands, from 0.4% of land as coastal level on 3170 to 3.1% on 71853. Wetland covered 2.3–4.0% of land in 186–247 patches, the largest 104–271 km², along coasts and valley floors. Places near wetland held 128–155 households against 201–211 near the trial 1 wetland, and drew 12–16% of their food from fishing. Regional households in year 1500 were within 5% of the current generator on two seeds and 5.2% lower on 40411; with fen fever they fell 2.5–6.2% on two seeds and rose 2.4% on 3170, where wetland is scarcest. Active trade routes crossed wetland at 37–43% of its share of land. *Decided:* the generator adopts these wetlands with fen fever, as marsh and swamp biomes in a new wetland family; existing biome codes keep their meaning. It reproduces the trial exactly on all three seeds. Benchmark worlds have 2–4% wetland, fen fever kills 4,900–11,400 households per world, and generation time did not change. *Open:* the terrain has few broad wet lowlands, so wetland stays scarce.

**Floodplain correction in generator 12.** The adopted rule was to take land within 5 m of a lake or river level within 5 cells, but the code compared each cell only with the lowest level in that square. Generator 12 compares it with every level there, within 5 m above or below. On the six benchmark worlds, temperate and tropical on seeds 3170, 40411 and 71853, with every other rule at generator 12, wetland rose from 2.3–4.1% of land to 7.8–10.6%, 91–100% of it swamp. Nearly all the added wetland lines stream valleys in the lowlands and middle elevations, and almost none of the old was lost. Fen fever deaths rose 2.1–2.9 times, to 29,000–49,000 per world; raids fell 23–39% on five worlds; places in 1500 rose 2–13%; and generation took 10–28 seconds longer. *Decided:* the creator kept the correction. *Open:* whether floodwater could reach each such cell across the ground between.

**Coalitions and conquest.** Large war parties need no government: Turkana raids drew about 315 men from several settlements ([Mathew & Boyd 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3136302)). A frozen trial let kin within 30 travel units join both sides of a raid, and a variant let an overwhelming force settle the place it took. Deaths rose 2.4–3.3 times, but raids succeeded no more often, and each people lost about as much as it took. *Learned:* lasting territorial change needs something that keeps what it takes. Not adopted.

**Polities.** Six frozen trials adapted chiefly cycling after [Gavrilets, Anderson & Turchin (2010)](https://www.sociostudies.org/almanac/articles/cycling_in_the_complexity_of_early_societies/): polities as trees of places paying tribute upward, chiefs attacking their weakest neighbour in stages, secession, and breakaways at a ruler's death. See the [research survey](survey.md#conflict-and-political-organization).

- Unlimited trees reproduced cycling every 25–35 years, but charging every battle to every place halved the population and built chains 26–45 levels deep. Run to year 3000, cycling continued, and contiguous territories made regional blocks.
- Districts of half a day around a capital and provincial seats in towns, after Wright (1977) and Spencer (2010), produced kingdoms and empires on every seed from about year 850, with war charged only to fighting places. Settled succession and war only under pressure made larger kingdoms, and kingdoms of ten or more seats lasted about 140 years, near the roughly 200 of historical states ([MOROS](https://pmc.ncbi.nlm.nih.gov/articles/PMC10691336/)).
- In a region the size of England the creator expected more consolidation. Squared battle odds, fuller tribute and submission of weak neighbours still left no polity above 5% of a region after year 1000, a failure: 46% of gains broke away because no capital or seat lay within half a day.
- Vassal seats, where a taken capital keeps governing its district, and districts of 45 travel units in kingdoms cut those losses to 10–15%. By year 1500 the ten largest polities held 67–92% of each region, though the largest held only 13–17%.

*Decided:* the creator called the last result the desired outcome, rival kingdoms rather than one realm. The generator adopts polities with districts, town and vassal seats, longer reach in kingdoms, settled succession, war under pressure, squared odds, submission, and war charged to fighting places. It reproduces the final trial exactly. The history was lengthened to 1,500 years so kingdoms mature; the first 1,000 years are unchanged. In year 1500 the benchmark seeds hold 25–34 kingdoms and empires, and the largest polity 128–136 places.

**Trails into roads.** Trails form where walkers' passage eases the ground and draws more walkers ([Helbing, Keltsch & Molnár 1997](https://www.nature.com/nature/journal/v388/n6637/abs/388047a0.html)), and Roman roads persisted where traffic kept them in use ([Dalgaard et al. 2022](https://web.econ.ku.dk/dalgaard/Work/WPs/Romanroads.pdf)). A frozen trial (design 23) on seeds 3170, 40411 and 71853, to year 1500, made a land cell on a route's path into road where it carried 20 units of goods a decade over 5 decades. A road reverted below 5 a decade over 10 decades. A route then cost 1 − 0.4r of its track cost, where r is its share of road, and a variant used 1 − 0.6r. Two fixes did not change the rule: traced expedition paths use the track cost, and the results writer handles numpy integers.

- Roads began around year 500 and peaked at 3,400–4,600 cells around 1000–1200. As trade fell after year 1000, in the current generator too, they shrank to 1.8–2.8% of land by 1500 (2.3–3.4% with the cheaper roads). About 9,000–11,000 cells became road and 6,000–9,000 reverted.
- In year 1500 roads were short, broken spurs, mostly where goods left the mountain mines, not roads linking towns.
- Active routes cost 9–17% less on average (20–33% with the cheaper roads). Goods moved in the century to 1500 rose 10–33% (35–59%), and regional households changed by −2 to +8%.
- Places within 1 km of a road held 167–195 households per place against 107–124 elsewhere, and 42% were towns against 31–40%. Roads form where traffic already is, so this does not show that roads made places grow.
- The largest polity in 1500 was larger on one seed and smaller on two, by up to 22% on 40411, against the expected 10% gain on two seeds. The history took 26–35% longer than current in the same run, against at most 20%.

*Learned:* traffic-built roads work as a mechanism but fragment and churn rather than forming a lasting network. Roads in year 1000 were not mapped. Not adopted; awaiting the creator's review.

**Roads, rerun.** Design 23's roads ran on a generator in which ore ran out, so a frozen rerun (design 27) used the same rule on the generator at 744e46f, with renewing ore and mostly mild epidemics, on seeds 3170, 40411 and 71853 generated with wetlands. It added maps of years 1000 and 1500 and counted the separate road networks and the towns near them. The no-road variant counted goods but was otherwise the generator.

- Roads began around year 300–400, peaked at 9,700–13,500 cells between 1100 and 1400, and held 86–91% of that in 1500 (88–90% with the cheaper roads). In 1500 they covered 8.6–11.3% of land, against the expected 0.5–3%. A road cell is 1 km of road, so that is about 0.1 km of road per km² of land. About 20,000–25,000 cells became road and 12,000–14,000 reverted.
- Roads formed networks across each region rather than spurs: in 1500, 85–96% of towns lay within 1 km of a road, and 85–92% of road cells were in networks passing within 1 km of two or more towns. The largest network held 2,100–7,000 cells, among 250–290 separate networks.
- Active routes cost 27–31% less on average (40–46% with the cheaper roads). Goods moved in the century to 1500 rose 7–14% (9–20%), and households in 1500 rose 0–5% (1–3%). Trade without roads still fell 20–28% from its peak century by the 1400s.
- In 1500, 71–83% of places lay within 1 km of a road. They held 229–278 households per place against 53–73 elsewhere, and 44–52% were towns against 10–19%. As before, roads form where traffic is, so this does not show that roads made places grow.
- The largest polity in 1500 was 60% larger on 40411 and 30–45% smaller on the other two seeds, against the expected 10% gain on two. There were 26–35 kingdoms and empires against 31–39. The history took 24–30% longer than without roads (25–37% with the cheaper roads), against at most 20%.

*Learned:* with lasting trade, the same rule gives a regional road network that links nearly every town and outlasts the decline after its peak. It gives far more road than expected and slows the history by about a quarter, and its effect on polities is inconsistent across seeds. Not adopted; awaiting the creator's review.

**Roads at current traffic.** Britannia had about 3,200 km of paved trunk roads ([Roman roads in Britannia](https://en.wikipedia.org/wiki/Roman_roads_in_Britannia)), about 0.02 km per km², and the Itiner-e map holds 299,171 km of Roman road over almost 4 million km², about 0.075 km per km² ([Scientific American](https://www.scientificamerican.com/article/ancient-roman-roads-mapped-in-detail-from-great-britain-to-north-africa/)). On seed 2129 without roads, 2% of land carried 48.4 units a decade or more in the 5 decades to year 1000, and 5.6% carried 20. A frozen trial (design 28) on the same seeds and revision as the rerun raised the threshold to 50 and the reversion level to 12.5. A **marked** variant recorded roads without changing costs; a **roads** variant made them 40% cheaper, as before.

- Marked's census equalled the generator's exactly on all three seeds, and it took no longer.
- In 1500 roads covered 3.4–4.9% of land in marked and 4.0–5.2% in roads, about 0.03–0.05 km per km², against the expected 1–4%. They peaked between 1200 and 1400 and held 81–96% of that.
- In 1500, 68–85% of towns lay within 1 km of a road in marked (71–83% in roads), and 59–67% of road cells (66–70%) were in networks passing within 1 km of two or more towns. Roads were broken into 330–460 separate networks, the largest 450–870 cells: road between neighbouring towns rather than through routes across the region.
- Cheaper roads cut the mean cost of active routes by 14–23%, raised goods moved in the century to 1500 by 4–10% and changed households in 1500 by −0.3 to +3%. Only 57–63% of marked's road cells were also road in roads, against the expected 70%.
- The largest polity in 1500 was 72% larger on 40411 and 23–55% smaller on the other two seeds, and the history took 20–24% longer than without roads, against at most 15%.

*Learned:* recording roads from traffic gives roads between most towns at no cost to the history. Making them cheaper adds a few percent of trade, moves about two fifths of the roads, swings the largest polity by a quarter to a half either way, and costs a fifth more time. *Decided:* the generator records roads from each finished history's traffic, as in marked, and reproduces the trial's roads exactly on all three seeds. Cheaper travel on roads is not adopted. The saved history lists each stretch of road with the years it was built and went back to track, and the atlas draws the roads of the chosen year. The benchmark worlds were otherwise unchanged, generated as fast, and had 2,500–4,300 road cells in 1500; seed 2129's history file grew by 32 KB.

**Ore running out.** On seed 2129, 71% of all ore was used up by year 1500. Mines fell from 85 in year 900 to 10, and workshops from 213 to 8. Food trade halved as the miners and smiths it fed disappeared, and towns, which need food suppliers, fell from 42 to 12. A frozen trial (design 24) on seeds 3170, 40411 and 71853, to year 1500, tested three changes, alone and together:

- **Renewal:** bog iron regrew 5% of its stock a decade, after accounts of bogs harvested again each generation ([Bog iron](https://en.wikipedia.org/wiki/Bog_iron)).
- **Deep workings:** an exhausted copper deposit gained twice its stock at half the output per worker, after drainage adits in the Harz ([Upper Harz mining](https://en.wikipedia.org/wiki/Mining_in_the_Upper_Harz)).
- **Prospecting:** a hidden second set of deposits, drawn by the same rule, was found with 5% chance a decade once a place lay within reach, after the Saxon silver rushes ([Berggeschrey](https://en.wikipedia.org/wiki/Berggeschrey)).

The current variant reproduced the generator exactly.

- In the current generator, ore left in 1500 fell to 4–17% of all ore, below the expected 30%, and mines to 4–7% of their peak.
- With all three changes, mines in 1500 stayed at 89–93% of their peak, and charcoal burners at 65–81% of theirs, but workshops fell to 23–37% of theirs. Ore moved in the century to 1500 was 38–54 times current and food moved 2.1–2.9 times. In 1500 the variant had 52–58 towns against 21–23, and 17–20% more households.
- Each change alone kept more mines than current: 52–79 with renewal, 31–39 with deep workings, 19–40 with prospecting, against 5–6. Renewal alone gave the most households, 21–46% above current, and 2–25 cities against 0–1, more than all three together on every seed; why was not examined.
- Prospecting found deposits from year 0 to 1300 or 1400, but 76–89% of them before year 1000, when the land filled.
- The largest polity and the number of kingdoms moved both ways with no pattern. Histories took 1–11% longer than current; all three together took 10.9% longer on 3170, against a limit of 10%.

*Learned:* renewing and newly found ore keeps industry and the trade it feeds going to year 1500. The trial seeds' saved terrain predated wetlands, so this trial and the roads trial ran without marsh and swamp. *Decided:* the creator chose all three. The generator adopts them, and reproduces the trial exactly on all three seeds. The atlas shows a hidden deposit from the decade it is found, with its finder, and when deep workings opened. On the benchmark seeds, which have wetlands, mines in year 1500 rose from 2–13 to 143–183, households by 29–42% and cities from 12–29 to 55–79. Epidemic deaths rose 6–15 times: epidemics pass along every trade link with the same chance, and trade no longer thins out late in the history. On seed 2129 they reached 270–884 places a century after year 800 against 7–215, and each century’s epidemics killed 16–44% of the households alive at its start. Generation took 44–71 seconds against 39–53. The region checker now compares a sponsor's census with only its last departure in a decade, after one port sent two drifting vessels in the same decade. *Open:* whether epidemic spread needs to weaken with a denser trade network.

**Immunity, a failure.** In large connected populations a crowd disease becomes endemic: measles persists only above about 250,000–500,000 people ([Keeling & Grenfell](https://pmc.ncbi.nlm.nih.gov/articles/PMC1690899)), and smallpox killed about 8–10% of cases in endemic Sweden, mostly children, against an estimated 43–55% in Iceland, where it came rarely ([Schneider & Davenport](https://researchonline.lse.ac.uk/id/eprint/130496)). In 1846 every Faroese who had had measles in 1781 escaped it ([Panum](https://jhanley.biostat.mcgill.ca/vaccinations/PanumMeasles.pdf)). A frozen trial (design 25) on seeds 3170, 40411 and 71853, generated afresh with wetlands, to year 1500, gave each place an immune share. An epidemic passed a link and killed in proportion to the susceptible share. 80% of susceptibles were infected and the survivors became immune. The immune share fell 30% a decade as children replaced the immune, or 15% in a slow-waning variant. The great plague was unchanged.

- In the current generator on these seeds, each century's epidemics killed up to 57–61% of the households alive at its start.
- After year 800, immunity changed epidemic deaths by −15% to +18% and places struck by −6% to +7%, against the expected halving and a third fewer. Slow waning cut deaths by 24–53% and places struck by 19–48%.
- Places were only 2–13% immune when struck, so each strike still killed about a third of a place, at the lethality of an unfamiliar disease. Immune shares reached 36–53% just after a region-wide wave but faded within two or three decades, while a century could pass with almost no epidemic: 3170 had 2 strikes in the 1200s and 71853 none in the 1000s. Poorly linked places were slightly less immune than well-linked ones but lost the same share.
- Households in year 1500 rose 16–20% on two seeds and fell 2% on 71853, and 1–35% with slow waning. The largest polity ranged from 62 to 219 places between variants of one seed. Histories took no longer.

*Learned:* immunity alone cannot make epidemics mild where scheduled outbreaks arrive decades apart. A connected population needs the endemic regime itself, in which the disease returns every few years, nearly every adult is immune and deaths fall on children each decade. Not adopted.

**Disease kinds.** The creator noted that the epidemics of different centuries need not be one disease. Pre-modern mortality crises were far milder than the generator's epidemics. All 11 severe English crises of 1541–1871, years at least 30% above the trend in deaths, fell before 1750, each killing about 1% of the population beyond normal ([Wrigley & Schofield, summarised](https://www.ucd.ie/t4cms/wp10_26.pdf)). French local crises came every 10–15 years ([Bretagne study](https://www.shabretagne.com/scripts/files/6810f6cb4fc6b2.26614622/2021_09.pdf)), and smallpox caused 8–20% of all deaths in 18th-century towns, almost all of them children ([LSE working paper](https://www.lse.ac.uk/asset-library/information/wp-377.pdf)). A frozen trial (design 26) on the same seeds kept the epidemic schedule and spread but drew each epidemic as a fever, with chance 0.7, or a pox:

- **Fever:** killed a tenth of the scheduled share, 1.3–6.1% of a place, and left no immunity.
- **Pox:** killed 0.6 of it in a wholly susceptible place, up to 20–37%, with immunity as in design 25 and waning 15% a decade.
- **Endemic variant:** each decade, any group of places joined by links and holding at least 50,000 households, about 250,000 people, had the pox endemic, with its immune share held at 0.9 or more.

The great plague was unchanged, and the current variant reproduced the generator exactly.

- After year 800, epidemic deaths fell 81–88% with the endemic regime and 65–81% without it, against the expected 70%.
- An endemic group formed by year 1000 on every seed, and by 1500 it held 88–95% of households. There the pox killed almost no one, and fevers made up 65–100% of epidemic deaths.
- Households in year 1500 were 15–48% above current with the endemic regime, and cities 8–20 against 1–16.
- *Failures:*
  - The worst century after 800 still lost 21–23% of its households on two seeds, all in the 800s, before any group reached 50,000 households.
  - Pox strikes on places with at most one link killed no more than strikes on places with five or more, 18–21% against 20–21%. Link count in a decade does not mark isolation; struck places of both kinds lay outside the endemic group and were equally unprotected.
- Histories took no more than 2% longer.

*Learned:* most of the epidemic surge came from treating every epidemic as an unfamiliar killer. *Decided:* the generator adopts fevers, the pox and the endemic regime, and reproduces the trial exactly on all three seeds. Epidemic events record their kind, and the atlas names it. On the benchmark seeds, epidemic deaths fell 77–88% against the ore generator, households in year 1500 rose 13–23%, and cities from 55–79 to 81–137. Endemic places held 90–96% of households in 1500, and generation took 40–69 seconds. *Open:* the 800s, before any group can sustain the pox, and a better mark of isolation than links in one decade.

**Feuds.** Raids left no memory: a raided place never struck back. Revenge for a previous killing is the stated motive for Yanomamö raids ([Chagnon 1988](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsjsr,edsjsr.1700080)). In nineteenth-century Corsica vengeance was rare and seldom reached beyond the nuclear family ([Gould 2000](https://scilit.com/publications/aeb768198d90b271c2d93523e2f563eb)). Of about 520 disputes in the Icelandic family sagas, 297 led to blood vengeance and the rest to arbitration or lawsuits (Heusler's count, quoted from [Miller](https://www.press.uchicago.edu/ucp/books/book/chicago/B/bo3774429.html) by a [secondary summary](https://fjorntheskald.com/2016/07/22/blood-feud-and-honor-in-the-viking-age/)). In a simulation, revenge killings were a major cause of death and tolerance reduced them ([Younger 2005](https://www.jasss.org/8/4/11.html)). A frozen trial (design 29) on seeds 3170, 40411 and 71853 generated with wetlands, to year 1500, at a863569, gave every raided place a grievance against its raider for 30 years, held by the place its households fled to if it was seized or fled. From the next decade, each place raided its oldest pursuable grievance with chance 0.2 a decade, if both places lived, belonged to different peoples and polities and lay within 30 travel units. A revenge raid that succeeded ended the grievance, and every raid gave the place raided a grievance in turn. A **settled** variant also ended each grievance with chance 0.15 a decade, with the raider paying back its plunder.

- With feuds, raids rose 33–52% and households killed in raids 40–51%. Revenge raids were 30–33% of all raids, and half of all raids succeeded, as before.
- The median feud was a single raid; 4.0–4.7% of feuds reached four raids, and the longest ran to 7–12.
- Of grievances that ended, 53–58% ran out after 30 years unavenged, 15–16% ended in successful revenge, 12–15% when both places came under one polity, and the rest when a place was abandoned or the two came to share a people.
- Places seized or fleeing rose 37–58%, but abandoned sites in year 1500 rose by only 2–6 per seed. Households in 1500 were within 0.3% of current.
- With settlement, 40–42% of grievances ended in settlement, raids rose 23–31%, places seized or fleeing rose 3–33%, and households in 1500 were within 2% of current.
- The largest polity in 1500 changed by −20% to +43% with feuds and −4% to +102% with settlement, and kingdoms by −12 to 0 and −17 to +3. The history took no longer.

*Learned:* feuds add a third more raids and give places chains of revenge a story can use, but they barely change who lives where: most grievances lapse, and polities end many of the rest. Raids rose less than the expected 40% on 40411. *Decided:* the creator chose feuds with settlement. The generator reproduces the settled variant exactly on all three seeds. Raid events record their feud and whether they were revenge, settlements are recorded as events, and the atlas lists both among a place's recent events. On the benchmark seeds, raids rose 15–23%, with 106–207 revenge raids and 197–358 settlements per world. Households in 1500 changed by −0.2% to +2.6%, kingdoms went from 28–39 to 16–35 and the largest polity from 65–185 places to 140–226, and generation took as long as before.

**Refuge and refuge peoples.** Peoples never formed after the five founders, and households driven out by raids joined their own people. Scott describes upland Southeast Asia as a refuge zone peopled largely by those fleeing valley states, with identities formed there ([The Art of Not Being Governed](https://asiasociety.org/sites/default/files/inline-files/JamesScott_The_Art_of_not_being_governed.pdf), [Zomia](https://en.wikipedia.org/wiki/Zomia)). Maroons lived for generations on the drier islands of the Great Dismal Swamp ([overview](https://en.wikipedia.org/wiki/Great_Dismal_Swamp_maroons)). Barth argued that ethnic boundaries persist while people cross them, kept by practice rather than isolation; later summaries name endogamy as one such practice ([Fredrik Barth](https://en.wikipedia.org/wiki/Fredrik_Barth), [Eriksen and Jakoubek](https://is.muni.cz/el/phil/jaro2019/DVE062/um/Eriksen_and_Jakoubek.pdf)). Three frozen trials ran on version 10, in the temperate and tropical climates on seeds 3170, 40411 and 71853.

- A failure (design 38): households leaving a seized or fleeing place founded a refuge at the nearest vacant site beyond raid reach of other peoples. Refuges were 0–5 per world, and 3 of 15 lived to 1500. Raids begin after about year 500, when every site is taken: on two worlds no reachable site was vacant at 76 of 86 and 50 of 65 flights.
- Design 39 added a marginal site to each 8 km tile with no ordinary site, on ground up to grade 0.15, marsh and swamp allowed, with 8 of starter food. Worlds held 86–318 such sites, mostly in forest. Only refugees settled them. With the sites present but unused, all six worlds reproduced version 10 exactly. Refuges then numbered 15–42 per world, nearly all marginal, and most lived to 1500 as hamlets of 19–30 households; on tropical 3170 only 7 of 21 did. They were outside open country only 0–19 points more often than all places.
- A failure (design 39): refuges on marginal ground that started their own peoples made 15–40 per world, and by 1500 only 0–4 held a place. Refuges lie beyond raid reach of other peoples but within marriage reach of their own, and marriage carried their neighbours' identity in.
- Design 40 let places on marginal sites marry only each other, and ordinary places only each other. Refuge-born peoples then lasted: 2–16 per world held a place in 1500. With daughters on marginal ground, the largest people on each world held 2–7 places and 52–164 households, though on tropical 3170 and 40411 none reached 3 places. Under half of living refuges kept a refuge-born majority on 7 of 12 runs, mostly because raiders who spread within reach later seized them. Only 3 refuges ever joined an existing refuge people. Households changed by at most 2.7% in every trial.

*Learned:* refugees need ground that settlers pass over, and a refuge people needs to marry among itself. Together they make small peoples in hard country that last for centuries, a few spreading to several hamlets, and record who fled, from whom and when. *Decided:* adopt marginal sites, refuges, and refuge-born peoples that marry among themselves with daughters on marginal ground, as generator version 11. It reproduces design 40's runs exactly on all six worlds. On the benchmark seeds 9022, 9001 and 41, households in 1500 rose 1–4%, raids rose 6–69% as raiders reached refuges, and generation took 8–12% longer. *Open:* whether a world should hold this many one-hamlet peoples, or whether refuges near each other should share one.

**Hunger raids.** Only crowded villages raided, and drought doubled their chance. On the six version 11 worlds, places in severe drought (summed drought weight 0.30 or more) lost 3–7 times the usual share of households to migration and 10–20 times to starvation. But they raided at 0.7–1.9 times the usual rate, because drought stops villages growing and so fewer become crowded. Hunger, not crowding, is the trigger the sources describe:
- nomadic attacks on China's farmland rose with drought ([Bai and Kung 2011](https://ideas.repec.org:443/a/tpr/restat/v93y2011i3p970-981.html));
- war nearly doubled in cold phases of 1400–1900 ([Zhang et al. 2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC2148270));
- Mesa Verde violence rose when maize per person fell, though the northern Rio Grande's did not ([Kohler et al.](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S0002731600003000));
- theft and attacks on storage barns rose in the famine of 1315–17;
- Turkana raids rose in dry years, while in Marsabit they rose in wet years.

A frozen trial (design 43) at 857a85f, on the temperate and tropical climates with seeds 3170, 40411 and 71853, let any place whose net food and opening stores fell at least 10% short of its households raid a foreign neighbour within 30 travel units. Its chance was min(0.3, shortfall); the thresholds are assumptions. The **hunger** variant took the nearest target, and **hunger-stores** the one with the most stores.

- Hunger raids were few, 28–171 per world, so raids rose only 5–31% in hunger and −2% to +20% in hunger-stores. Households in 1500 changed by −1.6% to +2.8%.
- The ratio of raids by places in severe drought to raids by places in no drought rose on every world. In hunger it went from 0.67–1.86 to 0.89–2.67, and in hunger-stores to 0.66–2.42.
- A failure: on temperate 40411 drought still brought no more raids (0.89 and 0.66). Only a fifth of its places had another people within 20 km, against a third or more elsewhere. Raids rose by less than the expected 20% on four of six worlds in hunger and five of six in hunger-stores.
- Targeting stores raised plunder per successful hunger raid on every world, from 5.8–8.4 to 8.3–13.1 households' worth of food. It also made fewer hunger raids, since places with empty stores were passed over.
- Hunger raids began only after about year 750, when peoples first met.

*Learned:* hunger raids happen only on frontiers, so drought brings conflict only where peoples meet. In an interior, a famine drives households out and leaves the peace. Most hungry places draw on stores and trade before their shortfall reaches 10%. *Decided:* not adopted; the creator judged hunger raids not worth continuing.

**Repairs in generator 12, and generator 13.** Generator 12, written with another model, corrected settlement accounts that did not do what the rules said. Founders must pay for a well, with sponsors paying first; claimed fields and setup costs are checked again when places compete; a seized home counts as the raiders' when its households look for a refuge; immunity moves with households; fen fever counts among disease deaths and plague waves count the deaths they caused; and a submission counts only the places the winner keeps. Its change to relief at the map edge altered only sea. The atlas draws roads only along links that traffic used, measures their length, shows a resettlement only once it happens, gives each deposit's working history, and keeps each founding journey's direction; checks on saved histories of seeds 2129, 3170 and 71853 confirmed these. Rerunning generator 11 at 5ba1fe7 reproduced its saved histories byte for byte, and runs with the old floodplain rule separated the history changes from the wetland on the six benchmark worlds.

- The rules said a whole neighbour's capital becomes a vassal seat "whatever its size", but the adopted code took only polities of two or more places. Generator 12 made single places vassals too, and any seat makes a polity a kingdom. Chiefdoms fell from 38% of places in year 500 to 1%, and kingdoms rose from 18% to 77%. Chiefdoms break up at every ruler's death and kingdoms only in a crisis, so succession crises fell 70–78%, breakaways 83%, wars 42–58% and submissions 43–55%.
- Charging refugees for a refuge's well cut new refuges across the six worlds from 125 to 68 and new peoples from 142 to 78, while raids that drove a place out fell only 8%. Wells free again restored 110 refuges and 139 peoples. Treating a seized home as the raiders' changed nothing.

Generation took 4–14% longer than generator 11, and history files kept their size. *Decided:* the creator kept the corrections but restored vassal seats to polities of two or more places, as generator 13. Chiefdoms then held 39% of places in year 500, wars and succession crises returned to generator 11's counts, and submissions stayed at about half, since only places the winner keeps now count. A sponsor's surplus spoils before it pays for a new site, as in generator 11, and the founding checks count only the stores it keeps; no surplus ever spoiled at departure on the six worlds, so histories did not change. The six-world comparison covered only temperate and tropical climates. On the standard benchmark seeds, the cold seed 41 ended with 22% fewer households than under generator 11, pox deaths rose from 41 to 8,646 and fen fever deaths from 6,510 to 16,064, and its history took 85% longer; households on arid 9022 and tropical 9001 changed by under 1%. Rerunning seed 41 with one change at a time showed that generator 13's history rules alone raised households in 1500 by 4%. The floodplain correction turned 20% of the mixed forest, the farmable temperate edge of this cold world, into swamp, nearly tripled fen fever deaths, and sent the founder lottery to four new sites. Drawing the founders from ten other seeds on each land, with everything else held (see Stage seeds below), gave on average 67,618 households in 1500 on the old land (56,686–74,035) and 55,334 on the new (48,841–58,227), 18% fewer. Generator 11's own draw was a lucky one at 71,522; generator 13's, at 54,100, was ordinary. On the new land half the draws reached the 50,000 linked households at which pox becomes endemic only after 1400, or never, and six of ten lost 3,703–11,188 households to pox epidemics; on the old land one of ten did both. *Learned:* a cold world's best farmland lies on valley floors, so it bears the correction hardest, and growth slowed near the endemic threshold leaves it open to a late pox epidemic.

**Refugees dig wells.** Search excerpts of an assessment of the 1980s Thai border camps report about 2,000 hand-dug wells at Khao I Dang, where water lay 2–3 m down ([IRC copy](https://es.ircwash.org/sites/default/files/822-4497.pdf)), and of a Peace Corps manual that an experienced team digs a 20 m well in about 5 weeks and a new group in about twice that ([M0009](https://files.peacecorps.gov/documents/M0009_Wells-Construction-Hand-Dug-And-Hand-Drilled.pdf)); neither document could be opened to check. A frozen trial (design 47) on generator 13 let refugees who cannot pay for a refuge's well dig it, giving up its cost in food, with clearing's ratio of work, in their first full decade. Across the six worlds new refuges rose from 62 to 104, 61 of them on dug wells, and new peoples from 69 to 134, against 142 in generator 11. Two of five expectations held: chiefdoms returned, and new peoples fell between 100 and 160. Missed: dug-well refuges lost a median 31% of households in their first decade, against about 2% for refuges that paid, and 30% lost over half; 61% were occupied in 1500, against 77% of those that paid; and households in 1500 changed by −1.8% to +3.2%, over the 3% limit on one world. *Learned:* the assumed well cost, about eight households' food for a decade, is far above the weeks of work the sources describe, so a dug well starves many small refuges. *Decided:* the creator adopted digging as tried, in generator 13. It reproduces the trial byte for byte on all six worlds, which generate in 91–122 seconds six at a time, against 99–147 for generator 11.

**Stage seeds.** Dwarf Fortress's advanced world generation keeps separate seeds for a world, its history, its names and its creatures, and one value sets all four ([DF wiki](https://dwarffortresswiki.org/index.php/DF2014:Advanced_world_generation)). Worldwright's history already drew each kind of randomness from a named stream, so at the creator's request `--stage-seed STAGE=SEED` now gives the climate, relief, minerals or any history stream its own seed while the world seed drives the rest. The founder lottery and the jitter in site scores, both once "geography", became `founders` and `sites` on the same streams. Without stage seeds the six benchmark worlds and cold seed 41 regenerate byte for byte. An experiment can now measure the spread of one random choice on fixed land, as for seed 41 above, instead of reading one draw as a cause.

**More livelihoods (design 53).** Places lived only by farming, herding and fishing, with mining, charcoal, metalwork, hauling and services beside them. The creator approved two more: hunting and gathering on woodland and shore, and salt from sea pans, salt lakes and brine springs ([livelihoods](../livelihoods.md), with prior work). Generator 16 adds them behind a switch, `WORLDWRIGHT_LIVELIHOODS`. A frozen trial ran generator 16 at 4604071 against generator 15 at bb355c0 on 9022, 9001 and 41, as control, wild, salt and both, with generator 15 under five `founding` draws as the noise envelope.

- Control reproduced generator 15 byte for byte, and every variant kept generator 15's geography, sites, founders, deposits and hazards.
- Wild food gave 0.15%, 1.3% and 2.0% of all food, 27% and 5% of the median hamlet's food on 9001 and 41, and was the main food of no place over 30 households.
- Salt made 191, 51 and 33 salt works in 1500. It reached 79% of places more than 30 km from a source on the arid world but 18% and 44% on the others, and never worked the arid world's brine springs. *Fail.*
- Marginal places did not gain: their median households fell 13% and 53% on two worlds and rose 2% on the third. This measure varied by more than 10% across generator 15's own draws. *Fail.*
- In both, households moved +5.9%, +3.2% and −3.4%, the last below the −2% floor. Three of eight outcomes left the envelope on every world, epidemic deaths on all three. *Fail.*
- The history grew 32%, 15% and 16% against 6%. Generation took 10.5%, 1.8% and 4.2% longer by the median of three interleaved runs, against 5%. Runs were byte-identical in parallel, in one process and under another hash seed. *Fail on size and arid time.*
- **Cause:** each salt sale is a route, and epidemics spread along every link used the decade before. Salt about doubled the links used a decade on the arid world (717 to 1,483) and added a third on the others, almost all carrying salt alone. In the salt variant epidemic deaths rose to 4–11 times the envelope's range on 9022 and 1.8–2.7 times on 9001. Wild alone kept them in the envelope everywhere.
- A refuge double count in `tests/check_region.py` was corrected: households that fled to a site their home had founded that same decade.

*Learned:* a traded good that opens its own links changes who meets whom, and so disease and the political history, far more than its food or work does. *Open:* the creator's choice among the options in the note. Recommended: salt only along links already used, re-timed under the same 5% budget, with markets passing salt on as the next step if distant places go without.

**Salt along links already used (design 53b).** The creator chose design 53's recommended option, recorded as a follow-up rather than a new frozen trial. Salt is sold by a place to itself or along a link that food, ore, fuel, metal or services already used that decade. It never opens a link, and no link is exempt from disease. The salt step therefore moved after food trade and service booking. Salt makers no longer ask for extra food, and salt no longer cheapens food from its salter. Same seeds, variants, envelope and scripts as design 53 ([livelihoods](../livelihoods.md#design-53b-salt-along-links-already-used)).

- Control still reproduced generator 15 byte for byte. Both was byte-identical in parallel, in one process and under another hash seed. A checked run of salt 9022 found that none of 13,005 salt shipments opened a new link.
- Links used a decade after 1000 fell from design 53's 1,483, 1,763 and 1,650 to 878, 1,341 and 1,326, against generator 15's 717, 1,279 and 1,242. The remaining salt-only links, 138, 57 and 35 a decade, all follow links that only services used.
- Epidemic deaths in both were 1,139, 8,716 and 10,817, inside the envelope on 9022 and 41 and 9 above it on 9001, against 8,439, 20,757 and 18,523 in design 53. Households rose 1.9%, 2.0% and 3.4%, inside the band. Three of eight measures still fell just outside the envelope on every world. *Fail on the count.*
- Salt reached 1.7%, 0.6% and 1.4% of places more than 30 km from a source, against 79%, 18% and 44%. The arid world's brine springs were still never worked. *Fail.*
- The median households of places on marginal sites fell 16%, 23% and 45%, and of places on 9022's small islands 1%. *Fail.*
- The history grew 12.2%, 3.6% and 7.3% against 6%. *Fail on two worlds.* Timing on 9022 was rough on a loaded machine: medians of 88.6 s against 87.3 s, with the runs spread 9 s and 19 s. The 5% budget was not judged precisely, and by the creator's decision it no longer blocks design 53b.
- Region and lore checks passed on all nine regions; no lore changed.

*Learned:* carrying salt only where people already trade removes its effect on disease and keeps the history in the noise, but salt then travels a single step from its works. *Open:* the creator's call on market towns passing salt on, the separate step design 53 named, and on the marginal-place expectation, which is noisier than the change it asks for.

**Salt through market towns (design 53c).** The creator approved market towns passing salt on, as a second follow-up. Salt still moves only along links that food, ore, fuel, metal or services used that decade. A market town is a place holding the existing market role, which means two or more food suppliers of 2.0 or more for three decades. Salt goes cheapest first, after a place's own salt, along paths of up to four legs over used links. Every stop between maker and buyer is a market town, and the market towns resell with no markup. Each leg is hauled by its sender at link cost ÷ 110 work a unit. This rule was set and committed before the rerun ([livelihoods](../livelihoods.md#design-53c-salt-through-market-towns)). The 9022 brine springs are never worked because every site within 7 km has no woodland and so no fuel to boil brine; that is the frozen rule's outcome, not a bug.

- Control still reproduced generator 15 byte for byte. Both was byte-identical in parallel, in one process and under another hash seed. Checked runs found that none of the 16,383, 8,162 and 6,112 salt shipments on 9022, 9001 and 41 used a new link.
- Salt reached 4.4%, 3.0% and 2.1% of places more than 30 km from a source in salt (5.6%, 3.0% and 0.7% in both), up from 1.7%, 0.6% and 1.4% but far from half. The arid world's brine springs were still never worked. *Fail.*
- Two different limits cap reach. On 9022, only 11 of 180 distant places could be reached from any maker through market towns over the decade's goods links, so the network itself is the limit. On 9001, 107 had a path of at most four legs. There a checked run found makers' work and fuel exhausted in most unmet cases, because salt now comes after food trade and boiling shares fuel with the charcoal burners.
- In both, households rose 2.4%, 3.6% and 1.6%, and epidemic deaths (1,827, 7,075 and 6,859) stayed in the envelope. Measures outside the envelope numbered one, two and three: wars on 9022; raids and workshops on 9001; living places, wars and mines on 41. *Fail on 41 only.*
- Links used a decade after 1000 were 924, 1,370 and 1,318, against 878, 1,341 and 1,326 in design 53b.
- The median households of places on marginal sites fell 24%, 10% and 53%. *Fail.*
- The history grew 13.4%, 4.2% and 7.7%. *Fail on two worlds.* One rough run each put the arid world's generation 15.5% above control and the others 2.1% and 2.4%, on a loaded machine; by the creator's decision timing does not block the prototype.
- Region and lore checks passed on all nine regions; the region check now lets salt leave a market town that received it. No lore changed.

*Learned:* salt that may only follow existing trade stays local because the trade it follows is local: inland clusters do not touch the coast through market towns, and works short of spare work and fuel cannot supply what paths exist. *Open:* the creator's call on more salt supply (food for salt makers, fuel bought along links, or solar brine), on relays that do not need market towns, or on leaving distant places without traded salt.

**Salt supply (design 53d).** The creator approved a round on salt supply, keeping design 53c's market towns and used links. Three changes, set and committed before the rerun ([livelihoods](../livelihoods.md#design-53d-salt-supply)):
- A brine spring that passes the solar pan's test (15 °C or more, moisture 1.0 or less) is sun-evaporated as a `solar brine spring`, at 0.6 work and no fuel a unit; all 13 springs on 9022 pass, 2 of 12 on 9001 and none on 41.
- Salt makers buy fuel through the existing fuel market, along used links, nearest first, at 0.38 + link cost ÷ 80 work a unit to the seller, after the workshops.
- Salt makers buy food for their salt work, at 0.85 a unit of work, in a second round of food trade right after the salt step, with the barter discount extended to salt.

Expectation 3's reach is judged only over distant places with a path of at most four used links through market towns, of which at least half must receive salt.

- Control still reproduced generator 15 (regenerated from main with lore library 5) byte for byte in history, layers, rivers and lore. Both was byte-identical in parallel, in one process and under another hash seed. Checked runs found that none of 18,633, 12,622 and 8,509 salt shipments, or 0, 1,357 and 826 fuel purchases, used a new link.
- Salt made in the 1400s rose from 5,959, 1,962 and 736 to 6,282, 4,125 and 1,250. Every kind of source was worked, 9022's springs as solar brine.
- Of distant places with a path of at most four used links through market towns, 7 of 8 received salt on 9022 (88%), 25 of 145 on 9001 (17%) and 10 of 54 on 41 (19%). A further 171, 192 and 247 distant places had no path and received none. *Fail on two worlds.*
- In both, households rose 1.6%, 3.6% and 3.8%. Measures outside the envelope numbered five, two and three. Epidemic deaths were 569 (below the envelope), 12,174 (above it) and 12,098. Links used a decade after 1000 were 988, 1,486 and 1,374, the food sold to salt makers adding contacts. *Fail on 9022 and 41.*
- The median households of places on marginal sites went −10%, 0% and −30%. *Fail.*
- The history grew 15.2%, 7.5% and 7.8%. *Fail.* One rough run each put both at about +9% on 9022 and no slower elsewhere.
- Region and lore checks passed on all nine regions; no lore changed.

*Learned:* more supply carries salt to most reachable places on the arid world but not along the long relays of the wetter ones, and feeding salt makers by trade adds contacts of its own. *Open:* the creator's choice between adopting wild food alone and dropping salt; no further salt round is planned.

## Lore

**First lore increment.** The model in the [modular lore notes](../modular-lore.md) was tried on the saved version 11 histories of the temperate and tropical climates on seeds 3170, 40411 and 71853 (design 41), with no supernatural, told in 1500. Authored patterns sifted four situations: refuge origins, feud chains of two or more raids, former mining villages, and declining towns that had reached 125 households. Twelve modules added up to two consequences each: entities such as a treaty stone, old workings, a carried hearthstone or a trail of flight; customs such as a flight day, an oath to marry within the hills, a blood price or an enmity; and figures with name slots. Each raid that drove a place out got a claim from the raiders and one from the refugees, marked true, false or unsupported from the events.

- Every expectation held. A separate validator found no reference or truth mark at odds with the history on any world, and redrawing the names along one path changed nothing else.
- 76–115 of 758–1,026 living places held a site identity: 7–23 refugee communities, 43–75 former mining villages and 21–57 declining towns.
- Raids that drove a place out numbered 15–40 per world. The raiders' claim was true retaliation on 2–11, a true claim to the land on 3–10, and an unsupported charge of theft on 9–22. Where the raid was revenge, the refugees' claim that it was unprovoked was false: on 2–11 per world.
- Declining towns claimed to have been their people's greatest place; 0–8 per world truly had been, and 13–37 had not.
- A failure of selection: feud chains numbered 79–224 per world, and 51–158 of them were settled, giving 43–103 treaty stones a world. Most chains are one raid and its revenge between two places, with at most five places linked.
- A failure of variety: every former mining village got the same two modules, old workings and a claim that its hills gave out, and that claim was true for 40–72 of 43–75 villages.
- Only flight day and treaty stone add figures, so a path had at most two names to swap.

*Learned:* sifted situations, authored modules and attributed claims give consistent, checkable lore from a saved history with no model, and true, false and unsupported claims arise from the events themselves. Lore needs selection as much as generation: a shared history should be rare enough to matter, and modules need alternatives that compete. *Open:* the creator has not yet read the samples.

**More kinds of lore, selection and variety.** Real traditions tell mostly of origins, disasters, wars and lost places. They attach to something that still exists, and they survive only while someone carries them: Vansina's accounts, legends sorted by the monument they explain, the [dindsenchas](https://en.wikipedia.org/wiki/Dindsenchas), Oberammergau's plague vow, the [hunger stones](https://en.wikipedia.org/wiki/Hunger_stone), and the horse that found the Rammelsberg's ore. Design 42 added five situations drawn from events the history already records: founding lineages with living daughters, great dyings (40% lost to disease in a decade), hunger years (20% lost to deprivation), lost villages with a living neighbour, and ore finds by a living finder. It kept only feud chains with four or more raids, a seizure or flight, or three or more raids over 50 years. It capped each event situation at 12 per world by salience. Each situation got one module from each group of competing alternatives. It ran on the same six worlds.

- The validator found no failure, and all nine situation kinds occurred on every world. 266–321 of 758–1,026 living places (30–37%) held some lore. Each swap check passed, but along paths with only two figures.
- Selection: 15–39 feud chains per world were notable, of 79–224. With the cap, 12 were kept and 5–7 treaty stones resulted, down from 43–103.
- Variety: mining villages now split between old workings and slag heaps, and between "worked out", "the finding" and "lean years". "Lean years" was true for half to six sevenths of them. Each world's lore includes plague pits, vows, hunger stones, granaries, founders' cairns, ruins, treasure tales and an animal that found the ore.
- A failure: the expectation that no module exceeds 60% of its group failed on every world. Most cases were two-way groups of 12, where a split of 8 to 4 is ordinary chance. Others came from eligibility. The market square is possible more often than ruined quarters, and few refuges qualify for the hill oath. Two groups had a single module: the hunger cause, and the ruins every lost village receives.
- A failure: no lost-village cause claim was false. The carrier blames the most memorable nearby blow. Across all 86 lost villages of one world, 11 such claims would have been false. But the 12 largest villages, which the cap keeps, had suffered that blow themselves.
- Neighbours claiming that a great dying passed them by were wrong in 27 of 28 cases. Epidemics strike whole districts. Towns claiming the plague emptied them were right once in 121.

*Learned:* a world's history already holds the stuff of origin legends, disasters and lost places, and these give each world varied lore. Salience caps keep shared histories rare. They also select against error: the most notable cases are the best remembered and the most often true. Variety readouts need groups of three or more alternatives, or more applications per group. *Open:* political memory (rulers, conquest, liberation), belief and shrines, and stories of landmarks need records the history does not yet keep in usable form. The creator has not read the samples.

**Regional famine.** Hunger had been told one place at a time, but droughts are regional shocks with a centre, a radius and years. Famines are named and serve as reference points in oral chronologies, as with Luhya and Soninke famine names. Irish folk memory of the Great Famine centres on named people and places, stigma and denial. Finland keeps 78 quiet memorials of 1866–68, many at mass graves. Design 44 added a situation on the same six worlds: a drought whose struck places lost at least 100 households to deprivation in its decades, in at least five places. The five deadliest per world were kept. Each famine got a swappable name from eight canned epithets. It also got one module from each group: graves or a memorial stone at the worst-hit place; one struck place denying any deaths, or the worst-hit place accusing a neighbour of keeping its grain; and a haven outside the drought claiming it took in the hungry, or keeping a bread dole with an almsgiver.

- Every expectation held. The validator found no failure, and every world kept five famines of 10–18 qualifying. Kept famines killed 410–5,200 households and linked 23–134 places living in 1500, across one to six peoples. Each had a haven. The swap check passed.
- Denials were true 7 times and false twice, since most struck places lost no one; the worst-hit places were few. Accusations of hoarding were true 16 times and false 5.
- Famines cluster after 1350, when the land is full, so most of them fall within or near living memory in 1500.
- A failure: overlapping droughts become separate famines. On temperate 71853, two droughts of 1420–70 and 1430–70 share their worst-hit place. On tropical 71853, two share their haven.
- A failure: eight epithets repeat within a world. Three of temperate 3170's five famines are "the Bitter Harvests". Across all worlds it was 12 of 30, though the draw itself is uniform.

*Learned:* a famine told across the places it struck gives a shared history that touches far more places than a feud. The recorded migrations supply its haven and its debts of hospitality. Overlapping droughts need merging, and famine names need to be unique within a world, or drawn from what made each famine distinct.

**Merged famines with distinct names.** Luhya famine names come from a famine's cause or context, and Soninke year names mark each crisis apart. Design 45 merged qualifying famines that struck a common place in a common decade. It named each famine first from a feature of its own among its world's kept famines: the most deaths ("the Great Hunger"), the longest span ("the Long Dry"), more households fleeing than dying ("the Years of Wandering"), 25 or more places with deaths, three or more peoples struck, or a haven that took in 100 or more households. Six generic epithets followed, then ordinals. Names were assigned in order of first year, never repeating within a world.

- Every expectation held. Merging joined 2–4 droughts into famines of up to 90 years, leaving 8–15 famines per world, and no two kept famines shared a struck place in a common decade. Names were unique on every world before and after the swap. 20 of 30 famines were named from a feature of their own and 10 from the generic list; none needed an ordinal. The validator found no failure, every famine had a haven, and denials and hoarding claims were each both true and false.
- Merging made the deadliest famines larger: up to 8,700 deaths and 203 struck places living in 1500.
- The feature names are drawn in seeded order, so on two worlds the deadliest famine is "the Taking-In" rather than "the Great Hunger". On two worlds the swap drew the same name again, since only its one feature was free.

*Learned:* merged famines read as distinct events, and names from each famine's own features make them recognisable. A provider should rank features by how much they set a famine apart, not draw them at random, and a swap should exclude the current name.

**Ranked famine names.** Design 46 ranked a famine's feature names by how few of its world's kept famines shared them, ties in a fixed order, and made a swap skip the current name. Every expectation held. Every world's deadliest famine was "the Great Hunger", and each swap changed the famine's name while keeping names unique: "the Great Hunger" became "the Long Dry" on two worlds. 22 of 30 famines were named from a feature of their own. All of design 45's other checks held unchanged.

- "The Taking-In" was never used. Most famines had a haven that took in many households, so the feature ranked last. The same six feature names now recur from world to world: names are distinct within a world, but not across worlds.

*Learned:* ranking by rarity names each famine for what sets it apart on its world. Names that differ between worlds will need naming languages or place names, not more epithets. *Open:* the creator has not read the samples.

**A versioned lore file.** Downstream tools need lore as a file they can read without Worldwright's code. The Dwarf Fortress legends export is the precedent; DFHack writes a fuller `legends_plus.xml` because the vanilla export left out what viewers needed. Wikibase JSON gives a reference to another entity its type along with its id ([format](https://doc.wikimedia.org/Wikibase/master/php/docs_topics_json.html)). Design 48 saved design 46's lore, built from the generator 13 histories of the six benchmark worlds at 691d3fa, as `lore.json.gz` beside `history.json.gz` under schema `worldwright-lore/1`. Its header names the generator, seed, climate and the history's SHA-256, the module library version (`increment-5`), the settings (supernatural none, told in 1500) and the name providers. Every reference is a typed string such as `place:151307` or `event:e2185`. The file declares its reference kinds and where each one resolves. It also declares a vocabulary of situation, entity and custom kinds, claim predicates and figure roles, each with typed roles, literal values and a short gloss. It holds digests of the places and peoples it mentions. A separate reader that uses only Python's standard library returns places with everything attached to them, along with figures and their names, entities, customs and claims. It also prints a gazetteer.

- A failure: design 48's writer stopped on every world. It required references that design 46 sometimes leaves empty. When a refuge is abandoned by 1500, the refugees' claim that the raid was unprovoked has no speaker. On temperate 40411, one feud's first target had no recorded people. Design 49 declared both as possibly empty and left the content unchanged. Its validator reports a claim with no speaker as a content failure: 0–2 per world, 7 in all.
- A failure: on design 49's first run the reader flagged every ruin. Design 42 gives ruins to every lost village outside the module groups, and the writer's module list had missed that module. Once the list was fixed, every expectation held.
- The reader recovered every record: design 46's record rebuilt from its output matched the original exactly on all six worlds. All 4,150–4,830 history references per world resolved, and every place digest matched the history. The validator found no truth mark at odds with the history. A check outside the design flipped one claim's mark for each predicate, and the validator caught every flip, for all 17 predicates.
- Building twice gave identical bytes. Temperate 3170 regenerated at 691d3fa gave a byte-identical history and so an identical lore file. Redrawing the names along one famine changed only the `slots` section.
- Files were 289–333 KB of JSON, or 42–47 KB compressed, and mention 536–621 places and 8–13 peoples. All ten situation kinds occurred on every world, and 30–35% of living places held some lore.
- Under generator 13, 3 of 40 lost-village cause claims were false, where design 42 found none under generator 11, and "the Taking-In" names three famines.
- Places have no names in the history, so the gazetteer can only say "place 188295". Founding lineages' descent claims are 1,048 of 2,189 claims, and they crowd any listing of the places with most lore.

*Learned:* with typed references and a declared vocabulary, a reader can handle lore without knowing any predicate in advance. The strict writer also exposed gaps that the prototype's records hid. Claims with no speaker need a library fix. An untested option is to give such a claim to the refuge's people from its last census if they still live somewhere, and otherwise drop it. The creator read a gazetteer sample and found it fine.

**Generator 14 writes lore.** *Decided:* the creator adopted the lore file. Generator 14 builds lore from the saved history alone, after saving it, and writes `lore.json.gz` beside it. The library is version 1, design 46's modules, in `worldwright/lore`. The standard-library reader ships as `worldwright/lore/reader.py`. A validator in the tests, separate from the builder, resolves every reference, compares the digests and judges every claim again. `tests/check_region.py` runs it on any region that has lore. On the six benchmark worlds the ported library reproduced design 49's files exactly, apart from the library name and the vocabulary. People references and a famine's haven are now declared as possibly empty, so a gap the history leaves cannot stop generation. Flipping one claim's mark for each predicate was caught for all 17. Generating the standard benchmark seeds gave histories identical to generator 13's: the cold seed 41 byte for byte, and households in 1500 the same on arid 9022 and tropical 9001. Their lore passed the validator, with 113, 200 and 110 situations, 305, 388 and 245 claims, and 0–2 claims with no speaker. The arid world had 3 great dyings, against 12 elsewhere, and the cold world 3 feud chains and 2 famines. Lore on 24 other saved cold histories, each with different founders or land, passed with no failure. Building lore takes about 3 seconds a world. *Open:* claims no one is recorded as telling, places with no names, and descent claims that crowd out the rest.

**Library 2: living tellers, and lineages kept once.** Library 1 left two defects. When a refuge was abandoned by 1500, the refugees' claim that the raid was unprovoked went to the people of the place they fled, which could be unrecorded or extinct, so 0–2 claims a world had no speaker. And every living daughter of a kept founding lineage claimed it was founded from its mother: half of all claims, always true, citing no event, and repeating the parent that each place digest already holds. In the gazetteer a mother listed up to 20 such lines. Prior work agrees on both. Traditions survive only while someone carries them (Vansina). Genealogies are told to back a present claim and drop links that no longer matter: Bohannan's [Tiv charter](https://scilit.com/publications/2be587ef69b0d012b7570f7290e8ecaf) and [structural amnesia](https://www.cambridge.org/core/books/models-and-interpretations/postscript-structural-amnesia-1947-523/1AAA3CA220BD3FC89EECA4C797B9AC91). Dwarf Fortress keeps kinship as link records, which viewers draw as family trees apart from events. Library 2 gives a gone place's claim to the first people that still lives in 1500, trying the people of its last census and then the people it had when raided; with neither, the claim is forgotten. It drops descent claims. A lineage stays as its situation, with the mother and her living daughters, every place digest keeps its parent, and the reader now prints that parent. The record's untested option of the last census's people or nothing would also have forgotten 52 refugees' claims that the people they fled from still carries, since most refuges abandoned by 1500 had become peoples of their own that died with them. The validator now fails a claim with no speaker, or one told by a people that no living place holds. Geography and history are unchanged, so the generator stays at 14.

- On nine saved histories, the six benchmark worlds under generator 13 and seeds 9022, 9001 and 41 under generator 14, the validator found no failure. Of 10 claims with no speaker, 2 passed to the refuge's last people and 8 were forgotten. One more claim on 9001 had been told by a people no living place holds, and it too was forgotten. One claim on temperate 71853 passed from the people the refugees fled from to the refuge's own. No other claim changed.
- Claims fell from 3,127 to 1,562, and descent claims from 1,556 (50%) to none. Compressed files are 22–43 KB, down from 25–46 KB. The five places atop each of the nine gazetteers listed 304 claim lines, 186 of them descent, and 11 of the 45 places listed 9–20 descent lines each. They now list 154. 20 of the 45 still hold a lineage.
- Flipping one claim's mark was caught for each of the 16 predicates left. Building twice gave identical bytes, and redrawing the names along each world's deadliest famine changed only the `slots` section.
- Generating seeds 9022, 9001 and 41 gave histories byte-identical to generator 14's saved ones. Their lore passed the region check with 119, 212 and 95 claims, against 305, 388 and 245, and none without a speaker, against 0, 1 and 2.

*Learned:* a claim that only restates a recorded relation crowds out the accounts the claims layer is for. Descent claims should come back once claims age, when a genealogy can be reshaped or forgotten.

**Library 3: naming languages.** Nothing in a world had a name: the gazetteer said "place 188295", figures took two or three syllables from a shared list, and famine epithets recurred from world to world. The creator recalled a naming scheme with classes of names in something like southern, eastern and northern groups, a linguistic heritage. The source was not found. Sources checked:
- O'Leary's naming languages ([code](https://github.com/mewo2/naming-language), MIT; the notes page is gone). Sound sets, syllable shapes, spellings and reused morphemes, but one language per map.
- Sound-change appliers such as Zompist's [SCA²](https://www.zompist.com/sca2.html) and [Lexurgy](https://www.lexurgy.com/), no license checked. Regular, ordered changes turn a parent's words into a daughter's.
- [World Forge](https://github.com/dhlevi/world-forge), no license found. The closest match: culture families from a proto-language, daughters 2–6 sound shifts apart and kin to each other, grouped by heritage rather than by direction.
- Azgaar's generator ([repo](https://github.com/Azgaar/Fantasy-Map-Generator), MIT code). Culture sets name places from per-culture name bases built on real-world names, which Worldwright does not copy.
- Dwarf Fortress. Its languages are fixed per race; only the divine language is generated per world ([wiki](https://dwarffortresswiki.org/index.php/Language_words.txt)).

A language family that splits into regular branches, as Germanic splits into North, East and West, fits the recollection best. Library 3's provider tongues-v1 makes one: a language per founding people from a seeded inventory, syllable shapes, spelling and 64 distinct roots, and for each refuge people a daughter of the language of the people it fled. The daughter takes its parent's words through two or three of 20 regular changes, such as lenition, final devoicing or a vowel shift, and replaces a quarter of its roots. Names are drawn from the saved history after the rest of the lore, with their own seeds. Every place is named once in the language of its founding census and keeps the name when its people change or it is resettled, as place names outlive their founders. Every people is named in its own language, figures in their people's, and each famine as its ranked epithet "of" its worst-hit place (provider epithets-v3). Places, peoples, famines and figures never share a name within their kind. The place and people digests point to their name slots, each people digest records its parent language and changes, the gazetteer and the atlas show names, and `build(history, generation)` redraws every name and nothing else. Run on seeds 9022, 9001 and 41 at b0f15f2 plus this change:

- History and layers were byte-identical to those of `main` at b0f15f2, building the lore twice gave identical bytes, and `tests/check_region.py` passed. Its validator now also requires every place and people to be named, names unique within their kind, each place named in its founding people's language, and each famine named for its worst-hit place.
- 836–1,035 places, 11–47 peoples and 32–95 figures were named, with place names of 4–11 letters, median 6–7. 65–115 places now held by another people keep their founders' name.
- Redrawing at generation 1 changed 878–1,136 of 881–1,143 name slots and nothing else. The rest drew the same name again, since a small language has few short words.
- Related peoples read as related: on 9022 the Romwur's refuges became the Somwour, Ponwur, Beyvur, Comwul and Riswur, and the Mampa's the Panpa and Mopa. Founding languages differ in sound and spelling: Rathpaz, Proguth and Tranarath against Sesumon, Romsam and Sonpemsor.
- A failure: most refuge peoples name only their refuge, and 5 of 28 on 9022 and 15 of 42 on 9001 name no place, because their refuge's first census still held the people they fled. Kinship shows mainly in people names.
- A failure on the first try: a language with open syllables and nine consonants coined 64 roots but only 39 distinct ones, and ran out of names at 461 places. Roots are now distinct, and after 300 failed draws a name takes two roots and an ending. Forty seeds each gave 1,200 unique place names from one language.
- Names that read badly remain, such as Rayaiyai, Manggaw, Kainfaiy and Namourp. Lore files grew from 22–40 KB to 48–68 KB compressed, since every place and people now has a digest and a slot.

**Words with a meaning.** The creator asked for words that recur in place names with a fixed sense, such as fort, mountain or green, as English reuses -ford, -by and Green-. O'Leary's generator keys a morpheme to a meaning in the same way. Each language now coins a one-syllable word for 24 meanings. Eleven are heads: mountain, sea, lake, river, marsh, hill, wood, hold (a refuge, the fort), well, field and town. Thirteen are qualifiers: old, new, the four directions from the founding place, high, white, green, red, black, copper and iron. Daughter languages inherit these words through their sound changes. A name uses a word only where it is true of the place at its founding, by thresholds declared in the file's vocabulary: relief within 5 km, water within 1–2 km, biome, temperature and moisture from the region's layers, and refuge, well village, farmland, known deposits and direction from the founding place from the history. Names then take a qualifier and a head, an opaque root and a head, or roots alone, in an order each language draws. Each place-name slot records its words' meanings, and each people digest records how its language writes all 24. The gazetteer prints "Thravru "... town"", and the atlas shows meanings in the place panel. *Decided for review:* names now read `layers.npz` as well as the history, and the lore header records its digest. Lore without layers names places from the history alone.

- On 9022, 9001 and 41, 60% of place names carried a word with a meaning: 618 of 1,035, 559 of 937 and 498 of 836. The arid world's commonest were town, well, lake and sea. The tropical world's were wood, town and lake, with green 38 times. The cold world's were wood and lake, with white 14 times.
- Kinship now shows in place names too. On 9001 the Wedbamun's word for hold is *ru*, and two of their refuge peoples named their refuges Muru and Wotoru. On 9022 the Nazor's *tar* (lake) and *gar* (mountain) became *tal* and *gal* in their daughter's tongue.
- The validator passed, rebuilding gave identical bytes, and a test with made-up layers confirmed that the heads and qualifiers follow the thresholds. Compressed lore files grew to 52–73 KB.
- Failures: "town" fits every place, so "... town" tells nothing, and it is the commonest head on two worlds. Roots alone still give names such as Sjosjlousju.

*Learned:* a language tree that follows the recorded descent of peoples makes related names without copying real ones, and naming from the saved files keeps it swappable. A fixed word for each meaning makes names readable as a language and shows kinship in place names, not only in people names. *Open:* whether the names read well enough to the creator, a founder's name in place names, and whether the five founding peoples should share a distant ancestor.

**Languages over time (tongues-v2).** The creator asked for fuller languages, downstream from history, with vocabularies and grammars drawn apart and a measure of how good a language is. The [design notes](../languages.md) record the prior work: Tolkien's languages and myths, the Swadesh lists and Lees's replacement rate, borrowing by field from the World Loanword Database, iterated learning, and Zompist's sound changes. Provider tongues-v2 (`worldwright/lore/language.py`, names in `names.py`) gives each founding language three parts with their own seeds: sounds (inventory, syllable shapes, spelling), a vocabulary (118 authored core meanings in eleven fields, the 24 place words and 64 roots), and a grammar (word order, compound order, seven affixes and place-name patterns). A refuge people's language is born in the year it arose as its parent's then. Each language takes a dated sound change every 150–350 years and replaces each word with 2.1% chance a century. A people's first raid, war, submission, famine, plague, mine, market and city give it a word dated to the event, borrowed from the other party at a rate set by its field and fitted to the borrower's sounds, or coined from two of its own words such as hunger+year. Its first such event with each other people may replace the word with theirs at half that rate. A place name is formed in the founding year from that year's words, and ages with its founders' language until another people holds the place or it is abandoned. A people's name takes the people affix in the year it arose, and a figure's name joins meaningful words, such as *black oak*. The quality score is the geometric mean of five measures: distinct, clear, short, varied and roomy. Each founding language keeps the best of four sound systems. Each living people's digest has a dictionary giving every word's origin and year, and the event or people it came from. `reader.py --languages` prints each language. Run on seeds 9022, 9001 and 41 at 0e31d3d plus this change:

- History and layers were byte-identical to those of `main` at b0f15f2, building the lore twice gave identical bytes, and `tests/check_region.py` passed. The validator now also checks each name's founding year, that a name stops ageing only once its place changed hands or was abandoned, and each word's event and source people.
- Over 40 seeds a single sound system scored a median 0.83 and at worst 0.46. The best of four scored a median 0.86 and at worst 0.81. In year 1500 the worlds' languages scored 0.49–0.86, lower because sound changes merge words. *Clear* is the weakest measure, 0.2–0.4, since one-syllable words are often a sound apart.
- 844 of 1,035, 617 of 937 and 576 of 836 place names have changed since they were formed, and 120, 199 and 247 are fossils. The reader shows both forms: "Wemthem "lake old", named Wemtham in 0". A daughter of it is named Wemlem.
- The 5–8 living languages of each world hold 210–255 replaced words, 27–33 coined and 11–13 borrowed. On 9001 the Migimin borrowed *miy*, war, from the Losch in 720, and the Firzuhu took it from the Migimin the same year.
- A failure on the first try: only the first such event could give a word, and that event was nearly always between kin, so the three worlds borrowed 0, 1 and 1 words. Borrowing at a first contact with each other people fixed it.
- Failures that remain: some coinages run long, such as *scheingesotze* for market, and refuge peoples of one parent share its people prefix: Vengnate, Vengren and Vengnin on 9001. Compressed lore files grew to 68–97 KB.

**A rough translator.** The creator asked to translate curated English into the generated languages. Each grammar now adds past and future markers, cases for "to" and "at", five pronouns and the particles *and* and *not*, all drawn after every earlier draw. `worldwright/lore/translate.py` reads simple English into clauses of meanings and roles, after Grammatical Framework's abstract syntax, and writes them in a language's word order, compound order and affixes. Greenberg's universals place an adposition after its noun only in a verb-final language. Vulgar's commercial translator handles the same range of simple sentences. On seeds 9022, 9001 and 41 every name slot was byte-identical before and after, and only each language's grammar sketch and dictionary grew. `tests/check_region.py` passed and seven tests cover word order, tense, both cases, pronouns, possession, names and gaps, shared subjects and the missing copula. Firzuhu on 9001 writes "The raiders came to Xeiwir and took the cattle" as *Waraneinruthureih thauzith Xeiwir-feith zas rurhuszith rauthihureih*, and the verb-first Migimin as *Gu mumgi limimilomiligi hi-Xeiwir nin gu hihi limli*. Failures: a verb the language lacks, such as *burn*, is kept in brackets, and sound changes leave homophones in sentences, as *zur* is both give and hearth in Firzuhu.

**Readable languages.** The creator asked for an opinion, independent of the score, on whether the languages feel good and are readable and pronounceable. A reading of twelve founding languages (seeds 1–12, `experiments/lang_gallery.py`) judged a third good, a third passable and a third poor. The score caught the two worst, at 0.47 and 0.49, but rated most of the rest 0.72–0.82 whether they read well or not. It missed five problems:
- spellings an English reader misreads: *x* or *sj* for *sh*, and *c* for *k* before *e*;
- most words ending alike, as in *-le* or *-il*;
- clusters that sound changes left behind, such as *-nm* or *zl-*;
- the same vowel shift taken twice, which left one language almost all *u*;
- homophones in a sentence, such as *tey tey* for "old song".

Spellings are now limited to those an English reader reads as meant. Initial and final consonant pairs follow English-sayable rules, and each sound change mends what it breaks. A language never repeats a sound change. It skips a change that would merge more than 2% of its words, after the finding that contrasts that distinguish many words resist merging (Wedel, Kaplan and Jackson 2013), or one that would flatten its endings or make more than 12% of its sounds diphthongs. Two measures join the score: endings, the effective number of three-sound word endings over 90, and spelling, the share of words that read back as spoken. *Short* now counts written letters. Figure names have at most four syllables.
- The same twelve seeds now score 0.80–0.88. Seeds 1 and 12 rose from 0.47 and 0.49 to 0.82 each. By ear, seed 1 went from *Thlepake* and *Thlezle* to *Floblo*, *Yagli* and *Oshima*, and seed 7's *Xonyonich* became *Shonyonech*.
- On 9022, 9001 and 41 the history and layers were unchanged, building twice gave identical bytes, and `tests/check_region.py` passed. Languages in year 1500 scored 0.81–0.91, against 0.49–0.86 before.
- Failures that remain: seed 12 still ends words in *-iru* and *-kiri*, and the score now says so (endings 0.77). Epenthesis fills names with *e*, as in *Himehisaus*. Palatalisation makes many names begin *Chi-*. The score still compresses: every language lands between 0.80 and 0.91, so it rejects bad draws better than it ranks good ones.

**Remaining readability fixes.** The creator asked for the remaining problems to be fixed too:
- Epenthesis now opens only clusters that start with a stop or a fricative other than *s*, with a copy of the vowel before it, so *Himehisaus*-style names full of *e* are gone.
- Neighbouring obstruents agree in voicing.
- Replaced words and grammatical forms never take a form the language already has, and a sound change may merge at most 1% of words. Ten of the twelve gallery languages now have no two meanings sharing a word, and the other two have one to four.
- A new *beginnings* measure, which drift also respects, catches words that start alike.
- A root and *town* mostly gives way to roots alone.

The score was the last problem. Before setting it, I rated the gallery by ear. The old geometric mean had a rank agreement of 0.00 with those ratings: *clear* dominated it, and it ran against the ear. The score is now 1 less the sum of each measure's shortfall, with *clear* counted only below 0.25. On a fresh rating of the same seeds, after the score had changed which sound systems were kept, rank agreement was 0.55, and scores spread over 0.78–0.99. The two languages rated worst, *Lulselsis*/*Blilisle* (seed 2, 0.78) and *Therederewe*/*Eyeymo* (seed 10, 0.88), scored lowest. A measure of diphthong share added nothing.
- On 9022, 9001 and 41 the history and layers were unchanged, building twice gave identical bytes, and `tests/check_region.py` passed. Languages scored 0.80–1.00, and lore built in 3.5 s on the 47-people world.
- Limits: the ratings are one reader's, over twelve languages, so 0.55 is weak evidence. The score still ranks some languages wrongly, as seed 8 (0.99, rated 5 for names like *Pibabguk*) shows. Refuge peoples of one parent still share its people prefix (*Veng-* on 9001), by design.

*Learned:* dated change gives names the layers Tolkien gave his: old names are worn and opaque, new ones transparent, and fossils keep the form of their last speakers. Words from events turn a history into a vocabulary. Most such words are coined, since first events fall within a people. *Open:* whether the creator finds the languages usable, a common ancestor for the founding peoples, grammar change in daughters, and words shaped by myth once claims age.

**Political memory (design 50).** Annals and oral traditions most often keep rulers, conquests, rebellions that threw off a lord and holy places, and the history recorded no ruler. The prior work and the proposal are in [political and sacred memory](../political-memory.md): Dwarf Fortress positions, Crusader Kings houses, Felt-style sifting, the Anglo-Saxon Chronicle, Henige and Miller on king lists, and founders' cults, battle abbeys and inauguration sites. The creator approved its five questions with the recommended answers: rulers recorded in the history by generator 15 with every outcome as in generator 14, reigns rather than persons, no effect on outcomes, holy places as lore entities whose power is belief, and names from the naming languages. Generator `worldwright-regional/15` adds a `rulers` section, `{reigns, houses}`, and a `battles` list on each war event. Its source is the ruler-death draw that successions already makes, so it draws nothing new. Library 4 adds five situations: royal houses, conquests, liberations, fallen seats and broken realms. Each has a group of three or four competing modules. It also adds five kinds of holy place, six claims judged from the record, and names for rulers, houses and realms, with ranked epithets for rulers. The [as-built notes](../political-memory.md#as-built) give the rules. The six expectations were frozen and committed (9074366, rebased as 2cf8b28) before any run. Run at 4bb2089 (rebased onto main as a56afe3) on seeds 9022 (arid), 9001 (tropical) and 41 (cold) with `region.generate(seed, folder)`, as `python -m worldwright generate --seed N --output DIR --no-open` calls it, against generator 14 at 4280e64. Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3, Windows 11. The scripts are in the untracked `experiments/political-memory-50/` and the runs in `runs/pm50/`.

1. *Outcomes untouched: held.* On all three seeds the history with `rulers` and `battles` removed was identical to generator 14's, and `layers.npz` and `rivers.json` were byte-identical. Library 3 lore built from both histories in one process differed only in the generator name and the history digest.
2. *Record consistent: held.* `tests/check_region.py` now checks the reigns against the events and every census, and replays each recorded death against the `polity` stream. Every crisis ends a `died` reign at its polity that year, and every `died` falls on a drawn death. No reigns overlap, and every census polity of two or more places, in every decade, has exactly one reign.
3. *Record cheap: failed.* The section is 162, 129 and 114 KB compressed (1.63%, 1.14% and 1.18% of the history), against under 100 KB and 1%. The 33 KB estimate was for bare reigns. Each reign keeps ten named fields, nulls and event links included. Generation took 67.0 → 67.6 s (+0.9%), 53.9 → 54.2 s (+0.6%) and 52.5 → 54.2 s (+3.2%). Those are the means of two interleaved runs, of which the history stage changed by 0.2–1.3 s and lore by 0.2–0.4 s. The cold world misses the 2% limit on one fast generator-14 run (50.5 s); its second pair differed by 0.3 s, and runs vary by about 4 s.
4. *Sizes: failed on two worlds.* Reigns were 6,717, 5,334 and 4,816, all in range. Conquests of ten or more places numbered 118, 102 and 22, and liberations leaving five or more 111, 86 and 22, so the cold world missed both. Houses of five or more reigns still reigning numbered 37, 54 and 140, against 10–40. Every cap of 12 bound except broken realms, with 4 on 9001 and 5 on 41.
5. *Predicates both true and false: failed on the cold world.* `restored_line` (8/4, 6/6, 7/5 true/false) and `never_conquered` (8/4, 5/7, 10/2) held everywhere. `unbroken_line` held on 9022 (10/2) and 9001 (6/6), but all 12 cold houses were unbroken. Among all living polities of two or more places, 13 of 63, 13 of 93 and 47 of 106 were never conquered, so it is mostly false, narrowly on the cold world.
6. *Names swappable: held.* Renaming every ruler of the first kept house (55, 59 and 60 rulers) changed only `slots`, 61–70 values. The validator found no failure on either build. Flipping one claim of each new predicate was caught for all six on every world.

Not expected: `ruled_since` was false for all 36 claims; no seat had rulers within 30 years of its founding. `land_was_ours` was true for 5, 7 and 4 of 12, and `fell_while_divided` for 8, 9 and 2. Every region passed `tests/check_region.py`. Two generations in separate processes gave identical history and lore files, and so did rebuilding lore from the saved files. Hashes (SHA-256, first 16 hex digits), history then lore: 9022 `5980e8c9f13942ca`, `b5b7088c5880e1f3`; 9001 `5f8af35078f7c4b5`, `be643fae197d1f68`; 41 `8e90ab1538ca211b`, `0ce9288c1107d2cf`. Histories grew by 1.3–2.0% to 10.1, 11.6 and 9.9 MB. Lore grew from 90, 97 and 69 KB to 128, 129 and 104 KB, with 439–572 named rulers. The lore stage took 0.2–0.4 s longer.

- A failure the record's rules make: a capital that loses every subordinate keeps its ruler, whom the death draw cannot reach. Reigns over 80 years numbered 136, 148 and 388. Of these, 63, 88 and 303 headed no polity of two or more for over half their censuses. On the cold world 104 of 210 open reigns sit at such capitals, and the longest has lasted 1,090 years, from a chiefdom crisis in 410 at place 114279. Such reigns enter king lists, as Chinsolyom the Long, 690–980, on 9001.
- A failure of selection: on the cold world a chiefdom ruler's death is always a crisis, so 3,601 of 4,816 reigns began `contested`, and a king list that keeps every contested reign kept 46 of 60. Two of 12 king lists on 9022 and 41 were mostly reigns of ten years or less. Reigns of one decade make 38–49% of all reigns, and 211–713 reigns start and end in one year.
- A failure of sizing: the cold world's polities are fewer and smaller, so the 9001-based ranges did not transfer. Its long-lived houses were all unbroken and 10 of 12 never conquered.
- A failure of names: a realm takes a root and the place affix, so in a language with a prefix every realm starts alike, as Vroklo, Vroniful and Vrofo on 41, or Houmigomu and Houmiru on 9022.
- Readouts: lone cities won 16 of 118, 21 of 102 and 3 of 22 conquests. 15, 7 and 4 liberations rose the decade after the taking. 28 of 63, 43 of 93 and 24 of 106 living polities are ruled by houses too young for a king list. Of 298, 183 and 59 restored lines, none lacked an earlier reign of its house at the seat. Cadet houses numbered 150, 121 and 51. Holy places per world were 4–5 royal barrows, 4–5 founders' tombs, 8–9 cairns of the fallen, 0–3 victory chapels and 0–2 inauguration stones.
- A side finding: library 3's spelling score varied with Python's string hashing. Where two sounds were both spelled *th*, the reader's table kept whichever a set gave last, and the score chooses among four sound systems. On 9022 one of four hash seeds gave different lore bytes. The table is now built in sorted order (b6fe8a0, on main as 5d25a75), and four hash seeds give the same bytes.

Samples for the creator, from the lore files (a house, a conquest and a liberation per world, claims in brackets as marked):
- 9022. Neradhi has reigned at Hovou since 320: 55 reigns, from Ronaga (320–330) through Kumonaja the Long (880–990) and Hudhefodhu the Conqueror (1170–1190) to Thenakouro the Long (1410–). Royal barrows stand at Hovou, a holy place. Hovou says its line is unbroken since 320 [true], that it has had rulers since its founding in 170 [false] and that it was never conquered [false]. Peiyoborou, under Neiyo the Conqueror, took the 52-place realm of Tebere in 1240 from Biyoke the Last; a cairn for the fallen stands at Tebere. Peiyoborou says Tebere was its land before [false]; Tebere says it fell because it was divided [true]. Hurzour threw off Shil in 1340, ten years after Shil took it, and keeps a day for Musoungme the Liberator; it says its old line was restored [false].
- 9001. Koujesung has reigned at Chemchisoun since 100: 59 reigns from Piniske, whose tomb is a holy place, through four Conquerors in 1160–1310 to Chintifi (1480–). Chemchisoun says it was never conquered [true]. In 1290 it took the 61-place realm of Pomchei from Shinische the Last; it says Pomchei was its land before [true], and Pomchei that it fell while divided [true]. Tofen threw off Nuti in 1470 under Shisnensou the Conqueror, an epithet rarer here than the Liberator, and says its old line was restored [true, in living memory].
- 41. Bontairje has reigned at Bourjaibair since 280, 60 reigns, and its king list keeps 46 of them. Mejem took the 73-place realm of Fuji in 1440; both claims are false and in living memory. Cheimu threw off Kouve in 980, 150 years after being taken, under Felchezi the Restorer [restored line true].

*Learned:* reigns can be recorded beside a history without touching an outcome. The record is consistent enough for a validator to replay every death, but its rules leave immortal rulers at capitals without subordinates. Ranges sized on one world did not hold on a cold one. *For the creator to decide:* whether a capital's reign should end when it loses its last subordinate; whether a chiefdom's crisis should count as contested in a king list; whether to compact the record, for example by dropping derivable fields, to meet the size budget; whether generator 15 and library 4 are adopted as tried.

**Political memory, revised (design 51).** The creator read design 50 and approved four recommendations ([after design 50](../political-memory.md#after-design-50)). First, a reign ends `diminished` at a census where its capital heads no other place, and a new house begins if it regains subordinates. Second, a succession is contested only if some place broke away, so a crisis that loses nothing is an heir's succession, in a chiefdom as in a kingdom. Third, the rulers record keeps only what cannot be derived (`worldwright/history/rulers.py`), and generation checks that the saved form gives back every field. Fourth, design 50's generator 15 and library 4 are not adopted as tried. The generator keeps the name `worldwright-regional/15`, which never reached `main`, so design 50's saved files use the earlier, uncompacted form. The atlas tells a house the lore does not name by where and when it was founded, as in "A ruler of a house founded here in 1100 has reigned since 1430". The six expectations of design 50 were rerun as frozen, with no threshold changed. Run on the code of 2473f76 on seeds 9022, 9001 and 41 (its atlas wording was refined after the runs, and generation does not use it), against generator 14 at 5d25a75 (4280e64 with the spelling fix), with library 3 lore for expectation 1 built by that commit's lore package. Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3, Windows 11. The scripts are in the untracked `experiments/political-memory-51/` and the runs in `runs/pm51/`.

1. *Outcomes untouched: held.* On all three seeds, the history with `rulers` and `battles` removed was identical to generator 14's, and `layers.npz` and `rivers.json` were byte-identical. Library 3 lore built from both histories in one process differed only in the generator name and the history digest.
2. *Record consistent: held.* `tests/check_region.py` replays every recorded death, ties each crisis, contested reign and crisis heir to its event, and checks that at every census the reigning places are exactly the capitals of two or more places.
3. *Record cheap: held.* The section is 60.9, 48.1 and 44.7 KB compressed (0.62%, 0.43% and 0.47% of the history), against 162, 129 and 114 KB before. Generation took 110.4 → 109.2 s (−1.1%), 96.6 → 98.0 s (+1.4%) and 95.6 → 96.8 s (+1.4%), as means of two interleaved runs. The machine was busier than in design 50: runs were about 40 s slower, and repeats of one configuration differed by up to 13 s, so the timing cannot resolve 2% well.
4. *Sizes: failed.* Reigns were 7,155, 5,692 and 5,607, so the arid world exceeded 7,000 because diminished capitals that regain subordinates start new reigns. Houses of five or more reigns still reigning numbered 35, 42 and 37, so 9001 exceeded 40. Conquests and liberations were unchanged at 118, 102 and 22 and at 111, 86 and 22, because the rules change no outcome; the cold world still has too few. Broken realms were 12, 4 and 5, so that cap binds only on 9022.
5. *Predicates both true and false: held.* `unbroken_line` was 7/5, 4/8 and 5/7 true/false, `restored_line` 8/4, 6/6 and 7/5, and `never_conquered` 8/4, 3/9 and 8/4. Among living polities of two or more places, 13 of 63, 13 of 93 and 47 of 106 were never conquered, so the claim is false for most, narrowly on the cold world.
6. *Names swappable: held.* Renaming every ruler of the first kept house (53, 35 and 56 rulers) changed only `slots`, 60, 42 and 62 values, with no validator failure. Flipping one claim of each new predicate was caught for all six on every world.

Not expected: `ruled_since` was again false for all 36 claims. `land_was_ours` was true for 5, 7 and 4 of 12, and `fell_while_divided` for 8, 9 and 2. Every region passed `tests/check_region.py`. Two generations in separate processes gave identical files, and lore built under four `PYTHONHASHSEED` values gave one digest per world. Hashes (SHA-256, first 16 hex digits), history then lore: 9022 `abbd65708a7f5d2f`, `4a106c1de80b1b6a`; 9001 `bf7c4f3c973cde18`, `a2c5cffe15242a93`; 41 `4a5e0c0ebc1996d3`, `dd33a825da2df65a`. Histories grew by 0.6–0.9% to 10.0, 11.5 and 9.8 MB. Lore grew from 90, 97 and 69 KB to 126, 124 and 96 KB, with 306–512 named rulers.

- The immortal rulers are gone. Reigns over 80 years fell from 136, 148 and 388 to 53, 43 and 44, and none heads a lone capital; the longest are 150, 140 and 130 years. Diminished reigns number 682, 625 and 1,060.
- Contested reigns fell on the cold world from 3,601 of 4,816 to 2,084 of 5,607. Its king lists now keep 11–21 reigns and forget 2–28, where one kept 46 of 60.
- A failure the new rules make: reigns that start and end in one year rose from 211–713 to 1,267, 994 and 968. Most (492, 426 and 718) are contested reigns crowned at a crisis that took every subordinate and then diminished at that census. Reigns of ten years or less are 54–57% of all.
- Capitals flicker: on the cold world, 875 of 1,353 founded reigns begin at a capital whose last reign was diminished, each starting a new house. Of 1,451 houses there, 37 still reign with five or more reigns.
- Readouts as in design 50: lone cities won 16 of 118, 21 of 102 and 3 of 22 conquests. 15, 7 and 4 liberations rose the decade after the taking. 28 of 63, 51 of 93 and 69 of 106 living polities are ruled by houses too young for a king list, up from 28, 43 and 24, because a diminished capital's line restarts. Of 292, 178 and 58 restored lines, none lacked an earlier reign of its house at the seat. Two, one and three of 12 king lists were mostly reigns of ten years or less. Realm names still share a prefix, as Houmihoumu, Houmigomu and Houmiru on 9022.

Samples for the creator, from the lore files:
- 9022. Grigilifi has reigned at Treifu since 100, 53 reigns from Blebotu (100–110) to Biyogoumu the Conqueror (1460–), with royal barrows at Treifu. Treifu says its line is unbroken [true] and that it was never conquered [true]. Peiyoborou took the 52-place realm of Tebere in 1240, and Hurzour threw off Shil in 1340, as in design 50.
- 9001. Togorama has reigned at Tochomvi since 730, 35 reigns, with an inauguration stone. Vuchuloja was conquered in 1400, and Chulvuvai the Restorer took the throne back by rebellion in 1410. So Tochomvi's claims of an unbroken line and of never being conquered are both false.
- 41. Dinchemfeim has reigned at Mendeim since 240, 56 reigns from Siki the Long, whose tomb is a holy place, to Fimchezi (1490–). 17 of its 56 reigns began contested. Mendeim's claims of an unbroken line and of never being conquered are both true.

*Learned:* ending reigns with the realm removes the immortal rulers and cuts contested reigns, and dropping derivable fields brings the record well under budget. The sizes still do not hold across worlds. The arid world now has slightly too many reigns, 9001 slightly too many long houses, and the cold world too few conquests and liberations, which no record rule can change. *For the creator to decide:* whether to adopt generator 15 and library 4 as revised; whether to resize expectation 4's ranges per world, since it was sized on 9001 before this trial; and whether a reign crowned at a crisis that took every subordinate should be recorded at all.

*Note on expectation 4, added after the creator's review:* the cold world's conquests and liberations are outcomes of the simulation, which no rule of the record can change, and the ranges were sized on 9001 alone, before any trial. The creator kept the ranges as frozen.

**Political memory, design 51b (a follow-up, not a frozen trial).** The creator decided that a ruler crowned at a succession crisis that leaves the capital no other place never held a realm, so no reign is recorded there. The seat has no open reign until it heads subordinates again, when the existing rule crowns a `founded` reign with a new house; the ruler who died keeps the crisis as the event the reign ended in, which the compact record now saves when no reign began at the seat as the ruler died. A broken realm's `heir` may therefore be empty, and a breakaway's house is a cadet of the house whose ruler died in the crisis. Run on the code of this follow-up's commit, on seeds 9022, 9001 and 41, with the scripts of design 51 (runs in `runs/pm51b/`), with no timing comparison. Every region passed `tests/check_region.py`; the history without `rulers` and `battles` was again identical to generator 14's, with byte-identical `layers.npz` and `rivers.json` and library 3 lore differing only in the generator name and history digest; and lore built under four `PYTHONHASHSEED` values gave one digest per world. Hashes, history then lore: 9022 `57097c5020dc97c4`, `8a5548f010fa67fe`; 9001 `002b0abc43505b26`, `51e55722a2134d67`; 41 `49b7edcf5d89a5a6`, `f0685b436f6a1aac`.

- Crises that crowned no one: 1,137 of 3,619, 989 of 2,898 and 1,395 of 3,601.
- Reigns fell to 6,550, 5,197 and 4,842, so the arid world is under 7,000. Reigns that start and end in one year fell from 1,267, 994 and 968 to 662, 499 and 203; contested reigns ended by the census in their own year are gone, and most of the rest are heirs or rebels conquered in the decade they began. Contested reigns are 871, 639 and 670.
- Houses rose from 1,781, 1,461 and 1,451 to 2,351, 1,997 and 2,102, because a capital that regains subordinates in the decade of its crisis now founds a house where the contested ruler's line used to go on. Reigning houses of five or more reigns are 32, 27 and 20, inside 10–40 on every world. Conquests and liberations are unchanged at 118, 102 and 22 and 111, 86 and 22, so expectation 4 still fails on the cold world.
- A new failure: `unbroken_line` was false for all 12 royal houses on 9022 (2/10 on 9001, 3/9 on 41), so the predicate is no longer both-valued on the arid world. Of the false seats, 10 of 12, 10 of 10 and 7 of 9 had a crisis that crowned no one, which leaves a gap in the line. The other claims stayed both-valued: `restored_line` 8/4, 6/6 and 7/5, `never_conquered` 6/6, 5/7 and 5/7. Name swaps changed only `slots` and every claim flip was caught.
- The rulers section is 59.0, 46.7 and 42.5 KB compressed (0.60%, 0.42% and 0.44% of the history). Lore files are 122, 120 and 91 KB, with 427, 218 and 244 named rulers. Living polities too young for a king list are 31 of 63, 66 of 93 and 86 of 106.

*Learned:* dropping the realmless crisis reigns removes most one-year reigns, but because the seat waits, a lone capital's line breaks at every such crisis, and long unbroken lines become rare. *Decided:* the creator adopted generator 15 and lore library 4 after this follow-up passed the checks above.

**Political memory, design 51c (a follow-up, not a frozen trial).** Design 51b left every royal line on the arid world broken, because a seat that a crisis left alone founded a new house when it regained subordinates. The creator approved a fix ([after design 51](../political-memory.md#after-design-51)). Such a seat keeps its house while it has no reign and restores it, in a reign that begins `restored`, when it heads subordinates again. It forgets the house only if the place falls or is taken by war or submission; a seat taken as a vassal hands the house to the vassal path. `unbroken_line` is now true while no other house held the seat: every reign there is of one house and none ended in a conquest or submission, and a gap with no reign does not break the line. `tests/check_region.py` checks that a restored reign follows a crisis that crowned no one with no fall between, and that a new house after such a crisis follows a fall or a taking. Run as design 51b (runs in `runs/pm51c/`), with no timing comparison. Every region passed `tests/check_region.py`; the history without `rulers` and `battles` was identical to generator 14's, with byte-identical `layers.npz` and `rivers.json` and library 3 lore differing only in the generator name and history digest; lore built under four `PYTHONHASHSEED` values gave one digest per world. Hashes, history then lore: 9022 `fa05fca8568280ff`, `02cd14a7deb8d086`; 9001 `a6aacf65c7d1df4d`, `656b4365d0bd8c91`; 41 `78e89f351e2bbbd1`, `6c48be18e8ae0309`.

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Reigns | 6,550 | 5,197 | 4,842 |
| Reigns that start and end in one year | 662 | 499 | 203 |
| Restored reigns | 890 | 791 | 1,167 |
| Houses | 1,455 | 1,197 | 933 |
| Reigning houses of five or more reigns (10–40) | 35 | 48 | 63 |
| Conquests, liberations (50–150) | 118, 111 | 102, 86 | 22, 22 |
| `unbroken_line` true/false | 10/2 | 5/7 | 10/2 |
| `restored_line` true/false | 8/4 | 6/6 | 7/5 |
| `never_conquered` true/false | 9/3 | 4/8 | 9/3 |
| Rulers section, compressed | 59.9 KB, 0.61% | 47.6 KB, 0.42% | 43.4 KB, 0.45% |
| Lore file | 127 KB | 125 KB | 102 KB |

- Every predicate is both true and false on every world again. Reigns and one-year reigns are as in design 51b, since only houses changed.
- Houses fell below design 51's (1,781, 1,461 and 1,451), and with fewer, longer lines, reigning houses of five or more reigns rose above 40 on 9001 and the cold world, so that part of expectation 4 now fails there, beside the cold world's conquests and liberations.
- Living polities too young for a king list are 28 of 63, 45 of 93 and 43 of 106. Named rulers number 540, 322 and 493.

*Learned:* keeping the house through an empty decade restores lines without recording a realmless ruler; most crisis-emptied seats regain subordinates under the same house.

**Mythology before year 0 (design 52).** The creator approved the [mythology proposal](../mythology.md) with the recommended answers to its nine questions. Lore library 5 ([as built](../mythology.md#as-built)) gives every people a creation myth and an origin myth, read from the land around its first hearth at year 0. It adds deities as figures, holy places as entities and three claim predicates. Generator 15 is unchanged.

The trial follows design 52 as frozen, run on the code of this entry's commit (on `bb355c0`), with seeds 9022 (arid), 9001 (tropical) and 41 (cold) told in 1500 with supernatural none. The environment was Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3 and Windows 11. The baseline was generator 15 with library 4, regenerated at `9e1e01e` into `runs/mythology/`; the trial output is in `runs/trial52/`. Every region passed `tests/check_region.py`.

The scripts are `experiments/mythology/trial52.py` (expectations 1–6 and 8, the readouts) and `timing.py` (expectation 7). Readings fixed before the first run where the frozen text leaves room:

- "A founding myth" in expectations 3 and 4 means a founding people's creation and origin myths together, as expectation 4's "the five founding myths" does. Expectation 3 is also reported per single myth.
- "Water motifs lead" means a beginning of *earth diver*, the beginning every homeland could take.
- Expectation 5 compares pairs of daughters of one parent with every pair of peoples whose founding ancestors differ, using each people's creation and origin motifs together.

1. *Geography and history untouched: held.* `history.json.gz`, `layers.npz` and `rivers.json` were byte-identical to the baseline on all three seeds. Library 5's lore, with the myths section, deity figures, holy entities, myth claims, deity slots and their vocabulary removed, equalled library 4's apart from the library version.
2. *Myths read only their own time: held.* Every founding people's myths built from the history truncated at year 0, and every daughter's built from the history truncated at its birth year, equalled those built from the whole history. Deity names formed with fresh languages matched the file.
3. *Every people has myths anchored in its land: failed.* The failure is in the sea clause.
   - All 33, 47 and 11 peoples have both myths.
   - Founding peoples have 4–7 anchored episodes each, at least 3 on every world. Per single myth, 2, 2 and 2 of the 10 myths per world hold fewer than 3; one myth on 9022 holds 1.
   - The validator confirmed every anchor's requirement at its cell.
   - No founding myth carries a sea motif without the sea, and none appears on 41. But 3 daughter peoples on 9022 and 5 on 9001 keep their parent's beginning, *raised from the salt waters*, though their refuges miss the sea and their flights do not reach it. A beginning with no like feature at the refuge is unmoored (kept without a place) rather than dropped, so the expectation's wording catches it. Whether an inherited memory of the sea is wrong is for the creator; the rule was not tuned.
4. *The land shows, and myths differ: held.*
   - Distinct beginnings among the five founding peoples: 4, 4 and 3.
   - Founding peoples with a motif of their world's climate: 2 (sun or drought), 4 (rain or forest) and 4 (ice or winter).
   - Across the 15 founding peoples, no beginning leads more than 3: *raised from the salt waters* 3, *first tree* 3, and *first body*, *parted parents*, *earth diver* and *thawed from ice* 2 each, *baked by the sun* 1.
   - *Earth diver* leads 2. Counting *raised from the salt waters* as water too, 5 lead, still within the limit.
5. *Inheritance is legible: held.* Every daughter keeps at least one cognate deity whose name the validator re-forms, and every daughter has at least one dated transformation. Mean Jaccard of motifs:

   | | 9022 | 9001 | 41 |
   | --- | --- | --- | --- |
   | Daughters of one parent | 0.93 (184 pairs) | 0.92 (196 pairs) | 0.79 (7 pairs) |
   | Different founding families | 0.34 | 0.21 | 0.26 |
   | Gap | 0.59 | 0.71 | 0.53 |
6. *Belief stays belief: held.* The validator found no failure, and flipping one claim of each new predicate was caught on every world. Across the 15 founding peoples, all living in 1500, `covenant_kept` was true for 4 (all on 9022) and false for 11. Each world has at least one `punished_for` claim: 2, 8 and 5.
7. *Cheap and repeatable: held.* Lore grew from 127, 125 and 102 KB to 144, 145 and 110 KB (+13.7%, +16.3% and +8.7%). Building lore took 5.25 → 5.71 s, 6.32 → 6.88 s and 4.43 → 4.56 s, as medians of two interleaved runs in separate processes (+0.46, +0.55 and +0.13 s). Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, gave the generator's bytes on every world.
8. *Names are swappable: held.* Redrawing every deity of founding people 0 (4, 4 and 3 deities, with 3, 7 and 2 daughter peoples) changed only `slots`: 16, 32 and 9 values, the daughters' cognates included. The validator passed.

Hashes (SHA-256, first 16 hex digits), history then lore: 9022 `fa05fca8568280ff`, `3d351ed015b5e9f7`; 9001 `a6aacf65c7d1df4d`, `c093fbf0aef3f8a6`; 41 `78e89f351e2bbbd1`, `dd7861af6086f40a`.

Failure readouts:

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Holy places, forgotten | 89, 70 | 99, 80 | 27, 17 |
| Cells held holy by two or more peoples | 10 | 17 | 1 |
| Daughters with no anchored episode besides the flight | 0 of 28 | 2 of 42 | 0 of 6 |
| Covenants told broken: by the great plague, by anything else | 0, 2 | 1, 7 | 4, 1 |
| `punished_for` with a false premise | 2 of 2 | 7 of 8 | 5 of 5 |
| Myths living, lost | 8, 25 | 8, 39 | 5, 6 |
| Daughter peoples that only ever held one place | 24 of 28 | 41 of 42 | 6 of 6 |

- *Water-led myths:* 2 of 15 by *earth diver*, 5 of 15 with the salt waters.
- *Interpretations whose premise is false:* 14 of 15. A people almost never let its duty lapse before the disaster, so `punished_for` says, falsely, that it did. Only Vengbilshe on 9001 (took a lord before 790) is unsupported.
- *Motifs never drawn on any world:* *always was* (no requirements, so always outweighed by salient motifs) and *over the sea*, so no `landing` exists. *Over the mountains* and *animal ancestor* were drawn on one world each, *down the river* on two. *Invert* never applied, because no daughter fled a raid by its parent's people. No myth is `carried`, because every founding people lives in 1500 and every lost myth is a daughter's.
- *Names that read badly:*
  - Rain, a sky god of Zairoun on 9022, is an English word.
  - Wabmi and Wabyi share one pantheon on 9022.
  - Nis and Fes on 9001 are very short.
- *Daughters' myths barely differ from their parents' in motifs.* Transformations move or drop anchors, and only shaping episodes are ever dropped. That is why siblings score 0.79–0.93. Beginnings and people episodes with no like feature are kept unmoored: the salt-waters failure above, and the mountain-bones beginning of Yirfir on 9001, whose refuge has no high ground.
- *Claim text is terse:* the reader prints duty keys ("keep hearth") rather than glosses, and changes without the episode they touched.

Samples for the creator, from `python -m worldwright.lore.reader LORE --myths` and the claims:

- **9022.** Truviyilou (living, founding):
  - Creation: the world was made from the body of Kovifo, the mountains its bones (at the peak 150 km E, 140 km S, a holy place). Jithone stood on the peak to hold up the sky, the grass is Doufu's hair, and the lake is Tefo's footprint.
  - Origin: the first people climbed out of a cleft in the mountain, then came down from beyond the mountains by the pass, and a fish showed them the first hearth. Tefo filled the waters with fish, and Kovifo promised that hunger would never come while the people kept the holy place.
  - Its daughter Thrufeberei (710, living) moved the peak, lake and emergence to its refuge, promoted Jithone to chief and replaced the journey with "Jithone led the people out of Zaklo to a new hearth". Kovifo is now Hovifo and Tefo Thefo.
  - Interpretation: Thrufeberei says it has lived at Plinou since the beginning [false]. Jorop says its covenant broke in 1110 because it did not keep its first hearth inhabited [false: the hearth was never abandoned before].
- **9001.** Yirte (living, founding):
  - Creation: the world was made from the body of Nis. Nidhir holds up the sky on the peak, Eyzidhir's rain weeps for the dead, and the marsh is land Fes left unfinished.
  - Origin: the first people rose out of the lake, called up by Fes, a deer showed them the hearth, and Nis gave grain.
  - Its daughter Yirfir (890, living) lost the peak and marsh, which its refuge lacks, so Nidhir faded to a spirit, and the rain god, now Heyzidhir, became chief.
  - Interpretation: Vengbilshe says its covenant, that the great sickness would pass it by, broke in 790 because it took a lord [unsupported].
- **41.** Fezoun (living, founding):
  - Creation: sky and earth lay joined until Feltei pushed them apart. The marsh is land Moulming left unfinished, the lake its footprint, the river its path to the sea.
  - Origin: the people rose out of the lake and were always here. Feltei promised that the great sickness would pass the first hearth by while the people took no lord.
  - Its daughter Felimche (790, lost) re-anchored marsh, lake and river at its refuge, and made Moulming chief. No daughter on the cold world lives in 1500.
  - Interpretation: Fezoun says the plague of 710 broke its covenant because it took a lord [false: Mendeim was in no other polity before 710].

*Learned:* myths read from year-0 land are anchored, varied by climate and repeatable, and leave history untouched at a cost of about 15% of the lore file and half a second. Covenants judged by the record are mostly broken, and interpretations of the breaking mostly false. Daughters re-anchor well but keep motifs their refuge cannot support. *For the creator to decide:*

- whether a daughter should drop or recast an inherited beginning, such as the salt waters, that its refuge cannot support, which is expectation 3's failure;
- whether `punished_for` should be told only when its premise is at least arguable;
- whether *always was* and arrivals over the sea need weights of their own;
- whether library 5 is adopted as tried.

*Note on fix 3:* both motifs already had nonzero weights in design 52. Over the 15 founding peoples, *always was* had an expected 1.4 draws, and *over the sea* an expected 1.6, possible only at the 5 sea homelands, none of them on 41. Drawing neither was chance: about a 23% and a 15% chance respectively.

**Mythology, design 52b (a follow-up, not a frozen trial).** The creator approved three fixes after design 52 ([after design 52](../mythology.md#after-design-52)):

1. A daughter tells an inherited beginning its refuge cannot support as a memory of the homeland it was first told in, anchored there (`remember`).
2. `punished_for` is told only where the record shows the duty lapsed, and is then unsupported.
3. *The world always was* weighs 2 instead of 1, and journeys are drawn by salience instead of evenly.

Both weighting rules were fixed before the rerun. Design 52's record above stands.

The run follows design 52's, on the code of this entry's commit, with the same scripts, environment and baseline. Readouts for fix 3 and names were added to `trial52.py`, and the outputs are in `runs/trial52b/`. Regions were generated one at a time, because three in parallel ran out of memory beside another session's runs.

Every region passed `tests/check_region.py` and `tests/check_lore.py`. History, layers and rivers were byte-identical to the baseline, and library 5 minus myths still equals library 4. Myths built from truncated histories matched. Lore files were 144, 145 and 110 KB (+13.6%, +16.3% and +8.6%). Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, gave the generator's bytes on every world.

Hashes, history then lore: 9022 `fa05fca8568280ff`, `7147449406e19915`; 9001 `a6aacf65c7d1df4d`, `05618cf8892b879c`; 41 `78e89f351e2bbbd1`, `3f37db8b311859ea`.

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Beginnings remembered from an earlier homeland | 4 (3 salt waters, 1 sun-baked) | 11 (5 salt waters, 4 earth diver, 2 first body) | 0 |
| Sea motifs told of a homeland without sea | 0 | 0 | 0 |
| Peoples telling a broken covenant; blaming a lapsed duty | 2; 0 | 8; 2 | 5; 0 |
| Founding peoples drawing *always was* | 1 | 0 | 1 |
| Founding peoples drawing *over the sea* | 3 | 1 | 0 (no sea homeland) |
| Founding peoples drawing *always here* (design 52) | 0 (3) | 3 (3) | 2 (5) |
| `here_from_the_first` true, false | 4, 1 | 4, 2 | 4, 0 |
| Mean Jaccard: siblings, strangers, gap | 0.93, 0.34, 0.59 | 0.92, 0.21, 0.71 | 0.79, 0.24, 0.55 |
| Holy places; cells held holy by two or more peoples | 92; 12 | 104; 20 | 30; 1 |
| Lore build, medians of two interleaved runs | 9.89 → 11.76 s | 10.18 → 10.28 s | 5.82 → 5.99 s |

- *Fix 1 holds.* The design 52 expectation 3 failure is gone: no sea motif is told of a land without sea. 15 daughters now hold a holy place in an ancestor's homeland, which is why shared holy cells rose. Unanchored people and gift episodes in daughters are still kept without a place, as before; fix 1 covers beginnings only.
- *Fix 2 leaves few claims.* Only 2 of 15 broken covenants are blamed. 9022 and 41 have no `punished_for` claim, so design 52's expectation 6 clause "at least one per world" would now fail on both. One of the two blames on 9001 is Lijiri's: its holy place is now the remembered shore in Likleysho's old homeland, which no place of Lijiri's keeps, so fixes 1 and 2 together make its duty lapse.
- *Fix 3 overshoots for journeys.* Drawn by salience, an arrival over the sea weighs 8 or 4 where the sea is rare, and *always here* weighs 1. So on 9022, 3 of 5 founding peoples arrive over the sea and none is always here. *Always was* is drawn twice across the 15. The rule was not retuned after the run.
- *Names are unchanged by the fixes.* Rain is still a sky god on 9022, the only deity name that spells an English word from the language's glossary. Nis and Fes on 9001 are the only names of three letters or fewer. Six pairs of gods in one pantheon share their first three letters: Wabmi and Wabyi and their cognates in four more pantheons on 9022, and Taigorme and Taire on 41.
- *Timing is unresolved.* The machine was loaded, and library 4 alone took 9.9 s on 9022 against 5.25 s in design 52. The +1.87 s there is within the spread of single runs (9.3–12.5 s), so this run cannot say whether the 1 s budget still holds. The fixes add no measurable work.

*Learned:* remembering an unsupported beginning keeps daughters faithful to their land and their past, and removes design 52's failure. Telling blame only where it is arguable leaves it rare, because peoples seldom let their duty lapse before a disaster. Weighting journeys by salience makes arrivals common rather than occasional. *For the creator to decide:*

- whether to accept that most worlds have no `punished_for`, or to widen what counts as a lapsed duty;
- whether journeys should keep salience weights or return to even draws with a fixed small weight for arrivals over the sea;
- whether to regenerate names like Rain that spell an English word.

**Mythology, design 52c (a correction of 52b within the approved fixes).** Design 52b's record above stands. Two corrections, with the rule fixed and committed before the rerun:

1. *Fix 3, as approved, means small weights.* Beginnings and journeys are drawn evenly among eligible motifs, without salience. *The world always was* and *over the sea* each take a fixed weight of 0.5, against 1 for every other motif. *Over the sea* stays unavailable where a homeland has no sea. People episodes keep their salience weights.
2. *Blame rests on the people's own history.* The duty to keep the holy place reads only a creation place in the people's own homeland. A beginning remembered in an earlier homeland (fix 1) gives no holy place to keep. A people with none cannot be blamed for neglecting one. What counts as a lapsed duty is not widened. Design 52's expectation 6 clause, "at least one `punished_for` claim on every world", no longer holds under fix 2, and design 52b showed it failing on 9022 and 41.

Names are left as they are; regenerating English-word names is the creator's call.

The rule was committed as `c22bd07` before the run; the results are on the code of this entry's commit, with design 52b's scripts and baseline, in `runs/trial52c/`. Seeds were generated one at a time.

Every region passed `tests/check_region.py` and `tests/check_lore.py`. History, layers and rivers were byte-identical to the baseline, and library 5 minus myths still equals library 4. Myths built from truncated histories matched. Lore files were 145, 145 and 111 KB (+14.1%, +16.3% and +8.9%). Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, gave the generator's bytes on every world. Timing was skipped, because the machine was still loaded: 29 Python processes were running.

Hashes, history then lore: 9022 `fa05fca8568280ff`, `d32046c8b167a225`; 9001 `a6aacf65c7d1df4d`, `07afb792a132c8f3`; 41 `78e89f351e2bbbd1`, `f54d2f7dd36fc60b`.

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Beginnings remembered from an earlier homeland | 0 | 7 (5 earth diver, 2 first body) | 0 |
| Sea motifs told of a homeland without sea | 0 | 0 | 0 |
| Peoples telling a broken covenant; blaming a lapsed duty | 2; 0 | 8; 1 | 5; 0 |
| Founding peoples drawing *always was*; expected at weight 0.5 | 0; 0.62 | 0; 0.65 | 0; 0.64 |
| Founding peoples drawing *over the sea*; expected at weight 0.5 | 0; 0.54 | 0; 0.40 | 0; 0 (no sea homeland) |
| Founding journeys: always here, down the river, over the mountains | 1, 4, 0 | 4, 1, 0 | 2, 2, 1 |
| `here_from_the_first` true, false | 4, 1 | 4, 2 | 4, 0 |
| Distinct beginnings; peoples with a climate motif | 3; 2 | 3; 4 | 3; 4 |
| Mean Jaccard: siblings, strangers, gap | 0.93, 0.41, 0.52 | 0.92, 0.23, 0.69 | 0.79, 0.28, 0.51 |
| Holy places; cells held holy by two or more peoples | 91; 10 | 103; 20 | 30; 1 |

- *The sea failure stays fixed.* No sea motif is told of a land without sea. With even draws, fewer parents hold a beginning their daughters' refuges lack, so only 7 daughters remember one.
- *Neither small-weight motif was drawn.* Across the 15 founding peoples the weights give an expected 1.9 draws of *always was* and 0.9 of *over the sea*. Drawing none has a chance of roughly 15% and 40%. The weight was not changed after the run.
- *Even beginnings favour the motif every homeland can take.* *Parted parents*, which needs nothing, leads 6 of the 15 founding myths, exactly design 52's limit of six. *Earth diver* leads 4, within its limit of five. Climate motifs still show on every world (2, 4 and 4).
- *Blame is rare and rests on the people's own history.* The only `punished_for` is Vengbilshe's on 9001: the great plague of 790 broke its covenant, and its hearth had taken a lord before. It is unsupported. Lijiri's design 52b blame, which rested on a remembered holy place, is gone. 9022 and 41 have none, so design 52's "at least one per world" does not hold, as recorded above.
- *Names are unchanged.* Rain on 9022, Nis and Fes on 9001, and pantheons with gods sharing their first three letters: five pairs on 9022, such as Wabmi and Wabyi, and three on 41.

*Learned:* small fixed weights keep rare myths rare, and on these three worlds rare means absent. Even draws let the unconditioned *parted parents* lead more myths than any motif of the land. Blame told only from a people's own record is rare but sound. *For the creator, as already put:* whether to widen what counts as a lapsed duty, and whether to regenerate English-word names. New: whether even beginning draws, which reach design 52's limit for one motif, should stay.

**Mythology, design 52d (widened lapses; rule and expected numbers fixed before the run).** The creator answered the questions after design 52c ([after design 52c](../mythology.md#after-design-52c)):

- widen what counts as a lapsed duty, still from the people's own history and arguable;
- *parted parents* leading 6 of 15 founding myths is fine;
- names will follow a "Common" convention in a separate proposal.

Design 52c's record above stands.

*The first rule widened nothing.* It was fixed before any code, and checked by an independent dry run (`experiments/mythology/predict52d.py`) on the saved histories, which 52d does not change. It read only the hearth and its homeland:

- *keep the hearth:* the hearth abandoned, or its households below half their peak;
- *take no lord:* the hearth, or a place of the people within 25 km, under a capital not of the people;
- *keep the holy place:* the people's own creation place unkept at any census.

It predicted the same single blame as 52c. Per covenant, the hearths grew at almost every census until the disaster, no homeland place came under a foreign capital, and most covenants broke early: 8 of 15 in the plagues of 710 and 790 or before 650. (The note committed before the run said 9; the count is 8.)

*The second rule, fixed after that dry run and before any code,* adds a place of the people anywhere: abandoned, for the hearth duty (`place_abandoned`), or under a capital not of the people, for the lord duty (`place_ruled`). Its rules are in [after design 52c](../mythology.md#after-design-52c). Because it was chosen after seeing the first rule fail on these worlds, these three seeds do not test it independently.

*Expected before the run,* from the dry run:

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Broken covenants | 2 | 8 | 5 |
| `punished_for` told, all unsupported | 2 | 3 | 4 |
| By lapse | `place_abandoned` 2 | `hearth_ruled` 1, `place_ruled` 2 | `place_ruled` 3, `place_abandoned` 1 |

Every told claim rests on a dated census of the people's own places, and none on a remembered holy place. Everything else should equal design 52c's output, apart from the added claims, their slots and ids, and the vocabulary.

*Result: as expected.* The run is on the code of this entry's commit, in `runs/trial52d/`, with seeds generated one at a time and no timing, at the creator's direction.

- `punished_for` was told 2, 3 and 4 times, by exactly the predicted lapses. Every claim's premise is supported by the people's own record, and every claim is unsupported, since the gods' part is belief.
- 8 of the 9 rest on the widened clauses (`place_abandoned` 3, `place_ruled` 5); only Vengbilshe's (`hearth_ruled`) would have been told before. Most of them concern the plague of 710 on 41 and of 790 and earlier on 9001, where the people had lost a village or let one be ruled from a foreign capital in the centuries before.
- 6 of 15 broken covenants are still not blamed: 5 on 9001 and 1 on 41.
- Apart from the new claims, their ids and slots and the vocabulary, the lore equals design 52c's.

Checks:

- Every region passed `tests/check_region.py` and `tests/check_lore.py`.
- History, layers and rivers were byte-identical to the baseline.
- Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, gave the generator's bytes on every world.
- Flipping a `punished_for` status, or replacing its `lapse` with another, was caught on every world.
- Lore files were 145, 145 and 111 KB.

Hashes, history then lore: 9022 `fa05fca8568280ff`, `9d2708621bb04926`; 9001 `a6aacf65c7d1df4d`, `1b5c2c373bd48295`; 41 `78e89f351e2bbbd1`, `5076d8ed986f2b27`.

Samples:

- Jorop on 9022 says its covenant broke in the famine of 1110 because it did not keep its first hearth inhabited. The record shows a place of the Jorop abandoned before then.
- Fezoun on 41 blames the plague of 710 on taking a lord: a place of the Fezoun was ruled from another people's capital before 710.

*Learned:* hearths and homelands almost never fail before an early disaster, so arguable blame needs the people's other places. With them, 9 of 15 broken covenants are blamed, every one by a dated record, and the validator re-derives each claim's lapse.

**Common tongue, design 54 (Common names and a filter for bad words; expectations frozen before any code).** Library 6 adds two things, frozen in [design 54](../common-tongue.md#design-54-frozen):

- Common names: English calques of names still transparent to their holders in the told year, with opaque names kept native.
- A filter that redraws any generated name spelling a word on the LDNOOBW lists, at commit `5faf2ba`, which are kept in `worldwright/lore/badwords/` under CC BY 4.0.

The run used the code at commit `f1235c3`. The baseline is library 5, regenerated from a clean export of `fdeba10`. Seeds were generated one at a time, with no timing, at the creator's direction. The run used Windows 11, Python 3.12.10, NumPy 2.2.6 and SciPy 1.15.3. The script is `experiments/common/trial54.py` and the outputs are in `runs/common54/`. GeoNames `cities15000` and an authored list of 32 brands were used for the clash check, outside the repository.

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Network: places; share of living households; source people; since | 86; **18.2%**; 3; 510 | 652; 78.8%; 1; 500 | 649; 94.0%; 0; 300 |
| Places calqued, kept (calque share; expected 15–60%) | 55, 980 (**5.3%**) | 48, 889 (**5.1%**) | 79, 757 (**9.4%**) |
| Kept places that would take a partial calque | 413 | 355 | 315 |
| Houses calqued, kept; realms; deity and famine epithets | 42, 18; 61; 145, 4 | 40, 7; 46; 156, 5 | 34, 12; 40; 47, 2 |
| Calques by fallback: synonym, qualifier, kept (expected ≤ 10%) | 9, 5, 4 (**30.5%**) | 6, 9, 0 (**31.2%**) | 9, 9, 3 (**25.6%**) |
| Most frequent non-head word (expected ≤ 15%) | **north 23.6%** | **green 37.5%** | **green 21.5%** |
| Exact clashes with cities of 100,000 or brands | **Norman, Miri, Mito, Fuji** | none | **Fuji, Dokri, Chengde** |
| Slots listed in `filter.rejected`; slots renamed (expected ≤ 1%) | 21; 13 (0.67%) | 36; **24 (1.45%)** | 26; **17 (1.13%)** |
| Native slots changed in all (expected ≤ 2 × renamed) | 18 | **51** | 24 |
| Lore, compressed (expected ≤ +10%) | 148,678 → 173,103 (**+16.4%**) | 148,509 → 173,437 (**+16.8%**) | 113,522 → 135,421 (**+19.3%**) |
| Slots outside one people's place redraw | 1 place | 2 places, 1 famine | 1 famine |

- *The filter held.* No name, `formed_as`, deity cognate or Common form on any world spells a listed word, by the validator's independent matcher. A planted word in a place, a deity and a Common name was caught each time. Rain on 9022 was kept.
- *Two counts of redrawn names.* `filter.rejected` also lists slots that rejected a flagged candidate the baseline had already skipped as taken. Their names did not change. By the listed count, 9022 fails the 1% limit and 9001 holds the cascade limit.
- *What else changed.* Other native slots changed only by cascade. Some took a value a redrawn name freed. Others mention a changed name, such as 17 deity cognates of one redrawn god on 9001. The frozen "nothing else changes" did not name these. History, layers, rivers and every other lore section were byte-identical to the baseline.
- *Every clash is an old native name.* The generated names *Fuji*, *Norman* and the others are kept because they are opaque. No calque matched a large city or a brand.
- *Calques are rare because transparency is rare.* By 1500 sound change has made most names opaque, and many places have changed hands. So the few calques lean on the qualifiers *green*, *north*, *east*, *west* and *south*, and on fallbacks.
- *Usable lists.* Matches came from 10 languages' lists, all through entries of four letters or more. Six of the 28 lists, in other scripts, have no usable entry: Arabic, Persian, Korean, Thai, Chinese and Klingon. Each world has 4 to 11 dictionary words the filter would flag. These are reported only.
- *Common is mostly not what speakers say.* Speakers name most calqued places natively in claims, since they are mostly the place's own people: 15 of 16, 17 of 19 and 34 of 35.
- *Source people.* The network's source people is the one with the most living households on 41 and 9001. On 9022 it is not.

Checks:

- Every region passed `tests/check_region.py` and `tests/check_lore.py`.
- Flipping a calque to a wrong word, or a kept name to a calque, was caught.
- Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, gave identical bytes.
- Redrawing Common's English words changed only Common slots.

Hashes, history then lore: 9022 `fa05fca8568280ff`, `50309768c4c246d1`; 9001 `a6aacf65c7d1df4d`, `972918db453e8073`; 41 `78e89f351e2bbbd1`, `537be5c6fa8180e8`.

Samples:

- On 41: *Copperwood (Norchup)*, "wood copper", named *Narchop* in 190.
- On 9001: *Green Southtown (Koungislo)*, a qualifier fallback.
- On 9022: *the Kingdom of Houmu (Houmigomu)*.
- On 41, Fezoun's sky god is *Feltei, the One of the Cloud*.

*Learned:* a filter applied at the draw is deterministic and cheap. It renamed about 1% of names and left no flagged form. A Common that calques only transparent names covers 5–9% of a map in 1500 and repeats a few qualifiers. The questions for the creator are listed in [design 54 results](../common-tongue.md#design-54-results).

**Common tongue, design 54b (the creator's answers to design 54).** [Design 54b](../common-tongue.md#design-54b) makes three changes:

- It allows half-translated names (*Mibourde Brook*).
- It widens the English table, with English-only qualifiers from each place's ground and history, and leaves *green* and the directions for last.
- It stores every compound name as a pattern and ids, rendered from the name slots: kept and half-translated Common names, realms, deities, and native and Common famines.

The run used this entry's commit on generator 16 histories, which came with main. Seeds were built one at a time, without timing. The script is `experiments/common/trial54b.py` and the outputs are in `runs/common54b/`.

| | 9022 | 9001 | 41 |
| --- | --- | --- | --- |
| Places calqued, half-translated, kept | 63, 423, 556 | 46, 417, 456 | 88, 296, 463 |
| Places with English in their Common name | 46.6% | 50.4% | 45.3% |
| Calques by fallback | 22.2% | 17.4% | 18.2% |
| Top non-head word in calques | west 23.8% | green 30.4% | green 18.2% |
| One people's place redraw: other places; other slots | 1; none | 2; none | 0; none |
| Lore, compressed | 169,570 | 167,929 | 145,569 |

- All 151 tests passed, as did ruff, `check_region` and `check_lore`, with no flagged word on any world.
- The lore bytes were identical under four hash seeds.
- A renamed place no longer changes any famine or realm slot.
- The top word is still above 15%, because calques translate the native meanings.
- Rulers' names and calque values still store joined text.

*Learned:* half-translation brings English into about half of each map without hiding the native names. Building compounds from ids confines a redraw to the names it touches.

## Performance

**Generation time.** A world took about five minutes, 95% of it in the history. Most of that went to two loops. The founding spacing test made 142 million distance checks, mostly after the map had filled. The mining search re-sorted suppliers and tried empty fuel sources. The fixes:

- Check each decade's free sites against a blocked-cell mask.
- Sort each workshop's suppliers once a decade, and drop sources that cannot fill a batch.
- Share one travel search per place between trade and founding.
- Run those searches in background processes, started at the beginning of generation and fed nearest-first.
- Cache the seed-independent mesh.

Seeds 9022, 9001 and 41 then took 19, 13.5 and 21 seconds. Every summary measure of their histories was unchanged. *Decided:* exact matches with earlier output are not required for speed, but these changes kept them. Parallel and single-process runs give byte-identical files. Remaining cost is mostly the mining search, recording 87 values per place per decade, and the 50 MB uncompressed history file.

**Search cost.** Each travel search took 31 ms. Of that, 11.6 ms was fixed SciPy overhead, because the three-layer graph has 786,000 nodes and 70% of them have no edges. Dropping those nodes once per world cut a search to about 21 ms with identical results. Seeds 9022, 9001 and 41 then took 17.8, 12.6 and 19.7 seconds, or 23.9, 17.3 and 25.2 in a single process. Half of each search re-walks land after a boat landing. Pruning that layer where walking is already cheaper would be exact, but SciPy cannot prune mid-search. Hierarchical preprocessing such as contraction hierarchies would cost more than the few hundred searches per world it replaces, and a coarser grid would change routes.

**Fuller land.** Scouts, pioneers and wells gave 3.3–3.8 times as many places, and generation rose to 38–64 seconds. Exact changes to mining, trade links, village knowledge, the census and food trade cut that to 27–42 seconds with seed 2129's saved history byte-identical. A frontier-ordered search queue did not help, because eight workers manage only about 190 searches a second while settlement through year 500 asks faster; it was dropped. With polities and the 1,500-year history, a world took 45–70 seconds and seed 2129's history file was 37 MB. *Decided:* the saved history keeps only what the atlas, the region checker and the benchmark read. Each census row dropped from 91 fields to 15 plus the people and polity fields, founding decisions keep their departures but not every sponsor's options, and route and field-clearance events are no longer recorded. Seed 2129's file fell to 7.9 MB, and the benchmark seeds generated in 36–56 seconds instead of 45–68, with the atlas data, kept census fields and departures identical. *Open:* whether speed needs work.

**Mining orders.** Under generator 14 the arid seed 9022 spent most of its history in the metal-trade step. A profile showed why: 8.2 million workshop orders in 1,500 years, 8.1 million of them for workshops with no usable fuel source, which still walked their ore suppliers. That added up to 113 million supplier checks for 5,528 batches. Reserves, labor, fuel and freight capacity only fall within a decade. So once a source or workshop cannot fill the smallest batch, it never will that decade. Skipping it is the exact pruning of Minoux's lazy greedy selection ([submodlib notes](https://submodlib.readthedocs.io/en/latest/optimizers/lazyGreedy.html)). The changes:

- Drop a workshop from the decade's orders once no fuel source can fill a batch, or its own labor cannot cover one.
- Skip sites that could not fuel a batch even burning their own fuel. Start each workshop's fuel list at the first source that can.
- Keep each link's fares and flood closures, and each place's raiding range, which do not change.
- Skip recomputing a heard-of mask when the place has heard of no one new.
- Take the nearest seat, district or raid target with `min` instead of sorting.

Seeds 9022, 9001 and 41 went from 239, 60–62 and 59–67 seconds to 69–70, 57–61 and 55–65. The arid history fell from 230 seconds to 62. The other two saved 2–4 seconds, within run-to-run noise. Saved histories, lore and layers stayed byte-identical in parallel and single-process runs. Timings came from two interleaved runs per seed of `main` (7c6d7ca) and the change, both unpinned. The laptop was an i9-12900H with 14 cores running Windows 11, Python 3.12.10, NumPy 2.2.6 and SciPy 1.15.3. Other programs were running, and repeat runs differed by about 5 seconds. Founding now takes about half of the history, mostly in its option checks, travel searches and seeded draws. Politics, war and the census take most of the rest. Options not taken:

- Seeded draws cost about 5 seconds per world, mostly in NumPy's seed setup. Only a faster reimplementation of that setup would cut it. Untested.
- Founding could skip draws for options that fail draw-free tests, but that changes the recorded rejection counts. Untested.
- More than eight search workers gained about 1.5 seconds.
- The 115–170 searches the main process runs itself while waiting cost 4–8 seconds.
- Vectorising route tracing gave identical routes but no gain, because Dijkstra is 78% of a search.

## Scope

*Decided* with the move to Python relief: remove the Node adapter, the four-phase model and the completed experiment code. Render reads only current (schema 5) regions, and older saved atlases keep their own HTML. Research runs stay in the untracked workspace, and lasting findings go in this record.
