# More livelihoods · design proposal and trial

**Current generator.** Version 19 includes wild food, salt, copper in mapped bedrock and quarrying for querns. The design proposals, earlier defaults and measured failures below describe the revisions in which they were tested. [Quarry results and adoption](#quarrying-with-different-founding-settlements)

The creator asked whether the world should have more livelihoods. Today every place lives by farming, herding or fishing, and some also mine, burn charcoal, work metal, haul goods or serve their neighbours. This note surveys prior work, measures what generator 15's histories offer, evaluates six candidates and proposes a first increment of two livelihoods, with a frozen trial, design 53. The creator approved it with every recommended answer (see [Decided by the creator](#decided-by-the-creator)), and design 53 was frozen before any code was written. Every rule and number under [Proposal](#proposal) was an assumption. The [results](#design-53-results) passed expectations 1 and 2 and failed 3–6, mainly because salt-only links spread epidemics. The creator chose salt [option 1](#options-for-the-creator), and [design 53b](#design-53b-salt-along-links-already-used) sends salt only along links already used: epidemic deaths and households return to the noise, but distant places now get almost no salt. [Design 53c](#design-53c-salt-through-market-towns) lets market towns pass salt on over those links. It opens no link and keeps the noise, but reaches only 1–6% of distant places, limited by the trade network on the arid world and by the works' spare work and fuel elsewhere. [Design 53d](#design-53d-salt-supply) adds solar brine, bought fuel and food for salt makers. Salt reaches 7 of 8 reachable distant places on the arid world but under a fifth on the others, and the envelope fails on two worlds, so the creator chooses between adopting wild food alone and dropping salt.

## Prior work

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| Dwarf Fortress world generation ([Caravan arc](https://dwarffortresswiki.org/index.php/Caravan_arc), [world generation](https://dwarffortresswiki.org/index.php/DF2014:World_gen)) | According to search excerpts of the wiki, release 0.31.19 "began to simulate food usage and trade in world gen", and its sparse-minerals setting leaves areas with one or two metal ores, making trade the way to get the rest. Hamlets peak near a hundred residents. The wiki refused automated reads during this survey, so nothing more was checked. | A scarce, located resource is what makes a good worth carrying. Site kinds in Dwarf Fortress follow race and biome, not a livelihood, so it offers no livelihood rules to borrow. | None. |
| Ethnographic Atlas, variables EA001–EA005 ([D-PLACE](https://d-place.org/parameters/EA005), [dominant activity](https://d-place.org/parameters/EA042)) | Codes each society's dependence on gathering, hunting, fishing, animal husbandry and agriculture in ten bands from 0–5% to 86–100%. A study of mixed economies over 1,290 societies found fishing in every mix ([PLOS ONE 2021](https://doaj.org/article/536b90cc355d469280c3ac5d2fa0012e)). | The census already keeps food accounts that sum to a place's food. A fourth account for hunting and gathering completes the atlas's five activities, and the main livelihood stays the largest account. | Whether the fourth account changes anything beyond forest margins. |
| Binford ([1980](https://www.cambridge.org/core/journals/american-antiquity/article/willow-smoke-and-dogs-tails-huntergatherer-settlement-systems-and-archaeological-site-formation/89CE96EE412C74E6CBCEA1DB904E88EB), [2001](https://www.ucpress.edu/flyer/books/constructing-frames-of-reference/paper)), Kelly ([2013](https://assets.cambridge.org/97811070/24878/frontmatter/9781107024878_frontmatter.pdf)), Marlowe's compilation ([as tabulated](https://pmc.ncbi.nlm.nih.gov/articles/PMC2999363/table/T1)) | Binford separates foragers, who move to resources, from collectors, who store and send parties out; his 2001 frames cover about 340 hunter-gatherer groups. Across 312 ethnographic cases, forager density averages about 0.30 people per km², median 0.12, from under 0.01 to 11. Complex foragers reach 0.2–10 ([HRAF](https://hraf.yale.edu/ehc/summaries/hunter-gatherers)). Known from abstracts, tables and summaries; Kelly's own tables were not read. | At five people a household, the working assumption since design 26, wild food feeds 0.024–0.06 households per km². Northern range already feeds 0.02, the top of the subarctic figures (design 31). | The yield for temperate and tropical woodland, set below as an assumption. |
| Forager–farmer exchange (Marlowe 2005, [Headland & Reid](https://core.ac.uk/download/32298108.pdf)) | The Hadza trade meat and honey to agropastoralist neighbours for iron and tobacco, and the Mbuti work for farmers for food. Headland and Reid argue that forest foragers have long lived by trading forest products with farmers, not in isolation. Known from the review's text and a search summary. | Wild food is a margin beside farming, not a separate world: the people of a forest hamlet can still trade, marry and be raided. | None beyond the trial. |
| Village Ecodynamics Project ([Kohler et al. 2012](https://econpapers.repec.org/RePEc:eee:ecomod:v:241:y:2012:i:c:p:30-41), [hunting models](https://core.tdar.org/document/405299/evaluation-of-the-village-ecodynamics-hunting-and-domestication-models), [Cowan et al.](https://www.canr.msu.edu/resources/supply-demand-return-rates-and-resource-depression-hunting-village-ecodynamics-world)) | An agent-based model of Pueblo households in which hunting depleted the simulated deer in every run, and the authors read the 11th-century rise of turkey raising as a response. Only abstracts and summaries were read. | Game as a commons that settlement uses up. The history's pasture and fish are already split among the places that reach them, and clearing removes pasture; game can follow both rules, so hunting matters where people are few and fades as land fills. | Whether sharing and clearing deplete game enough without a stock that regrows. |
| MASS and ENKIMDU ([Christiansen & Altaweel](https://webarchive.library.unt.edu/eot2008/20080916031507/http://www.dis.anl.gov/publications/articles/Sim_of_Interactions.pdf), [Wilkinson et al.](https://escholarship.org/uc/item/33w3s07r.pdf)) | Agent-based Bronze Age settlement models of farming households, later with exchange between nomadic and settled groups by a utility rule. | Confirms the household as the unit. No parameters were found to transfer. | None. |
| Gavrilets, Anderson & Turchin (2010), in the [survey](research/survey.md#conflict-and-political-organization) | Polities over undifferentiated village resources. | Nothing for livelihoods. Polity power counts households, so a new livelihood moves polities only through households: an expected channel for unintended change. | Read in design 53's noise envelope. |
| Salt ([history of salt](https://en.wikipedia.org/wiki/History_of_salt), [saltern](https://en.wikipedia.org/wiki/Saltern), [Droitwich](https://en.wikipedia.org/wiki/Droitwich_Spa), [Marsal](https://archeologie.culture.gouv.fr/en/marsal-sel), [Seille briquetage](https://www.cambridge.org/core/journals/antiquity/article/briquetage-de-la-seille-lorraine-france-protoindustrial-salt-production-in-the-european-iron-age/E6C748E195B20F27DF93E97843B6D889)) | Salt comes from sea water or rock salt. Solar pans need evaporation well above rain, as on dry, sunny coasts; elsewhere brine was boiled in pans, early on in briquetage clay vessels, with fuel. Brine springs rise over salt beds: Droitwich's is ten times as strong as sea water, and the Seille springs in Lorraine were worked for over 500 years, several hundred km from the sea, leaving mounds of broken vessels 12 m high. Salt was a valued trade good, taxed and tolled: the Domesday "wiches", Munich's toll of 1158, the French gabelle of 1286. Solnitsata, called the earliest town in Europe, grew around a salt works. No reliable pre-modern consumption per person was found. | Three kinds of source, each from existing layers or one seeded draw: dry warm coasts and salt lakes (solar), other flat coasts (boiled), and inland brine springs (boiled, rich). Salt is carried like metal and paid for in food. | The demand per household, herd and catch, which is an assumption below. |
| Stone ([Langdale](https://Wikipedia.com/wiki/Langdale_axe_industry), [querns](https://en.wikipedia.org/wiki/Quern-stone), [Mayen querns](https://books.ub.uni-heidelberg.de/propylaeum/catalog/view/726/1181/90726)) | Langdale's rough-out axes reached all of Britain and Ireland over about 1,000 years, becoming rarer with distance and preferred over nearer stone. Igneous rock such as basalt makes the best querns, and basalt querns travelled far; the Mayen–Mendig quarries, among the largest north of the Alps, shipped millstones down the Rhine. | Quarried stone is a located good like salt, with demand per field for querns. | It needs a layer of good stone, which the geography lacks. |
| Pottery and crafts ([Arnold 1985](https://mitpressbookstore.mit.edu/book/9780521272599), [Harry 2005](https://www.cambridge.org/core/journals/american-antiquity/article/abs/ceramic-specialization-and-agricultural-marginality-do-ethnographic-models-explain-the-development-of-specialized-pottery-production-in-the-prehistoric-american-southwest/8C70B87E70B4EEF49689232FD2E1D22D)) | Ethnographically, specialist potting goes with poor farmland and land pressure (Arnold); a prehistoric test found marginality was not the main driver (Harry). Known from abstracts and summaries. | A craft is what land-poor households turn to, which the history already counts as service work. | Whether a craft step does anything that service work does not. |

## What the history offers now

*Observed* on generator 15 at 9e1e01e with default settings: `python -m worldwright generate --seed N --output runs/livelihoods/N --no-open` for N = 9022 (arid), 9001 (tropical) and 41 (cold), on Python 3.12.10, NumPy 2.2.6 and SciPy 1.15.3. The throwaway measuring script is in the untracked `experiments/livelihoods/measure.py`.

**In the code.**

- **Food** comes in three census accounts (`CENSUS` in `worldwright/history/core.py`, and `base_provisions`). `crop` is from cleared fields; flat rainforest is swidden at half a field's yield. `grazing` is pasture plus northern range, which `resources.py` calls "herding and hunting": 0.02 food per km² of land below 2 °C, drawn from within 20 km. Hunting therefore exists only on cold land and is recorded and shown as herding. `fishing` is sea, lake, river and wetland fishing and fowling. Pasture, range and fish are commons split among the places that reach them; claimed fields remove pasture. Gathering takes a worker per 3.1 food of capacity.
- **Specialist work** is mining copper and bog iron, charcoal burning from the fuel of woodland in a place's own tile, workshops turning ore and fuel into metal for nearby demand, hauling food, ore, fuel and metal along routes of limited capacity, and services at 0.71 jobs per household (`industry`, `provisions_trade`, `population`). Specialists ask for 0.85 food per unit of work, which is how work beyond farming lets a place grow, and a buyer of metal gets food more cheaply from its smith. The census flags markets, towns, cities, mines and workshops; charcoal burning is recorded only as events (`roles`, `capture`).
- **Timber** is only fuel. Salt, stone, clay, game outside cold range and wild plants do not exist.
- **Display and lore.** The atlas colours a place by its largest food account, three colours (`livelihoods` in `worldwright/atlas-history.js`), and rings markets, mines and workshops in gold. The only livelihood situation in lore is the former mining village (`mining_villages` in `worldwright/lore/sift.py`).

**On the benchmark worlds in 1500.**

| | Arid 9022 | Tropical 9001 | Cold 41 |
| --- | ---: | ---: | ---: |
| Living places · households | 1,008 · 102,782 | 894 · 153,965 | 722 · 54,100 |
| Places by main food: farming · herding · fishing | 611 · 348 · 46 | 653 · 5 · 234 | 216 · 290 · 205 |
| Share of food: crop · grazing · fishing | 81 · 17 · 2% | 90 · 1 · 9% | 73 · 12 · 16% |
| Land more than 8 km from a place | 6% | 13% | 29% |
| Woodland that is not cropland or range, share of land · share of it empty | 0.3% · 2% | 48% · 23% | 32% · 28% |
| Hamlets under 13 households · their main food | 44 · mostly herding and fishing | 57 · 35 fishing | 146 · 72 fishing, 63 herding |
| Places on marginal sites · median households · share in forest | 46 · 27.7 · 0% | 30 · 17.1 · 50% | 20 · 27.3 · 45% |
| Places off the largest landmass · median households | 78 · 19.2 | 97 · 29.8 | 20 · 9.1 |
| On landmasses under 1,000 km² · median households · fishing first | 25 · 12.8 · 19 | 23 · 29.9 · 8 | 1 · 13.9 · 1 |
| Flat coast cells (grade ≤ 0.02, ≤ 10 m) · of them warm and dry (≥ 15 °C, moisture ≤ 1.0) | 2,841 · 2,636 | 634 · 0 | 272 · 0 |
| Closed lakes of 4 km² or more on dry ground (moisture < 0.85) · area | 31 · 260 km² | 3 · 15 km² | 11 · 79 km² |
| Mines · workshops · charcoal burners | 29 · 7 · 36 | 188 · 133 · 267 | 166 · 238 · 264 |
| Goods carried 1410–1500: food · ore · fuel · metal | 82,342 · 2,346 · 3,415 · 0 | 114,644 · 26,887 · 26,735 · 120 | 43,595 · 18,560 · 20,723 · 1,012 |
| `history.json.gz` · events | 10.0 MB · 38,354 | 11.5 MB · 49,918 | 9.8 MB · 42,546 |

- **Where the gaps are.** Each world is empty in a different place. The arid world is 82% pasture; 93% of its empty land is dry pasture, and almost none is woodland. On the tropical world 84% of the empty land is wild woodland, much of it humid forest that cannot be farmed (design 35). On the cold world 48% of the empty land is range and 30% wild woodland south of the range line; 52% of range, 80% of alpine land and 95% of tundra lie more than 8 km from a place.
- **Islands, open question 2.** Its statement that island villages stay near 10 households now holds only in places. Under generator 15 the cold world's 20 island places have a median of 9.1 households and none reaches 28, and the arid world's 25 places on small islands have 12.8, mostly fishing. The tropical world's small islands farm and hold 29.9. Fishing-first places hold a median of 14.0, 29.7 and 20.8 households on the three worlds: the fish a place reaches is fixed, so a fishing village grows only by farming or by work that earns food.
- **What wild food could reach.** As a bound, woodland at 2 °C or more and not cropland, at 0.03 food per km² within 20 km and shared among every place in 1500 within 20 km, would give 0.0%, 0.8% and 1.6% of each world's food. It would give the median hamlet 0%, 25% and 8% of its food, the median place on a marginal site 0%, 6% and 4%, and at most 0.6, 11.8 and 9.2 food to any one place. Counting wooded cropland too, as before it is cleared, raises the world shares to 0.0%, 1.5% and 2.2%. This ignores claimed fields and connectivity, and the history would split it among fewer places in earlier centuries.
- **What salt could reach.** Flat coast is plentiful on the arid world and nearly all of it is warm and dry enough for solar pans, so salt there would be cheap almost everywhere on the coast. The tropical and cold worlds would boil sea salt, with fuel the charcoal burners also use. Every world has some closed lakes on dry ground. No layer marks rock salt or brine.
- *A representative oddity:* the arid world's 1400s carried no metal along routes: its workshops made metal only for their own places. A livelihood that depends on carrying goods will look different on each world for reasons that have nothing to do with it.

## Candidates

| Candidate | Ground it reads | New geography | Where it matters | Lore | Verdict |
| --- | --- | --- | --- | --- | --- |
| Hunting and gathering | Woodland (`timber`), temperature, coast | None | Tropical and cold forest margins, refuges, hamlets | Hunting peoples, forest refuges, hunger years the forest eased | **First** |
| Salt-making | Coast, grade, elevation, temperature, moisture, closed lakes | Brine springs, one seeded draw | Arid coasts and dry basins; inland places without salt; boiling competes for fuel | Salt towns and their decline, salt roads, tolls | **First** |
| Quarrying | Relief and grade | A layer of good stone | Upland places beside farming regions | Quarries, standing stones, monuments | Second: reuse the salt step once a stone layer exists |
| Crafts: pottery, cloth, tanning | Clay by rivers, wool from herds, hides and bark | Clay, if not floodplain alone | Land-poor places, which the history already gives service work | Potters' villages, dye works | Later: first as labels on service work that change no outcome |
| Timber as a trade | Woodland, fuel stock | None | Towns that need building timber, against charcoal | Timber floats, felled forests | Not proposed: it splits the existing fuel account and adds little that charcoal does not |
| Pilgrimage and religious centres | Holy places and myths | Sacred geography | Places that draw visitors | Shrines, festivals | A link point to the parallel mythology work; not designed here |

Hunting and gathering and salt cover different gaps: wild food has nothing to do on the arid world, and salt has most to do there. Both are close to rules the history already has: wild food is range on warmer ground, and salt is a located good carried and paid for like metal, without metal's three-stage chain of ore, fuel and workshop.

## Proposal

### What the history should do

A new generator, `worldwright-regional/16`, with two livelihoods, each behind its own switch for the trial. Every constant below is an assumption.

1. **Hunting and gathering.** Two kinds of wild ground feed a place that works them:
   - *Woodland game and plants:* every woodland cell (forest biomes and swamp, as `timber`) at 2 °C or more and not claimed as a field, at 0.03 food per km², within 20 km over connected land, as range is drawn. Land below 2 °C stays range, so the creator's decision to keep taiga at the recorded density (design 33) stands. Wooded cropland feeds game until it is cleared.
   - *Shore gathering:* shellfish, seabirds and the strand, at 0.05 food per land cell beside the sea, within 7 km, as fish are drawn. This is the part that reaches islands. Its yield has no source; it is a guess to be read in the trial.

   Wild food is a commons shared among the places that reach it, like pasture and fish, takes gathering work at 3.1 food per worker, and varies with the season less than crops do, at 0.75 + 0.25 of the season's factor. It is recorded in a new census account, `hunting`. It does not count when sites are nominated, in starter food, in a site's food potential or in the founders' draw, so every candidate site and founder stays as it is (question 2).

2. **Salt.** Salt sources are fixed before anyone arrives:
   - *Sea-salt pans:* in each 8 km tile with flat coast, the flattest cell beside the sea at 10 m or lower and grade 0.02 or less. A pan is solar where the cell is at 15 °C or more with moisture 1.0 or less, and boiled elsewhere.
   - *Salt lakes:* each closed lake of 4 km² or more where moisture is below 0.85, solar.
   - *Brine springs:* one try per 32 km block, with chance 0.15, on dry ground 20–400 m high, grade 0.05 or less and more than 16 km from the sea, drawn on a new `salt` stream. Boiled.

   A source is worked by the nearest living place of 10 or more households within 7 km over land, so no new travel search is needed. Making one unit takes 0.5 work at a solar pan or lake, 0.8 work and 1.0 fuel boiling sea water, and 0.6 work and 0.6 fuel at a brine spring, the fuel from the same stock that charcoal burners use. Sources never run out.

   Each decade a place wants 0.01 salt per household, plus 0.01 per unit of grazing food for its herds and 0.01 per unit of fishing and hunting food for curing. After the metal step and before food trade, salt is sold cheapest first over the decade's links, a place's own salt first, sharing link capacity with other goods and charged hauling at the metal rate. Salt makers ask for food at the specialists' 0.85 per unit of work, and a buyer of salt gets food more cheaply from its salter, as a buyer of metal does from its smith. A place that cannot buy salt loses nothing (question 4). A place making 0.5 units or more in a decade has a salt works, with `salt_works_opened` and `salt_works_closed` events.

### What it records and shows

- **History file.** Census rows gain `hunting` (food) and `salt` (the role flag), route rows gain `salt`, the shared record gains `salt_sources` (cell, kind, solar or boiled), and the ledger gains the two salt events. `worldwright/history/view.py` adds `hunting` to its series and a salt bit to its roles. Budget: `history.json.gz` at most 6% larger.
- **Atlas.** A fourth livelihood colour, for hunting and gathering, chosen for contrast against the biome greens. Salt works join the gold-ringed roles and a place's list of roles and food accounts, and salt sources are drawn beside mineral occurrences, with their kind and the places that worked them.
- **Lore, in a later library.** A *former salt town* like the former mining village; a *salt road*, a link that carried salt for ten decades or more; a *hunting people*, whose places drew a third or more of their food from the wild; claims judged from the record, such as a refuge's "the forest fed us" (true if hunting food was at least its crops in its worst hunger decade) or a polity's "our salt fed the kingdom" (true if its places sold most of the salt its other places bought). A naming language could gain a word for salt, used where a source lies within reach; that changes names, so it belongs to a library version.
- **Link point for sacred economies.** Brine springs, salt lakes and wild forests are located and dated in the history, so a mythology layer can bind holy springs or a lord of the beasts to them. This proposal designs neither.

### Random draws, determinism and cost

- **Draws.** Wild food needs none. Brine springs take one new stream, `salt`, keyed apart from the minerals draw so that copper and bog iron, and every existing stream, draw exactly as before; `--stage-seed salt=N` can redraw them alone. Nothing else is random.
- **Determinism.** Sums run over sorted cells, so parallel and single-process runs, and runs under different hash seeds, must give byte-identical files, as now.
- **What changes, and how intended changes are told from regressions.** Today's histories are exact and byte-reproducible, and any change to food or work in one decade reshuffles every later decision, so generator 16's histories will differ from generator 15's from the first decade in which a place reaches woodland, shore or salt. Three checks separate intended change from regression. With both switches off, generator 16 must reproduce generator 15 byte for byte. In every variant the geography, candidate sites, founders, deposits and hazard schedule must stay identical. And outcomes the livelihoods are not meant to move are judged against a noise envelope: generator 15 itself, run under five draws of the `founding` stream, shows how far each measure moves for reasons unrelated to livelihoods.
- **Expected movement.** From the bounds above: regional food rises by under 0.5% on the arid world and by about 1–3% on the other two from wild food, and households by about as much, more where hamlets and refuges grow. At the demand above, salt would take 700–1,700 units a decade on these worlds and about 1% of households' work. Places in forests, on marginal sites and on small islands should gain most; polities, raids, epidemics and towns should stay within the envelope.
- **Cost.** A naive per-place sum over the 1,000 or so woodland cells within 20 km, every decade, would cost tens of seconds; game must be summed with arrays, with shares recounted only when a place is founded or abandoned or a field is cleared. Finding each site's woodland is one small search per candidate site, as range already does on cold land, about a second. Salt is a single greedy pass like food trade. Budget: generation at most 5% slower on each benchmark seed, about 3.5 s on the arid world's 69–70.

### Why these two first

They reach the gaps the measurements show, need one new seeded draw between them, reuse the commons, work and trade rules the history already has, and give lore a new kind of place each. Quarrying would reuse the salt step but needs geology the region does not have; crafts mostly rename service work; timber trade competes with charcoal for the same account. The smallest worthwhile step is wild food alone, which needs no draw at all; salt is the smallest step that adds a traded good and a new kind of town. The trial runs both separately and together so either can be adopted alone.

## Questions for the creator

1. **Which livelihoods first?** *Recommended:* hunting and gathering and salt-making in one generator, trialled separately and together, each adopted on its own result. Quarrying follows if a stone layer is wanted; crafts begin as labels on service work.
2. **Should wild food count when settlers choose a site and when founders are drawn?** *Recommended:* not yet. Keeping it out leaves every candidate site and founder identical, which makes the trial readable, and settlers in this history are farmers looking for land. Revisit if forests stay empty.
3. **Should northern range be shown as hunting?** *Recommended:* leave it in grazing for now. Moving it changes no outcome, but on tundra and taiga it stands for reindeer herding as much as hunting, and splitting it needs a rule of its own.
4. **Does a place without salt suffer?** *Recommended:* no, in this first trial. Salt then acts only through work and exchange, so its effect is legible. A penalty, such as herds and catches yielding less without salt, could follow as a trial of its own.
5. **Where does inland salt come from?** *Recommended:* closed lakes on dry ground and seeded brine springs, both. Lakes come from the existing water, and springs give every climate some inland salt.
6. **Should the island question wait for this trial?** *Recommended:* yes. The measurements suggest these livelihoods will help small arid islands only through shore gathering, since mainland coasts there make salt as cheaply, and cold islands little at all. If design 53 leaves arid and cold islands small, open question 2's own draw, such as groups seeking distance from conflict, is the next step.
7. **May generator 16 change every history?** *Recommended:* yes, as generators 9, 11 and 13 did, with generator 15's histories kept as the baseline and the noise envelope used to tell intended changes from regressions.

## Decided by the creator

The creator approved the proposal with the recommended answers to all seven questions:

1. **Hunting and gathering and salt-making come first,** in generator `worldwright-regional/16`, trialled separately and together, each adopted on its own result.
2. **Wild food does not count** when settlers choose a site or when founders are drawn, so every candidate site and founder stays as it is.
3. **Northern range stays in grazing.**
4. **A place without salt loses nothing** in this first trial.
5. **Inland salt comes from closed lakes on dry ground and from seeded brine springs.**
6. **The island question waits** for design 53's result.
7. **Generator 16 may change every history,** with generator 15's histories as the baseline and the noise envelope telling intended changes from regressions.

## Next steps

The creator set the order of what follows, each step with a trial of its own and none built now: a layer of good stone and then quarrying, which reuses the salt step; then crafts as labels on service work that change no outcome; then pilgrimage, once myths and sacred places exist ([mythology](mythology.md)).

### Regional geology before quarrying (proposal)

The stone trial could begin with a regional bedrock map. Today `mineral_deposits` in `worldwright/resources.py` draws a temporary copper host field and uses wet, low-gradient ground near fresh water for bog iron. Only the occurrences pass on to the history. A saved geological unit could describe the ground at a place even when nobody finds ore or works stone there.

The [British Geological Survey](https://www.bgs.ac.uk/datasets/bgs-geology/) maps bedrock and superficial deposits separately. That distinction would let the atlas follow one formation beneath a valley while marking where river sediment covers it. [TerraFirmaCraft's field guide](https://terrafirmacraft.github.io/Field-Guide/en_us/the_world/ores_and_minerals.html) describes sparse ore veins with different host rocks. Worldwright could use a formation to influence the chance of an occurrence and leave discovery and working to the history. Both are references for the design only.

One possible first experiment is to draw seeded formations on the existing 1 km grid and compare bedrock, likely exposure and relief on the three livelihood trial regions. Trace a unit across a ridge and valley, inspect whether its boundaries simply repeat elevation or biome bands, and compare how far farming places lie from exposed stone suitable for querns. Keep examples where a whole district lacks a nearby source. This would test the geography before changing mine locations or adding quarry work. Whether geology should also shape relief is a separate design decision.

### Fixed-terrain geology trial, 2026-12-06

**Question.** Can one regional bedrock map describe rock across ridges and river valleys and produce meaningful gaps in access to quern stone? This exploratory run used the saved design 53d regions with both livelihoods, including their real year-1500 farming sites. The geology was drawn without seeing those sites. All cutoffs below are modelling assumptions.

| Year 1500 | Arid 9022 | Tropical 9001 | Cold 41 |
| --- | ---: | ---: | ---: |
| Occupied places producing crops | 674 | 704 | 248 |
| Exposed basalt, km² of candidate cells | 6,530 | 2,474 | 6,331 |
| Farming places within 10 km of a candidate | 87 | 87 | 12 |
| Farming places over 30 km away with a source on their landmass | 457 | 499 | 211 |
| Farming places on a landmass with no candidate | 27 | 40 | 0 |
| Median km among farming places with a same-landmass source | 55.0 | 73.7 | 70.5 |
| Same median after redrawing geology only | 16.2 | 31.4 | 190.4 |

**Reading the maps.** Each region has at least one 12 km east–west section where the same unit crosses exposed valley sides and a covered river cell. The selected examples maximize the smaller of the two flank rises, so they illustrate continuity rather than its frequency. Cold 41's upper sandstone descends from 963 m on the west to 394 m at the channel and rises to 766 m on the east. Across all land contacts between different units, the two adjacent cells have the same biome on 94.5%, 89.5% and 85.2% of edges and fall in the same 100 m elevation band on 63.1%, 70.1% and 58.9%. Unit boundaries can cross the older map patterns. Whether rock type helps explain the shape of a ridge remains open.

**A district worth keeping.** On cold 41, the 32 × 32 km square starting at column 320, row 448 contains 13 farming places. Every one lies over 30 km from the nearest exposed basalt on its landmass. The arid and tropical worlds have comparable squares with 10 and 11 farms. Distances are straight lines between cell centres on four-connected dry landmasses. They are lower bounds for land travel and exclude boat access. A candidate cell represents possible local outcrop at 1 km resolution.

**What failed or remains uncertain.** The basalt rule produces large, smooth-edged patches. The farm distances depend heavily on where a patch lands relative to farms. The alternate draw on cold 41 more than doubles the median distance while every farm and valley stays fixed. This small sample gives no basis for interpreting the results as climate differences or setting a quarry's trade radius. The model treats all exposed basalt alike, omits other possible quern stones and assigns channel cells to the cover class even where a stream might cut bedrock. A follow-up could compare a second suitable material and a range of actual outcrops within each unit before using these distances in trade. Adoption of a geology stage and any influence on relief are open.

**How to repeat.** The code checkout was `ce0e861`. Inputs were the three default `d53d/both/<seed>` regions from the trial recorded at `6691bda`. The sampler reads `world.json`, `layers.npz`, `rivers.json` and `history.json.gz`. The output JSON includes their individual SHA-256 digests and the sampler digest. The experiment ran on Windows 11, Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3 and Pillow 11.3.0. From the repository root, with its environment active and the original worktree present:

```powershell
python experiments/geology/trial.py .claude/worktrees/livelihoods-design-dd5fc0/runs/d53d/both runs/geology-fixed-1
python experiments/geology/figures.py runs/geology-fixed-1
```

- **Rock.** Draw four standard-normal grids with NumPy's default RNG seeded by `SeedSequence([seed, 5501])`. Sample them by cubic spline at 105, 145, 55 and 72 km spacing respectively. With a two-node margin at the origin, coordinates are the row or column index divided by spacing plus two. Each grid dimension is the integer part of the maximum sampled coordinate plus four. For fields A, B, C and D in that order, use level = 620 B + 130 C + 0.24 × elevation in metres + 120. Below zero choose gneiss for A < 0 or granite otherwise. From zero upward, intervals divided at 210, 370 and 550 represent lower sandstone, limestone, mudstone and upper sandstone. D > 0.95 overrides any unit with basalt. Repeat with seed + 1 while holding every input fixed.
- **Surface.** Compute the maximum height difference to a dry cardinal neighbour in metres and height above a Gaussian-smoothed local land mean (sigma 4 km, excluding water). Land channel cells are covered, as are cells within 3 km of the channel network at or below the local mean with neighbour difference ≤45 m. Remaining land is likely exposed where the neighbour difference is ≥60 m or the height above the local mean is ≥30 m. Other land has undetermined exposure.
- **Measurements.** Select occupied census places with positive crop output in year 1500. Count exposed basalt as the sole candidate stone. Find the nearest candidate on the same landmass for each farming place. For the district example, use fixed 32 km squares from the northwest origin and select the square with the most farms all beyond 30 km, counting farms without a source as beyond reach.
- **Outputs.** The working scripts are in `experiments/geology/`. The local run directory holds `regional-comparison.png`, `valley-profiles.png`, three raster archives, three farm-distance CSVs and `results.json`. An independent invocation reproduced all nine files byte for byte.

### Copper and quarry trials on the saved geology

Before running the histories, the comparison is set to three arms on the same 9022, 9001 and 41 maps: the existing economy, mapped copper alone, and mapped copper with quarrying. Wild food and salt use the standard generator settings in all three. The map experiment also compares three geology draws on each fixed landscape. It counts farming places within 10 km of a workable basalt source and within that distance of either basalt or sandstone. An outcrop still needs to contain suitable stone. Excavated querns include both lava and sandstone. [Beckford worked-stone report](https://historicengland.org.uk/research/results/reports/3512/REPORTONWORKEDSTONEFROMBECKFORDWORCESTERSHIRE)

For the copper trial, use short mineralized traces near granite contacts with gneiss or sandstone. The workings and reserves belong to one occurrence per trace. This is one hypothetical copper setting. The shape and host constraints follow the separation illustrated by [TerraFirmaCraft](https://terrafirmacraft.github.io/Documentation/1.21.x/worldgen/features/veins/) and [Luanti](https://github.com/luanti-org/luanti/blob/master/src/mapgen/mg_ore.cpp). Compare occurrence counts, sites within reach, mines, metal output where recorded, and the continuity of the traces across host boundaries. Bog iron is the control.

For the quarry trial, use exposed basalt and sandstone with a sparse workable outcrop draw. A settlement within 7 km on the same landmass can work one. Farms want replacement querns each decade. Makers fill local demand first, then trade with farms over existing direct links with spare carrying capacity. Buyers send food back to the quarry. Count sources, works, local consumption, shipments, buyers, households and epidemic deaths. Record failures where mines, quarries or customers are sparse. All costs, quantities and thresholds are experimental.

#### Trial settings and results

Generator 17 saves seven bedrock units and the exposure estimate in every region. The production rasters reproduced the earlier experiment cell for cell on all three seeds. The control's previous layers, rivers and compressed histories matched generator 16. Lore content also matched library 6 after accounting for the new generator label and layer-file digest.

For the copper arm, visible anchors require exposed ground. Hidden anchors can lie beneath cover. Each 16 km tile with eligible cells gets a 0.48 chance per draw of an anchor within 8 km of both granite and surrounding gneiss or sandstone. A short trace follows one of four grid directions, stopping at unsupported rock, water, a channel, another occurrence or the map edge. The anchor carries the deposit's stock, discovery and workings. A line in the atlas represents its regional extent. The older sampler supplies the control bog-iron occurrences, including their original stock and yields.

For the quarry arm, each 8 km tile containing likely exposed basalt or sandstone has a 0.35 chance of one workable outcrop. Assign it to the nearest occupied place of at least 10 households within 7 km on the same landmass. If a maker has several outcrops it uses the closest. A place producing crops orders 0.25 quern units per field per decade. Cutting one costs 0.6 units of work plus distance to the outcrop divided by 20. Deliveries cost the maker route cost divided by 90 per unit. Each imported quern costs one unit of surplus food, above a reserve of 1.10 times the buyer's households, plus the ordinary food hauling cost. The exchange reserves capacity for both cargoes. Demand left unfilled carries no yield penalty.

| Measure | Arid 9022 | Tropical 9001 | Cold 41 |
| --- | ---: | ---: | ---: |
| Copper occurrences, control → mapped | 138 → 137 | 160 → 84 | 190 → 81 |
| Mapped traces crossing a rock boundary | 24 | 15 | 21 |
| Control year-1500 places within 15 travel units of any copper anchor, control → mapped | 306 → 225 | 272 → 99 | 280 → 108 |
| Copper deposits worked at any date, control → mapped | 41 → 42 | 133 → 63 | 138 → 57 |
| Total metal shipped, control → mapped (rounded units) | 53 → 43 | 7,412 → 3,641 | 14,469 → 5,802 |
| Workable quern sources / ever worked / worked in 1500 | 141 / 78 / 64 | 179 / 104 / 72 | 311 / 38 / 15 |
| Querns used locally / shipped over 1,500 years (rounded units) | 12,308 / 5,831 | 29,127 / 13,755 | 4,166 / 2,273 |
| Distinct importing places / importers in 1500 | 207 / 31 | 311 / 32 | 89 / 11 |
| Mean travelled km per shipped quern / longest shipment km | 16.4 / 126.1 | 24.4 / 149.8 | 34.0 / 127.1 |
| Year-1500 households, copper → copper with quarries | 105,759 → 108,258 | 161,419 → 160,968 | 58,663 → 58,489 |
| Epidemic household deaths, control / copper / copper with quarries | 569 / 1,764 / 1,669 | 12,174 / 5,449 / 6,993 | 12,098 / 3,160 / 3,587 |

With farms and terrain held fixed, three bedrock draws per region used the world seed, seed + 1 and seed + 2. Counts of farms within 10 km of a workable basalt outcrop were 62/169/63, 61/100/37 and 7/13/55 respectively. Including the workable sandstone outcrops raised the counts to 176/350/324, 252/264/194 and 56/54/124. Each pair of counts uses the same outcrop draw. A source across water is excluded even when closer.

**Reading.** The host rule preserves iron and produces continuous copper traces across rock contacts. It substantially reduces access to copper and metal shipments on two worlds. The counts alone would miss the arid world's loss of access. Adding sandstone gives more farms a local source on all nine maps. Quarry work and direct barter both emerge, but 273 of 311 cold-world outcrops go unworked throughout the history. The tropical quarry run has 1,544 more epidemic household deaths than its paired copper run. One history per arm does not establish a typical disease effect. Both economic rules remain available for opt-in trials. Quantifying ordinary variation across founder draws would be useful before adopting either.

**Repeat.** Base revision `ce0e861` with the generator 17 changes, default livelihoods, Python 3.12.10, NumPy 2.2.6 and SciPy 1.15.3 on Windows 11. Run `python -m worldwright generate --seed SEED --output DEST --no-open` for each seed and arm, adding `--geology-trial copper` or `--geology-trial quarry` for the experimental economies. The nine runs used two history workers. The control outputs are in `runs/geology-atlas-v17/SEED`, the others in `runs/geology-v17-trials/ARM/SEED`. The comparison script `experiments/geology/compare_trials.py` writes `runs/geology-v17-trials/results.json`. The saved-region checker verifies copper trace continuity, host rock, quarry locations, reciprocal food payments and the production, delivery and consumption balance at each place in every census.

On seed 41, repeating the quarry run with one worker and `PYTHONHASHSEED=17` reproduced all six saved files byte for byte, including the offline atlas. A separate standard generation with `--stage-seed geology=42` changed only `bedrock_id` among the saved rasters and reproduced the control's rivers and compressed history.

#### Quarrying with different founding settlements

The creator accepted regional variation in copper supply and a paired follow-up on quarrying. Generator 18 uses the mapped copper economy by default and keeps quarrying opt-in. The `legacy` geology trial setting replays generator 17's original control.

For each of the arid (9022), tropical (9001) and cold (41) regions, compare ordinary generation with `--geology-trial quarry` while giving both arms `--stage-seed founders=K` for K = 1, 2 and 3. The `founders` draw determines the five starting sites. All other stages retain the regional seed. Keep the earlier default-founder pair as a fourth observation and report its results separately from the new draws. Primary checks are whether quarrying repeatedly increases epidemic household deaths within pairs, how large those changes are relative to differences between starting configurations, and whether quarries still produce and trade. Report plague separately, and check copper working and metal shipments in the ordinary economy. These are descriptive comparisons across three fixed landscapes.

**Results.** Each entry in the four founder columns gives the difference in household deaths over 1,500 years when quarries are enabled. Positive values mean more deaths. The last column shows the lowest and highest totals with quarrying off across all four starts.

| Landscape and cause | Original founders | Draw 1 | Draw 2 | Draw 3 | Range with quarries off |
| --- | ---: | ---: | ---: | ---: | ---: |
| Arid 9022, epidemic | −95 | +79 | +937 | +1,414 | 833–1,764 |
| Tropical 9001, epidemic | +1,544 | −1,890 | −791 | −754 | 5,449–14,098 |
| Cold 41, epidemic | +427 | −3,551 | +1,486 | −820 | 3,160–7,484 |
| Arid 9022, great plague | +868 | −506 | +67 | +224 | 36–2,731 |
| Tropical 9001, great plague | +1,049 | −38 | +411 | −1,918 | 16,439–23,719 |
| Cold 41, great plague | +633 | +999 | +1,572 | −119 | 4,471–5,819 |

Epidemic deaths rose in four of the nine new pairs and fell in five. On the tropical landscape all three repeats reversed the original increase. On the arid landscape all three repeats showed an increase. Draws 2 and 3 reached 2,429 and 2,650 deaths, above the highest of its four controls. All four arid quarry economies ended with more households (+0.6% to +2.4%). All four cold quarry economies ended with fewer (−0.3% to −4.3%). A single landscape per climate leaves open whether the arid result occurs elsewhere. After reviewing these results, the creator chose to enable quarrying by default. Generator 19 uses the tested quarry economy for ordinary generation. Select `--geology-trial copper` to repeat the copper-only control.

| Across the four starting configurations | Arid 9022 | Tropical 9001 | Cold 41 |
| --- | ---: | ---: | ---: |
| Distinct places that imported querns in 1,500 years | 207–244 | 260–311 | 67–89 |
| Quern units shipped, rounded | 4,832–5,896 | 9,360–13,755 | 2,273–3,648 |
| Active quarries in 1500 | 63–67 | 72–81 | 13–17 |
| Copper deposits worked at any date, quarrying off | 35–49 | 62–65 | 53–59 |
| Metal workshops in 1500, quarrying off | 5–7 | 106–109 | 187–197 |
| Metal units shipped, quarrying off, rounded | 0–43 | 1,287–3,641 | 3,641–7,343 |

All twelve quarry histories produced and traded querns. Copper mining and metal workshops persisted in every control. Arid draws 2 and 3 recorded zero metal shipped with quarrying off. Each of the 18 new regions passed the region and lore checks, including reciprocal food payments and quern balances. Within each pair the starting settlements, layers, rivers, deposits, salt sources and scheduled shocks matched. Across draws only the founding settlements differed among those checked inputs. The individual results are saved locally in `runs/quarry-founders-v18/comparison.csv`.

**Why the two arid starts shipped no finished metal.** Across 1,500 years, workshops made 23,154 and 25,041 units in founder draws 2 and 3 respectively, and their own settlements consumed all of it. Miners shipped 19,024 and 22,220 units of ore to workshops. Every producing workshop had a trading neighbour, and its own order cost less to serve. Local demand still exceeded deliveries by at least one minimum batch in 760 of 1,046 and 740 of 1,221 producing workshop-decades.

The diagnostic replays used the generator 18 revision and environment below. Before each decade's industry step, run the same market on a copy of its starting state with one change. Discard the copy and advance the real history under the ordinary rules. Both real histories reproduced the saved compressed files byte for byte. Raising every positive ore reserve to one million units yielded zero finished-metal exports in both draws. Giving every active settlement one million units of fuel, with the ordinary charcoal work cost, yielded 8,776 and 3,745 units of finished-metal exports. With ordinary inputs, moving local orders behind every neighbouring buyer's order instead yielded 24,414 and 25,678. These totals sum isolated decade replays. They show that reachable fuel constrained production and that workshops could serve outside demand when given priority. They do not predict how the settlements would develop under changed rules.

**Repeat the founder comparison.** Use base revision `ce0e861` with the generator 18 changes, Python 3.12.10, NumPy 2.2.6 and SciPy 1.15.3 on Windows 11. Set `WORLDWRIGHT_WORKERS=1`, `OPENBLAS_NUM_THREADS=1`, `PYTHONHASHSEED=17` and `WORLDWRIGHT_LIVELIHOODS=wild,salt`. For each seed and founder draw above, run the following commands into distinct new directories.

```text
python -m worldwright generate --seed SEED --stage-seed founders=K --geology-trial copper --output CONTROL_DIR --no-open
python -m worldwright generate --seed SEED --stage-seed founders=K --geology-trial quarry --output QUARRY_DIR --no-open
python tests/check_region.py CONTROL_DIR
python tests/check_region.py QUARRY_DIR
```

On seed 41 with its original founders, generator 18 reproduced the compressed history, layers and rivers byte for byte in two checks against generator 17. Ordinary generation matched the mapped-copper trial, and `--geology-trial legacy` matched the earlier control. Each lore document differed only in the generator identifier. The first arid quarry run with founder draw 1 stopped while naming a famine. The stock English epithet “the Bitter Harvests” matched the multilingual word filter. Replacing it with “the Failed Harvests” allowed the same world to finish. A regression test checks the authored famine epithets and ordinal prefixes against that filter.

## Design 53, frozen

Frozen on 2026-12-06, after the creator's approval and before any code was written or result seen. Generator 16 adds the rules above behind two switches; generator 15 at bb355c0, whose history and layers are those of 9e1e01e, is the baseline, on seeds 9022 (arid), 9001 (tropical) and 41 (cold) with default settings. Four variants run on each seed: **control** (both off), **wild**, **salt** and **both**. The noise envelope runs generator 15 with `--stage-seed founding=K` for K = 1–4, giving five draws with the default. "Small islands" are landmasses under 1,000 km²; "hamlets" are places under 13 households; the kinds of salt source are solar sea pans, boiled sea pans, salt lakes and brine springs; a place "receives salt" in a decade if it makes salt or is the destination of a route carrying salt; measures are taken in 1500. The eight envelope measures are counted as in `tests/benchmark.py`: living places, kingdoms and empires, the largest polity, raids, wars, households lost to epidemics, mines and workshops. Timing compares both with generator 15 in at least two interleaved runs per seed.

1. **Nothing else moves.** Control reproduces generator 15's `history.json.gz`, `layers.npz`, `rivers.json` and lore byte for byte apart from the generator name and history digest. In every variant, layers, rivers, candidate sites, founders, deposits and the hazard schedule equal generator 15's.
2. **Wild food reaches the margins, not the core.** In wild, hunting and gathering gives 0.5–4% of all food on 9001 and 41 and under 1% on 9022, at least 5% of the median hamlet's food on 9001 and 41, and is the main food of no place of 35 households or more.
3. **Salt is made and carried.** In salt, each world has at least 10 salt works in 1500; every kind of source a world has is worked in at least one decade; and at least half of the living places more than 30 km from every source receive salt in the decade to 1500.
4. **The margins gain.** In both, the median households of places on marginal sites rise by at least 10% on at least two worlds, and of places on small islands on 9022 by at least 10%.
5. **Unrelated outcomes stay in the noise.** In both, households in 1500 are within −2% to +8% of generator 15 on every world. Living places, kingdoms and empires, the largest polity, raids, wars, epidemic deaths, mines and workshops each fall within the range of the five-draw envelope, with at most two of these eight outside it per world.
6. **It is cheap and reproducible.** In both, generation is at most 5% slower than generator 15 by the median of interleaved runs per seed, `history.json.gz` is at most 6% larger, the region and lore checks pass, and parallel, single-process and hash-seed runs are byte-identical.

Reported as failure readouts even if every expectation holds: salt works that open and close within 20 years; places with a tenth or more of their households making salt; charcoal burners in 1500 against the envelope, since boiling takes their fuel; arid coasts where every place makes its own salt and none is carried; island salt that finds no route; hamlets fed mostly by wild food that never reach 13 households; desert, alpine land and tundra still empty; and the distance salt travels from its source. Then the creator reads one salt town and one hunting place from each world.

## Design 53 results

Generator 16 at the commit that records these results, with generator 15 from bb355c0 in a separate worktree. Windows 11, Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3. Each variant was generated with default settings and `WORLDWRIGHT_LIVELIHOODS` set to `none`, `wild` or `salt`, or unset for both. The measures came from a throwaway script over the saved regions. Expectations 1 and 2 held, and 3, 4, 5 and 6 failed.

1. **Nothing else moves: pass.** On all three seeds control reproduced generator 15's history, layers, rivers and lore byte for byte once "regional/16" was read as "regional/15". The history's digest in the lore file matched too, since the history is the same. In wild, salt and both, the layers, rivers, founders, candidate sites and their kinds, deposits and hazard schedule equalled generator 15's.
2. **Wild food reaches the margins, not the core: pass.** In wild, hunting and gathering gave 0.15% of all food on 9022, 1.26% on 9001 and 2.05% on 41. It gave 27.0% of the median hamlet's food on 9001 and 5.4% on 41. It was the main food of four places on each of 9001 and 41, the largest of 29.5 households.
3. **Salt is made and carried: fail.**
   - Salt works in 1500: 191 on 9022, 51 on 9001 and 33 on 41, so the first condition held.
   - Every kind of source was worked on 9001 and 41. On 9022 none of the 13 brine springs was worked, against 462 solar pans, 42 boiled pans and 31 salt lakes.
   - Of the living places more than 30 km from every source, 79% received salt in the decade to 1500 on 9022, but only 18% on 9001 and 44% on 41.
4. **The margins gain: fail.** In both, the median households of places on marginal sites went from 27.7 to 24.1 on 9022 (−13%), from 17.1 to 17.4 on 9001 (+2%) and from 27.3 to 12.9 on 41 (−53%). Places on small islands on 9022 went from 12.8 to 12.1 (−6%). The measure is noisier than the 10% it asks for: across generator 15's five draws, the marginal median ran 22.6–28.6 on 9022, 14.1–19.8 on 9001 and 12.5–27.7 on 41.
5. **Unrelated outcomes stay in the noise: fail.**
   - Households in 1500 rose 5.9% on 9022 (102,782 to 108,802) and 3.2% on 9001 (153,965 to 158,964), but fell 3.4% on 41 (54,100 to 52,266), below the −2% floor and below all five draws (53,469–54,839).
   - Three of the eight measures fell outside the envelope on every world:
     - 9022: the largest polity (62 against 68–173), raids (1,679 against 1,309–1,545) and epidemic deaths (8,439 against 720–1,834);
     - 9001: kingdoms and empires (37 against 38–52), wars (4,172 against 3,716–4,147) and epidemic deaths (20,757 against 5,931–8,707);
     - 41: living places (746 against 722–738), epidemic deaths (18,523 against 5,998–15,043) and workshops (267 against 230–257).
6. **It is cheap and reproducible: fail.**
   - `history.json.gz` grew 31.9% on 9022, 14.7% on 9001 and 15.6% on 41, against a budget of 6%.
   - By the median of three interleaved runs per seed, generation took 10.5% longer on 9022 (71.7 s to 79.1 s), 1.8% longer on 9001 (62.5 s to 63.6 s) and 4.2% longer on 41 (58.0 s to 60.4 s). The arid world misses the 5% budget. Each seed's three runs lay within 1.6 s of each other.
   - Single-process runs and runs under another hash seed matched the parallel run byte for byte in every file on all three seeds.
   - The region check and library 4's lore check passed on all twelve regions once one counting error in the region check was corrected (below). No lore was changed.

**Why epidemic deaths, size and the outer measures moved.** Each salt sale is a flow between two places and is recorded as a route. Epidemics spread along every link used in the previous decade. Salt about doubled the links used in a decade after year 1000 on the arid world, from 717 to 1,483, and raised them by about a third on the others, from 1,279 to 1,763 and from 1,242 to 1,650. Nearly all of the added links carried salt alone (691, 439 and 378 a decade). In the salt variant epidemic deaths were 4–11 times the envelope's range on 9022 and 1.8–2.7 times on 9001, and just above it on 41, while the wild variant kept them inside the envelope on every world. Without the added links, both's history would be 12%, 1.5% and 1.7% larger rather than 32%, 15% and 16%; the new `hunting` and `salt` keys on every census row and route add the rest.

**Wild alone.** Wild was not one of the frozen comparisons for expectations 4 and 5, but it shows what wild food does without salt:
- households rose 0.4%, 2.5% and 1.4%;
- the envelope held all eight measures on 41, all but raids and workshops on 9001, and all but living places, kingdoms and wars on 9022;
- the marginal median rose 27% on 9001 (17.1 to 21.7), fell 5% on 9022 and fell 66% on 41, where only two places on marginal sites still lived in 1500 against 20 in generator 15.

**Failure readouts.**
- **Short-lived salt works:** of the salt works that opened, 24% on 9022, 28% on 9001 and 41% on 41 closed within 20 years in both.
- **Places heavily into salt:** measured against a place's households when the decade began, 59 places on 9022, 76 on 9001 and 53 on 41 put a tenth or more of their households to salt in at least one decade in both. The most any place gave was 31%, 58% and 55% of its households.
- **Charcoal burners in 1500, both:** 36 on 9022 (envelope 31–36), 299 on 9001 (267–304) and 282 on 41 (264–291), all inside the envelope. In salt alone 9001 rose to 315 and 41 fell to 255, both outside it.
- **Arid coasts:** salt did not stay where it was made. On 9022, 76% of the salt made in the 1400s was carried to another place, and 92% on the other two worlds.
- **Island salt:** on 9022, 57 places off the mainland made salt and 38 of them sold it elsewhere. On 9001 the figures were 34 and 30, and on 41 four and four.
- **Wild-fed hamlets:** in both, 16 hamlets on 9001 and 10 on 41 drew more than half their food from the wild in some decade, and 8 and 5 of them never reached 13 households. On 9022 there were none.
- **Empty land:** land more than 8 km from any living place in 1500. Desert on 9022 stayed 47% empty in wild and in salt but fell to 28% in both, so the fall comes from a different history rather than from either livelihood. On 41, alpine land went from 80% empty to 84% in wild, 81% in salt and 72% in both, and tundra from 95% to 94%, 90% and 94%. Forest on 41 went from 33% to 30% in wild and in both.
- **Distance salt travelled:** in the 1400s, half the salt carried went 22.7 km or less on 9022, 35.4 km on 9001 and 25.3 km on 41, the farthest 100–121 km.

**The correction to the region check.** On salt 9001 a place funded an expedition that resettled a site, then was raided in the same decade and its households fled to that new daughter. The check counted a flight as a founding whenever the refuge's resettlements named the same year and parent, so it counted this one twice. The record was consistent. A flight to a place its home founded that decade now joins it and founds nothing. Generator 15's regions still pass.

### As built

- **The switch.** `WORLDWRIGHT_LIVELIHOODS` takes `wild`, `salt`, both separated by a comma, or `none`; unset means both. A setting other than both is recorded in `world.json` as `livelihoods`. With a livelihood off, its keys are left out of the record entirely, which is how control reproduces generator 15.
- **Salt reach.** A source is worked by the nearest place of ten households or more within 7 km in a straight line on the same landmass, not 7 km over land as proposed. Brine springs leave a border of four cells unsearched.
- **Floods.** Wild food is not cut while a place is under floodwater, unlike fields, pasture and fish.
- **The record.** Each snapshot lists every worked source with the place that worked it and the amount made, and the shared record lists every source with its kind. Census rows carry `hunting` and the `salt` role flag, and routes carry `salt`. In the atlas, hunting and gathering has its own livelihood colour, salt works join the gold-ringed roles, and salt sources are drawn in white among mineral occurrences, with the places that worked them.

### Reading

Wild food behaved as proposed and stayed close to the noise; salt did not. Salt was made widely, but it reached less than half of distant places on two worlds. Every sale opened a link that the history treats as contact, so salt more than doubled epidemic deaths, pushed three outer measures outside the envelope on every world, and made the history far larger. These results were not tuned. Two problems need the creator's decision before anything is adopted.

### Options for the creator

**Salt links spread epidemics.** Salt-only links are new contacts, and the history spreads disease along every contact.

1. *Salt rides existing links (recommended).* Salt is sold only by a place to itself or along a link that food, ore, fuel, metal or services already used in the same decade. This adds no contact, removes most of the file growth (both would have been 12%, 1.5% and 1.7% larger without salt-only links), and keeps disease as it is. The cost is reach: places that trade nothing get no salt, so expectation 3's half of distant places would likely fail further on 9001 and 41. The trial would need re-freezing with that expected.
2. *Salt carried through markets.* A salt maker sells to its nearest market town, which passes salt on along its own links, as salt roads ran between works and market towns. This restores reach without new links between hamlets, but it is a larger design and a trial of its own. Recommended as the step after option 1 if distant places stay short of salt.
3. *Salt links carry no contagion.* This keeps reach and the envelope but hides a rule. Carters and boatmen did bring disease, and a salt link would be the only link exempt. Not recommended.
4. *Accept the rise.* Re-freeze with higher epidemic deaths expected. Not recommended: 4–11 times the arid world's range is a different history, not a livelihood.

To cut file size further with any option, routes could record `salt` and census rows the `salt` flag only where they are non-zero, as `hunting` could be on worlds without wild food. This changes no outcome.

**The arid world is 10.5% slower.** A profile of single-process runs of 9022 under both generators put the extra time in three parts. The salt step itself took about 4.1 s, mostly a Python loop over every maker's links each decade on a coast with 191 works. The terrain setup, wild food, and recording and serving the extra links took about 2 s more. The rest came from a different history, with about 1,200 more war resolutions and more random draws.

1. *Re-time after salt option 1 (recommended).* Option 1 removes the salt-only links that cost recording, service and disease time. It also shrinks the salt step's orders to links already in use, which should cut most of the step's 4 s, and the loop can stop offering salt to places whose demand is met. Keep the 5% budget and judge it in the re-frozen trial.
2. *Raise the arid budget to 10%.* Not recommended before option 1 is tried, since most of the cost comes from salt-only links that option 1 removes.
3. *Adopt wild food alone now.* Its cost was not timed separately. Its own step measured about 0.8 ms a decade on the arid world, 12 ms on the tropical and 4 ms on the cold one, about 3% on the tropical world. Wild alone met expectation 2 and stayed close to the envelope, but it was not frozen to be judged alone, so adopting it needs the creator's call.

## Design 53b: salt along links already used

The creator chose salt option 1 and asked for it to be recorded as a follow-up, design 53b, as designs 51b and 51c were. Design 53 and its failures stay as recorded above. Design 53b is not a new frozen trial; it gives its own counts against the same expectations and the same generator 15 envelope.

**The change.** Salt is sold by a place to itself, or along a link that food, ore, fuel, metal or services already used in the same decade. A salt sale never opens a link of its own, and no link is exempt from disease. Food trade and services are settled later in the decade than salt was, so the salt step now runs after food is traded and services are booked, just before each place's work and growth are counted. Two parts of the frozen design depended on salt coming before food trade, and both are gone: salt makers no longer ask for extra food for their salt work, and buying salt no longer makes food cheaper from the salter. Wild food is unchanged. With both livelihoods off, the generator still reproduces generator 15.

**How it was run.** Generator 16 at the commit that records these results, on seeds 9022, 9001 and 41, as control (`WORLDWRIGHT_LIVELIHOODS=none`), salt and both, measured with the same throwaway scripts as design 53 against design 53's generator 15 regions at bb355c0. Windows 11, Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3. The wild variant has no salt sources, so this change cannot reach it and it was not rerun. A single-process run of salt 9022, with the salt step wrapped to check each sale, matched the parallel run byte for byte. Of 13,005 salt shipments over 150 decades, 7,003 went along a link that also carried goods, 6,002 along a link only services used, and none along a new link.

1. **Nothing else moves: pass.** On all three seeds control reproduced generator 15's history, layers, rivers and lore byte for byte once "regional/16" was read as "regional/15".
2. **Wild food reaches the margins, not the core.** Not rerun; unchanged from design 53, a pass. In both, hunting gave 0.15%, 1.24% and 2.04% of all food.
3. **Salt is made and carried: fail, and worse than design 53.**
   - Salt works in 1500: 177 on 9022, 49 on 9001 and 26 on 41, so the first condition held.
   - Every kind of source was worked on 9001 and 41. On 9022 the 13 brine springs were still never worked.
   - Of living places more than 30 km from every source, 1.7% received salt in the decade to 1500 on 9022, 0.6% on 9001 and 1.4% on 41, against 79%, 18% and 44% in design 53. Distant places go short of salt. Market towns that pass salt on would be a separate step for the creator, and none was added.
4. **The margins gain: fail.** In both, places on marginal sites in 1500 numbered 50, 30 and 23 (generator 15: 46, 30 and 20; its five draws 46–52, 19–36 and 17–22). Their median households fell from 27.7 to 23.1 on 9022 (−16%), from 17.1 to 13.2 on 9001 (−23%) and from 27.3 to 14.9 on 41 (−45%). Places on small islands on 9022 went from 12.8 to 12.7 (−1%). As in design 53, the marginal median varies by more than 10% across generator 15's own draws.
5. **Unrelated outcomes stay in the noise: fail, on the count of measures only.**
   - Households in 1500 rose 1.9% on 9022 (102,782 to 104,732), 2.0% on 9001 (153,965 to 157,085) and 3.4% on 41 (54,100 to 55,915), all inside −2% to +8%.
   - Epidemic deaths returned to the envelope's scale: 1,139 on 9022 (envelope 720–1,834, design 53 8,439), 8,716 on 9001 (5,931–8,707, design 53 20,757), 9 above its top, and 10,817 on 41 (5,998–15,043, design 53 18,523).
   - Three of the eight measures still fell outside the envelope on every world, against at most two allowed:
     - 9022: living places (1,012 against 1,007–1,010), wars (6,488 against 6,068–6,456) and mines (30 against 25–29);
     - 9001: raids (731 against 479–688), epidemic deaths (8,716 against 5,931–8,707) and workshops (145 against 125–133);
     - 41: living places (747 against 722–738), wars (3,594 against 3,194–3,554) and mines (177 against 166–175).
   - Most misses are small, just past an edge of five draws.
   - In salt alone, households moved +2.2%, −1.0% and −0.5%. Epidemic deaths were 664 on 9022, below the envelope; 7,479 on 9001, inside it; and 15,869 on 41, above it.
6. **It is cheap and reproducible: fail on size; time not judged precisely.**
   - `history.json.gz` grew 12.2% on 9022, 3.6% on 9001 and 7.3% on 41 in both, against 31.9%, 14.7% and 15.6% in design 53 and a budget of 6%.
   - Generation time was measured only roughly, on a machine loaded by other work. Three interleaved runs of 9022 took 83.1, 88.6 and 91.8 s for generator 15 and 100.4, 87.3 and 81.4 s for both. The medians were 88.6 and 87.3 s, and the runs spread 9 s and 19 s. Both runs were slower than design 53's measurements of the same seed. The 5% budget was not judged precisely. Since this is prototyping, the creator does not need precise timing, and it no longer blocks design 53b.
   - Single-process runs and runs under another hash seed matched the parallel run of both byte for byte in every file on all three seeds.
   - The region check, which includes library 4's lore check, passed on all nine regions. No lore was changed.

**Links per decade.** After year 1000, both used 878 links a decade on 9022, 1,341 on 9001 and 1,326 on 41. Generator 15 used 717, 1,279 and 1,242 (five draws 714–739, 1,279–1,314 and 1,219–1,261), and design 53 used 1,483, 1,763 and 1,650. Of design 53b's links, 138, 57 and 35 a decade carried salt alone. Every one of those followed a link that only services used that decade. Services were not recorded as routes before, so these links now appear in the record and wear roads, but disease already joined those places. Without them, both used 740, 1,284 and 1,291 links a decade, at or just above the envelope's top.

**Failure readouts, both.**
- Salt works that closed within 20 years of opening: 36% on 9022, 39% on 9001 and 47% on 41, up from 24%, 28% and 41%.
- Places that put a tenth or more of their households to salt in some decade: 26, 47 and 14, down from 59, 76 and 53. The most any place gave was 25%, 28% and 18% of its households.
- Salt made in the 1400s and carried to another place: 50%, 67% and 68%, down from 76%, 92% and 92%. Half of it went 14.3 km or less on 9022, 19.0 km on 9001 and 17.0 km on 41.
- Charcoal burners in 1500: 34, 300 and 261, against envelopes of 31–36, 267–304 and 264–291, so 41 is just below.
- Island places that made salt: 61, 27 and 3, of which 34, 21 and 3 sold some elsewhere.

**Reading.** Salt along existing links fixes what design 53 broke. Salt adds no contacts, epidemic deaths are back at the envelope's scale, and households stay well inside their band. The history is much smaller than in design 53, though larger than budgeted on two worlds. What remains is reach. Salt now goes one step, from a works to the places it already trades with or serves, so almost no place more than 30 km from a source receives any. This is the outcome option 1 expected, and it is the case for market towns that pass salt on, if the creator wants distant places supplied. The three envelope misses per world are small. The marginal-place expectation is too noisy to judge as written, as in design 53.

## Design 53c: salt through market towns

The creator approved salt option 2, salt carried through market towns, as a second follow-up, design 53c. Designs 53 and 53b stay as recorded. Design 53c keeps design 53b's rule that salt moves only along links that food, ore, fuel, metal or services already used in the same decade, and that no link is ever opened for it. The rule below and its numbers were set and committed before the rerun.

**Market towns.** A market town is a place that holds the history's market role at the start of the decade: in each of the last three decades it bought 2.0 food or more from each of at least two suppliers (`roles` in `worldwright/history/core.py`). No new role or threshold is added. In 1500 on design 53b's regions, 91, 99 and 27 places on 9022, 9001 and 41 held it.

**The rule.** Each decade, after food trade and service booking, as in design 53b:

1. A place uses its own salt first.
2. All other salt goes cheapest first, by the summed cost of the links it crosses. A path runs from a salt maker to a buyer in one to four legs. Every leg is a link already used that decade. Each stop between maker and buyer is a market town, so salt can pass through up to three market towns. A one-leg path is design 53b's direct sale.
3. A market town that relays salt buys it from the previous stop and resells it along the next leg, with no markup. Its own salt need is a separate order.
4. Each leg is hauled by the place that sends it, at the metal rate: link cost ÷ 110 work per unit, as in design 53. The maker also pays the salt's making work and fuel.
5. A shipment is limited by:
   - the buyer's remaining need;
   - the maker's work and fuel;
   - each relaying market town's work for its leg;
   - the free capacity of each link, which salt shares with other goods.
6. Every leg is recorded as a salt flow, and the relaying market town as importing and exporting salt.

**Brine springs on 9022, before the rerun.** Each of the 13 springs has candidate sites within 7 km. Twelve had a living place of 10 or more households within reach, most with hundreds. But every one of those sites lies on steppe or savanna with no woodland in its tile, so it has no fuel. Boiling brine takes 0.6 fuel a unit, drawn from the maker's own wood, so these springs cannot be worked. This is an outcome of the frozen rule, not a bug, and design 53c does not change it. Two ways to change it are for the creator: let salt makers buy fuel along used links, as workshops do; or let brine evaporate in the sun where a solar pan would, as at hot, dry inland springs.

**Expectations.** The six expectations of design 53 are judged the same way, against the same generator 15 envelope and the same budgets. Design 53b reached 0.6–1.7% of places more than 30 km from a source. Design 53c should raise that figure and should leave links per decade, epidemic deaths and households where design 53b left them. Whether it reaches half of those places is the open question.

### Design 53c results

Generator 16 at the commit that records these results, run the same way as design 53b. Each seed was generated alone, as control, salt and both, to avoid running out of memory. The region check now lets salt leave a market town of the decade's start that received salt that decade, as well as a maker. Generator 15 and design 53b's regions still pass it.

1. **Nothing else moves: pass.** Control reproduced generator 15's history, layers, rivers and lore byte for byte on all three seeds.
2. **Wild food reaches the margins, not the core.** Unchanged and not rerun, a pass. In both, hunting gave 0.15%, 1.24% and 2.06% of all food.
3. **Salt is made and carried: fail.**
   - Salt works in 1500 in salt: 181 on 9022, 44 on 9001 and 22 on 41.
   - Every kind of source was worked on 9001 and 41. On 9022 the brine springs were still never worked, for want of fuel (above).
   - Of living places more than 30 km from every source, 4.4% received salt in the decade to 1500 on 9022, 3.0% on 9001 and 2.1% on 41. That is up from design 53b's 1.7%, 0.6% and 1.4%, but far from half. In both the figures were 5.6%, 3.0% and 0.7%.
4. **The margins gain: fail.** In both, places on marginal sites numbered 47, 25 and 26 in 1500 (generator 15: 46, 30 and 20). Their median households went from 27.7 to 20.9 on 9022 (−24%), 17.1 to 15.3 on 9001 (−10%) and 27.3 to 12.9 on 41 (−53%). Places on 9022's small islands went from 12.8 to 12.4 (−3%).
5. **Unrelated outcomes stay in the noise: pass on 9022 and 9001, fail on 41.**
   - Households in 1500 rose 2.4% on 9022 (to 105,262), 3.6% on 9001 (to 159,581) and 1.6% on 41 (to 54,984), all inside −2% to +8%.
   - Epidemic deaths were 1,827, 7,075 and 6,859, all inside the envelope (720–1,834, 5,931–8,707 and 5,998–15,043).
   - Measures outside the envelope:
     - 9022: one, wars (6,579 against 6,068–6,456);
     - 9001: two, raids (691 against 479–688) and workshops (117 against 125–133);
     - 41: three, living places (749 against 722–738), wars (3,650 against 3,194–3,554) and mines (176 against 166–175).
   - In salt alone, households moved +2.4%, −1.4% and +3.9%. Epidemic deaths were 939, 5,631 and 5,977, the last two just below the envelope.
6. **It is cheap and reproducible: fail on size; time rough.**
   - `history.json.gz` grew 13.4%, 4.2% and 7.7% in both, against 6%.
   - One rough run per variant, on a machine loaded by other work: 9022 took 83.1 s as control, 97.2 s in salt and 96.0 s in both (+15.5%); 9001 71.2, 70.1 and 72.7 s (+2.1%); 41 66.7, 62.3 and 68.3 s (+2.4%). The arid world may be slower than budgeted, but one run cannot say; by the creator's decision timing does not block this prototype.
   - Single-process runs of both, with the salt step wrapped to check each sale, and runs under another hash seed matched the parallel runs byte for byte on all three seeds.
   - The region check, with library 4's lore check, passed on all nine regions. No lore was changed.

**No salt sale opened a link.** The checked single-process runs counted every salt shipment, each leg of a relay counting once:
- 9022: 9,685 on links that also carried goods and 6,698 on links only services used, of 16,383;
- 9001: 6,543 and 1,619, of 8,162;
- 41: 5,378 and 734, of 6,112.

None used a new link.

**Links per decade.** After year 1000, both used 924, 1,370 and 1,318 links a decade, against 878, 1,341 and 1,326 in design 53b, and 717, 1,279 and 1,242 in generator 15. Of these, 191, 80 and 41 a decade carried salt alone, all along links only services used.

**Why distant places still go short.** Two limits, one per kind of world:
- **The network, on 9022.** Through the links that carried goods in the decade to 1500, only 11 of the 180 distant places could be reached from a maker through market towns at all, with or without the four-leg cap. 72 traded no goods that decade. The inland market towns are not joined to the coastal works by any chain of market towns.
- **Supply, on 9001 and 41.** On 9001, 107 of 332 distant places had a path of at most four legs, and 146 with no cap, but only 10 received salt. A checked run of 9001 looked, after each decade's salt step from year 1000, at every place with a path that still needed salt. Their unmet need was 79% of their total, and the limit that had run out was:
  - the maker's work in 49% of cases;
  - the maker's fuel in 47%;
  - a relaying town's work in 22%;
  - link capacity in 20%.

  The shares overlap because several limits often ran out at once. Salt now comes after food trade, so makers have less work left than in design 53, and boiled pans and brine springs share fuel with the charcoal burners. Salt made in the 1400s, in both:

  | | 9022 | 9001 | 41 |
  | --- | --- | --- | --- |
  | Design 53 | 12,456 | 7,077 | 2,528 |
  | Design 53b | 5,224 | 1,635 | 512 |
  | Design 53c | 5,959 | 1,962 | 736 |

**Failure readouts, both.**
- Salt works that closed within 20 years: 34%, 42% and 52%.
- Places that put a tenth or more of their households to salt in some decade: 61, 56 and 22. The most any place gave was 57%, 67% and 37% of its households, since a works now serves the markets beyond its neighbours.
- Salt carried: the share of salt made in the 1400s that was carried was 71%, 104% and 101%. This counts each leg of a relay, so it can exceed 100%. Half of it went 15.8, 21.4 and 17.0 km or less per leg.
- Charcoal burners in 1500: 35, 285 and 275, inside the envelope.
- Island places that made salt: 61, 29 and 2, of which 35, 24 and 2 sold some elsewhere.

**Reading.** Market towns carry salt further without opening any link, and they leave disease and households in the noise. Two of the three worlds now hold the envelope rule. But reach rises only to 1–6% of distant places, for two reasons. On the arid world the distant trade clusters are not joined to the coast through market towns. On the others the works run out of work and fuel. Supply is limited because the salt step runs after food trade, where design 53b put it so that salt could use only links already in use. Raising reach further would need one of:
- more salt made: salt makers ask for food again, or buy fuel along used links;
- relays that do not need market towns;
- accepting that distant places live without traded salt.

Each changes a rule the creator has set, so this report recommends none and leaves the choice to the creator.

## Design 53d: salt supply

The creator approved a round on salt supply, design 53d. Designs 53, 53b and 53c stay as recorded. Design 53d keeps everything else from design 53c: market towns, salt only along links already used that decade, no link opened for salt, and no link exempt from disease. The rule, its numbers and the expectations below were set and committed before the rerun.

**The rule.** Each decade, after food trade and service booking, as in design 53c:

1. *Solar brine.* A brine spring whose cell is at 15 °C or more with moisture 1.0 or less, the solar pan's test, is evaporated in the sun: 0.6 work and no fuel a unit. Its kind is recorded as `solar brine spring`. Other brine springs keep 0.6 work and 0.6 fuel. On these seeds, all 13 springs on 9022 pass the test, 2 of 12 on 9001 and none of 13 on 41.
2. *Bought fuel.* A salt maker short of its own fuel for a boiled pan or brine spring buys fuel through the existing fuel market. The seller is a place with fuel joined to the maker by a link already used that decade, nearest first. The seller cuts and hauls the fuel at the charcoal burners' rate, 0.38 + link cost ÷ 80 work a unit. The fuel comes from the seller's own woodland stock and shares the link's capacity. It is recorded as a fuel flow, the seller's charcoal and hauling work, and the maker's fuel imports. The salt step still runs after the metal step, so workshops buy fuel first and salt makers compete for what is left, as a later workshop would. A maker's own fuel still costs no work beyond the salt's own.
3. *Food for salt makers.* Right after the salt step, salt makers buy food for their salt work in a second round of food trade. A maker asks for food at the specialists' 0.85 per unit of salt work, beyond what its own food and the first round already cover. Sellers offer only what they have left after the first round. Prices, the hauling work of 0.019 + link cost ÷ 650 a unit, link capacity, and the metal barter discount, now extended to salt, all work as in the first round. Like any food sale, this round may use any link. These purchases count toward a place's food suppliers.

**Expectations.** Design 53's six, judged the same way against the same generator 15 envelope and budgets, with two changes. First, expectation 3's reach is judged only over places more than 30 km from every source that, in the decade to 1500, had a path of at most four used links to a salt maker through market towns. At least half of those must receive salt. Places with no such path are accepted as going without traded salt and are reported separately. Second, every kind of source a world has should be worked, now including 9022's brine springs as solar brine. If salt still falls short, the creator will choose between adopting wild food alone and dropping salt; no further round is planned.

### Design 53d results

Generator 16 at the commit that records these results, after main was merged in with lore library 5. Generator 15 was regenerated from main at e9913f3 for the control comparison; its histories equal those at bb355c0. Each seed was generated alone, in the order generator 15, control, salt, both, followed by a checked single-process run of both and a hash-seed run. Measures used the same scripts and the same five-draw envelope.

1. **Nothing else moves: pass.** On all three seeds control reproduced generator 15 at main byte for byte in history, layers, rivers and lore once "regional/16" was read as "regional/15". `world.json` differs only in recording `livelihoods: []`.
2. **Wild food reaches the margins, not the core.** Unchanged, a pass.
3. **Salt is made and carried: fail on two worlds.**
   - Salt works in 1500 in both: 182 on 9022, 52 on 9001 and 26 on 41.
   - Every kind of source was worked. On 9022 the 13 springs were worked as solar brine; on 9001 both solar and boiled springs were worked.
   - Salt made in the 1400s, in both:

     | | 9022 | 9001 | 41 |
     | --- | --- | --- | --- |
     | Design 53c | 5,959 | 1,962 | 736 |
     | Design 53d | 6,282 | 4,125 | 1,250 |

   - **Reach among distant places with a path** (the judged measure), counted in the checked runs of both in the decade to 1500. Distant means more than 30 km from every source.

     | | 9022 | 9001 | 41 |
     | --- | --- | --- | --- |
     | Distant places | 179 | 337 | 301 |
     | With a path of at most four used links through market towns | 8 | 145 | 54 |
     | Of those, received salt | 7 (88%) | 25 (17%) | 10 (19%) |
     | No path, accepted as going without | 171 | 192 | 247 |

     None of the places without a path received salt. Overall, 3.9%, 7.4% and 3.3% of distant places received salt.
4. **The margins gain: fail.** In both, places on marginal sites numbered 48, 34 and 26 (generator 15: 46, 30 and 20). Their median households went from 27.7 to 24.8 on 9022 (−10%), 17.1 to 17.0 on 9001 (0%) and 27.3 to 19.2 on 41 (−30%). Places on 9022's small islands went from 12.8 to 12.3 (−4%).
5. **Unrelated outcomes stay in the noise: fail on 9022 and 41.**
   - Households in 1500 rose 1.6%, 3.6% and 3.8%, all inside −2% to +8%.
   - Measures outside the envelope:
     - 9022: five, living places (1,015 against 1,007–1,010), kingdoms (54 against 34–53), wars (6,528 against 6,068–6,456), epidemic deaths (569 against 720–1,834) and mines (30 against 25–29);
     - 9001: two, epidemic deaths (12,174 against 5,931–8,707) and workshops (112 against 125–133);
     - 41: three, living places (753 against 722–738), the largest polity (116 against 35–93) and wars (3,596 against 3,194–3,554).
   - In salt alone, households moved +2.2%, +0.3% and −1.7%, and epidemic deaths were 1,516, 10,496 (above the envelope) and 10,569.
6. **It is cheap and reproducible: fail on size; time rough.**
   - `history.json.gz` grew 15.2%, 7.5% and 7.8% in both, against 6%.
   - One rough run each on a loaded machine: generator 15 took 81.5, 77.7 and 62.2 s, and both 89.2, 70.1 and 60.6 s. That is about +9% on 9022 and no slower on the others, within the noise of single runs.
   - The checked single-process runs and the hash-seed runs matched the parallel runs of both byte for byte on all three seeds.
   - The region check and library 5's lore check passed on all nine regions. No lore was changed.

**No salt or fuel shipment opened a link.** The checked runs counted each salt shipment of every relay leg, and each fuel purchase:
- 9022: 18,633 salt and no fuel;
- 9001: 12,622 salt and 1,357 fuel;
- 41: 8,509 salt and 826 fuel.

In each case the count of shipments on a link that carried other goods and on a link only services used added up to the total, and none used a new link. The food round for salt makers may use any link, like any food sale, and those links are contacts.

**Links per decade.** After year 1000, both used 988, 1,486 and 1,374 links a decade, against 924, 1,370 and 1,318 in design 53c, and 717, 1,279 and 1,242 in generator 15. Of these, 211, 159 and 67 a decade carried salt alone, along links only services used. The rest of the rise, about 100 a decade on 9001, comes from food sold to salt makers and from fuel. On 9001 that pushed epidemic deaths above the envelope again, to 12,174, after design 53c's 7,075.

**Failure readouts, both.**
- Salt works that closed within 20 years: 37%, 46% and 51%.
- Places that put a tenth or more of their households to salt in some decade: 58, 62 and 33. The most any place gave was 55%, 60% and 72% of its households.
- Salt carried: the share of salt made in the 1400s that was carried, counting each leg, was 67%, 116% and 86%. Half of it went 15.0, 23.0 and 19.8 km or less per leg.
- Charcoal burners in 1500: 35, 304 and 274, inside the envelope (31–36, 267–304, 264–291).

**Reading.** Supply roughly doubled salt made on 9001 and 41, and solar brine put 9022's springs to work. On the arid world, salt now reaches 7 of the 8 distant places that have a path. On the tropical and cold worlds it still reaches under a fifth of them, though most distant places there have one: salt rises but still falls well short of need along long relays. The food round for salt makers adds food links, and on 9001 those links again push epidemic deaths above the envelope. Measures outside the envelope rose to five on the arid world. **Salt still falls short:** expectation 3 fails on two worlds, and expectations 4, 5 and 6 fail. As the creator set out, the choice is now between adopting wild food alone and dropping salt. No further round was started.
