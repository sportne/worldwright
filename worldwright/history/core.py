"""Decadal settlement history resolved from a region's terrain, food and travel."""

import heapq
import itertools
import threading
from collections import defaultdict
from dataclasses import dataclass, field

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
from ..travel import travel_graph
from . import searches

GEOGRAPHY_LAYERS = (
    "elevation_m",
    "water",
    "ocean",
    "lake_id",
    "biome_id",
    "temperature_c",
    "moisture_ratio",
)
YEARS = range(0, 1501, 10)
TILE = 8
RADIUS = 7
# A place herds and hunts over range within this many km, farther than it farms or grazes.
RANGE_KM = 20
START_FIELDS = 3
ROUTE_LIMIT = 90
MIN_DISTANCE = 6
FOUNDER_DISTANCE = 68
COHORT = 8
FOUNDING_INTERVAL = 30
MIN_VIABLE_HOUSEHOLDS = 7
FOOD_PER_FIELD = 13
MIN_SHIPMENT = 0.025
TOWN_HOUSEHOLDS = 125
# Each decade's census records these food and trade accounts for every place.
CENSUS = ("crop", "grazing", "fishing", "imports", "exports")
CITY_HOUSEHOLDS = 500
# Provisions and workers to clear one wooded field.
CLEAR_WOODLAND, CLEAR_WOODLAND_WORK = 4.1, 3.8
WELL_COST = 2 * CLEAR_WOODLAND
# A tile with no site may hold a marginal site, which only refugees settle: ground up to
# this grade, marsh and swamp allowed, with this much starter food.
MARGINAL_GRADE, MARGINAL_FOOD = 0.15, 8
WELL_HOUSEHOLDS = 30
# Stores beyond this much food per household spoil.
STORE_CAP = 0.64
# Each decade bog iron regrows this share of its stock. A worked-out copper deposit is
# followed deeper once, gaining DEEP_STOCK times its stock at DEEP_YIELD of its output per
# worker. A hidden deposit within reach of a place is found with PROSPECT_CHANCE a decade.
BOG_REGROWTH, DEEP_STOCK, DEEP_YIELD, PROSPECT_CHANCE = 0.05, 2.0, 0.5, 0.05
# Livelihoods of generator 16, each of which can be switched off for a trial (design 53).
LIVELIHOODS = ("wild", "salt")
# Wild food: woodland at WILD_MIN_C or warmer, not claimed as a field, feeds WILD_FOOD a km²
# of game and wild plants within RANGE_KM, and land beside the sea SHORE_FOOD a cell of
# shellfish, seabirds and strand within RADIUS. Both are commons, like pasture and fish.
WILD_FOOD, SHORE_FOOD, WILD_MIN_C = 0.03, 0.05, 2
# Salt sources, with the work and fuel to make a unit of salt at each kind.
SALT_KINDS = {
    "solar pan": (0.5, 0.0),
    "boiled pan": (0.8, 1.0),
    "salt lake": (0.5, 0.0),
    "brine spring": (0.6, 0.6),
    "solar brine spring": (0.6, 0.0),
}
# A sea pan is solar, and a brine spring is evaporated in the sun, at SOLAR_C or warmer with
# moisture up to SOLAR_MOISTURE. A closed lake of SALT_LAKE_KM2 or more is a salt lake where
# moisture is below SALT_LAKE_MOISTURE.
SOLAR_C, SOLAR_MOISTURE, SALT_LAKE_KM2, SALT_LAKE_MOISTURE = 15, 1.0, 4, 0.85
PAN_GRADE, PAN_HEIGHT = 0.02, 10
# Brine springs: one try per BRINE_BLOCK km block, on dry ground within BRINE_HEIGHT, up to
# BRINE_GRADE and more than BRINE_SEA km from the sea.
BRINE_BLOCK, BRINE_CHANCE, BRINE_HEIGHT, BRINE_GRADE, BRINE_SEA = 32, 0.15, (20, 400), 0.05, 16
# A source is worked by the nearest place of SALT_HOUSEHOLDS or more within SALT_REACH km on
# its landmass. Each decade a place wants salt per household, per unit of grazing food and per
# unit of fishing and hunting food, and a place making SALT_WORKS a decade has salt works.
SALT_REACH, SALT_HOUSEHOLDS, SALT_WORKS = 7, 10, 0.5
SALT_PER_HOUSEHOLD, SALT_PER_HERD, SALT_PER_CATCH = 0.01, 0.01, 0.01
# Salt goes at most SALT_LEGS links from its maker, stopping between only at market towns.
SALT_LEGS = 4
# Each named stream can take its own seed (see Terrain.rng). Sites and founders share a
# channel under different keys, as they did when both were "geography".
RNG_CHANNELS = {
    "weather": 617,
    "sites": 2301,
    "founders": 2301,
    "founding": 2303,
    "stock": 2309,
    "drift": 2311,
    "explore": 2313,
    "scout": 2317,
    "raid": 2333,
    "disease": 2339,
    "polity": 2341,
    "prospect": 2347,
    "disease_kind": 2351,
    "revenge": 2357,
    "salt": 2371,
}


def rng(seed, kind, *keys):
    return np.random.default_rng(np.random.SeedSequence([seed, RNG_CHANNELS[kind], *keys]))


def clipped(value, lower, upper):
    return max(lower, min(upper, value))


def covers_setup(provisions, cost):
    """Allow for roundoff when provisions are split between sponsor and settlers."""
    return cost - provisions <= 1e-9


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


def pair(a, b):
    return min(a, b), max(a, b)


def route_id(key):
    return f"{key[0]}-{key[1]}"


@dataclass
class Settlement:
    id: int
    founded: int
    parent: int | None
    households: float
    stocks: float
    fields: list = field(default_factory=list)
    weak: int = 0
    abandoned: bool = False
    market_run: int = 0
    city_run: int = 0
    market: bool = False
    town: bool = False
    city: bool = False
    mine: bool = False
    workshop: bool = False
    charcoal: bool = False
    salt: bool = False
    quarry: bool = False
    fuel: float = 0.0
    previous_households: float = 0.0
    previous_peak: float = 0.0
    last_foundation: int = -100
    flood_until: int = 0
    abandoned_in: int = -1


class History:
    digging = None

    def __init__(self, terrain):
        self.terrain = terrain
        self.people = {}
        self.claims = set()
        deposits = terrain.deposits.items()
        self.reserves = {c: 0.0 if d["hidden"] else d["stock"] for c, d in deposits}
        self.ore_yield = {c: d["output_per_worker"] for c, d in deposits}
        self.unfound = {c for c, d in deposits if d["hidden"]}
        self.deepened = set()
        # A refuge whose households cannot pay for its well digs it themselves: the site
        # being founded so, and the cost each such refuge bears in its first full decade.
        self.digging, self.well_debts = None, {}
        # Each salt source worked this decade, with the place that worked it and the salt made.
        self.salt_worked = {}
        self.quarry_worked = {}
        self.ledger = []
        self.snapshots = []
        self.used = set()
        self.service_before = set()
        # Founding year and sponsor of each site's first village, later resettlements,
        # and each new village's households and stores on arrival.
        self.first, self.resettlements, self.starters = {}, {}, {}
        self.year = 0
        for cell in terrain.founders:
            self.found(cell, None, 12, 10)

    def event(self, kind, site=None, route=None, **details):
        item = {
            "id": f"e{len(self.ledger) + 1}",
            "year": self.year,
            "type": kind,
            "details": details,
        }
        if site is not None:
            item["site"] = site
        if route is not None:
            item["route"] = route
        self.ledger.append(item)

    def minimum_site_setup_cost(self, cell):
        if cell == self.digging:
            return 0.0
        return WELL_COST if self.terrain.candidates[cell].kind == "well" else 0.0

    def starter_setup(self, cell, *, claims=None, budget=float("inf")):
        """Plan the well, if needed, and the best available fields the group can open."""
        candidate = self.terrain.candidates[cell]
        if claims is None:
            claims = self.claims
        fields = []
        cost = self.minimum_site_setup_cost(cell)
        for field_cell in candidate.start_fields:
            if field_cell in claims:
                continue
            field_cost = CLEAR_WOODLAND if self.terrain.timber[field_cell] else 0.0
            if covers_setup(budget, cost + field_cost):
                fields.append(field_cell)
                cost += field_cost
                if len(fields) == START_FIELDS:
                    break
        return fields, cost

    def found(self, cell, parent, people, provisions):
        candidate = self.terrain.candidates[cell]
        sponsor = self.people[parent] if parent is not None else None
        sponsor_funds = max(0.0, sponsor.stocks) if sponsor is not None else 0.0
        budget = sponsor_funds + provisions
        if not covers_setup(budget, self.minimum_site_setup_cost(cell)):
            raise ValueError(f"Founders at site {cell} cannot pay for a well")
        fields, cost = self.starter_setup(cell, budget=budget)
        # Pay for the well and wooded fields with sponsor stores first and landing supplies second.
        paid = min(cost, sponsor_funds)
        if sponsor is not None:
            sponsor.stocks -= paid
        settler_paid = min(provisions, cost - paid)
        self.claims.update(fields)
        site = Settlement(
            cell,
            self.year,
            parent,
            people,
            provisions - settler_paid,
            fields,
            fuel=3.2 * len(candidate.woodland),
            previous_households=people,
            previous_peak=people,
        )
        if cell in self.people:
            self.resettlements.setdefault(cell, []).append({"year": self.year, "parent": parent})
        else:
            self.first[cell] = (self.year, parent)
        self.people[cell] = site
        details = {}
        if cost:
            details = {
                "setup_cost": cost,
                "setup_paid_by_sponsor": paid,
                "setup_paid_by_settlers": settler_paid,
            }
        self.event(
            "settlement_founded",
            cell,
            parent=parent,
            households=people,
            provisions=provisions,
            field_cells=sorted(fields),
            cause="founding cohort" if parent is None else "provisioned daughter settlement",
            site_kind=candidate.kind,
            resettled=cell in self.resettlements,
            **details,
            **({"dug_well": True} if cell == self.digging else {}),
        )
        if cell == self.digging:
            self.well_debts[cell] = WELL_COST
        self.starters[cell] = (site.households, site.stocks)
        return site

    def active_pairs(self, active):
        currents = {}
        upcoming_floods = [
            e for e, _ in self.terrain.shocks_by_year[self.year] if e["type"] == "flood"
        ]
        # A place's links to higher-numbered places, with their routes, never change, and
        # nor do a link's price and capacity when unused or used the decade before.
        upper = self.__dict__.setdefault("_upper_links", {})
        # Whether a flood closes a link's crossings depends only on the two.
        closes = self.__dict__.setdefault("_flood_closes", {})
        for a in active:
            links = upper.get(a)
            if links is None:
                links = upper[a] = []
                for b, cost in self.terrain.connections(a).items():
                    if b > a:
                        route = self.terrain.routes[a, b]
                        crossings = np.array(route["crossings"]) if route["crossings"] else None
                        fares = []
                        for prior in (1, 0.91):
                            price = cost * prior
                            fares.append((price, 81 * max(0, 1 - price / ROUTE_LIMIT)))
                        links.append(((a, b), route, crossings, fares))
            for key, route, crossings, fares in links:
                if key[1] not in active:
                    continue
                impacts = []
                if crossings is not None and upcoming_floods:
                    for e in upcoming_floods:
                        shut = closes.get((key, e["id"]))
                        if shut is None:
                            shut = closes[key, e["id"]] = (
                                self.terrain.weight(crossings, e).max() >= 0.29
                            )
                        if shut:
                            impacts.append(e["id"])
                used = key in self.service_before
                if impacts:
                    if used:
                        self.event(
                            "crossing_closed",
                            route=route["id"],
                            shocks=impacts,
                            crossing_cells=route["crossings"],
                        )
                    continue
                price, capacity = fares[used]
                if capacity >= 2:
                    currents[key] = (price, capacity)
        return currents

    def wild_capacity(self, active):
        """Wild food each place can gather this decade, its share of every commons it reaches."""
        wild = self.terrain.wild
        cells = [c for c in sorted(active) if len(wild[c][0])]
        if not cells:
            return {}
        every = np.concatenate([wild[c][0] for c in cells])
        counts = np.bincount(every, minlength=2 * self.terrain.size)
        open_ground = np.ones(2 * self.terrain.size, dtype=bool)
        if self.claims:
            open_ground[np.fromiter(self.claims, dtype=np.int64)] = False
        share = np.concatenate([wild[c][1] for c in cells]) / counts[every] * open_ground[every]
        sizes = np.array([len(wild[c][0]) for c in cells])
        totals = np.add.reduceat(share, np.cumsum(sizes) - sizes)
        return dict(zip(cells, totals.tolist(), strict=True))

    def base_provisions(self, active, environment, effects):
        wild = self.wild_capacity(active) if self.terrain.wild else {}
        commons = defaultdict(int)
        for cell in active:
            candidate = self.terrain.candidates[cell]
            for common in candidate.pasture.keys() | candidate.fish.keys():
                commons[common] += 1
        rows = {}
        for cell, site in active.items():
            start = site.households
            for shock, strength in effects[cell]:
                if shock["type"] in ("epidemic", "plague") and shock["year"] == self.year:
                    loss = site.households * strength
                    site.households -= loss
                    kind = {"disease": shock["disease"]} if "disease" in shock else {}
                    self.event(
                        "shock_impact",
                        cell,
                        shock=shock["id"],
                        hazard=shock["type"],
                        households_lost=loss,
                        severity=strength,
                        **kind,
                    )
                if shock["type"] == "flood" and shock["year"] == self.year:
                    exposure = float(strength * self.terrain.flood_exposure[cell])
                    if exposure >= 0.46:
                        site.flood_until = max(site.flood_until, shock["end"] + 10)
                        self.event(
                            "inundation",
                            cell,
                            shock=shock["id"],
                            severity=exposure,
                            end=site.flood_until,
                        )
            c = self.terrain.candidates[cell]
            field_base = float(sum(self.terrain.field_yield[site.fields]))
            # Working the currently cleared area competes with gathering and industry.
            field_work = min(0.86 * site.households, field_base / 4.2)
            farm_capacity = min(field_base, 4.2 * field_work)
            pasture_capacity = sum(
                val / commons[key] for key, val in c.pasture.items() if key not in self.claims
            )
            fish_capacity = sum(val / commons[key] for key, val in c.fish.items())
            wild_capacity = wild.get(cell, 0.0)
            inundated = site.flood_until > self.year
            if inundated:
                # Prolonged floodwater closes fields and makes part of the site uninhabitable.
                field_work *= 0.24
                farm_capacity *= 0.24
                pasture_capacity *= 0.30
                fish_capacity *= 0.55
            gatherable = pasture_capacity + fish_capacity
            if wild_capacity:
                gatherable += wild_capacity
            gather_work = min(gatherable / 3.1, max(0, 0.90 * site.households - field_work))
            gather_share = min(1.0, 3.1 * gather_work / max(0.001, gatherable))
            crop = farm_capacity * environment[cell]
            grazing = pasture_capacity * gather_share * (0.47 + 0.53 * environment[cell])
            fishing = fish_capacity * gather_share * (0.86 + 0.14 * environment[cell])
            hunting = wild_capacity * gather_share * (0.75 + 0.25 * environment[cell])
            food = crop + grazing + fishing
            if hunting:
                food += hunting
            forest = sum(w not in self.claims for w in c.woodland)
            wood_before = site.fuel
            wood_lost = 0.0
            for shock, strength in effects[cell]:
                if shock["type"] == "woodland_fire" and shock["year"] == self.year:
                    lost = site.fuel * strength
                    site.fuel -= lost
                    wood_lost += lost
                    self.event(
                        "shock_impact",
                        cell,
                        shock=shock["id"],
                        hazard=shock["type"],
                        fuel_lost=lost,
                    )
                if (
                    shock["type"] in ("drought", "flood", "bumper_harvest")
                    and shock["year"] == self.year
                ):
                    self.event(
                        "shock_impact",
                        cell,
                        shock=shock["id"],
                        hazard=shock["type"],
                        crop_multiplier=environment[cell],
                        crop=crop,
                        reference_worked_capacity=farm_capacity,
                        severity=strength,
                    )
            after_fire = site.fuel
            site.fuel = min(5 * forest, site.fuel + 0.52 * forest)
            rows[cell] = {
                "before": start,
                "disease_losses": start - site.households,
                "housing_capacity": 0.19 * start if inundated else None,
                "inundated": inundated,
                "food": food,
                "crop": crop,
                "grazing": grazing,
                "fishing": fishing,
                "hunting": hunting,
                "field_reference": field_base,
                "productivity": float(environment[cell]),
                "stocks_before": site.stocks,
                "wood_before": wood_before,
                "wood_lost": wood_lost,
                "wood_net_growth": site.fuel - after_fire,
                "labor": max(0.0, site.households - field_work - gather_work),
                "primary": min(site.households, field_work + gather_work),
                "primary_capacity": field_base / 4.2 + gatherable / 3.1,
                "local": 0.71 * site.households,
                "hauling": 0.0,
                "mining": 0.0,
                "charcoal": 0.0,
                "metalworking": 0.0,
                "imports": 0.0,
                "exports": 0.0,
                "ore": 0.0,
                "fuel": 0.0,
                "metal": 0.0,
                "ore_imports": 0.0,
                "ore_exports": 0.0,
                "fuel_imports": 0.0,
                "fuel_exports": 0.0,
                "metal_imports": 0.0,
                "metal_exports": 0.0,
                "metal_consumed": 0.0,
                "salt": 0.0,
                "salting": 0.0,
                "salt_imports": 0.0,
                "salt_exports": 0.0,
                "migration_in": 0.0,
                "migration_out": 0.0,
                "founders_out": 0.0,
                "births": 0.0,
                "deaths": 0.0,
                "departed": 0.0,
                "foundation_cost": 0.0,
                "clearance_cost": 0.0,
                "clearance_work": 0.0,
                "food_spoiled": 0.0,
                "starter_households": 0.0,
                "starter_provisions": 0.0,
            }
        return rows

    def send(self, flows, commodity, source, destination, amount):
        if source != destination and amount > MIN_SHIPMENT:
            flows[source, destination][commodity] += amount
            return True
        return False

    def industry(self, active, rows, neighbors, capacity, flows, extracted):
        extractors = {}
        worked = {}
        # Each finite deposit is worked by at most one accessible settlement per step.
        licensees = {}
        for a in active:
            if active[a].households >= 10:
                for deposit, cost in self.terrain.ore_access[a].items():
                    if self.reserves[deposit] > MIN_SHIPMENT:
                        licensees[deposit] = min(
                            licensees.get(deposit, (float("inf"), -1)), (cost, a)
                        )
        for deposit, (distance, a) in licensees.items():
            extractors.setdefault(a, []).append((distance, deposit))
        demand = {
            b: 0.065 * active[b].households
            + 0.15 * len(active[b].fields)
            + 0.10 * max(0.0, rows[b]["food"] - active[b].households)
            for b in active
        }
        # Fuel burned where it is cut takes the least work, so a site that could not fill
        # the smallest batch that way supplies no workshop this decade.
        fuel_sites = {
            a for a in active if min(active[a].fuel, rows[a]["labor"] / 0.38) / 1.45 >= 0.15
        }

        def fuel_limit(fuel_site, distance, shop):
            fuel_effort = 0.38 + distance / 80
            fuel = min(active[fuel_site].fuel, rows[fuel_site]["labor"] / fuel_effort)
            if fuel_site != shop:
                fuel = min(fuel, capacity[pair(fuel_site, shop)])
            return fuel_effort, fuel

        # A workshop's suppliers and ore sources stay fixed within a decade. Reserves,
        # labor, fuel and freight only fall, so a source that cannot fill the smallest
        # batch now never will, and a workshop left without ore or fuel takes no orders.
        supply = {}
        for shop in active:
            if active[shop].households < 16 or rows[shop]["food"] < 7:
                continue
            if rows[shop]["labor"] < 0.40:
                continue
            if shop not in extractors and not any(b in extractors for b in neighbors[shop]):
                continue
            ores = []
            for option in sorted(
                (travel + dist, seller, deposit)
                for seller, travel in [(shop, 0.0), *neighbors[shop].items()]
                if seller in extractors
                for dist, deposit in extractors[seller]
            ):
                _, ore_site, deposit = option
                ore_yield = self.ore_yield[deposit]
                ore_effort = 1 / ore_yield + neighbors[ore_site].get(shop, 0.0) / 74
                ore_limit = min(self.reserves[deposit], rows[ore_site]["labor"] / ore_effort)
                if ore_site != shop:
                    ore_limit = min(ore_limit, capacity[pair(ore_site, shop)])
                if ore_limit >= 0.15:
                    ores.append(option)
            if not ores:
                continue
            # Fuel sources, nearest first, from the first that can fill a batch.
            providers = sorted(
                ((b, cost) for b, cost in neighbors[shop].items() if b in fuel_sites),
                key=lambda r: (r[1], r[0]),
            )
            providers[:0] = [(shop, 0.0)] * (shop in fuel_sites)
            first = next(
                (i for i, p in enumerate(providers) if fuel_limit(*p, shop)[1] / 1.45 >= 0.15),
                None,
            )
            if first is not None:
                supply[shop] = (providers[first:], ores)
        # Pooled orders find reachable workshops, then the workshop must purchase
        # physically deliverable inputs for each batch. Large plants have lower setup friction.
        # Orders are taken cheapest first across all workshops. Each workshop's orders
        # wait in their own heap, so a workshop that runs out of labor or ore is dropped
        # with every order it has left.
        streams, heads = {}, []
        for a in supply:
            setup = 110 / (active[a].households ** 0.68)
            stream = [
                (cost + setup, a, b)
                for b, cost in [(a, 0.0), *neighbors[a].items()]
                if demand[b] >= 0.15
            ]
            if stream:
                heapq.heapify(stream)
                heads.append(heapq.heappop(stream))
                streams[a] = stream
        heapq.heapify(heads)
        while heads:
            _, shop, buyer = heads[0]
            stream = streams[shop]
            providers, ore_options = supply[shop]
            spent = rows[shop]["labor"] < 0.40 or not ore_options or not providers
            if spent or not stream:
                heapq.heappop(heads)
            else:
                heapq.heapreplace(heads, heapq.heappop(stream))
            if spent or demand[buyer] < 0.15:
                continue
            in_shop = rows[shop]
            work_remaining = min(
                demand[buyer], 0.60 * in_shop["labor"], 0.30 * active[shop].households
            )
            if buyer != shop:
                work_remaining = min(work_remaining, capacity[pair(shop, buyer)])
            if work_remaining < 0.15:
                continue
            # The workshop's own work per batch for this buyer grows only when its ore or
            # fuel is local too, so once its labor cannot cover the smallest batch, no
            # source can fill one.
            shop_work = 1 / 0.60 + neighbors[shop].get(buyer, 0.0) / 110
            # Reserves, labor, fuel and freight only fall within a decade, so a source
            # that cannot fill the smallest batch for this workshop is dropped for good.
            spent_ores, spent_fuels = set(), set()
            for option in ore_options:
                if in_shop["labor"] / shop_work < 0.15:
                    break
                _, ore_site, deposit = option
                ore_yield = self.ore_yield[deposit]
                ore_effort = 1 / ore_yield + neighbors[ore_site].get(shop, 0.0) / 74
                ore_limit = min(self.reserves[deposit], rows[ore_site]["labor"] / ore_effort)
                if ore_site != shop:
                    ore_limit = min(ore_limit, capacity[pair(ore_site, shop)])
                if ore_limit < 0.15:
                    spent_ores.add(option)
                    continue
                input_limit = min(work_remaining, ore_limit)
                if input_limit < 0.15:
                    continue
                for fuel_site, distance in providers:
                    if fuel_site in spent_fuels:
                        continue
                    fuel_effort, fuel = fuel_limit(fuel_site, distance, shop)
                    amount = min(input_limit, fuel / 1.45)
                    # Later limits only lower the batch, so a small one can stop here.
                    # The input limit is at least 0.15, so the fuel source is spent.
                    if amount < 0.15:
                        spent_fuels.add(fuel_site)
                        continue
                    # Combine and reserve all workers and freight when two legs use
                    # a common producer or route, including local ore and fuel use.
                    worker_per = defaultdict(float)
                    worker_per[shop] += shop_work
                    worker_per[ore_site] += ore_effort
                    worker_per[fuel_site] += 1.45 * fuel_effort
                    for a, labor in worker_per.items():
                        amount = min(amount, rows[a]["labor"] / labor)
                    per_route = defaultdict(float)
                    for source, destination, per_unit in (
                        (ore_site, shop, 1),
                        (fuel_site, shop, 1.45),
                        (shop, buyer, 1),
                    ):
                        if source != destination:
                            per_route[pair(source, destination)] += per_unit
                    for key, units in per_route.items():
                        amount = min(amount, capacity[key] / units)
                    if amount < 0.15:
                        continue
                    for a, labor in worker_per.items():
                        rows[a]["labor"] -= labor * amount
                    for key, units in per_route.items():
                        capacity[key] -= units * amount
                    fuel_used = 1.45 * amount
                    self.reserves[deposit] -= amount
                    active[fuel_site].fuel -= fuel_used
                    demand[buyer] -= amount
                    work_remaining -= amount
                    extracted[deposit] += amount
                    worked[deposit] = ore_site
                    rows[ore_site]["ore"] += amount
                    rows[ore_site]["mining"] += amount / ore_yield
                    rows[ore_site]["hauling"] += amount * (ore_effort - 1 / ore_yield)
                    rows[fuel_site]["fuel"] += fuel_used
                    rows[fuel_site]["charcoal"] += 0.38 * fuel_used
                    rows[fuel_site]["hauling"] += fuel_used * (fuel_effort - 0.38)
                    in_shop["metal"] += amount
                    in_shop["metalworking"] += amount / 0.60
                    in_shop["hauling"] += amount * neighbors[shop].get(buyer, 0.0) / 110
                    rows[buyer]["metal_consumed"] += amount
                    for good, a, b, quantity in (
                        ("ore", ore_site, shop, amount),
                        ("fuel", fuel_site, shop, fuel_used),
                        ("metal", shop, buyer, amount),
                    ):
                        if self.send(flows, good, a, b, quantity):
                            rows[a][f"{good}_exports"] += quantity
                            rows[b][f"{good}_imports"] += quantity
                    break
                if work_remaining < 0.15 or len(spent_fuels) == len(providers):
                    break
            if spent_ores:
                ore_options[:] = [o for o in ore_options if o not in spent_ores]
            if spent_fuels:
                providers[:] = [p for p in providers if p[0] not in spent_fuels]
        return worked

    def service_pairs(self):
        """Pairs of places joined by services bought this decade."""
        return set()

    def buy_fuel(self, maker, wanted, active, rows, linked):
        """Buy up to wanted fuel for a salt maker from the nearest places with fuel joined to it
        by a link already used this decade, cut and hauled at the charcoal burners' rate."""
        neighbors, capacity, flows = self.salt_trade_state
        site = active[maker]
        for seller in sorted(linked[maker], key=lambda b: (neighbors[maker][b], b)):
            if wanted <= MIN_SHIPMENT:
                break
            effort = 0.38 + neighbors[maker][seller] / 80
            got = min(
                wanted,
                active[seller].fuel,
                rows[seller]["labor"] / effort,
                capacity[pair(maker, seller)],
            )
            if got <= MIN_SHIPMENT:
                continue
            self.send(flows, "fuel", seller, maker, got)
            capacity[pair(maker, seller)] -= got
            active[seller].fuel -= got
            site.fuel += got
            wanted -= got
            seller_row = rows[seller]
            seller_row["labor"] -= effort * got
            seller_row["fuel"] += got
            seller_row["charcoal"] += 0.38 * got
            seller_row["hauling"] += (effort - 0.38) * got
            seller_row["fuel_exports"] += got
            rows[maker]["fuel_imports"] += got

    def salt_provisions(self, active, rows, neighbors, capacity, flows, peers):
        """A second round of food trade, for salt makers' work at the specialists' rate."""
        extra = {}
        for b, row in rows.items():
            if row["salting"] <= 0:
                continue
            professional = row["metalworking"] + row["mining"] + row["charcoal"] + row["salting"]
            short = (
                active[b].households * 1.10
                + 0.85 * professional
                - row["food"]
                - 0.20 * active[b].stocks
                - row["imports"]
            )
            extra[b] = min(0.85 * row["salting"], max(0.0, short))
        available = {
            a: max(0.0, row["food"] - active[a].households * 1.10 - row["exports"])
            for a, row in rows.items()
        }
        orders = []
        for buyer, wanted in extra.items():
            if wanted < MIN_SHIPMENT:
                continue
            for seller, price in neighbors[buyer].items():
                if available[seller] >= MIN_SHIPMENT:
                    goods = flows.get((buyer, seller), {})
                    barter = goods.get("metal", 0.0) + goods.get("salt", 0.0)
                    orders.append((price - min(19.0, 5 * barter), seller, buyer))
        orders.sort()
        for _, seller, buyer in orders:
            if extra[buyer] <= MIN_SHIPMENT or available[seller] <= MIN_SHIPMENT:
                continue
            row = rows[seller]
            labor = 0.019 + neighbors[seller][buyer] / 650
            amount = min(
                extra[buyer], available[seller], capacity[pair(seller, buyer)], row["labor"] / labor
            )
            if self.send(flows, "food", seller, buyer, amount):
                row["exports"] += amount
                rows[buyer]["imports"] += amount
                row["labor"] -= labor * amount
                row["hauling"] += labor * amount
                available[seller] -= amount
                extra[buyer] -= amount
                capacity[pair(seller, buyer)] -= amount
                peers[buyer][seller] = peers[buyer].get(seller, 0.0) + amount

    def salt_paths(self, maker, linked, markets, neighbors):
        """The cheapest path of at most SALT_LEGS links already used this decade from a
        salt maker to each place, stopping between maker and buyer only at market towns."""
        best = {maker: (0.0, (maker,))}
        frontier = [maker]
        for _ in range(SALT_LEGS):
            changed = {}
            for u in frontier:
                cost, path = best[u]
                for v in sorted(linked[u]):
                    if v in path:
                        continue
                    c = cost + neighbors[u][v]
                    if c < changed.get(v, best.get(v, (float("inf"),)))[0]:
                        changed[v] = (c, (*path, v))
            best.update(changed)
            frontier = sorted(v for v in changed if v in markets)
        del best[maker]
        return best

    def salt_trade(self, active, rows, neighbors, capacity, flows):
        """Make salt at the sources places work and sell it, own salt first, then cheapest.
        Salt goes only along links that food, ore, fuel, metal or services already used
        this decade, so a salt sale never joins two places that were not already joined.
        Market towns buy salt and resell it onward along such links, with no markup."""
        t = self.terrain
        makers, worked = defaultdict(list), {}
        for source in t.salt_sources:
            for _, cell in t.salt_near[source["cell"]]:
                if cell in active and active[cell].households >= SALT_HOUSEHOLDS:
                    work, fuel = SALT_KINDS[source["kind"]]
                    makers[cell].append((work + fuel, work, fuel, source["cell"]))
                    break
        if not makers:
            return worked
        for options in makers.values():
            options.sort()
        demand = {
            b: SALT_PER_HOUSEHOLD * active[b].households
            + SALT_PER_HERD * row["grazing"]
            + SALT_PER_CATCH * (row["fishing"] + row["hunting"])
            for b, row in rows.items()
        }
        linked = defaultdict(set)
        for a, b in self.service_pairs().union(pair(a, b) for a, b in flows):
            linked[a].add(b)
            linked[b].add(a)
        markets = {c for c, site in active.items() if site.market and not site.abandoned}
        self.salt_trade_state = neighbors, capacity, flows
        orders = [(0, 0.0, (maker,)) for maker in makers]
        for maker in makers:
            for cost, path in self.salt_paths(maker, linked, markets, neighbors).values():
                orders.append((1, cost, path))
        orders.sort()
        for _, _, path in orders:
            maker, buyer = path[0], path[-1]
            if demand[buyer] <= MIN_SHIPMENT:
                continue
            legs = [(a, b, neighbors[a][b] / 110) for a, b in itertools.pairwise(path)]
            row, site = rows[maker], active[maker]
            haul = legs[0][2] if legs else 0.0
            for _, work, fuel, source in makers[maker]:
                amount = min(demand[buyer], row["labor"] / (work + haul))
                for a, b, per in legs:
                    amount = min(amount, capacity[pair(a, b)])
                    if a != maker and per > 0:
                        amount = min(amount, rows[a]["labor"] / per)
                if fuel:
                    if site.fuel < fuel * amount:
                        self.buy_fuel(maker, fuel * amount - site.fuel, active, rows, linked)
                    amount = min(amount, site.fuel / fuel)
                if amount <= MIN_SHIPMENT:
                    continue
                row["labor"] -= (work + haul) * amount
                row["salting"] += work * amount
                row["hauling"] += haul * amount
                row["salt"] += amount
                site.fuel -= fuel * amount
                demand[buyer] -= amount
                worked[source] = maker, worked.get(source, (maker, 0.0))[1] + amount
                for a, b, per in legs:
                    self.send(flows, "salt", a, b, amount)
                    capacity[pair(a, b)] -= amount
                    rows[a]["salt_exports"] += amount
                    rows[b]["salt_imports"] += amount
                    if a != maker:
                        rows[a]["labor"] -= per * amount
                        rows[a]["hauling"] += per * amount
                if demand[buyer] <= MIN_SHIPMENT:
                    break
        return worked

    def quarry_trade(self, active, rows, neighbors, capacity, flows, peers):
        """Cut querns to order. Local farms first, then direct buyers paying in surplus food."""
        makers = {}
        for source, candidates in self.terrain.quarry_near.items():
            for distance, place in candidates:
                if place in active and active[place].households >= 10:
                    # A maker uses the closest outcrop it has the right to work.
                    makers[place] = min(
                        makers.get(place, (float("inf"), source)), (distance, source)
                    )
                    break
        demand = {
            c: 0.25 * len(site.fields) if rows[c]["crop"] > 0 else 0.0 for c, site in active.items()
        }
        orders = [(0.0, c, c) for c in makers]
        links = self.service_pairs().union(pair(a, b) for a, b in flows)
        for a, b in links:
            if b not in neighbors[a]:
                continue
            for maker, buyer in ((a, b), (b, a)):
                if maker in makers and demand[buyer] > MIN_SHIPMENT:
                    orders.append((neighbors[a][b], maker, buyer))
        worked = {}
        for cost, maker, buyer in sorted(orders):
            distance, source = makers[maker]
            quarry, farm = rows[maker], rows[buyer]
            cutting = 0.6 + distance / 20
            haul = cost / 90
            quantity = min(demand[buyer], quarry["labor"] / (cutting + haul))
            if maker != buyer:
                key = pair(maker, buyer)
                surplus = (
                    farm["food"]
                    + farm["imports"]
                    - farm["exports"]
                    - 1.10 * active[buyer].households
                )
                food_haul = 0.019 + cost / 650
                # One unit of food buys one quern. Both cargoes occupy the route.
                quantity = min(quantity, surplus, capacity[key] / 2, farm["labor"] / food_haul)
            if quantity <= MIN_SHIPMENT:
                continue
            if maker != buyer:
                self.send(flows, "querns", maker, buyer, quantity)
                self.send(flows, "food", buyer, maker, quantity)
                capacity[key] -= 2 * quantity
                farm["exports"] += quantity
                quarry["imports"] += quantity
                peers[maker][buyer] = peers[maker].get(buyer, 0.0) + quantity
                farm["labor"] -= food_haul * quantity
                farm["hauling"] += food_haul * quantity
            quarry["labor"] -= (cutting + haul) * quantity
            quarry["hauling"] += haul * quantity
            quarry["quarry_work"] = quarry.get("quarry_work", 0.0) + cutting * quantity
            farm["querns_used"] = farm.get("querns_used", 0.0) + quantity
            worked[source] = maker, worked.get(source, (maker, 0.0))[1] + quantity
            demand[buyer] -= quantity
        return worked

    def provisions_trade(self, active, rows, neighbors, capacity, flows):
        peers = defaultdict(dict)
        available = {
            a: max(0.0, row["food"] - active[a].households * 1.10) for a, row in rows.items()
        }
        requested = {}
        for a, row in rows.items():
            professional = row["metalworking"] + row["mining"] + row["charcoal"]
            # Carry a small growth margin, with extra demand from earnings of actual work.
            requested[a] = max(
                0.0,
                active[a].households * 1.10
                + 0.85 * professional
                - row["food"]
                - 0.20 * active[a].stocks,
            )
        orders = []
        for seller, supply in available.items():
            if supply < MIN_SHIPMENT:
                continue
            for buyer, price in neighbors[seller].items():
                if requested[buyer] >= MIN_SHIPMENT:
                    goods = flows.get((buyer, seller), {})
                    barter = goods.get("metal", 0.0)
                    orders.append((price - min(19.0, 5 * barter), seller, buyer))
        # Split sizeable orders to reduce dependency on any one grower, then
        # backfill demand that other suppliers proved unable to fill.
        original = requested.copy()
        orders.sort()
        for limit in (0.73, 1.0):
            for _, seller, buyer in orders:
                # A shipment must exceed MIN_SHIPMENT, which neither side may lack.
                if requested[buyer] <= MIN_SHIPMENT or available[seller] <= MIN_SHIPMENT:
                    continue
                row = rows[seller]
                labor = 0.019 + neighbors[seller][buyer] / 650
                quota = original[buyer] * limit - peers[buyer].get(seller, 0.0)
                amount = min(
                    requested[buyer],
                    available[seller],
                    capacity[pair(seller, buyer)],
                    row["labor"] / labor,
                    quota,
                )
                if self.send(flows, "food", seller, buyer, amount):
                    row["exports"] += amount
                    rows[buyer]["imports"] += amount
                    row["labor"] -= labor * amount
                    row["hauling"] += labor * amount
                    available[seller] -= amount
                    requested[buyer] -= amount
                    capacity[pair(seller, buyer)] -= amount
                    peers[buyer][seller] = peers[buyer].get(seller, 0.0) + amount
        return peers

    def expand_fields(self, active, rows):
        changes = {}
        for cell, site in active.items():
            row = rows[cell]
            candidate = self.terrain.candidates[cell]
            eligible = candidate.fields
            budget = max(
                0.0, row["food"] + row["imports"] - row["exports"] - 0.92 * site.households
            )
            # Clear additional area only with work, provisions and demand for its expected yield.
            if (
                site.households < 15
                or row["inundated"]
                or row["field_reference"] >= 1.14 * site.households + row["exports"]
            ):
                continue
            for field_cell in eligible:
                if field_cell in self.claims:
                    continue
                forest = bool(self.terrain.timber[field_cell])
                provisions = CLEAR_WOODLAND if forest else 2.2
                workers = CLEAR_WOODLAND_WORK if forest else 1.7
                if row["labor"] < workers or budget + 0.18 * site.stocks < provisions:
                    continue
                self.claims.add(field_cell)
                row["labor"] -= workers
                row["clearance_cost"] = provisions
                row["clearance_work"] = workers
                changes[cell] = field_cell
                break
        # Digging a well costs its price in food not grown, and work at the rate of clearing.
        for cell in sorted(self.well_debts):
            cost = self.well_debts.pop(cell)
            if cell not in active:
                continue
            row = rows[cell]
            work = cost * CLEAR_WOODLAND_WORK / CLEAR_WOODLAND
            row["clearance_cost"] += cost
            row["clearance_work"] += work
            row["labor"] = max(0.0, row["labor"] - work)
            self.event("well_dug", cell, cost=cost, work=work, households=active[cell].households)
        return changes

    def local_work(self, row):
        """Household work in local services this decade."""
        return row["local"]

    def mix_arrivals(self, arrivals):
        """Update household attributes after a batch of arrivals has joined its destinations."""

    def population(self, active, rows, neighbors, changes):
        # Salt is made and sold once the decade's food is traded and its services booked.
        if self.terrain.salt_sources:
            capacity, flows, peers = self.decade_trade
            self.salt_worked = self.salt_trade(active, rows, neighbors, capacity, flows)
            self.salt_provisions(active, rows, neighbors, capacity, flows, peers)
        if "quarry" in self.terrain.livelihoods:
            self.quarry_worked = self.quarry_trade(active, rows, neighbors, *self.decade_trade)
        capacity = {}
        arrivals = defaultdict(list)
        # Households a site can house this decade: fewer while flooded, and at most
        # WELL_HOUSEHOLDS where a well is the only water.
        housing_limit, water_bound = {}, set()
        for cell, site in active.items():
            row = rows[cell]
            net = row["food"] + row["imports"] - row["exports"]
            services = self.local_work(row) + min(
                0.165 * (row["imports"] + row["exports"])
                + 0.13 * (row["metal_imports"] + row["metal_exports"]),
                0.26 * site.households,
            )
            row["jobs"] = (
                row["primary_capacity"]
                + services
                + row["hauling"]
                + row["mining"]
                + row["charcoal"]
                + row["metalworking"]
            )
            if row.get("salting"):
                row["jobs"] += row["salting"]
            if row.get("quarry_work"):
                row["jobs"] += row["quarry_work"]
            row["service_capacity"] = services
            row["services"] = min(row["labor"], services)
            row["labor"] -= row["services"]
            room = net + site.stocks - row["clearance_cost"]
            housing = row["housing_capacity"] if row["inundated"] else float("inf")
            if self.terrain.candidates[cell].kind == "well":
                if WELL_HOUSEHOLDS < min(housing, room, row["jobs"]):
                    water_bound.add(cell)
                housing = min(housing, WELL_HOUSEHOLDS)
            housing_limit[cell] = housing
            deficit = max(0.0, site.households - min(room, row["jobs"], housing))
            # Early hunger is cushioned by reserves. Repeated severe shortfalls
            # leave fewer survivors or push the last households to leave as a group.
            row["net_food"] = net
            row["pressure"] = deficit
            row["births"] = min(
                0.115 * site.households,
                max(0.0, room - site.households) * 0.45,
                max(0.0, min(row["jobs"], housing) - site.households) * 0.58,
            )
            capacity[cell] = max(
                0.0,
                min(net + 0.32 * site.stocks, row["jobs"], housing)
                - site.households
                - row["births"]
                - row["clearance_cost"],
            )
        for cell, site in active.items():
            row = rows[cell]
            if row["pressure"] < 0.5:
                continue
            excess = min(0.44 * site.households, 0.53 * row["pressure"])
            candidates = sorted(
                neighbors[cell], key=lambda b: (neighbors[cell][b] - 0.9 * capacity[b], b)
            )
            for destination in candidates:
                move = min(excess, capacity[destination] * 0.85)
                if move < 0.5:
                    continue
                capacity[destination] -= move
                excess -= move
                row["migration_out"] += move
                rows[destination]["migration_in"] += move
                arrivals[destination].append((cell, move))
                self.event(
                    "migration",
                    cell,
                    destination=destination,
                    households=move,
                    cause=(
                        "inundated homes"
                        if row["inundated"]
                        else "well water limit"
                        if cell in water_bound
                        else "food shortage"
                        if row["net_food"] + site.stocks < site.households
                        else "scarcity of household work"
                    ),
                )
                if excess < 0.5:
                    break
            left = max(0.0, row["pressure"] - row["migration_out"])
            hunger = max(
                0.0,
                site.households
                - row["net_food"]
                - site.stocks
                + row["clearance_cost"]
                - row["migration_out"],
            )
            row["deaths"] = min(0.52 * site.households, 0.49 * hunger)
            row["departed"] = min(0.30 * site.households, 0.23 * max(0.0, left - hunger))
            if housing_limit[cell] < float("inf"):
                row["departed"] = max(
                    row["departed"],
                    site.households - housing_limit[cell] - row["migration_out"] - row["deaths"],
                )

        for cell, site in active.items():
            row = rows[cell]
            site.households += (
                row["births"]
                + row["migration_in"]
                - row["migration_out"]
                - row["deaths"]
                - row["departed"]
            )
            if cell in changes:
                site.fields.append(changes[cell])
            site.weak = site.weak + 1 if site.households < MIN_VIABLE_HOUSEHOLDS else 0
        # Ordinary departures are simultaneous. Households leaving an abandoned place
        # below include the arrivals already received in this decade.
        self.mix_arrivals(arrivals)
        for cell, site in active.items():
            if site.weak >= 2:
                row = rows[cell]
                candidates = sorted(
                    neighbors[cell], key=lambda b: (neighbors[cell][b] - 0.9 * capacity[b], b)
                )
                for destination in candidates:
                    receiver = active[destination]
                    if receiver.abandoned or receiver.weak:
                        continue
                    move = min(site.households, capacity[destination] * 0.75)
                    if move < 0.5:
                        continue
                    capacity[destination] -= move
                    site.households -= move
                    # The remaining group leaves with its own provisions. Relocations
                    # scheduled later in the step see the updated capacity.
                    receiver.households += move
                    self.mix_arrivals({destination: [(cell, move)]})
                    row["migration_out"] += move
                    rows[destination]["migration_in"] += move
                    self.event(
                        "migration",
                        cell,
                        destination=destination,
                        households=move,
                        cause="abandonment after repeated losses",
                    )
                row["departed"] += site.households
                self.event(
                    "settlement_abandoned",
                    cell,
                    households_departed=site.households,
                    before=row["before"],
                    food=row["net_food"],
                    jobs=row["jobs"],
                    crop_multiplier=row["productivity"],
                )
                site.households = 0.0
                site.abandoned = True
                site.abandoned_in = self.year
                self.claims.difference_update(site.fields)
                site.fields.clear()
        for cell, site in active.items():
            row = rows[cell]
            after_usage = site.stocks + row["net_food"] - row["clearance_cost"]
            row["consumption"] = max(0.0, min(site.households, after_usage))
            site.stocks = clipped(
                after_usage - row["consumption"], 0.0, STORE_CAP * site.households
            )
            row["food_spoiled"] = max(0.0, after_usage - row["consumption"] - site.stocks)
            row["unmet"] = site.households - row["consumption"]
            if row["before"] >= 10 and site.households <= 0.79 * row["before"]:
                self.event(
                    "population_loss",
                    cell,
                    before=row["before"],
                    after=site.households,
                    disease_losses=row["disease_losses"],
                    deprivation_losses=row["deaths"],
                    net_migration=row["migration_in"] - row["migration_out"],
                    other_departures=row["departed"],
                )
            if (
                site.previous_households >= 5
                and site.households > 1.23 * site.previous_households
                and site.households >= 1.05 * site.previous_peak
            ):
                self.event(
                    "population_growth",
                    cell,
                    before=row["before"],
                    after=site.households,
                    births=row["births"],
                    migration=row["migration_in"],
                    net_food=row["net_food"],
                    jobs=row["jobs"],
                )
            site.previous_households = site.households
            site.previous_peak = max(site.previous_peak, site.households)

    def ore_changes(self):
        """Bog iron regrows, worked-out copper is followed deeper, and hidden ore is found."""
        t = self.terrain
        for cell, deposit in t.deposits.items():
            if cell in self.unfound:
                continue
            stock = deposit["stock"]
            if deposit["mineral"] == "bog iron":
                gain = min(BOG_REGROWTH * stock, stock - self.reserves[cell])
                if gain > 0:
                    self.reserves[cell] += gain
            elif cell not in self.deepened and self.reserves[cell] < 0.15:
                self.deepened.add(cell)
                self.reserves[cell] += DEEP_STOCK * stock
                self.ore_yield[cell] *= DEEP_YIELD
                self.event("deep_workings_opened", deposit=cell, added=DEEP_STOCK * stock)
        if not self.unfound:
            return
        finders = {}
        for cell, site in self.people.items():
            if not site.abandoned and site.households >= 10 and cell in t.ore_access:
                for deposit, cost in t.ore_access[cell].items():
                    if deposit in self.unfound:
                        finders[deposit] = min(finders.get(deposit, (cost, cell)), (cost, cell))
        draw = t.rng("prospect", self.year)
        for deposit in sorted(finders):
            if draw.random() < PROSPECT_CHANCE:
                self.unfound.discard(deposit)
                self.reserves[deposit] = t.deposits[deposit]["stock"]
                self.event(
                    "ore_found",
                    deposit=deposit,
                    mineral=t.deposits[deposit]["mineral"],
                    finder=finders[deposit][1],
                    stock=t.deposits[deposit]["stock"],
                )

    def roles(self, cell, site, row, peers):
        suppliers = sorted(a for a, food in peers.items() if food >= 2.0)
        site.market_run = site.market_run + 1 if len(suppliers) >= 2 and not site.abandoned else 0
        site.city_run = (
            site.city_run + 1 if len(suppliers) >= 4 and site.households >= CITY_HOUSEHOLDS else 0
        )
        market = site.market_run >= 3
        flags = {
            "market": (market, "market_opened", "market_lost"),
            "town": (market and site.households >= TOWN_HOUSEHOLDS, "town_emerged", "town_lost"),
            "city": (site.city_run >= 5, "city_emerged", "city_lost"),
            "mine": (row["ore"] >= 0.5 and not site.abandoned, "mine_opened", "mine_closed"),
            "workshop": (
                row["metal"] >= 0.5 and not site.abandoned,
                "workshop_opened",
                "workshop_closed",
            ),
            "charcoal": (
                row["fuel"] >= 1 and not site.abandoned,
                "charcoal_burning_began",
                "charcoal_burning_ended",
            ),
            "salt": (
                row["salt"] >= SALT_WORKS and not site.abandoned,
                "salt_works_opened",
                "salt_works_closed",
            ),
        }
        if "quarry" in self.terrain.livelihoods:
            flags["quarry"] = (
                bool(row.get("quarry_work")) and not site.abandoned,
                "quarry_opened",
                "quarry_closed",
            )
        for name, (value, opened, lost) in flags.items():
            if value != getattr(site, name):
                self.event(
                    opened if value else lost,
                    cell,
                    households=site.households,
                    suppliers=suppliers,
                    net_food=row["net_food"],
                    jobs=row["jobs"],
                    ore=row["ore"],
                    fuel=row["fuel"],
                    metal=row["metal"],
                )
                setattr(site, name, value)
        row["suppliers"] = suppliers

    def capture(self, rows, flows, mines, newly):
        wild, salt = "wild" in self.terrain.livelihoods, "salt" in self.terrain.livelihoods
        goods = (
            ("food", "ore", "fuel", "metal", "salt") if salt else ("food", "ore", "fuel", "metal")
        )
        if "quarry" in self.terrain.livelihoods:
            goods += ("querns",)
        snapshots = []
        for cell, site in sorted(self.people.items()):
            row = rows.get(cell, {})
            record = {
                "id": cell,
                "households": site.households,
                "stocks": site.stocks,
                "abandoned": site.abandoned,
                "market": site.market,
                "town": site.town,
                "city": site.city,
                "mine": site.mine,
                "workshop": site.workshop,
                **{key: row.get(key, 0.0) for key in CENSUS},
                **({"hunting": row.get("hunting", 0.0)} if wild else {}),
                **({"salt": site.salt} if salt else {}),
                **({"quarry": True} if site.quarry else {}),
                **({"querns_used": row["querns_used"]} if row.get("querns_used") else {}),
                "starter_households": self.starters[cell][0] if cell in newly else 0.0,
            }
            # Rounding leaves a zero unchanged, so zeros skip it.
            snapshots.append(
                {
                    key: round(value, 7) if value and isinstance(value, float) else value
                    for key, value in record.items()
                }
            )
        traffic = {pair(a, b) for a, b in flows}
        self.used.update(traffic)
        self.service_before = traffic
        route_rows = [
            {
                "id": route_id(pair(a, b)),
                "from": a,
                "to": b,
                **{g: flows[a, b].get(g, 0.0) for g in goods if g != "querns" or g in flows[a, b]},
            }
            for a, b in sorted(flows)
        ]
        self.snapshots.append(
            {
                "year": self.year,
                "sites": snapshots,
                "routes": route_rows,
                "mines": [[deposit, place] for deposit, place in sorted(mines.items())],
                **(
                    {
                        "quarries": [
                            [c, place, made]
                            for c, (place, made) in sorted(self.quarry_worked.items())
                        ]
                    }
                    if "quarry" in self.terrain.livelihoods
                    else {}
                ),
                **(
                    {
                        "salt": [
                            [c, place, round(made, 7)]
                            for c, (place, made) in sorted(self.salt_worked.items())
                        ]
                    }
                    if salt
                    else {}
                ),
            }
        )

    def run(self):
        self.terrain.prepare_searches(first=self.terrain.founders)
        try:
            record = self._run()
            # Searches for sites nobody settled are no longer needed. Dropping them
            # frees the workers for any journeys still being traced.
            self.terrain.cancel_searches()
            return self.collect(record)
        finally:
            self.terrain.finish_searches()

    def collect(self, record):
        """Gather any work still running in the background into the finished record."""
        return record

    def _run(self):
        self.capture({}, {}, {}, set(self.people))
        for self.year in YEARS[1:]:
            active = {k: v for k, v in self.people.items() if not v.abandoned}
            environmental, effects = self.terrain.environment(self.year)
            pairs = self.active_pairs(active)
            neighbors = defaultdict(dict)
            for (a, b), (cost, _) in pairs.items():
                neighbors[a][b] = cost
                neighbors[b][a] = cost
            capacity = {key: max_amount for key, (_, max_amount) in pairs.items()}
            flows = defaultdict(lambda: defaultdict(float))
            extracted = defaultdict(float)
            rows = self.base_provisions(active, environmental, effects)
            mines = self.industry(active, rows, neighbors, capacity, flows, extracted)
            peers = self.provisions_trade(active, rows, neighbors, capacity, flows)
            changes = self.expand_fields(active, rows)
            self.decade_trade = capacity, flows, peers
            self.population(active, rows, neighbors, changes)
            for deposit, quantity in extracted.items():
                if self.reserves[deposit] < 0.15 and self.reserves[deposit] + quantity >= 0.15:
                    self.event(
                        "ore_exhausted",
                        deposit=deposit,
                        quantity=quantity,
                        remaining=self.reserves[deposit],
                    )
            self.decade_flows = flows
            newly = self.new_settlements(active, rows, environmental)
            for cell, site in active.items():
                self.roles(cell, site, rows[cell], peers[cell])
            self.capture(rows, flows, mines, set(newly))
            self.ore_changes()
        return {
            "schema": 3,
            "seed": self.terrain.seed,
            "sites": [
                {
                    "id": a,
                    "cell": a,
                    "founded": self.first[a][0],
                    "parent": self.first[a][1],
                    "kind": self.terrain.candidates[a].kind,
                    **({"marginal": True} if self.terrain.candidates[a].marginal else {}),
                    **({"resettlements": self.resettlements[a]} if a in self.resettlements else {}),
                }
                for a in sorted(self.people)
            ],
            "routes": [self.terrain.routes[key] for key in sorted(self.used)],
            "snapshots": self.snapshots,
            "events": self.ledger,
        }
