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

## Thousand-year histories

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

**People groups.** A tracker gave each place two shares over five peoples, one per founding cohort, without changing any decision. *Descent* follows daughters, which copy their sponsor, and migrants, who blend in by household weight. *Identity* follows the same flows and then takes one assimilation step towards the local majority each decade. Its strength is set so that a 10% minority fades in about three generations. This follows conformist transmission ([Henrich & Boyd, 1998](https://henrich.fas.harvard.edu/files/henrich/files/henrich_boyd_1998.pdf)) and the three-generation pattern of language shift ([Alba et al., 2002](https://muse.jhu.edu/article/9389/pdf)). The design was frozen before seeds 3170, 40411 and 71853 were generated, and the reruns matched the saved histories.

- **Territories:** each people holds a compact territory, because daughters settle near their sponsor. Frontiers form where territories touch, and trade crosses them: in year 1000, 20%, 40% and 29% of active trade and service links joined places with different majorities.
- **Little mixing, even by descent:** this contradicted the frozen expectation. In year 1000 only 2%, 2% and 7% of households lived in places where no descent reached 80%. About 5,000 households migrated in each history, against about 50,000 alive at the end, and only 18–30% of migrants crossed into another people. Assimilation then left at most two mixed places.
- **Uneven peoples:** on 3170 one people stayed at 170 households on poor northern land while another reached 19,900. On 40411 the smallest held 1,950 and the largest 14,800.
- **Islands:** the one island village (40411) was wholly its sponsor's people. No new people can arise under this rule.

Violence tends to concentrate where group boundaries are poorly defined, not where groups are separated or thoroughly mixed ([Lim, Metzler & Bar-Yam, 2007](https://necsi.edu/global-pattern-formation-and-ethniccultural-violence)), and peripheries can collect people avoiding the powers of the lowlands (Scott, [*The Art of Not Being Governed*](https://asiasociety.org/sites/default/files/inline-files/JamesScott_The_Art_of_not_being_governed.pdf), 2009, contested). Today's histories have sharp frontiers and almost no mixed places, so those mechanisms would have little to act on.

Two further frozen trials used the same seeds and ran to year 3000. Extending the decade list left the first 1,000 years unchanged.

- **Longer history alone:** settlement stops spreading by about year 1000, when the land is full. Majority territories then hardly move. Households in places of mixed descent rose slowly to 9%, 11% and 22% by year 3000, and identity stayed unmixed.
- **Marriage between nearby places (trial 2):** historical village exogamy ranged from under 20% to over 80%, mostly over short distances. In some [Kleve-Gelderland villages](https://research.rug.nl/en/publications/trouwen-over-de-grens-grensoverschrijdende-huweljksmigratie-in-kl/), for example, within-village marriage fell from 80% to under 50% in 1770–1811. Each decade, a place replaced 10% of its shares with the mix of linked places within 30 travel units, which assumes half of new couples marry out. Mixed descent reached 12%, 31% and 34% of households by year 1000, and 34%, 44% and 53% by year 3000, in broad zones where peoples meet. Identity stayed sharp: at most 5% of households lived in places of mixed identity. Its frontiers crept towards the larger peoples: by year 3000 smaller peoples had lost frontier villages, from 44 to 31 places on 40411 and from 37 to 23 on 71853.
- **New peoples from 200 years apart (trial 3):** a people's places outside its largest marriage-linked cluster counted decades apart, and a cluster apart for 200 years became a new people. This failed. It formed 31, 32 and 24 peoples. Of those 87, 58 were single villages, 64 formed by year 1000, and only one was on an island. A village farther than 30 units from its nearest kin counted as cut off even while it traded with them. The rule also found two plausible splits: on 40411, a people split across the central mountains into a 51-place, 7,700-household people in year 1460, and on 71853, a people's eastern peninsula settlements became peoples of their own. Separation alone may not make a people anyway: Iceland stayed linguistically uniform for about a thousand years ([Leonard, 2011](https://resolve.cambridge.org/core/journals/language-in-society/article/relative-linguistic-homogeneity-in-a-new-society-the-case-of-iceland/5C522D096346A1127E9FA0DA1135C04F)).

- **Separation over all travel links (trial 4):** places of one people were linked by any usable route this decade, up to the 90-unit route limit. A new people also needed 3 places and 100 households. No new people formed on any seed. At most three places were ever apart at once, and only the island village on 40411 stayed apart for long. Every people's places stay connected by routes.

*Decided:* the generator records descent, identity and marriage mixing under the trial 2 rules, as a layer that changes no decision, so that conflict can build on it. Marriage and assimilation now run as array steps over all places. With the people fields removed, the saved history for seed 2129 equals the one without the layer. In its year 1000, 218 of 783 places had mixed descent but only 26 had mixed identity. The layer costs about 1.2 seconds per world, and the history file grew by 4%. The atlas can colour places by the people they identify with, and lists each place's identity and descent. *Open:* new peoples need real separation, which today's histories rarely produce.

**Where peoples meet.** A probe of the current history on seeds 3170, 40411 and 71853 counted places with a place of another majority people within 12 km. Trade links were too sparse to show contact, and food and work shortfalls stayed below 0.5% of households. From about year 600, peoples touched along clear frontiers. In year 1000, 78–146 frontier places held 9–15% of households, and each people had about 70–100 small groups cut off from its main body. Once the land filled, nearly every crowded village that wanted to found a daughter found no site: 478, 690 and 620 villages in year 1000, of which 56–105 sat on a frontier.

**Raids (conflict trial 1).** A frozen trial let those blocked villages raid. Each decade a blocked village raided with a 10% chance, doubled in drought, choosing the nearest place of another people within 30 travel units. A raid succeeded with probability A / (A + 1.5 D) for raider and defender households A and D. Success killed 10% of the defenders, sent 25% of the rest fleeing to the nearest place of their own people, took half their stores and killed 2% of the raiders. Failure killed 5% of the raiders and 2% of the defenders. No land was seized. Prior work links harvest failure to war ([Zhang et al., 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3198350)), defensive aggregation to 13th-century Mesa Verde depopulation ([Palonka, 2011](https://www.cambridge.org/core/books/defensive-architecture-and-the-depopulation-of-the-mesa-verde-region-utahcolorado-in-the-thirteenth-century-ad/9175B17D00C140553669D4FA3FD5FFD3)), and refugee movement to safe places along networks ([Flee](https://bura.brunel.ac.uk/bitstream/2438/19394/1/FullText.pdf)). Estimates of war's share of deaths in small-scale societies run from near zero to about 14% and are contested ([overview](https://ourworldindata.org/ethnographic-and-archaeological-evidence-on-violent-deaths)). No source gave raid sizes or losses, so those values are assumptions.

| To year 1000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Raids, won | 333, 178 | 530, 276 | 803, 382 |
| Places raided | 94 | 145 | 167 |
| Killed, defenders + raiders | 886 + 842 | 1,301 + 1,186 | 2,469 + 2,216 |
| Refugees | 1,615 | 2,386 | 4,142 |
| Households in year 1000, without → with raids | 75,810 → 73,844 | 100,143 → 99,370 | 88,401 → 85,748 |

- **Frontier raiding, from year 500:** raids began as the land filled and peaked in the 800s. They concentrated along frontiers, and each raided place was raided 3.5–4.8 times on average. Raids exceeded the expected 100–400 on two seeds.
- **Raiders died almost as often as defenders:** losses scaled with the whole raiding village, often hundreds of households, rather than with a raiding party. This was a design flaw.
- **Little lasting change:** raid deaths equalled 2.3–5.5% of year-1000 households, and year-1000 households fell 0.8–3.0%. Only 0–4 places were abandoned within 30 years of a raid. Almost every refugee found a place of their own people. Blocked villages fell by only 1–5%, because raids took no land. Majority territories differed by up to 24 places, mostly because the histories diverged.

**Seizure and flight (conflict trial 2).** A second frozen trial kept trial 1 and changed three things. A fifth of the raiding village formed the party, which lost 5% on success and 20% on failure. A successful raid that left 12 households or fewer seized the place: the rest fled, and 8 raiding households settled it with the raiders' peoples. A place under 30 households that suffered a second successful raid within 30 years fled whole to the nearest larger place of its own people and was abandoned. Raiding parties range from 4–25 men who rarely die (Nyangatom) to about 315 warriors (Turkana) ([Mathew & Boyd](https://pmc.ncbi.nlm.nih.gov/articles/PMC8977660)), and highland Papua New Guinea clans still fight to take land ([DevPolicy](https://devpolicy.org/enga-tribal-violence-20240925/)). The party share and losses are assumptions.

| To year 1000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Raids, won | 299, 156 | 481, 236 | 758, 359 |
| Killed, defenders + raiders | 902 + 524 | 1,209 + 764 | 2,489 + 1,481 |
| Places seized | 13 | 15 | 29 |
| Places abandoned by flight | 14 | 30 | 43 |
| Frontier places in year 1000, current → trial 2 | 78 → 80 | 129 → 82 | 146 → 77 |
| Households in year 1000, current → trial 2 | 75,810 → 73,955 | 100,143 → 98,934 | 88,401 → 85,425 |

- **Raiders still died often:** their deaths fell from 91–95% of the defenders' deaths in trial 1 to 58–63%, short of the expected half. About half of all raids failed, and each failure cost a fifth of a large village's party.
- **Seizures moved places, not frontiers:** 13–29 places changed hands, but each people lost about as many as it took. Majority places at year 1000 differed from the current history by at most 16 for any people.
- **Flight emptied the frontiers:** 14–43 places were abandoned by flight, and on two seeds frontier places fell by about half. Abandoned sites are never resettled, so raided frontiers became empty buffer zones. Refugees rose to 1,905–5,112 households, and almost all reached their own people.
- **Little change in total:** year-1000 households fell 1.2–3.4%. Blocked villages fell only 1–5%, so raids still relieved little crowding.

**Resettlement after 20 years.** At the creator's suggestion, a frozen trial let a site abandoned for any reason be settled again 20 years after abandonment, under the ordinary founding rules, with a new lineage from its sponsor. The wait is the creator's choice: reoccupation gaps range from decades to centuries ([King 2023](https://discovery.ucl.ac.uk/10183801/1/An%20archaeology%20of%20interruption%20%20Expulsion%20and%20hiatus%20in%20Southern%20Africa%20s%20long%20past.pdf)). Buffer zones between warring groups are documented, as between the Dakota and Chippewa (Hickerson 1965) and in [Southwestern no-man's lands](https://www.archaeologysouthwest.org/pdf/asw_29-1_Borck_No-Mans-Land.pdf), and they shrink as population density rises ([Golitko 2025](https://link.springer.com/article/10.1007/s10816-025-09760-2)). It ran on the current history and on conflict trial 2.

| To year 1000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Resettled, without raids | 22 | 19 | 13 |
| Resettled, with raids | 34 | 43 | 39 |
| Places abandoned by flight, resettled | 10 of 22 | 21 of 32 | 20 of 47 |
| Seized, trial 2 → with resettlement | 13 → 36 | 15 → 35 | 29 → 43 |
| Frontier places: current, trial 2, with resettlement | 78, 80, 81 | 129, 82, 112 | 146, 77, 101 |

- **Sites fill as soon as they open:** the median site stood empty exactly 20 years, because so many crowded villages want land. Without raids, abandoned sites at year 1000 fell by half or more, and households stayed within 1% of the current history.
- **Buffer zones partly refill:** 43–66% of the places abandoned by flight were resettled by year 1000. Frontier places came back to within 20% of the current history on two seeds, and to 31% below it on 71853.
- **Resettled hamlets are easy prey:** new villages of 8 households fall within reach of seizure, so seizures rose to 35–43 per seed. Raids stayed within 8% of trial 2.
- **The raiders gain ground:** on 40411 and 71853, the raiders' people resettled more fled places than the people that fled, 14 against 7 and 12 against 8. On 3170 it was the reverse, 3 against 6. Majority places changed between year 600 and 1000 on 11–39 places.

Against the expectations, resettlement without raids changed little, as expected, but buffer zones refilled less, raids did not rise, and the raiders' people took more of the refilled land than expected.

*Decided:* the generator adopts raids with raiding parties, seizure and flight, and the 20-year resettlement of abandoned sites, exactly as tested. On seeds 3170, 40411 and 71853 it reproduces the trial's raids, seizures, flights, resettlements, households and places. The saved record keeps each site's first founding and lists its resettlements. Benchmark worlds had 79–615 raids and 21–55 resettlements, and generation time did not change measurably. As in the trial, drift landings use only island sites never settled, and a resettled village inherits the site's earlier raids and heard-of sites. On review seed 2129, sites that cannot hold a village were resettled again and again, two of them seven times, each abandoned after repeated losses. *Open:* whether a site that failed should stay empty longer, and whether new hamlets need protection near a frontier. [Trial 1 map](../../runs/people-groups/conflict1/raids.png) · [Trial 2 map](../../runs/people-groups/conflict2/raids.png) · [Resettlement map](../../runs/people-groups/conflict3/raids.png) (workspace only)

**Epidemics along routes, and plague (disease trial 1).** Epidemics are seeded local hazards: in 30% of decades one strikes a random point, and places within 28–72 km lose up to 33–61% of their households, falling off with distance. With raids and resettlement, they killed 10,588, 7,958 and 13,284 households on seeds 3170, 40411 and 71853, three to six times the raid deaths. A frozen trial instead started each scheduled epidemic at the place nearest its centre and spread it along the trade and service links used the decade before, each link carrying it with a 40% chance. A second variant added plague: from year 300, with a 2.5% chance each decade, a wave arrived at a coastal place drawn by households and crossed each link with an 80% chance, killing 30–60% at each place. The Black Death spread along trade and pilgrimage routes and hit cities in dense parts of the network hardest ([Gómez & Verdú 2017](https://www.doi.org/10.1038/srep43467)). It killed about 40% of Europe, and cities took up to two centuries to recover, largely through migration ([Jedwab, Johnson & Koyama](https://cepr.org/voxeu/columns/pandemics-places-and-populations-evidence-black-death)). Later waves killed 10–20% each ([second plague pandemic](https://en.wikipedia.org/wiki/Second_plague_pandemic)).

| To year 1000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Places hit per epidemic, today → along routes | 28.9 → 15.3 | 34.7 → 17.3 | 36.4 → 22.6 |
| Epidemic deaths, today → along routes | 10,588 → 13,601 | 7,958 → 7,831 | 13,284 → 16,954 |
| Hit rate, most- and least-linked quarters, today | 4.0%, 8.4% | 5.6%, 5.2% | 6.5%, 4.6% |
| Hit rate, most- and least-linked quarters, along routes | 5.4%, 0.7% | 5.2%, 0.5% | 7.5%, 0.6% |
| Plague waves that spread | 1, in 460: 13% died | 1, in 680: 22% died | none |

- **Routes concentrate disease on hubs:** along routes, the most-linked quarter of places was hit 8–13 times as often as the least-linked, against roughly equal rates today. Epidemics reached about half as many places, but deaths stayed within a third of today's, because the places hit were the larger, linked ones. Isolated well villages largely escaped.
- **Plague mostly fizzled:** of four waves, two arrived at ports with no links and died out there. The wave on 40411 reached 258 of 868 places across the west and centre and killed 22% of the region.
- **Recovery took decades, not centuries:** the region regained its households within 10–30 years, because the population was still growing fast as the land filled. Plague did not raise abandonments.
- **Large variance:** with plague, seed 3170's epidemic deaths rose from 13,601 to 24,932 after its small wave in 460, because the history diverged and later epidemics hit different hubs.

Against the expectations, routes concentrated disease on linked places as expected, and deaths stayed within range. But plague was rarer, smaller and quicker to recover from than expected, and did not raise abandonment. **A great plague (disease trial 2).** A second frozen trial kept epidemics along routes and gave every history one great plague, in a decade drawn between years 600 and 900, arriving at a coastal place with at least one link. It crossed each link with an 80% chance and killed 30–60% at each place. In each of the next 6 decades, a smaller wave returned with a 40% chance, crossing links at 60% and killing 10–20%. The window and recurrence chance are assumptions.

| Great plague | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Year | 720 | 610 | 660 |
| Places reached | 132 of 710 | 3 of 653 | 419 of 765 |
| Share of the region killed | 13% | 0% | 34% |
| Years to regain the region's households | 10 | 10 | 50 |
| Recurrences, households killed | 1, 15 | 3, 882 | 1, 92 |

- **Reach depends on the link cluster at the port:** on 71853 the plague crossed the linked south and centre and killed 34%, close to the Black Death's 40%. On 40411 it reached only 3 places from a peninsula port, and on 3170 it stayed in the linked west. Last decade's trade and service links form separate clusters, and the plague cannot leave the one it enters.
- **Recovery was quick:** even the 34% loss was regained in 50 years, because births and migration refill places while land pressure is high. Abandonments did not rise; they fell by 1–14 against trial 1, as the histories diverged.
- **Recurrences were weak:** 1–3 per history, each killing under 3% of the region, because most arrived at ports with few links.
- **Epidemic deaths vary widely between histories:** without changing epidemics, their deaths moved from 13,601 to 19,220 and from 7,831 to 15,962, because once histories diverge, epidemics strike different hubs.

Against the expectations, only 71853's great plague reached more than half the places and killed 25–45%, and only it took 50 years or more to recover. Recurrences and abandonments fell short. **Disease that travels with people (disease trial 3).** A third frozen trial kept trial 2 and added two paths. Every migration, raid or flight of refugees in the previous decade linked its two places for epidemics and plague alike. Plague waves also passed to unlinked places within 12 km, with a 50% chance for the great plague and 30% for a recurrence; ordinary epidemics did not. Overland the Black Death advanced about 2 km a day, roughly 700 km a year, enough to cross a region within one decade ([Noble 1974 in review](https://cambridge.org/core/services/aop-cambridge-core/content/view/6B70B323BC04D13C7EBCDBB991B728CB/S0025727300072100a.pdf/4-epidemiology-of-the-black-death-and-successive-waves-of-plague.pdf)). The neighbour chances are assumptions.

| Great plague | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Places reached, trial 2 → 3 | 132 → 506 of 710 | 3 → 5 of 653 | 419 → 561 of 765 |
| Share of the region killed, trial 2 → 3 | 13% → 37% | 0% → 0% | 34% → 40% |
| Years to regain the region's households | 50 | 10 | 70 |
| Abandoned within 50 years, trial 2 → 3 | 10 → 16 | 3 → 5 | 6 → 23 |
| Households in year 1000, trial 2 → 3 | 77,478 → 68,535 | 94,771 → 96,607 | 84,132 → 74,567 |

- **A Black Death on two seeds:** the great plague reached about 70% of places and killed 37% and 40%, close to the 40% recorded for Europe. The regions took 50 and 70 years to regain their households and were still 11% smaller in year 1000 than in trial 2. On 3170 the north escaped.
- **A fizzle on one:** on 40411 the plague arrived at a remote peninsula port and died out after 5 places. Its recurrences killed up to 6% of the region.
- **Epidemics travel further with people:** places hit per epidemic rose 20–42% over trial 1, and epidemic deaths stayed within 11,000–21,000 per seed.
- **Some abandonment:** abandonments in the 50 years after the plague rose on every seed, but doubled only on 71853. Resettlement followed: resettlements rose by 3–12.

Against the expectations, the great plague crossed the region and took decades to recover from on two seeds of three, epidemics spread 20–42% further where 10–40% was expected, and abandonment doubled on one seed. *Decided:* the generator adopts trial 3's rules: epidemics along last decade's trade, service, migration, raid and refugee links, one great plague per history between years 600 and 900 that also passes between neighbours, and recurrences over the following 60 years. It reproduces the trial exactly on seeds 3170, 40411 and 71853. Plague is recorded as its own hazard. On the benchmark seeds plague killed 3,100–12,200 households, year-1000 households fell 6–11%, and generation time did not change. On review seed 2129 the great plague of 790 reached only 31 places, but a recurrence in 840 reached 527 of 753 and killed 12%. [Trial 1 plague map](../../runs/people-groups/disease1/plague.png) · [Trial 2 map](../../runs/people-groups/disease2/plague.png) · [Trial 3 map](../../runs/people-groups/disease3/plague.png) (workspace only)

**Coalitions and conquest (conflict trial 4).** Raids in the generator are one village's party against its nearest foreign neighbour. Large war parties do not need a government: Turkana raids drew about 315 men from several settlements, and segmentary peoples massed their segments against other peoples ([survey](survey.md#conflict-and-political-organization)). A frozen trial on the current generator added allies. Each place of the raiders' people within 30 travel units joined with a 50% chance, and each place of the target's people within 30 units joined the defence with the same chance. Forces were a fifth of the households of each side, and losses fell on every contingent. A second variant added conquest: when a winning force was at least twice the defence, the target's survivors fled, and the surviving fighters settled the place for good. The join chance and force ratio are assumptions.

| To year 1000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Raids won, current → coalitions | 151 of 283 → 176 of 326 | 273 of 503 → 250 of 481 | 378 of 695 → 307 of 680 |
| Raid deaths: current, coalitions, conquest | 1,060, 3,542, 3,342 | 2,081, 5,032, 5,445 | 2,803, 7,949, 7,619 |
| Conquests, settlers | 55, 3,866 | 113, 8,516 | 119, 8,548 |
| Refugees: current, conquest | 1,660, 3,478 | 3,144, 5,956 | 4,302, 7,876 |
| Places whose majority changed, 600 → 1000: current, conquest | 12, 18 | 39, 62 | 47, 61 |
| Households in year 1000: current, conquest | 68,535, 71,337 | 96,607, 80,511 | 74,567, 70,721 |

- **Coalitions mass on both sides:** a raid drew on average 5 places, and forces of 55–62 households met defences of 37–45. Because the defenders' kin also gathered, raids succeeded no more often, but deaths rose 2.4–3.3 times, since every contingent took losses.
- **Conquest moves people, not frontiers:** 55–119 places were conquered per seed and 3,900–8,500 households settled them. But each people took about as much as it lost, so majority places per people stayed within 25 of the current history, and blocked villages changed by −6% to +3%. Conquest moves crowding around the region; it does not add land.
- **Deaths and flight rise:** raid deaths reached 4.7–10.8% of year-1000 households with conquest, and refugees roughly doubled. On 40411 year-1000 households fell 17%.

Against the expectations, coalitions were the expected size and frontiers barely moved, but raids did not succeed more often, conquest neither shifted territory by more than 30 places nor relieved crowding, and deaths reached 5–15% on two seeds. *Open:* whether to adopt coalitions or conquest, and whether lasting territorial change needs something that accumulates advantage, such as polities that keep what they take. [Conquest map](../../runs/people-groups/conflict4/conquests.png) (workspace only)

**Polities (polity trial 1), a failure.** A frozen trial adapted Gavrilets, Anderson & Turchin's (2010) chiefly cycling to places, with its formulas checked against the paper's appendix ([survey](survey.md#conflict-and-political-organization)). Each place belonged to a polity tree with at most 6 subordinates per place, passing a fifth of its total households-as-resources to its superior. Each decade a chief's death let each direct subordinate break away with a 50% chance, subordinates could secede, and each chief could attack its weakest neighbouring polity within 30 travel units, with success probability Fᵢ / (Fᵢ + Fⱼ) and the paper's staged battles. Every battle killed a share of every place in both polities, 5% times the less likely outcome's probability. Places of one polity stopped raiding each other. A second variant made daughter villages join their sponsor's polity. The cost scale, loser effect and breakaway share are assumptions.

| To year 1000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Wars, places conquered | 3,291, 6,769 | 4,647, 10,091 | 4,302, 9,062 |
| War deaths | 16,548 | 28,225 | 26,978 |
| Households in year 1000, current → polities | 68,535 → 37,771 | 96,607 → 47,126 | 74,567 → 40,070 |
| Significant chiefdoms, average years significant | 284, 25 | 275, 28 | 288, 26 |
| Largest polity's share of places after year 700 | 4–13% | 6–17% | 6–13% |
| With colonies: polities in year 1000, largest | 1, 784 places | 4, 630 places | 13, 229 places |

- **Chiefly cycling appeared:** about 280 significant chiefdoms formed per seed and stayed significant 25–28 years on average, up to 160–340 years, close to the paper's under 55–68. Polities took in places of other peoples: 20–55% of a large polity's places had another majority people.
- **War killed half the region:** charging every battle to every place in both polities made large polities bleed with each of 30–45 wars a decade. Year-1000 households fell 45–51%, far beyond any historical estimate in the survey.
- **Hierarchies became chains:** attaching conquered places under the nearest member with an open slot built trees 26–45 levels deep, where the paper's stay at 2–3.
- **Polities did not form territories:** members of different polities interleaved across the map, and chief places clustered.
- **Colonies merged everything:** with daughters joining their sponsor's polity, one polity held all 784 places of 3170 by year 1000.

Against the expectations, chiefdoms formed and cycled as expected, polities crossed peoples, and raids fell by more than half. But war deaths were catastrophic, and colonies made polities follow peoples less, not more. *Open:* a second polity trial that charges war only to the places that fight, keeps hierarchies to two or three levels within a day's reach of the chief, and lets parts cut off from their chief secede, as the paper does. [Polity map](../../runs/people-groups/polity1/polities.png) (workspace only)

**Polities over 3,000 years, and contiguous territories (polity trial 2).** At the creator's request, a frozen trial ran polity trial 1, daughters starting independent, to year 3000, alongside the current generator, and a variant added the paper's contiguity rule: a place with no chain of its polity's places, each within 30 travel units of the next, to its chief broke away with the places under it. Extending the run left the first 1,000 years exactly as in trial 1.

| | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Households in year 3000: current, polities, contiguous | 182,382, 83,326, 81,656 | 224,116, 95,273, 94,340 | 181,837, 64,490, 71,360 |
| War deaths 1000–3000: polities, contiguous | 535,014, 499,584 | 675,797, 689,571 | 587,276, 582,197 |
| Significant chiefdoms to 3000, average years: polities, contiguous | 956, 31; 1,114, 33 | 958, 35; 1,119, 33 | 914, 32; 1,110, 31 |
| Polities in year 3000: polities, contiguous | 17, 42 | 16, 36 | 53, 34 |
| Largest polity in year 3000: polities, contiguous | 224, 88 places | 206, 192 places | 470, 176 places |
| Places that broke away when cut off | – | – | 3,152; 3,072; 4,242 on the three seeds |

- **A steady state of endless war:** after year 1000, wars killed about 3–4% of households every decade, and births refilled them. Households grew slowly but stayed at 35–56% of the current generator's from year 1500 on, while the current history kept growing.
- **Cycling continued:** about 950 significant chiefdoms formed per seed without contiguity and 1,110 with it, each significant for 31–35 years on average and up to 320–570. No polity held more than half of a region for more than 40 years.
- **Longer runs consolidated territory:** without contiguity, by year 3000 the largest polities held broad regions, up to 470 places, 53% of 71853.
- **Contiguity made regional blocks, not small polities:** polities formed clearer territories, and 3,000–4,200 places broke away when cut off. On two seeds there were more and smaller polities in year 3000, but on 71853 fewer. The largest still held 10–23% of places at most century marks, and war deaths did not fall.

Against the expectations, the longer run matched trial 1 to year 1000 and households stayed mostly within 40–60% of the current generator's, though they fell to 35% on 71853. Cycling continued, and no polity dominated for long. Contiguity did not keep polities below 10% of places or reduce war deaths. *Open:* war costs charged to every place, and hierarchies of 5–17 average levels, remain from trial 1. [Polity maps](../../runs/people-groups/polity2/polities.png) (workspace only)

**Chiefdoms, kingdoms and empires (polity trial 3).** At the creator's go-ahead, a frozen trial replaced trial 1's open-ended trees with administration. Each decade a polity's structure was rebuilt from its places. The capital and each provincial seat governed a district of the polity's places within 30 travel units, about half a day, of at most 43 places in two levels. If the capital was a town, every other town in the polity became a seat, linked to the capital or another seat within 60 units, about a day. Places and towns that fit nowhere broke away. Polities without seats were chiefdoms, or city-states with a town capital; with seats they were kingdoms, and empires if two majority peoples each held at least 20% of their places. A ruler's death let each direct subordinate of the capital break away with a 50% chance, or 20% in a kingdom. Wars and secession followed trial 1. Two variants charged war either to every place of both polities or only to the place attacked and the attacker's places within 30 units of it. Chiefdoms have two levels of decision-making and states three or more ([Wright 1977](https://wiki.santafe.edu/images/4/4c/Wright_1977.pdf)), states reach beyond a day's round trip by delegating ([Spencer 2014](https://www.sociostudies.org/journal/articles/242734/)), and states before 1800 lasted about 200 years on average ([MOROS](https://pmc.ncbi.nlm.nih.gov/articles/PMC10691336/)). The kingdom breakaway chance is an assumption.

| To year 3000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| First kingdom (year) | 870 | 910 | 810 |
| Kingdoms formed, average and longest years as kingdoms | 2,140, 51, 760 | 2,298, 52, 600 | 1,888, 49, 740 |
| Largest polity's highest share of places | 36% | 27% | 25% |
| Kingdoms and empires in year 3000 | 54, 10 | 57, 14 | 46, 13 |
| Households in year 3000: current, fighting places, every place | 182,382, 142,082, 119,704 | 224,116, 172,292, 147,597 | 181,837, 146,541, 127,929 |
| War deaths: fighting places, every place | 137,801, 273,538 | 159,068, 293,950 | 140,993, 244,888 |

Figures in the first four rows are for the fighting-places variant; every-place was similar.

- **Kingdoms and empires formed on every seed:** the first kingdoms appeared around years 810–910, once towns grew, and by year 3000 each region held 46–57 kingdoms and 10–14 empires among about 200 polities.
- **But they stayed small and short-lived:** kingdoms lasted about 50 years on average, up to 600–760. About 70% ended by breaking apart and most of the rest by conquest. The largest polity held at most 25–36% of a region, and only 16–32 decades out of 300 above 20%. In year 3000 the largest held 24–35 places, mostly towns serving as seats.
- **Administration spared lives:** with war charged to fighting places, households reached 77–81% of the current generator's by year 3000, against 35–56% in polity trial 2. Even charging every place, small polities kept households at 66–70%.
- **Endless small wars:** about 140–200 wars a decade, almost all between small neighbours.

Against the expectations, kingdoms and empires formed on every seed and the largest polity sometimes held over 20% of a region. Kingdoms came a century or more later than expected and lasted about 50 years, not 100–300. With every-place costs households stayed higher than expected. *Open:* why kingdoms break apart so often, perhaps because a ruler's death tests every seat and subchief at once and every polity attacks a neighbour each decade, and whether the generator should adopt kingdoms. [Kingdom maps](../../runs/people-groups/polity3/polities.png) (workspace only)

**Steadier kingdoms (polity trial 4).** At the creator's request, a frozen trial tested two reasons kingdoms might break apart, on polity trial 3's fighting-places variant. With *succession*, a kingdom's ruler's death caused a succession crisis only 30% of the time, and only a crisis let subordinates break away. With *pressure*, a polity attacked only if one of its villages was blocked that decade or its power was at least twice its weakest neighbour's. A third variant combined both. Father-to-son succession goes with longer reigns ([dynasties study](https://www.cambridge.org/core/product/5C02DCBEA731533340E3D6B144C32924/core-reader)), and Gavrilets, Anderson & Turchin found larger polities more stable with well-defined succession. The crisis chance and strength threshold are assumptions.

| To year 3000: trial 3 → succession, pressure, both | 3170 | 40411 | 71853 |
| --- | --- | --- | --- |
| Average years as a kingdom | 51 → 60, 52, 61 | 52 → 66, 51, 66 | 49 → 64, 50, 58 |
| Longest | 760 → 760, 740, 1,070 | 600 → 1,110, 640, 1,240 | 740 → 1,090, 510, 1,050 |
| Wars | 42,192 → 36,790, 37,607, 32,446 | 58,714 → 54,069, 51,459, 42,513 | 55,557 → 49,534, 45,445, 41,040 |
| Households in year 3000 | 142,082 → 143,823, 141,603, 142,901 | 172,292 → 177,645, 180,614, 184,209 | 146,541 → 147,951, 149,481, 152,551 |
| Largest polity's most places | 73, 46, 51 with the three variants | 58, 89, 105 | 52, 41, 62 |

- **Succession helped a little:** kingdoms lasted 58–66 years on average instead of about 50, and the longest over 1,000 years. Still 55–63% of kingdoms ended by breaking apart.
- **Pressure barely reduced war:** wars fell only 11–18%, because nearly every polity had a blocked village or a much weaker neighbour once the land was full. Households rose by 0–5%, to 78–82% of the current generator's.
- **Both together gave larger kingdoms:** the largest polity reached 51–105 places, and by year 3000 broad regional kingdoms showed on the map. No polity held more than 30% of a region for more than 5 decades.
- **The average hides the large kingdoms:** a diagnostic on 3170 with both changes followed 1,822 kingdoms. 502 lasted 10 years or less, and kingdoms with a single seat lasted 20 years at the median, often flickering as a town crossed 125 households. The 131 kingdoms that ever held 10 or more seats lasted 142 years on average (median 90), and 19 of them 300 years or more, near the 200 years of historical states.

Against the expectations, neither change reached its target on its own, and together they did not keep a polity above 30% of a region for 30 decades. Kingdoms of ten or more seats did last about as long as historical states. *Decided:* the generator adopts polities under the `both` rules: districts of half a day, provincial seats in towns, settled succession, war under pressure and war charged to fighting places, with daughter villages starting independent. To year 1000 it reproduces the trial exactly on seeds 3170, 40411 and 71853: households, polity kinds, the largest polity and wars. Each census row records its place's polity and role, each decade lists polities of two or more places with their kind, and wars, rebellions and succession crises are events naming the places they struck. The atlas can colour places by polity. Kinds are recorded as the rules define them, including one-seat kingdoms. Within the generator's thousand years, polities stay small: on the benchmark seeds year 1000 had 5–15 kingdoms, the largest polity held 6–8 places, wars numbered 5,500–9,700, and households were 16–19% below the history without polities. Generation time did not change. [Steadier kingdom maps](../../runs/people-groups/polity4/polities.png) (workspace only)

**Forces for consolidation (polity trial 5), a failure.** The creator expected more consolidation in a region the size of England. In the adopted generator run to year 1500, seed 9022 ended with over 200 polities, 327 of them under five places, and 559 of 1,023 places changed polity in the last century. A frozen trial tested three forces toward larger polities, alone and together, to year 1500 on seeds 3170, 40411 and 71853: battle odds by power squared instead of linear (*odds*), provincial seats passing half their resources to their superior instead of a fifth (*tribute*), and a neighbour at least three times weaker submitting without battle (*submission*). In Gavrilets, Anderson & Turchin (2010), squared odds sometimes let one polity hold the whole system. The tribute share and submission ratio are assumptions.

| Largest polity's places in year 1500 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Current generator | 22 | 21 | 16 |
| Odds, tribute, submission alone | 40, 19, 30 | 53, 25, 39 | 47, 15, 27 |
| All three | 23 | 52 | 31 |

- **No polity held more than 5% of a region after year 1000.** The only decades above 30% fell in years 150–300, when a few dozen places existed. Expectation 2 failed on every seed.
- **Squared odds helped most:** the largest polity roughly doubled, kingdoms lasted 70–81 years instead of 46–58, rebellions fell by about 40%, and war deaths by about a third. Seat tribute did nothing measurable.
- **Submission replaced half the wars but kept little:** about 10,000 places per seed joined by submission. A diagnostic on 40411 with all three levers, years 1000–1200, found that of 5,260 places gained by submission or conquest, 2,415 (46%) broke away at once because no capital or seat lay within half a day.
- **Households rose:** with all three, households in year 1500 were 8–13% above the current generator's, as submission and squared odds cut war deaths.

The binding force is reach: a polity can hold only places within 30 travel units of its capital or a seat, and only towns become seats. Villages between towns cannot be held, whatever wins the war. *Open:* whether a kingdom's reach should grow with administration, for example by letting a conquered or submitted capital become a seat whatever its size, or by allowing districts beyond half a day under a seat. [Consolidation maps](../../runs/people-groups/polity5/polities.png) (workspace only)

**A kingdom's reach (polity trial 6).** A frozen trial kept trial 5's squared odds and submission (*levers*) and added two ways for a kingdom to hold what it gains. With *vassals*, the capital of a whole polity conquered or submitted became a vassal seat of the winner whatever its size, governing its old district if within a day of the capital or another seat. With *reach*, districts in a polity with seats reached 45 travel units instead of 30. A fifth variant combined both. In Gavrilets, Anderson & Turchin (2010) a conquered polity joins the winner with its hierarchy intact, and states reach further by delegating to provincial centres (Spencer 2010). Both rules' values are assumptions.

| Year 1500 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Largest polity: current, levers, vassals, reach, both | 22, 34, 59, 115, 105 | 21, 72, 166, 96, 161 | 16, 38, 46, 88, 154 |
| Gains after 1000 that broke away: levers, vassals, reach, both | 43%, 28%, 27%, 15% | 42%, 21%, 30%, 12% | 49%, 32%, 36%, 10% |
| Ten largest polities' share of places: levers → both | 29% → 67% | 31% → 72% | 21% → 92% |
| Kingdoms and empires: levers → both | 58 → 29 | 68 → 25 | 56 → 14 |
| Households: current, both | 102,039, 110,461 | 123,264, 145,514 | 103,680, 114,065 |

- **Kingdoms now hold what they take:** with both rules only 10–15% of gains broke away, against 42–49% with levers alone. Each rule alone roughly halved the losses less.
- **Regions consolidate into a few large polities:** by year 1500 the ten largest held 67–92% of places, and the largest held 105–161 places, 13–17% of a region. Kingdoms and empires fell from 56–68 to 14–29.
- **But no single polity dominates:** the largest exceeded 30% of places for only 8 decades, on 40411, and never 50%. The largest reached 29% of 71853 around year 1250 before shrinking.
- **Fewer wars, more people:** wars fell to 4,000–4,900 per seed against 15,800–21,800 in the current generator, and households in 1500 were 8–18% higher.
- The largest polity was an empire of two or three peoples on two seeds and a kingdom on 3170.

Against the expectations, both rules cut breakaways below 25% only when combined, the largest polity reached 20% on two seeds and 30% for 10 decades on none, and households stayed within 10% of levers. *Decided:* the creator called this the desired outcome, rivals rather than one realm. The generator adopts squared odds, submission of neighbours three times weaker, vassal seats and districts of 45 travel units in polities with seats. It reproduces the trial exactly at year 1000 on seeds 3170, 40411 and 71853. Submissions are events, and vassal seats are recorded with their own role. On the benchmark seeds, year 1000 had 50–67 kingdoms and empires, against 5–15, the largest polity held 26–60 places, wars roughly halved, households rose 10–13%, and generation took 25–40 seconds. The creator then lengthened the history to 1,500 years, so kingdoms have time to mature; extending the decade list leaves the first 1,000 years unchanged. In year 1500 the benchmark seeds held 25–34 kingdoms and empires, the largest polity 128–136 places, and 80,500–127,500 households. Generation took 45–68 seconds, against 25–40, and seed 2129's history file grew to 37 MB and its atlas to 24 MB. [Reach maps](../../runs/people-groups/polity6/polities.png) (workspace only)

**Why founding stops.** On the same seeds run to year 3000, foundings fell from 102–212 per 500 years before year 1000 to 0–4 in 1000–1499, then to almost none. The founding code works as written, but two rules run the region out of sites.

- **Few candidate sites:** sites are chosen once, before people arrive, one per 8 km tile at most. A site needs fresh water within 2 km, flat ground, and enough starter food from open fields, pasture and fish. Only 28–33% of land tiles had one. About 30% of tiles lacked fresh water within 2 km, and 33–38% had too little open land, because 62–81% of cropland is wooded and wooded fields do not count. Existing villages clear woodland, but no village can be founded in it. The broad empty lowlands on the maps are mostly these wooded tiles.
- **Unknown sites:** by year 3000, 14, 20 and 51 sites were free. On 71853 in year 1500, 47 of the 51 lay within reach of some place, but none lay within 57 units of a place that knew it, so nobody knew of them. Island voyages exist, but nothing explores the mainland.

**Filling the land.** Three frozen trials ran one after the other on the same seeds to year 3000, with the people tracker riding along.

- **Trial 5, overland scouts:** each decade, a place of 28 or more households scouts with a 5% chance. It learns of the cheapest free site within its 171-unit reach that it did not know, and the news spreads like island news.
- **Trial 6, woodland pioneers:** trial 5 plus a pioneer site in every 8 km tile that had no site but had fresh water and flat dry ground. Starter food counts wooded fields, and settlers clear their first fields on arrival at the history's own cost of 4.1 provision equivalents per wooded field. The sponsor pays the clearing first, and any shortfall comes from the settlers' own provisions.
- **Trial 7, wells:** trial 6 plus a well site in every tile still without a site that had flat dry ground more than 2 km from a lake or river. Founders pay 8.2 provision equivalents to dig the well. A well place holds at most 60 households; the excess is handled like homes lost to flood, so births stop and extra households move on. A sensitivity run used a limit of 30. The first run crashed on an islet well site with no travel edges; the design was amended to exclude such cells before any result was read.

Medieval clearing (Landesausbau) enlarged settled and farmed land by about a third ([overview](https://en.wikipedia.org/wiki/Landesausbau)). Spring-line villages cluster where water emerges, and higher ground had a harder water supply ([overview](https://en.wikipedia.org/wiki/Spring_line_settlement)). A modern hand-dug well with a handpump serves about 300 people ([WaterAid 2013](https://www.pseau.org/outils/ouvrages/wateraid_hand_dug_wells_2013.pdf)), which sets the 60-household limit at 5 people per household. No source found gives clearing or well-digging costs, a pre-industrial well's capacity, or models overland scouting, so those numbers are assumptions.

| Year 3000 | 3170 | 40411 | 71853 |
| --- | ---: | ---: | ---: |
| Places · current rules | 297 | 247 | 265 |
| Places · trial 5 | 309 | 257 | 293 |
| Places · trial 6 | 504 | 590 | 514 |
| Places · trial 7 | 790 | 979 | 862 |
| Land over 10 km from a place · current rules | 53% | 59% | 56% |
| Land over 10 km from a place · trial 5 | 50% | 57% | 51% |
| Land over 10 km from a place · trial 6 | 23% | 14% | 22% |
| Land over 10 km from a place · trial 7 | 13% | 2% | 9% |

- **Scouts used up the free sites:** free sites left in year 3000 fell from 14, 20 and 51 to 0, 2 and 0. Most of the extra foundings came before year 1000, and empty land barely changed. Earlier knowledge also changed who held the land: on 40411 one people grew from 50 to 107 places and another fell from 31 to 17.
- **Pioneers filled the woodland but not the timeline:** trial 6 added 413–632 pioneer sites per seed, settlers took 218–351, and year-3000 households rose by 47–120%. Founding still stopped by year 1000, with 1–3 foundings in the next 2,000 years on each seed, because every site was taken. The remaining empty land is mostly country without fresh water within 2 km. On 3170 the smallest people lost every place, and on 40411 two new peoples of six places formed, in 720 and 860.
- **Wells filled most of the rest, still by year 1000:** trial 7 added 459–696 well sites and settlers took 326–465. Most well places (72–74%) sat within 5% of the limit, and well places held only 8–11% of households in year 3000. Yet total households rose by a further 34–46% over trial 6, because places without wells also grew by 22–31%. Why is untested, perhaps denser trade links or migrants leaving capped wells. Well places founded 290–358 daughter villages, against the expectation, because at the limit the founding screen does not see ample food and work at home. Foundings after year 1000 numbered 4–9 per seed. With a limit of 30, well places held 5–6% of households and the land filled almost the same. Zero to three new peoples formed per seed, the largest of 29 places on 3170.

The fixed grid of sites sets the ceiling: at most one site per 8 km tile, 6 km apart. Each region fills it within about 1,000 years, faster when more sites exist. After that, growth happens only inside existing places. Wells do not lift that ceiling either; they enlarge the grid. *Decided:* the generator adopts overland scouts, pioneer sites and well sites, with the 30-household well limit. Every site now needs a travel edge, founding groups still start at open sites, and a search from a site without a node fails loudly. On seed 3170 the generator's sites match trial 7's exactly: 564 open, 413 pioneer and 459 well sites. On review seed 2129 places at year 1000 rose from 229 to 783, and about half of all sites are wells. *Open:* why places without wells grow when wells are added, and what should keep settlement changing after the land fills, such as resettling abandoned sites or sites that change over time.

## Performance

**Generation time.** A world took about five minutes, 95% of it in the history. Most of that went to two loops. The founding spacing test made 142 million distance checks, mostly after the map had filled. The mining search re-sorted suppliers and tried empty fuel sources. The fixes:

- Check each decade's free sites against a blocked-cell mask.
- Sort each workshop's suppliers once a decade, and drop sources that cannot fill a batch.
- Share one travel search per place between trade and founding.
- Run those searches in background processes, started at the beginning of generation and fed nearest-first.
- Cache the seed-independent mesh.

Seeds 9022, 9001 and 41 then took 19, 13.5 and 21 seconds. Every summary measure of their histories was unchanged. *Decided:* exact matches with earlier output are not required for speed, but these changes kept them. Parallel and single-process runs give byte-identical files. Remaining cost is mostly the mining search, recording 87 values per place per decade, and the 50 MB uncompressed history file.

**Search cost.** Each travel search took 31 ms. Of that, 11.6 ms was fixed SciPy overhead, because the three-layer graph has 786,000 nodes and 70% of them have no edges. Dropping those nodes once per world cut a search to about 21 ms with identical results. Seeds 9022, 9001 and 41 then took 17.8, 12.6 and 19.7 seconds, or 23.9, 17.3 and 25.2 in a single process. Half of each search re-walks land after a boat landing. Pruning that layer where walking is already cheaper would be exact, but SciPy cannot prune mid-search. Hierarchical preprocessing such as contraction hierarchies would cost more than the few hundred searches per world it replaces, and a coarser grid would change routes.

**Fuller land.** With scouts, pioneer sites and wells, seeds 9022, 9001 and 41 founded 3.3–3.8 times as many places, and generation rose from 17.0, 12.5 and 19.1 seconds to 63.7, 38.0 and 51.0. The mining search was the largest cost: it kept re-testing ore and fuel sources that could no longer fill a batch. Those sources now drop out for the rest of the decade, which is exact because reserves, labor, fuel and freight only fall within a decade. Generation then took 47.9, 31.4 and 40.6 seconds. Further exact changes followed:
- Build each workshop's ore list once a decade, and take its orders from a heap, so a workshop that runs out of labor or ore is dropped with all its remaining orders.
- Keep each place's links to higher-numbered places, and a running mask of the sites near the places it has heard of.
- Skip rounding zeros in the census, and skip food orders when either side has nothing left to trade.

The saved history for seed 2129 stayed byte-identical, and generation took 42.3, 27.3 and 35.6 seconds. Eight search workers remain best: four or six leave more searches for the main thread, and fourteen slow it through contention. The remaining main-thread time is spread over many loops that grow with the number of places: founding choices, the decade's trade pairs, mining, the census, food trade and provisions. About 5 seconds per world goes on searches the main thread runs itself because no worker has reached them. Saving and rendering doubled to about 4.4 seconds. Longer expeditions rose from 64–132 to 497–634 per world, each traced separately. History files grew from 6.5 to 15.7 MB on seed 2129.

**Frontier search queue.** A trial replaced the up-front queue of every candidate's search with a short one: searches for sites within 57 units of each place the history asked about, nearest first, plus sites just heard of, with each finished search submitting the next. On seed 9022 workers then made 1,699 searches instead of every candidate's, but the main thread still ran 145 itself and the history took 34 seconds, as before. When those sites were needed, about 400 searches were still waiting ahead of them, whether ordered by cost or by when each place came into use. Eight workers manage about 190 searches a second here, about 43 ms each against 25 ms alone, and settlement through year 500 asks for them faster than that. *Decided:* keep the nearest-first queue of every site, which is simpler and no slower. *Open:* reaching 20 seconds needs a history about three times faster, which means cheaper searches, array-based decade steps or a smaller census.

## Scope

*Decided* with the move to Python relief: remove the Node adapter, the four-phase model and the completed experiment code. Render reads only current (schema 5) regions, and older saved atlases keep their own HTML. Research runs stay in the untracked workspace, and lasting findings go in this record.
