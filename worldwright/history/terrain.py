"""Settlement sites, resources, travel searches and shocks on a regional landscape."""

import threading
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi

from ..geology import copper_occurrences, quarry_sources
from ..resources import (
    CARD,
    PASTURE_FOOD,
    RANGE_FOOD,
    SWIDDEN_YIELD,
    food_resources,
    mineral_deposits,
    settlement_fields,
)
from ..travel import route_id, travel_graph
from . import searches
from .rules import (
    BRINE_BLOCK,
    BRINE_CHANCE,
    BRINE_GRADE,
    BRINE_HEIGHT,
    BRINE_SEA,
    FOOD_PER_FIELD,
    FOUNDER_DISTANCE,
    GEOGRAPHY_LAYERS,
    LIVELIHOODS,
    MARGINAL_FOOD,
    MARGINAL_GRADE,
    PAN_GRADE,
    PAN_HEIGHT,
    RADIUS,
    RANGE_KM,
    RNG_CHANNELS,
    ROUTE_LIMIT,
    SALT_LAKE_KM2,
    SALT_LAKE_MOISTURE,
    SALT_REACH,
    SHORE_FOOD,
    SOLAR_C,
    SOLAR_MOISTURE,
    START_FIELDS,
    TILE,
    WILD_FOOD,
    WILD_MIN_C,
    YEARS,
)


def rng(seed, kind, *keys):
    return np.random.default_rng(np.random.SeedSequence([seed, RNG_CHANNELS[kind], *keys]))


@dataclass(frozen=True)
class Candidate:
    """A potential settlement site.

    kind is "open" for a site with open farmland and a lake or river within 2 km,
    "pioneer" for one whose first fields must be cleared from woodland, and "well" for
    one more than 2 km from a lake or river. start_fields are the crop fields settlers
    may take on arrival, best first: open ones only at an open site that has START_FIELDS of
    them, and otherwise wooded ones too, cleared on arrival. food_potential is the food of all
    its cropland, pasture, range and fish, which weighs it in the founders' draw. A marginal
    site is on ground that ordinary settlers pass over, and only refugees settle it.
    """

    cell: int
    fields: tuple
    start_fields: tuple
    pasture: dict
    fish: dict
    woodland: tuple
    food_potential: float
    kind: str = "open"
    marginal: bool = False


class Terrain:
    """Shared geography, founders and hazard schedule for every history of one region."""

    def __init__(
        self, seed, layers, hydro, stage_seeds=None, livelihoods=LIVELIHOODS, geology_trial=None
    ):
        self.seed = seed
        self.stage_seeds = dict(stage_seeds or {})
        self.livelihoods = frozenset(livelihoods)
        self.geology_trial = geology_trial
        if geology_trial == "quarry":
            self.livelihoods |= {"quarry"}
        self.ocean = np.asarray(layers["ocean"], dtype=bool)
        fields = settlement_fields({name: layers[name] for name in GEOGRAPHY_LAYERS}, hydro)
        resources = food_resources(fields, hydro)
        self.graph, self.crossings = travel_graph(fields, hydro)
        self.height, self.width = fields["z"].shape
        self.size = self.width * self.height
        self.field_yield = (
            FOOD_PER_FIELD
            * np.clip(
                0.78
                + 0.27 * (resources["fresh"] <= 1)
                + 0.10 * (fields["temperature_c"] - 9) / 6
                - 2.2 * fields["grade"],
                0.67,
                1.24,
            ).ravel()
            * np.where(resources["swidden"], SWIDDEN_YIELD, 1.0).ravel()
        )
        self.timber = resources["timber"].ravel()
        self.biome = np.asarray(layers["biome_id"]).ravel()
        wet_level = np.where(
            fields["ocean"], 0.0, np.where(fields["water"] | (fields["q"] > 0), fields["z"], np.inf)
        )
        floodplain = ndi.minimum_filter(wet_level, size=7)
        self.flood_exposure = np.exp(-np.maximum(0.0, fields["z"] - floodplain) / 12)
        self.flood_exposure[~np.isfinite(floodplain)] = 0.0
        self.flood_exposure = self.flood_exposure.ravel()
        self.candidates = self.find_candidates(fields, resources)
        self.cells = np.array(sorted(self.candidates))
        self.marginal = np.zeros(self.size, dtype=bool)
        self.marginal[[c for c, site in self.candidates.items() if site.marginal]] = True
        self.deposits = {}
        mineral_seed = self.stage_seeds.get("minerals", seed)
        occurrences = mineral_deposits(mineral_seed, fields, resources)
        if geology_trial:
            dry = ~fields["water"] & (fields["q"] == 0)
            occurrences = copper_occurrences(
                mineral_seed, layers["bedrock_id"], layers["exposure_id"], dry, occurrences
            )
        for occurrence in occurrences:
            cell = occurrence["cell"]
            if occurrence["hidden"] and cell in self.deposits:
                continue
            native = self.rng("stock", cell)
            self.deposits[cell] = {
                **occurrence,
                "stock": float(native.integers(180, 720)),
                "output_per_worker": float(native.uniform(0.68, 1.20)),
            }
        self.deposit_cells = np.array(sorted(self.deposits), dtype=int)
        self.wild = self.wild_ground(fields, resources) if "wild" in self.livelihoods else {}
        self.salt_sources, self.salt_near = [], {}
        if "salt" in self.livelihoods:
            self.find_salt(fields, hydro)
        if geology_trial == "quarry":
            self.quarry_sources = quarry_sources(
                mineral_seed, layers["bedrock_id"], layers["exposure_id"]
            )
            self.quarry_near = self.nearby_sites(self.quarry_sources, ~fields["water"], 7)
        self.travel = {}
        self.routes = {}
        self.ore_access = {}
        # One bounded search per place serves trade (ROUTE_LIMIT) and any longer reach.
        self.search_limit = ROUTE_LIMIT
        self.far = {}
        self.pending = {}
        self.shocks = self.make_shocks(fields)
        self.shocks_by_year = {
            year: [
                (e, self.weight(self.cells, e)) for e in self.shocks if e["year"] <= year < e["end"]
            ]
            for year in YEARS
        }
        # A weighted geographic draw chooses small founder groups before branches start.
        # Founding groups begin at open sites with a lake or river nearby, drawn by their whole
        # food potential: fish and pasture are fixed, but cropland grows as it is cleared.
        open_sites = np.array(
            [
                c
                for c in self.cells
                if self.candidates[int(c)].kind == "open" and not self.candidates[int(c)].marginal
            ]
        )
        lottery = self.rng("founders", 1).exponential(
            1.0 / np.sqrt([self.candidates[int(cell)].food_potential for cell in open_sites])
        )
        self.founders = []
        for cell in open_sites[np.argsort(lottery)]:
            if all(self.dist(cell, other) >= FOUNDER_DISTANCE for other in self.founders):
                self.founders.append(int(cell))
                if len(self.founders) == 5:
                    break

    def rng(self, kind, *keys):
        """A random stream for one kind of draw, from its stage seed or the world seed."""
        return rng(self.stage_seeds.get(kind, self.seed), kind, *keys)

    def dist(self, a, b):
        ay, ax = divmod(a, self.width)
        by, bx = divmod(b, self.width)
        return float(np.hypot(ay - by, ax - bx))

    def find_candidates(self, fields, resources):
        dry = ~(fields["water"] | (fields["q"] > 0))
        # Pooling scores nominate one potential settlement per tile. These are
        # uninhabited opportunities, rather than inherited towns or assigned roles.
        # A site needs a walking or landing edge, so a bare islet cell never qualifies.
        edges = (np.diff(self.graph.indptr) > 0) | (
            np.bincount(self.graph.indices, minlength=self.graph.shape[0]) > 0
        )
        edges = edges[: self.size].reshape(dry.shape)
        interior = np.zeros_like(dry)
        interior[RADIUS:-RADIUS, RADIUS:-RADIUS] = True
        # No village is founded on marsh or swamp.
        wetland = np.isin(fields["biome_id"], [11, 12])
        flat = dry & ~wetland & (fields["grade"] <= 0.07) & edges & interior
        fresh = resources["fresh"] <= 2
        # A tile without an open site may hold a pioneer site that clears woodland, and
        # a tile without either may hold a well site away from lakes and rivers.
        kinds = (("open", flat & fresh), ("pioneer", flat & fresh), ("well", flat & ~fresh))
        offsets = np.arange(-RADIUS, RADIUS + 1)
        disk = offsets[:, None] ** 2 + offsets[None, :] ** 2 <= RADIUS**2
        settlement_kernel = disk.astype(float) / (1 + np.hypot(offsets[:, None], offsets) / 2)
        fit = (
            ndi.convolve(
                1.35 * (resources["crop"] & ~resources["timber"])
                + 0.37 * resources["crop"]
                + 0.14 * resources["graze_value"] / PASTURE_FOOD
                + 0.48 * resources["fish"],
                settlement_kernel,
            )
            - 6 * fields["grade"]
            + self.rng("sites", 2).uniform(0, 0.5, dry.shape)
        )
        cell_ids = np.arange(self.size).reshape(dry.shape)
        far = np.arange(-RANGE_KM, RANGE_KM + 1)
        range_disk = far[:, None] ** 2 + far[None, :] ** 2 <= RANGE_KM**2
        rangeland = resources["range"]
        base = np.zeros_like(disk)
        base[RADIUS, RADIUS] = True

        def nominate(block, kinds, least_food, marginal):
            for kind, eligible in kinds:
                score = np.where(eligible[block], fit[block], -np.inf)
                if not np.isfinite(score).any():
                    continue
                # A highly scored coast cell can face the wrong side of a ridge or river.
                for pos in np.argsort(-score, axis=None)[:5]:
                    if not np.isfinite(score.flat[pos]):
                        break
                    dy, dx = np.unravel_index(pos, score.shape)
                    y, x = int(block[0].start + dy), int(block[1].start + dx)
                    cell = y * self.width + x
                    window = np.s_[y - RADIUS : y + RADIUS + 1, x - RADIUS : x + RADIUS + 1]
                    connected = ndi.binary_propagation(
                        base, structure=CARD, mask=dry[window] & disk
                    )
                    near_water = ndi.binary_dilation(connected, CARD) & disk
                    ids = cell_ids[window]
                    crop = ids[connected & resources["crop"][window]]
                    # Open fields first, then nearer and better ones.
                    reach = np.hypot(crop // self.width - y, crop % self.width - x)
                    crop = tuple(
                        crop[
                            np.lexsort(
                                (crop, reach - 0.24 * self.field_yield[crop], self.timber[crop])
                            )
                        ].tolist()
                    )
                    # Settlers clear wooded first fields on arrival: at an open site only
                    # to make up START_FIELDS, and open fields alone count as its food.
                    counted = (
                        tuple(c for c in crop if not self.timber[c]) if kind == "open" else crop
                    )
                    start = counted if len(counted) >= START_FIELDS else crop
                    pasture_cells = connected & resources["graze"][window]
                    fish_cells = near_water & (resources["fish"][window] > 0)
                    pasture = {
                        int(c): float(v)
                        for c, v in zip(
                            ids[pasture_cells],
                            resources["graze_value"][window][pasture_cells],
                            strict=True,
                        )
                    }
                    pasture.update(self.range_cells(y, x, dry, rangeland, range_disk))
                    fish = {
                        int(c): float(1.15 * f)
                        for c, f in zip(
                            ids[fish_cells], resources["fish"][window][fish_cells], strict=True
                        )
                    }
                    wood = tuple(map(int, cell_ids[block][resources["timber"][block]]))
                    starter = sum(self.field_yield[list(counted[:START_FIELDS])])
                    starter += sum(pasture.values()) + sum(fish.values())
                    if starter >= least_food:
                        potential = (
                            float(sum(self.field_yield[list(crop)]))
                            + sum(pasture.values())
                            + sum(fish.values())
                        )
                        return Candidate(
                            cell, crop, start, pasture, fish, wood, potential, kind, marginal
                        )
            return None

        blocks = [
            np.s_[y0 : y0 + TILE, x0 : x0 + TILE]
            for y0 in range(0, self.height, TILE)
            for x0 in range(0, self.width, TILE)
        ]
        sites, empty = {}, []
        for block in blocks:
            site = nominate(block, kinds, 15, False)
            if site is None:
                empty.append(block)
            else:
                sites[site.cell] = site
        # Refugees settle steeper ground, marsh and swamp, with less starter food.
        hard = dry & (fields["grade"] <= MARGINAL_GRADE) & edges & interior
        kinds = (("open", hard & fresh), ("pioneer", hard & fresh), ("well", hard & ~fresh))
        for block in empty:
            site = nominate(block, kinds, MARGINAL_FOOD, True)
            if site is not None:
                sites[site.cell] = site
        return sites

    def range_cells(self, y, x, dry, rangeland, disk):
        """Herding and hunting range within RANGE_KM over connected dry land."""
        ya, yb = max(0, y - RANGE_KM), min(self.height, y + RANGE_KM + 1)
        xa, xb = max(0, x - RANGE_KM), min(self.width, x + RANGE_KM + 1)
        if not rangeland[ya:yb, xa:xb].any():
            return {}
        clip = disk[ya - y + RANGE_KM : yb - y + RANGE_KM, xa - x + RANGE_KM : xb - x + RANGE_KM]
        start = np.zeros_like(clip)
        start[y - ya, x - xa] = True
        reach = ndi.binary_propagation(start, structure=CARD, mask=dry[ya:yb, xa:xb] & clip)
        cells = np.flatnonzero(reach & rangeland[ya:yb, xa:xb])
        rows, cols = np.divmod(cells, xb - xa)
        return {
            int((ya + r) * self.width + xa + c): RANGE_FOOD for r, c in zip(rows, cols, strict=True)
        }

    def wild_ground(self, fields, resources):
        """Each candidate site's woodland game and shore, as commons keys and food a decade.

        A woodland cell's key is the cell and a shore cell's is the cell plus the region's size,
        so a cell can be both and each is shared among the places that reach it as such.
        """
        dry = ~(fields["water"] | (fields["q"] > 0))
        woods = resources["timber"] & (fields["temperature_c"] >= WILD_MIN_C)
        shore = dry & ndi.binary_dilation(fields["ocean"], CARD)
        far = np.arange(-RANGE_KM, RANGE_KM + 1)
        disk = far[:, None] ** 2 + far[None, :] ** 2 <= RANGE_KM**2
        near = np.arange(-RADIUS, RADIUS + 1)
        near_disk = near[:, None] ** 2 + near[None, :] ** 2 <= RADIUS**2
        wild = {}
        for cell in self.cells.tolist():
            y, x = divmod(cell, self.width)
            game = self.reach(y, x, dry, woods, disk, RANGE_KM)
            strand = self.reach(y, x, dry, shore, near_disk, RADIUS)
            keys = np.concatenate([game, strand + self.size])
            food = np.concatenate([np.full(len(game), WILD_FOOD), np.full(len(strand), SHORE_FOOD)])
            wild[cell] = (keys, food)
        return wild

    def reach(self, y, x, dry, mask, disk, radius):
        """Cells of mask within radius of (y, x) over connected dry land, ascending."""
        ya, yb = max(0, y - radius), min(self.height, y + radius + 1)
        xa, xb = max(0, x - radius), min(self.width, x + radius + 1)
        if not mask[ya:yb, xa:xb].any():
            return np.zeros(0, dtype=np.int64)
        clip = disk[ya - y + radius : yb - y + radius, xa - x + radius : xb - x + radius]
        start = np.zeros_like(clip)
        start[y - ya, x - xa] = True
        reached = ndi.binary_propagation(start, structure=CARD, mask=dry[ya:yb, xa:xb] & clip)
        rows, cols = np.divmod(np.flatnonzero(reached & mask[ya:yb, xa:xb]), xb - xa)
        return ((ya + rows) * self.width + xa + cols).astype(np.int64)

    def find_salt(self, fields, hydro):
        """Sea pans, salt lakes and brine springs, and the candidate sites that can work each."""
        z, grade, ocean = fields["z"], fields["grade"], fields["ocean"]
        t, m = fields["temperature_c"], fields["moisture_ratio"]
        dry = ~(fields["water"] | (fields["q"] > 0))
        sources = {}
        # Sea pans: the flattest low cell beside the sea in each tile.
        flat_coast = (
            dry & ndi.binary_dilation(ocean, CARD) & (grade <= PAN_GRADE) & (z <= PAN_HEIGHT)
        )
        for y0 in range(0, self.height, TILE):
            for x0 in range(0, self.width, TILE):
                block = np.s_[y0 : y0 + TILE, x0 : x0 + TILE]
                cells = np.argwhere(flat_coast[block])
                if not len(cells):
                    continue
                dy, dx = min(cells.tolist(), key=lambda c: (grade[y0 + c[0], x0 + c[1]], c))
                y, x = y0 + dy, x0 + dx
                solar = t[y, x] >= SOLAR_C and m[y, x] <= SOLAR_MOISTURE
                sources[y * self.width + x] = "solar pan" if solar else "boiled pan"
        for lake in hydro["lakes"]:
            cell = lake["cell"]
            if (
                lake["outflow_m3s"] == 0
                and lake["area_km2"] >= SALT_LAKE_KM2
                and m.flat[cell] < SALT_LAKE_MOISTURE
            ):
                sources[cell] = "salt lake"
        # Brine springs, drawn on their own stream so no other draw moves.
        inland = ndi.distance_transform_edt(~ocean) > BRINE_SEA
        low, high = BRINE_HEIGHT
        eligible = dry & inland & (z >= low) & (z <= high) & (grade <= BRINE_GRADE)
        eligible[:4] = eligible[-4:] = False
        eligible[:, :4] = eligible[:, -4:] = False
        draw = self.rng("salt", 1)
        for y0 in range(0, self.height, BRINE_BLOCK):
            for x0 in range(0, self.width, BRINE_BLOCK):
                cells = np.argwhere(eligible[y0 : y0 + BRINE_BLOCK, x0 : x0 + BRINE_BLOCK])
                if len(cells) and draw.random() < BRINE_CHANCE:
                    dy, dx = cells[draw.integers(len(cells))]
                    y, x = y0 + dy, x0 + dx
                    solar = t[y, x] >= SOLAR_C and m[y, x] <= SOLAR_MOISTURE
                    kind = "solar brine spring" if solar else "brine spring"
                    sources.setdefault(int(y * self.width + x), kind)
        self.salt_sources = [{"cell": c, "kind": k} for c, k in sorted(sources.items())]
        self.salt_near = self.nearby_sites(self.salt_sources, ~ocean, SALT_REACH)

    def nearby_sites(self, sources, land_mask, radius):
        """Candidate places within radius on the same landmass, nearest first."""
        land, _ = ndi.label(land_mask, CARD)
        sy, sx = np.divmod(self.cells, self.width)
        sites = {}
        for source in sources:
            y, x = divmod(source["cell"], self.width)
            d = np.hypot(sy - y, sx - x)
            near = np.flatnonzero((d <= radius) & (land.flat[self.cells] == land[y, x]))
            sites[source["cell"]] = sorted((float(d[i]), int(self.cells[i])) for i in near)
        return sites

    def make_shocks(self, fields):
        shocks = []
        gen = self.rng("weather", 0)
        # Select all event centers and dates before anybody occupies this geography.
        land = np.flatnonzero((~fields["water"]) & (fields["grade"] < 0.22))
        for year in YEARS[3:]:
            for kind, chance, severity, duration in (
                ("drought", 0.48, (0.38, 0.80), (20, 50)),
                ("bumper_harvest", 0.23, (0.19, 0.39), (10, 30)),
                ("flood", 0.30, (0.34, 0.67), (10, 30)),
                ("epidemic", 0.30, (0.33, 0.61), (10, 10)),
                ("woodland_fire", 0.20, (0.34, 0.57), (10, 20)),
            ):
                if gen.random() < chance:
                    center = int(gen.choice(land))
                    shocks.append(
                        {
                            "id": f"w{len(shocks) + 1}",
                            "type": kind,
                            "year": year,
                            "end": year
                            + int(gen.integers(duration[0] // 10, 1 + duration[1] // 10)) * 10,
                            "cell": center,
                            "radius_km": int(gen.integers(28, 73)),
                            "strength": float(gen.uniform(*severity)),
                        }
                    )
        return shocks

    def weight(self, cells, shock):
        y, x = divmod(shock["cell"], self.width)
        distance = np.hypot(cells // self.width - y, cells % self.width - x)
        return np.maximum(0, 1 - (distance / shock["radius_km"]) ** 2) * shock["strength"]

    def environment(self, year):
        phase = self.rng("weather", 1, year // 10).uniform(-0.085, 0.085, 3)
        y, x = self.cells // self.width, self.cells % self.width
        season = (
            1
            + 0.12 * np.sin(year / 42 + x / 105)
            + 0.08 * np.cos(year / 28 + y / 80)
            + phase[0]
            + phase[1] * (x / self.width - 0.5)
            + phase[2] * (y / self.height - 0.5)
        )
        effects = defaultdict(list)
        for shock, strength in self.shocks_by_year[year]:
            for i in np.flatnonzero(strength > 0.035):
                effects[int(self.cells[i])].append((shock, float(strength[i])))
            for kind, factor in (("drought", -1), ("flood", -0.48), ("bumper_harvest", 1)):
                if shock["type"] == kind:
                    season *= 1 + factor * strength
        return dict(zip(map(int, self.cells), np.clip(season, 0.14, 1.60), strict=True)), effects

    def connections(self, cell):
        if cell not in self.travel:
            future = self.pending.pop(cell, None)
            # A background search that has not started is cheaper to run here than to wait for.
            if future is not None and not future.cancel():
                self.store(future.result())
            else:
                self.store(searches.search(self.search_inputs(), cell))
        return self.travel[cell]

    def search_inputs(self):
        if getattr(self, "_compact", None) is None:
            self._compact = searches.compact(self.graph, self.cells, self.size, self.deposit_cells)
        small, used, targets, ore_at = self._compact
        return (
            small,
            self.crossings,
            self.cells,
            self.size,
            self.deposit_cells,
            self.search_limit,
            ROUTE_LIMIT,
            used,
            targets,
            ore_at,
        )

    def store(self, result):
        cell, far, reachable, paths, ore = result
        self.far[cell] = far
        self.travel[cell] = reachable
        self.ore_access[cell] = ore
        for other, path in paths.items():
            key = cell, other
            self.routes[key] = {
                "id": route_id(key),
                "a": cell,
                "b": other,
                "cost": reachable[other],
                **path,
            }

    def prepare_searches(self, first=()):
        """Queue every candidate site's search with the background workers.

        The history takes each result when the site is first settled. Settlement spreads
        out from the founders, so the nearest sites are queued first. A thread submits the
        work so the history never waits for it. Without workers the searches run on demand.
        """
        self.pending = {}
        self._owns_pool = searches.start()
        pool = searches.pool()
        if pool is None:
            return
        self._shared = searches.Shared(*self.search_inputs())
        spec = self._shared.spec
        y, x = np.divmod(self.cells, self.width)
        fy, fx = np.divmod(np.asarray(first or self.cells[:1], dtype=np.int64), self.width)
        spread = ((y[:, None] - fy) ** 2 + (x[:, None] - fx) ** 2).min(axis=1)
        order = [int(c) for c in self.cells[np.argsort(spread, kind="stable")]]
        self._closing = threading.Event()

        def submit_all():
            for cell in order:
                if self._closing.is_set():
                    return
                try:
                    self.pending[cell] = pool.submit(searches.search_task, spec, cell)
                except RuntimeError:
                    return

        self._feeder = threading.Thread(target=submit_all, daemon=True)
        self._feeder.start()

    def trace(self, origin, destination, known_cost):
        """Trace a journey's path, in a worker when one is available."""
        args = (origin, destination, known_cost)
        pool, shared = searches.pool(), getattr(self, "_shared", None)
        if pool is not None and shared is not None:
            try:
                return pool.submit(searches.trace_task, shared.spec, *args)
            except RuntimeError:
                pass
        return searches.trace(self.search_inputs(), *args)

    def cancel_searches(self):
        if getattr(self, "_closing", None) is not None:
            self._closing.set()
            self._feeder.join()
            self._closing = None
        for future in self.pending.values():
            future.cancel()
        self.pending = {}

    def finish_searches(self):
        self.cancel_searches()
        if getattr(self, "_owns_pool", False):
            searches.stop()
            self._owns_pool = False
        if getattr(self, "_shared", None) is not None:
            self._shared.close()
            self._shared = None

    def shared_record(self):
        return {
            "seed": self.seed,
            **({"stage_seeds": self.stage_seeds} if self.stage_seeds else {}),
            "shape": [self.height, self.width],
            "founders": self.founders,
            "deposits": list(self.deposits.values()),
            **({"geology_trial": self.geology_trial} if self.geology_trial else {}),
            **({"quarry_sources": self.quarry_sources} if "quarry" in self.livelihoods else {}),
            "shocks": self.shocks,
            "candidate_count": len(self.candidates),
            "candidate_kinds": {
                kind: sum(c.kind == kind for c in self.candidates.values())
                for kind in ("open", "pioneer", "well")
            },
            "marginal_count": int(self.marginal.sum()),
            **({"salt_sources": self.salt_sources} if "salt" in self.livelihoods else {}),
        }
