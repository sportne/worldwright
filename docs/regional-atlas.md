# Generate a regional atlas

From the repository root, with the environment below active, run one command. It saves a resolved 512 × 512 km region and opens its read-only atlas in the default browser.

```powershell
python -m worldwright generate --seed 42
```

The default destination is `runs/atlas/42`. Use `--output <new-directory>` to choose another. Seeds range from 0 to 2147483647. Generation uses a new directory and publishes it once the data and atlas are ready. Add `--no-open` for a batch run.

Double-click a saved `atlas.html` to explore it offline. The file can travel on its own. To rebuild the atlas after changing its presentation, run the following command on the directory containing the resolved data.

```powershell
python -m worldwright render runs/atlas/42
```

## Settlement history

Each new atlas includes a thousand-year settlement history. Generation runs it from the saved terrain. Allow about five minutes for that step. In **Settlement history**, drag the year slider, step a decade at a time, or press **Play**. The atlas opens in year 1000.

Each marker is sized by households and colored by the place's main local food source in that decade. A gold ring marks a market, mine or workshop. A red edge marks a place founded by a longer expedition or on an island. A grey cross marks an abandoned site. Lines show the trade routes that carried goods during that decade. Select a place to see:

- how and when it was founded
- households and local food
- imports, exports and stores
- recent events
- its household count every 50 years

For a place founded by a longer expedition, the founding journey is highlighted.

| Process | Rule |
| --- | --- |
| Founding groups | In year 0, a food-weighted draw places five groups of 12 households at least 68 km apart. |
| Each decade | Fields, pasture and fishing produce food. Weather, floods, droughts, bumper harvests and epidemics follow a schedule fixed by the seed. Food, ore, fuel and metal move along routes of up to 90 travel units. Mines, charcoal burning, workshops and nearby services provide work. Households grow, migrate, suffer losses or abandon a place. |
| Founding choice | A crowded village with stores to spare decides each decade to stay, settle a site within 57 travel units, or fund a longer expedition of up to 171 units. The longer trip may reach another landmass. Every candidate must be unoccupied, well spaced, able to feed its settlers, and better fed than home. It must also pass a seeded founding draw. The village must be able to pay 12.8 provision equivalents, plus 4.8 for every 57 units beyond the ordinary range. Nearby and distant sites compete on one score that favors food and penalizes distance. A distant site therefore wins only when nothing nearer qualifies. |
| Size | Hamlets have up to 12 households, villages 13–34, large villages 35–124, towns 125–499, and cities 500 or more. |

The rules come from the research histories, which also list their limitations. [Founding choice on 9022](research/settlement-dynamics.md#founding-choice-on-9022) · [Living settlements](research/living-settlements.md) · [Service demand](research/service-demand.md)

On seed 9022, step to year 350 to see the first longer expeditions head into the empty eastern highlands. In year 770, select island village 208810 and follow its fishing settlement through year 1000.

### Earlier four-phase atlases (schema 4)

Atlases saved by generator version 5 show four phases instead of years. Render still reads them. The phase rules are below.

| Phase | What can change |
| --- | --- |
| 1 · Founding | Up to ten villages form on gentle, freshwater-accessible land. Their livelihoods follow the productive land and fishing grounds within 4 km. A single village can support several livelihoods. |
| 2 · Food trade | A route opens when one village has abundant local access to a good another lacks and the cheapest feasible journey falls within 100 travel units. Walking and a boat journey with a landing at each end can compete. |
| 3 · Expansion and copper working | Four further founding opportunities are available. Food-producing villages can form, a long trade trail can attract a wayside, and an existing village with different incoming and outgoing goods and distinct partners can gain a market. Copper enters demand. |
| 4 · Regional exchange and ironworking | One further food village or wayside can form. Earlier roles and copper remain available, and bog iron enters demand. Each phase draws on the routes already open at its start for market, wayside and mine decisions. |

Once a mineral is valued, a mine can open if its site has fresh water, gentle ground and a reachable partner that has already exported a food the site lacks. The preset chooses the cheapest qualifying exchange and allows at most one new mine per valued mineral per phase. [Resource assumptions](resource-catalogue.md#regional-mineral-occurrences)

### Trails, roads and village size

Each phase starts with the infrastructure inherited from the previous one. A new trade journey can use existing trails at 80% of the original walking cost. A trail from an earlier phase qualifies as a road once three distinct trade routes use the same stretch. The road then costs 60% of the original walking effort in the next phase. Journeys retain their recorded course as the cost of traveling it changes. Only the dry walking segments are eligible for upgrades. Boat passages, landings and channel crossings keep their own travel rules. Route count is a proxy for traffic, so a single busy commercial link counts once regardless of its cargo. [Prior work on shared roads and settlement growth](research/survey.md#settlement-connections-and-lore)

Village size is an illustrative household count at the end of each phase. Food comes from cultivable land, grazing and accessible fishing grounds. Farming and herding divide land suited to both. Each supplier has a finite amount to export, shared across its customers. Imports can support additional households, and trading or serving a passing route can provide work. Growth takes time and is limited by both livelihoods and available food. The atlas groups places into hamlets (up to 12 households), villages (13–34), and large villages (35 or more). The phases have no fixed duration in years.

On seed 9021, follow village 9 from 16 to 44 households as the larger trade network develops. A second pair of villages, 2 and 7, trades separately. On 9022, village 5 grows from 22 to 52 households within the only connected group, while villages 6 and 7 each finish at 17. Select a route and step through the phases to compare its opening and current travel costs.

## One-time setup

Use Python 3.12, Node, Git, pnpm 9.15.9 and esbuild 0.25.12. The review environment used Node 24.22.3 on Windows x64. With Node's npm installed, `npm install --global pnpm@9.15.9 esbuild@0.25.12` provides both build tools. In PowerShell, substitute `.\.venv\Scripts\python` for `python` after creating the environment if you prefer to skip activation.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python tools/setup_terrain.py
```

Setup acquires the pinned Mapgen4 checkout and its locked dependencies, bundles the headless adapter, and checks the common mesh fingerprint. The local bundle and mesh live in `runs/atlas-tools`. Ordinary generation uses Python, Node and these two local files. Atlas rendering only needs the Python environment. The browser reads everything from the atlas itself.

If the regional research tools are already installed, use their pinned checkout and esbuild binary to perform the same setup offline in a fresh tool directory.

```powershell
python tools/setup_terrain.py --checkout runs/regional-01/tools/mapgen4 --esbuild runs/regional-01/tools/esbuild/package/esbuild.exe
```

Mapgen4 is pinned to `c1d8cb018a11a8b9e17d59233c36c176429d37eb`. The upstream Apache-2.0 generator and its bundled MIT/ISC dependencies retain their own terms. The build products stay local. Include the applicable licenses, notices and change notices if distributing a compiled bundle. [Dependency and reuse inventory](research/reuse.md)

## Annual climate and biome maps

Select **Detailed biomes**, **Biome families**, **Annual mean temperature** or **Moisture ratio** under **Base map**. Click a cell to read elevation, annual temperature, precipitation, moisture and habitat. The saved climate catalogue defines each detailed ID and its family. Steppe and grassland form open country, six forest types form forest, and the two alpine types form alpine. A consumer can supply a different grouping. Sea and resolved lakes have a separate water code.

The regional temperate preset uses the reviewed 5× north–south temperature gradient (0.73 °C per degree before exaggeration, 111.2 km per degree), a 6 °C/km elevation lapse, and fixed cutoffs. Forest starts at a precipitation-to-demand ratio of 1.35 and becomes humid at 2.0. Warm forest starts at 18 °C annual mean. The seed sets the central sea-level temperature and wind direction in a separate random stream. Seeded Mapgen4 rainfall supplies both the moisture ratio and ordinary runoff, so new worlds can have different rivers and lake levels from the earlier fixed-wind atlas on the same relief. Classification and grouping run after water routing. This preset represents annual regional conditions.

Mapgen4's wind sweep supplies terrain-sensitive rainfall. Red Blob's two-field example informed the classifier. The climate settings and grouping are Worldwright's. Other climates and seasonal effects remain open. [Pinned rainfall implementation](https://github.com/redblobgames/mapgen4/blob/c1d8cb018a11a8b9e17d59233c36c176429d37eb/map.ts) · [Two-field biome example](https://www.redblobgames.com/maps/terrain-from-noise/#biomes)

The three review worlds used the same fixed cutoffs and 100% moisture supply. Boundary retention counts horizontal and vertical cell edges where two distinct dry-land biomes meet and then asks how many also separate broad families.

| Seed | Detailed classes present | Open country | Forest | Alpine | Boundaries retained |
| --- | ---: | ---: | ---: | ---: | ---: |
| 9001 | 11 | 24.1% | 73.7% | 2.2% | 24.5% |
| 9003 | 10 | 17.4% | 79.4% | 3.2% | 23.1% |
| 9004 | 11 | 27.8% | 63.0% | 9.2% | 39.8% |

Existing installations can refresh the wind-aware adapter with `python tools/setup_terrain.py --refresh`, optionally adding the local checkout and esbuild arguments shown above. Existing saved worlds reopen with their original layers.

## Ordinary rivers and natural lakes

Select a river to trace its ordinary flow downstream. The trace stops drawing at a lake's inlet shore and resumes at the outlet shore when the lake spills. A closed lake ends the trace. River line width indicates discharge. All lake areas and shorelines in this atlas are resolved on 1 km cells.

Click teal water or select a lake under **Natural lakes**. Its panel gives surface elevation, area and ordinary outflow, with links to mapped inlets and its outgoing reach. Open a specific lake by appending `#lake=CELL_ID` to the atlas URL. The light blue water connected to the frame is sea. **Inspect deepest fill** shows the difference between the terrain and a hypothetical surface filled to drain to the exterior. Actual lake depth is shown separately when sampling a wet cell.

### Earlier fixed-wind review regions (schema 2)

| Seed | Select lake | What to follow |
|---|---:|---|
| 41 | 164520 | The reviewed depression holds 4 km² at 595.82 m. Reach R163497 ends there. At the original sample the lake is 17.90 m deep. |
| 9001 | 176827 | Two mapped inlets enter a 201 km² lake. Its outlet carries 0.27 m³/s under ordinary supply. |
| 9002 | 228788 | A 165 km² lake releases 10.13 m³/s. Follow its outlet west toward the sea. |

The lake in seed 41 is particularly sensitive to resolution. The previous source-mesh check (workspace `docs/research/local-terrain/seed-41/depression/README.md`) found a continuous lower channel through this valley between atlas samples. The 4 km² result describes the sampled atlas terrain. It should not be used as a confirmed shoreline for a walkable tile. No artificial sill was applied on any seed.

### What drew the creator to explore

The islands drew the creator's eye first on all three maps. There were few enough that each seemed worth a journey to discover what might be there. The creator felt that more islands would probably weaken that effect. Across these three atlases, no area stood out as repetitive or unconvincing.

| Seed | Journey the map suggested |
| --- | --- |
| 9002 | Find a way into the central river valley among the mountains. The apparent difficulty of reaching it was part of the appeal. |
| 9001 | Explore the hills in the south-central region and visit the large lake in the south. Both places caught the eye. |
| 41 | Search the central-eastern mountains for a south-to-north pass. Separately, investigate an apparent depression in the northwest because it looks unusual for this region. |

The pass and northwestern depression are the creator's readings of the map. Their existence and accessibility at walking scale remain open. For a climate and biome comparison, the southern hills and lake on 9001 offer two places of interest on the same map. The existing relief can serve as the control.

### Method and saved data

The 512 × 512 atlas reuses the pinned folded relief. The waterline remains the 60th percentile and the 98th percentile of land remains 1,500 m above it. Frame-connected cells at or below zero are ocean. Inland depressions remain available to hold freshwater. Mapgen4 rainfall at the nearest solid mesh site supplies each inland cell using the [ordinary runoff preset](water-generation-v1.md). Cells route runoff downhill into pits or to the exterior. Closed flats drain to one deterministic pit.

Using the [published Fill–Spill–Merge approach](https://esurf.copernicus.org/articles/9/105/2021/), the atlas finds the lowest pass between adjacent catchments, fills a basin to that pass, routes surplus into its neighbor, and merges the pools when both sides fill. The Python implementation uses the existing NumPy and SciPy dependencies. Lake storage consumes a fraction of the supply according to the preset's one-year retention time. Downstream river flow includes only the surplus. The generator checks that ordinary runoff equals lake retention loss plus ocean and frame discharge. The map displays wet reaches with at least 128 km² contributing area, flowing lake outlets and their continuations. Smaller inflows still enter the budget.

| File | Contents |
|---|---|
| `world.json` | Schema version 5, climate preset, biome and family catalogues, seed, coordinate frame, water preset, terrain settings and versions. |
| `layers.npz` | Annual temperature (°C), precipitation (mm/year), moisture ratio and detailed biome ID (255 for water), original and metric relief, ocean and combined water masks, and the lake ID at each wet inland cell. The filled elevation, receiver, contributing-area and basin rasters give the potential route to the exterior. |
| `rivers.json` | Ordinary-flow reaches, nodes, discharge and lake records. Inlet and outlet reaches meet the same lake node at their respective shores. |
| `history.json.gz` | The compressed thousand-year history. It holds every decade's census for each place, the routes used and their cargo, the event ledger, and each founding decision with the alternatives considered. It also holds the shared founders, mineral deposits and hazard schedule. Schema 4 regions save the four-phase `settlements.json` instead. |
| `atlas.html` | Self-contained atlas derived from the four files above. Render reads schemas 1–5 and displays the layers saved by each generator version. To generate the thousand-year history for an older seed, use a new output directory. |

Generate the three climate review seeds into new directories:

```powershell
foreach ($seed in 9001,9003,9004) {
    python -m worldwright generate --seed $seed --output "runs/atlas-climate/$seed" --no-open
}
python tests/check_region.py runs/atlas-climate/9001 runs/atlas-climate/9003 runs/atlas-climate/9004
```

Seven unit tests cover the original atlas and the new lake rules, including the independent RichDEM two-bowl example, a dry catchment, a flat valley, and a spilling lake feeding a closed one. All three saved graphs passed shoreline, reach continuity and terminal checks. Seed 41 reproduced its manifest, numeric layers, graph and atlas in a fresh process. The inlet and outlet controls were exercised in Edge offline on all three maps.

## Original area-only atlas review (schema 1)

Seed 41 reproduces the earlier relief cell for cell. Seeds 9001 and 9002 were chosen before generation. All three review regions are kept locally under `runs/atlas/<seed>`. To recreate them on a fresh checkout, run the generation command once per seed.

| Seed | Reaches | Junctions | Deepest fill | Location, km east and south | Native relief SHA-256 prefix |
| ---: | ---: | ---: | ---: | --- | --- |
| 41 | 299 | 103 | 278.1 m | 168.5, 322.5 | `244448820093f237` |
| 9001 | 273 | 99 | 283.2 m | 344.5, 245.5 | `a2849c40d3a70ba4` |
| 9002 | 316 | 117 | 279.8 m | 276.5, 219.5 | `07336851813e84d4` |

In seed 41, start with reach R167202, where two tributaries meet south of the high country. Try following one branch toward its source. Which region contains a place you would set out to survey? Which stretch seems geographically unconvincing? Keep both examples for the next decision.

### Original atlas verification

```powershell
python -m unittest discover -s tests -v
python tests/check_region.py runs/atlas/41 runs/atlas/9001 runs/atlas/9002
```

The bowl fixture drains through its single low spill. The junction fixture exercises water and frame terminals. For all three regions, every qualifying land-to-land channel edge appears once, and every reach leads to its recorded basin outlet. Seed 41 reproduced all seven numeric layers and the reach table in fresh processes, including with a rebuilt bundle and Node network connections disabled. Its native raster also matched the original regional experiment. Re-rendering a copy containing only the three data files, with Node absent from PATH, produced identical atlas HTML in this environment.

Edge loaded the saved atlas with network access disabled. Browser checks exercised tributary selection, divides, deepest fill, zoom, region fit and narrow-screen layout. The initial deliverable covers regional relief and drainage. Local channel geometry, lake surfaces, travel times and creative preference across these new seeds remain open.

Ground-level comparison of seed 41's deepest fill and western outlet (workspace `docs/research/local-terrain/seed-41/depression/README.md`)

Native-mesh outlet check for seed 41 (workspace `docs/research/local-terrain/seed-41/depression/README.md`) traces the western channel and explains the large fill in the 1 km atlas.
