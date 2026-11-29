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

## Performance

**Generation time.** A world took about five minutes, 95% of it in the history. Most of that went to two loops. The founding spacing test made 142 million distance checks, mostly after the map had filled. The mining search re-sorted suppliers and tried empty fuel sources. The fixes:

- Check each decade's free sites against a blocked-cell mask.
- Sort each workshop's suppliers once a decade, and drop sources that cannot fill a batch.
- Share one travel search per place between trade and founding.
- Run those searches in background processes, started at the beginning of generation and fed nearest-first.
- Cache the seed-independent mesh.

Seeds 9022, 9001 and 41 then took 19, 13.5 and 21 seconds. Every summary measure of their histories was unchanged. *Decided:* exact matches with earlier output are not required for speed, but these changes kept them. Parallel and single-process runs give byte-identical files. Remaining cost is mostly the mining search, recording 87 values per place per decade, and the 50 MB uncompressed history file.

**Search cost.** Each travel search took 31 ms. Of that, 11.6 ms was fixed SciPy overhead, because the three-layer graph has 786,000 nodes and 70% of them have no edges. Dropping those nodes once per world cut a search to about 21 ms with identical results. Seeds 9022, 9001 and 41 then took 17.8, 12.6 and 19.7 seconds, or 23.9, 17.3 and 25.2 in a single process. Half of each search re-walks land after a boat landing. Pruning that layer where walking is already cheaper would be exact, but SciPy cannot prune mid-search. Hierarchical preprocessing such as contraction hierarchies would cost more than the few hundred searches per world it replaces, and a coarser grid would change routes.

## Scope

*Decided* with the move to Python relief: remove the Node adapter, the four-phase model and the completed experiment code. Render reads only current (schema 5) regions, and older saved atlases keep their own HTML. Research runs stay in the untracked workspace, and lasting findings go in this record.
