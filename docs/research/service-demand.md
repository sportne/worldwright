# What supports a town's service workers?

The earlier [millennium experiment](living-settlements.md) assigned each household 0.71 potential local service jobs before counting work associated with freight. Reducing that coefficient to 0.60 on seed 9021 brought the largest settlement down from 712 to 498 households. That observation motivates two questions. Can demand from nearby villages sustain specialists? Does moving orders among villages change which places stay large, even if the region has the same resources?

## Comparison design

Use the combined mining and expanding-farmland history on 9021 and 9022 as the old case. Compare it with a new service rule on the same geography, starting population, mineral deposits, and weather and hazard schedule. Settlement founding and abandonment, crop clearance, migration and freight continue to operate in each history. Matching the random opportunities lets those outcomes diverge in response to an economic change.

SIMPOP connects agricultural producers, service centers, and demand within reach of an urban center. Its comparison of different system evolutions motivates tracing which clients actually sustain each place. The historical Gazetteer of Markets and Fairs records where and when markets were documented and, where possible, whether they survived. Its authors discuss the uncertainty of inferring commercial activity from legal market status. Worldwright can record a stronger distinction in its own simulated world by keeping the population count, food deliveries and service customers separately. These sources motivate the structure. The budget shares and travel limits in this experiment are trial assumptions. [Sanders et al., SIMPOP](https://doi.org/10.3406/bagf.1997.1998) · [Letters, Gazetteer introduction and methodology](https://archives.history.ac.uk/gazetteer/fullintro.html)

For both service rules the review measures size from the households living at each site at each recorded date. A village has fewer than 125, a town has 125 to fewer than 500, and a city has at least 500. A former city can remain a town. The separate food-market flag requires two qualifying suppliers across three successive decade-end observations. A place can also supply services without qualifying as a food market. For persistence, the settlement directory reports the first and last observations of the longest uninterrupted spell at or above each size threshold. Events within a decade are unresolved.

## What changed in a millennium

| Seed and service rule | Towns at year 1000 (125–499) | Cities at year 1000 (500+) | Distinct sites ever city-sized | Sites at 125+ at every census from 900 to 1000 |
| --- | ---: | ---: | ---: | ---: |
| 9021 old | 167 | 4 | 7 | 156 |
| 9021 nearby demand | 169 | 3 | 8 | 163 |
| 9022 old | 151 | 4 | 10 | 150 |
| 9022 nearby demand | 148 | 4 | 5 | 146 |

Each household with adequate provisions can support up to 0.54 units of routine work locally and orders for another 0.17 units of specialist work. The provision allowance includes a fraction of existing food stocks. Sites with at least 18 households can offer specialist services, and buyers consider providers within 45 travel units. Larger providers have a lower setup cost. Fulfillment draws on the remaining labor after primary work, industry, hauling, clearance, local routine services and freight-related services. An order can signal hiring capacity even when some work remains unfilled. The ledger tracks orders and deliveries separately. This represents purchasing power with food coverage and commissioning capacity. It leaves individual service trades, prices and monetary payments unresolved.

**A center that sold services.** In 9021, cell 150674 reached 904 households in year 590. Clients from 14 other villages ordered 65 household work equivalents from the center, and its residents delivered 40. The workshop employed another 102 equivalents in metalworking, and the food account recorded 468 produced locally and 337 brought in. This place participated in a service economy while relying on workshops, its surrounding fields, external provisions, and stocks.

**A city that outlasted its external customers.** Cell 208725 in 9021 was at city size at every sampled date from year 540 through year 1000, compared with 600–1000 under the old rule. At the last census, 62 field cells provided most of the settlement's 816 local food equivalents. It had 611 households, no incoming food and zero recorded external service jobs. On 9022, cell 105591 stayed at city size from 610 through 1000. At the last census it produced 760 food equivalents, received no food shipments, and housed 567 households.

**How much work really came from neighbors?** Across all decadal work assignments, external orders accounted for 0.58% of staffed service work on 9021 and 0.63% on 9022. At year 1000, none of the seven city-sized sites on the two maps did external service work. Six also had no incoming food. The substantial resident-service allowance makes urban-sized farming communities possible even where neighbors buy nothing from them. The outcome supports a limited role for service trade under these rules and leaves the historical scale of those communities open.

On 9022, four cities at the last census in each history disguises a change in location. Cells 105591 and 189068 retain city size in both histories. Cells 186500 and 196735 replace 185452 and 181902 in the nearby-demand version. At 196735, the old history ends at 201 households and the new at 614. The site crossed 500 in year 890 with 136 food equivalents brought in, 51 industrial work equivalents and zero incoming customer orders for services. The comparison records the shift in food, labor and trade across the two histories; attributing all of that growth to service sales at the site would be incorrect.

## What changes when orders can travel?

The new rule also caps demand at what households can provision and staff. To isolate the effect of allowing an order to travel, run the same new budgets and provider limits again with every village purchasing locally. On 9021, allowing external orders lifted the regional peak settlement from 696 to 904 households, with three cities present at year 1000 in either case. On 9022, the peak grew from 683 to 727 and the ending city count rose from two to four. These are whole-history effects. Earlier purchases can change where workers move, which providers trade, and which lands are farmed long after the last order.

Cell 150674 worked 37 field cells and produced 468 food equivalents locally in both treatments at year 590. In the local-only control it housed 608 households and received 164 food equivalents from eight qualifying suppliers. With outside orders it housed 904 and received 337 from 15 qualifying suppliers. Forty staffed service jobs for outsiders explain one contribution directly. The much larger difference in households also depended on residents finding work and the food network supplying them.

## Inspect and reproduce

The offline directory in `runs/service-history/directory.html` matches all sites by geographic cell, plots both populations, and shows work and provisions at each decade. Each seed directory holds three illustrations: `settlement-comparison.png` (year 1000), `settlements-600.png`, and `place-histories.png`. The experiment reads the original combined histories in `runs/living-history` and writes new records to `runs/service-history`. To generate the two new cases per seed, run `.venv/Scripts/python.exe -m experiments.service_history` from the workspace root. Build the directory with `.venv/Scripts/python.exe -m experiments.service_history_directory`. The local experiment uses the Python environment and input layers identified in the [previous millennium experiment](living-settlements.md#reproduction).

Archived old histories retain the exact paths chosen during their original generation. A shared corridor can have an equally cheap alternative geometry when a later history queries its endpoints in a different order. The comparison measures households, costs, goods and customers. The [settlement dynamics audit](settlement-dynamics.md) examines island access, disease and the frequency of population declines on these seeds.
