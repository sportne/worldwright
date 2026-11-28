# Working resource catalogue

Worldwright describes the resources a place offers before placing the people who might use them. A wooded slope can provide timber, a gentle part of the same woodland can support cultivation after clearing, and either can remain unused. The resource map describes the landscape before clearance. A later land-use layer can record a field, pasture, fishery or quarry and the settlement that works it. A harbor, ford or pass describes access. Its value can change as trails and settlements develop.

## Families and first regional layers

| Family | First regional layer | What this could change for a community | Later candidates |
| --- | --- | --- | --- |
| Fresh water | Access to ordinary-flow streams and lake shores from nearby land | Where a community can obtain water, particularly near a saltwater coast | Springs, groundwater and seasonal reliability |
| Productive land | Cultivable land and open grazing ground, retained as two overlapping layers | Whether people might clear fields, raise livestock or exchange food with another community | Crop-specific suitability, soils, growing season and improved pasture |
| Wild food | Baseline fishing throughout the sea, richer coastal grounds, and habitat in lakes and streams | Which stretches of water could support fishing, including grounds shared by multiple landings | Game and forage |
| Wood and plant materials | Standing woodland as a proxy for timber potential | Where wood might be cut and what an agricultural clearing would displace | Fuelwood, reeds and fibers |
| Stone, earth and minerals | Hypothetical copper and bog-iron occurrences | A concentrated deposit can support a mining village once an earlier food exporter can provision it | Building stone, clay, salt and other ores |

## Regional mineral occurrences

The atlas places deposits before villages, using a random stream specific to minerals. Copper uses a broad seeded field as a proxy for suitable rock, with elevation above 80 m and local grade of at least 1%. Bog iron favours wet, low ground within two cells of fresh water, below 300 m at up to 4.5% grade and a moisture ratio of at least 1.2. Each eligible 32 km square has a 70% chance of one occurrence per material. These are speculative regional siting rules. Rock strata, ore bodies, grades and yields would require additional evidence.

Vintage Story's ore generator ties occurrences to suitable host material. At Saugus, ironworkers harvested bog ore from wetlands and fields that had once been bogs. These examples inform the distinction between occurrence types. The sampling rates, thresholds and progression from copper demand to iron demand are Worldwright preset choices. [Vintage Story ore deposits](https://wiki.vintagestory.at/Ore_Deposits) · [Saugus Iron Works on bog ore](https://www.nps.gov/places/blast-furnace.htm)

The catalogue can expand when a distinct distribution would change a worldbuilding decision. For example, salt can justify a route to a scarce source. Its placement would need a setting-appropriate source of salt. At regional scale, grazing ground is an area and a mineral occurrence could be a localized cluster. [Resource distribution experiments](https://www.redblobgames.com/x/1736-resource-placement/)

## Seed 9004 trial

Each cell spans 1 km. Geography alone determines the five trial layers. The following thresholds are working assumptions for a temperate region. They have not been calibrated against agricultural yields or fish surveys.

| Layer | Rule used for the comparison | Uncertainty that matters |
| --- | --- | --- |
| Freshwater access | Mark dry cells within two north/south/east/west steps of a mapped lake cell or ordinary-flow channel. Sea cells are excluded. | Proximity can overlook banks and steep ground. The earlier fishery trial separately checked the walk to an intake. Water quality, salinity at the mouth and dry-season supply remain unresolved. |
| Cultivable land | Grassland, mixed forest or warm forest, maximum dry-neighbour grade 8%, annual average at least 7 °C and moisture ratio at least 0.85. Exclude standing water and mapped channels. Cultivable woodland retains its timber flag. | Shares the earlier farm placement inputs. Woodland incurs a clearing cost when used. Soil depth, flooding and season length could change the rating. |
| Grazing potential | Naturally open grassland, steppe (including sparse steppe) or alpine heath with grade at most 18%, annual average at least 2 °C and moisture ratio at least 0.50. Exclude standing water and channels. | Tests open forage at a wider slope and climate range. Grass species, seasonal feed, wooded grazing and animal carrying capacity need other evidence. |
| Timber potential | Flag non-channel land in any of the six forest biome classes. | Indicates standing woodland. Species, trunk sizes, harvestable volume and hauling costs are unresolved. |
| Fishing habitat in the original comparison | Count two indicators within each water type. Marine cells get one each for water up to 30 m deep and proximity to a mapped river mouth (within four connected sea steps of its neighboring marine cells). Lake cells get one each for up to 5 m depth below the ordinary surface and a mapped lake of at least 8 km². A mapped ordinary-flow stream cell gets one, with a second for reach flow of at least 4 m³/s. | These are coarse, habitat-specific indicators. They do not establish catches or comparability of marine and freshwater production. Shallow shelves, nearshore vegetation, fish movement and seasonal runoff can occur below the grid scale. |

FAO's land-evaluation approach separates climate, terrain, soils and crop requirements. Worldwright can already test the terrain and climate components. NOAA describes the habitat importance of estuaries, and Minnesota DNR explains the role of light and depth in lake littoral habitat. Those sources motivate testing river mouths and shallow water. The numerical cutoffs above are Worldwright trial choices. [FAO land evaluation](https://www.fao.org/geospatial/our-focus/agro-ecological-zoning---land-evaluation/) · [NOAA estuary habitat](https://www.fisheries.noaa.gov/national/habitat-conservation/estuary-habitat) · [Minnesota DNR littoral habitat](https://www.dnr.state.mn.us/shorelandmgmt/apg/wheregrow.html)

### What the overlay showed

The two farms and all 133 distinct cells on the six saved farm trails lie on cultivable woodland. This explains the clearing tradeoff across the district. It gives little reason to prefer the exact two farm locations. All four stream villages sit next to mapped fresh water. Grazing without crop potential occurs on 20,010 km² across the region and on zero cells in the western review window.

Starting directly offshore from each reviewed landing, a three-step water-only search reaches ten cells in each case. Both marine indicators occur in nine of the coastal cells. Both lake indicators occur in four of the lake cells. The lake still has nearby shallow grounds even though the cell directly in front of its landing meets only the lake-size criterion.

The workspace run `runs/resources-9004/` contains the matched district and whole-region maps, numeric layers, site measurements, input hashes and reproduction notes. The settlement overlay uses the 24-unit clearing scenario and its six original trails.

### Placing villages from the resources

A whole-region comparison kept the two 9004 fisheries fixed and selected six new farming and six herding villages from freshwater access, terrain and reachable resources before evaluating trade. At the western farm F6 all 43 locally cultivable cells also qualify for grazing. Herding sites H5 and H6 each have 47 grazing cells and no cultivable ground within 4 km. The least-cost land routes from F6 are 50.8 and 81.0 km. This suggests a market for grain at both destinations. Supplying livestock in return could free dual-use land for crops at F6. The trial did not assign land to specific uses or model surpluses. The number of candidate exchange routes rose from one to six across the tested travel budgets. The workspace run `runs/resource-villages-9004/` holds the placement and trade rules, map, inputs and pair comparisons.

### Marine fishing baseline

Give every marine cell ordinary fishing potential. Retain one bonus for shallow water (up to 30 m) and one for proximity to a river mouth. The revised marine score is 1–3. Lake and stream cells retain their original scores. The marine baseline describes the availability of a resource across the sea. Walking access to a shore and boat access from a landing determine which cells a settlement can use.

On seed 9004 the old map highlighted 5,666 of 156,583 sea cells. The revised map shows ordinary fishing in the other 150,917. For this comparison an accessible marine cell contributes 0.5, 0.75 or 1 local fish unit for zero, one or two bonuses. This keeps the earlier value for the richest grounds. These experimental weights describe relative potential. Fish stocks, catch and prices have not been estimated.

All 14 sites, both landing walks, the previous access rules and transport costs were held fixed. At the usual 4 km shore-gathering radius, only the coastal fishery gained local fish potential, from 14 to 14.75 units, including its inland-water access. No offered good or partner changed across 91 pairs. As a separate access check, at 5 km farm F2 can reach three marine cells with one bonus each. Under the earlier supply rule these contributed zero. Under the revised rule F2 reaches 2.25 units, above the fish-import scarcity cutoff of 1. Both fisheries lose F2 as a prospective customer at that radius. Neither of those journeys qualified under the 100-unit budget in the original comparison. The workspace run `runs/marine-baseline-9004/` contains the revised layers and matched maps.
