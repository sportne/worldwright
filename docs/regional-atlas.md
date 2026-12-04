# Generate a regional atlas

From the repository root, with the environment below active, run one command. It saves a resolved 512 × 512 km region and opens its read-only atlas in the default browser.

```powershell
python -m worldwright generate --seed 42
```

The default destination is `runs/atlas/42`. Use `--output <new-directory>` to choose another. Seeds range from 0 to 2147483647. Generation takes 40–70 seconds, most of it the settlement history. It writes to a new directory and publishes it once the data and atlas are ready. Add `--no-open` for a batch run.

A saved `atlas.html` works offline on its own. To rebuild it after changing its presentation, run `python -m worldwright render runs/atlas/42`.

## One-time setup

Use Python 3.12. In PowerShell, substitute `.\.venv\Scripts\python` for `python` if you prefer to skip activation.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The first generation also builds the mesh that every seed shares, which adds about 17 seconds. It is saved as a 30 MB file in `~/.cache/worldwright`. Set `WORLDWRIGHT_CACHE` to use another folder. The history runs its travel searches in up to eight background processes. Set `WORLDWRIGHT_WORKERS=1` to run everything in one process. That gives the same files, more slowly. `python tests/benchmark.py --out times.json` times each stage on three fixed seeds.

## What the atlas shows

**Settlement history.** Drag the year slider, step a decade at a time, or press **Play**. The atlas opens in year 1500. Markers are sized by households and colored by each place's main food source that decade:

- A gold ring marks a market, mine or workshop.
- A red edge marks a place founded by a longer expedition, on an island, or by survivors of a vessel that went astray.
- A grey cross marks an abandoned site.

Lines show trade routes used that decade, and brown lines the roads heavy traffic has worn; **Roads** turns them on or off. Select a place to see its founding, households, food, trade, stores, recent events and household count every 50 years. For a place founded by a longer expedition, the founding journey is highlighted.

**Climate and biomes.** The line under the region title names its climate. Under **Base map**, choose detailed biomes, biome families, annual temperature or moisture ratio; the key lists only the biomes the region has. Click a cell to read its elevation, climate and habitat.

**Rivers and lakes.** Select a river to trace its flow downstream through lakes. Select a lake for its level, area, outflow, inlets and outlet. Append `#lake=CELL_ID` to the URL to open one. **Inspect deepest fill** shows how far drainage filling raised the surface.

## How a region is made

| Stage | Rule |
| --- | --- |
| Relief and rain | `worldwright.mapgen` follows Mapgen4's design. It uses a seeded land shape, a Poisson-disc mesh with mountain peaks, hills and mountains by distance from peaks, and humidity carried on a seeded wind with rain over rising ground. Sea level is the 60th height percentile, and the 98th percentile of land is 1,500 m. |
| Water | Ordinary runoff fills natural pits by the Fill–Spill–Merge method, spilling over the lowest pass and merging pools that fill. Lakes retain one year of supply. Rivers are drawn from 128 km² of contributing area. Generation checks that the water budget closes. |
| Climate | A seed picks one of four climates with equal chance. **Temperate** is the reviewed preset: a 5× north–south temperature gradient and a 6 °C/km lapse rate, forest from a precipitation-to-demand ratio of 1.35, humid forest from 2.0 and warm forest from 18 °C. **Arid** and **tropical** worlds run from about 13.5 °C at a temperate northern edge to 30.5 °C in the south, with rain falling to a fifth or rising to 2.5 times southward. **Cold** worlds run from 12 °C at a temperate southern edge to 4 °C three-fifths of the way north, then fall steeply to −20 °C, with rain halving northward. In these three, moisture demand is the preset's at 3–18 °C and changes by 58.93 mm per degree beyond, after Holdridge, and they add hot and cold desert, savanna, tropical seasonal forest, tropical rainforest, taiga, tundra and polar desert. Flat, moist floodplains, filled hollows and coastal levels become marsh, or swamp where they would be forest, in patches of at least four cells. Twenty-one detailed biomes group into open country, forest, alpine, wetland, desert and tundra. |
| Resources | Cropland, grazing, timber, fresh water and fishing come from terrain, climate and water. Each newer biome yields as the reviewed biome it resembles: deserts as sparse steppe, savanna as grassland, tropical forests as warm forests, taiga as cool upland forest, tundra as alpine heath and polar desert as sparse alpine. Open land within 1 km of a river or lake is cropland however dry, at 7 °C or more. Flat tropical rainforest is swidden cropland, cleared like other woodland, at half a field's usual yield for the long fallow. Grazing reaches down to moisture 0.15, feeding in proportion to moisture below 0.5. Land below 2 °C that is not pasture is range for herding and hunting, feeding 0.02 households' worth a km², which a place draws from within 20 km. Wetland is never cropland or an ordinary village site: marsh grazes, swamp gives timber, both are fishing and fowling ground, and crossing them costs 1.6–1.8 times open ground. Seeded copper and bog-iron deposits use rock and wetness proxies. Bog iron regrows 5% of its stock a decade. A worked-out copper deposit is followed deeper once, with twice its stock at half the output per worker. A second, hidden set of deposits drawn from the same ground is found with a 5% chance each decade once a place of 10 households lies within reach. |
| Sites | Each 8 km tile holds at most one potential site, and a new village must lie at least 6 km from any occupied place. An open site has flat dry ground within 2 km of a lake or river, and enough food from open fields, pasture and fish. Settlers at an open site with fewer than three open fields clear wooded ones on arrival to make three. A tile without one may hold a pioneer site, whose settlers clear wooded first fields for 4.1 provision equivalents each. Failing that, it may hold a well site more than 2 km from a lake or river, which costs 8.2 to dig and holds at most 30 households. The sponsor pays these costs first, and the settlers make up any shortfall; the first founders pay from their own stores. A tile with none of these may hold a marginal site on ground up to grade 0.15, marsh and swamp included, with at least 8 of starter food. Only refugees and places on marginal ground settle marginal sites. |
| Founding groups | In year 0, a draw places five groups of 12 households at open sites at least 68 km apart, weighted by the square root of each site's food potential: all cropland within reach, which grows as it is cleared, plus its fixed pasture, range and fish. |
| Each decade | Weather and a seeded hazard schedule set harvests from fields, pasture and fishing, with floods, droughts, good harvests and epidemics. Food, ore, fuel and metal move along routes of up to 90 travel units. Mines, charcoal, workshops and services within 45 units provide work. Households grow, migrate, suffer losses or abandon a place. |
| Founding choice | A crowded village with spare stores can stay, settle within 57 travel units, or fund a trip of up to 171 units to any landmass. A village knows a site only if it lies within 57 units of the village, of a place it has traded with, or of an island it has heard of. A site must be free, well spaced, able to feed eight settler households better than home, and pass a seeded draw. The village pays 12.8 provision equivalents, plus 4.8 for every 57 units beyond 57. One score favors food and penalizes distance, so a distant site wins only when nothing nearer qualifies. |
| Discovery | A vessel on a boat trade route goes astray with a 1% chance each decade. Its survivors, 3–8 households from the sending end, come ashore at the nearest suitable island site within 150 km. Small groups often die out, but word of the island reaches home either way. A coastal town of 125 households or more sends an exploring voyage with a 2% chance each decade, and learns of the nearest island it had not heard of within 200 km. News of islands spreads one trade link per decade. A village of 28 households or more scouts overland with a 5% chance each decade, and learns of the cheapest free site within 171 units that it did not know. That news spreads the same way. |
| Peoples | Each founding group starts a people, and so may a refuge on marginal ground (see Raids). Every place records two shares over the peoples. Descent follows daughter villages and migrants, and identity then takes one step each decade towards the local majority. Linked places within 30 travel units exchange 10% of both each decade through marriage, places on marginal ground only with each other and other places only with each other. Peoples change no decision except through raids. |
| Raids | A crowded village that finds no site to found raids with a 10% chance each decade, doubled in drought, against the nearest place of another majority people within 30 travel units. A fifth of its households go. A raid succeeds with probability A / (A + 1.5 D), for raider and defender households A and D. Success kills 10% of the defenders, sends a quarter of the rest to the nearest place of their own people, and takes half the stores. A place left with 12 households or fewer is seized for 8 of the raiders' households, and a place under 30 households raided successfully twice within 30 years flees whole. Households leaving a seized or fleeing place found a refuge at the nearest free site, ordinary or marginal, that no living place of another people can reach within 30 travel units, or else join the nearest place of their own people, a larger one if they fled. A refuge on marginal ground joins the refuge-born people of the nearest place within 30 units that has one, or starts a new people. Every raid gives the place raided, or the place its households fled to, a grievance against the raider for 30 years. Each decade a grievance is settled with a 15% chance, the raider paying back what it took, and otherwise the place may raid back with a 20% chance if the raider lies within 30 travel units in another people and polity. Revenge that succeeds ends the grievance, and each revenge raid gives its target a grievance in turn. |
| Disease | Each scheduled epidemic starts at the living place nearest its centre, within its radius, and spreads along the links places used in the previous decade: trade, services, migration, raids and refugees. Each link carries it with a 40% chance. Seven in ten epidemics are fevers, which kill a tenth of the scheduled share, 1.3–6.1% of a place, and leave no immunity. The rest are a pox, which kills 0.6 of the scheduled share among the susceptible. Its survivors become immune, and immunity fades 15% a decade as children replace them. Any group of places joined by links and holding 50,000 households or more has the pox endemic, with at least 90% of its households immune. One great plague per history arrives at a linked port in a decade between 600 and 900, crossing links with an 80% chance and passing to neighbours within 12 km with 50%, and kills 30–60% wherever it reaches. Smaller waves may return over the next 60 years, killing 10–20%. Each decade, places within 2 km of marsh or swamp lose 1% of their households to fen fever. |
| Polities | Every place belongs to a polity ruled from a capital. The capital, and in a kingdom each provincial seat, governs a district of the polity's places in at most two levels of six, within 30 travel units, or 45 in a polity with seats. A town capital makes the polity's other towns seats, linked within 60 travel units, and the capital of a whole polity taken in war or by submission becomes a vassal seat whatever its size. Each place passes a fifth of its households and tribute upward. Each decade a ruler may die, causing a crisis in which subordinates may break away, always in a chiefdom and 30% of the time in a kingdom. Subordinates may rebel. A polity with a blocked village, or at least twice as strong as its weakest neighbour, may attack it in stages, conquering border places up to the capital, with odds by power squared. A neighbour at least three times weaker submits without battle. Battles kill people at the place attacked and the attacker's places near it. Polities are chiefdoms, city-states, kingdoms with seats, or empires of several peoples. |
| Roads | Every 50 years, each land cell on a trade route's path that carried at least 50 units of food, ore, fuel and metal a decade becomes a road, and a road that carried under 12.5 a decade over the last 100 years goes back to track. Boat legs are never roads. Roads record traffic and change no travel cost. |
| Abandonment | A place below 7 households for two decades is abandoned, and its households join nearby places. Any abandoned site can be settled again 20 years after it was abandoned. |
| Size | Hamlets have up to 12 households, villages 13–34, large villages 35–124, towns 125–499, and cities 500 or more. |

The thresholds are working assumptions, not calibrated yields. [Experiments behind these rules](research/record.md)

## Saved files

| File | Contents |
| --- | --- |
| `world.json` | Schema 5: seed, generator version, relief and climate settings, biome catalogue, coordinate frame and software versions |
| `layers.npz` | Relief, metric elevation, filled drainage surface, ocean, water and lake masks, temperature, precipitation, moisture and biome IDs |
| `rivers.json` | River reaches, junctions, discharge and lakes |
| `history.json.gz` | Every decade's census for each place (households, stores, roles, food and trade, descent and identity shares, and polity), routes and cargo, the event ledger, every founding departure, founders, deposits and hazards |
| `atlas.html` | The self-contained atlas built from the files above |

Check a saved region with `python tests/check_region.py runs/atlas/42`.
