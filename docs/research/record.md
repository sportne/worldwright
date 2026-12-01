# Experiments, findings and decisions

A short record of the completed work. Each entry says what was tried, what it showed and what was decided. The detailed write-ups, scripts and run outputs are in the git history. Revision `a1acbc1` has the experiment code and notes up to the funded expedition. Revision `72465d1` adds the founding-choice trial and the last Node-based generator.

## Physical geography

**Terrain source.** Three sources were compared across several seeds: WorldEngine with PyPlatec plates, a short Python noise generator, and Mapgen4. In a blind eye-level review the creator chose Mapgen4 on all three seeds (601–603). *Decided:* use Mapgen4's relief and wind-driven rainfall for a 512 km region at 1 km cells. Store a raster plus a directed river network, and keep the raw relief separate from the drainage-filled surface.

**Relief in Python.** Mapgen4 first ran through Node. The same algorithms were then rebuilt in Python, without aiming for bit-identical output: land shape, Poisson-disc mesh, peak-distance mountains, upwind rain, drainage carving and the ridge/valley raster. The land-shape grid matched Mapgen4 exactly for seed 9001. On seven seeds, land and sea agreed on 98.5–99.9% of cells and rainfall on land correlated at 0.97–0.99. Individual peaks shifted. 32-bit rainfall upset a closed lake's water budget, so rainfall is kept in double precision. *Decided:* generator version 7 uses `worldwright.mapgen`, needs no Node, and gives new terrain for old seeds. The whole project stays under the MIT License. The module header credits Mapgen4, `@redblobgames/prng` and `simplex-noise`.

**Water.** Ordinary runoff from the rainfall fills natural pits by the Fill–Spill–Merge method, using the lowest pass between catchments, with one-year lake retention. Rivers are drawn from 128 km² of contributing area. The water budget is checked to close. Seed 41's depression held a 4 km² lake that the native mesh showed draining through a narrow channel the 1 km grid misses. A fuller preset was specified but not built: a 100 m grid, dry and wet states, and channel beds and banks. *Decided:* keep the 1 km ordinary lakes and follow natural drainage, with no artificial sills.

**Climate and biomes.** On seed 9001 the creator preferred a 5× north–south temperature gradient and warm forest from 18 °C. Moisture supply at 75%, 100% and 125% gave forest on 55%, 74% and 80% of land. Tuning cutoffs moved many detailed biome boundaries but few family boundaries. *Decided:* one temperate preset with fixed cutoffs, 11 detailed biomes and three families. The seed sets central temperature and wind direction.

**What drew the creator.** On the first three atlases (41, 9001, 9002) islands drew attention first, and fewer islands seemed better. A ringed valley, a possible pass and an unusual depression also invited a journey. No region looked repetitive.

**Walking scale.** Local 2 m patches tested tile seams, terraced banks and river constraints. Sampling the regional mesh at 1 km instead of 500 m raised typical height errors two- to threefold, and even 500 m missed a narrow outlet. On compact 20 km worlds, a valley cut that protected the original channel kept the headwater connected. *Decided:* the regional atlas stays at 1 km. Local terrain, compact worlds and deliberate valley shaping are future work. If they return, use the protected-channel blend for shaped valleys.

## Resources and early settlements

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

## Scope

*Decided* with the move to Python relief: remove the Node adapter, the four-phase model and the completed experiment code. Render reads only current (schema 5) regions, and older saved atlases keep their own HTML. Research runs stay in the untracked workspace, and lasting findings go in this record.
