"""Decadal settlement growth, population and census records."""

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np

from ..travel import pair, route_id
from .rules import (  # noqa: F401 - historically importable from history.core
    BOG_REGROWTH,
    BRINE_BLOCK,
    BRINE_CHANCE,
    BRINE_GRADE,
    BRINE_HEIGHT,
    BRINE_SEA,
    CENSUS,
    CITY_HOUSEHOLDS,
    CLEAR_WOODLAND,
    CLEAR_WOODLAND_WORK,
    COHORT,
    DEEP_STOCK,
    DEEP_YIELD,
    FOOD_PER_FIELD,
    FOUNDER_DISTANCE,
    FOUNDING_INTERVAL,
    GEOGRAPHY_LAYERS,
    LIVELIHOODS,
    MARGINAL_FOOD,
    MARGINAL_GRADE,
    MIN_DISTANCE,
    MIN_SHIPMENT,
    MIN_VIABLE_HOUSEHOLDS,
    PAN_GRADE,
    PAN_HEIGHT,
    PROSPECT_CHANCE,
    RADIUS,
    RANGE_KM,
    RNG_CHANNELS,
    ROUTE_LIMIT,
    SALT_HOUSEHOLDS,
    SALT_KINDS,
    SALT_LAKE_KM2,
    SALT_LAKE_MOISTURE,
    SALT_LEGS,
    SALT_PER_CATCH,
    SALT_PER_HERD,
    SALT_PER_HOUSEHOLD,
    SALT_REACH,
    SALT_WORKS,
    SHORE_FOOD,
    SOLAR_C,
    SOLAR_MOISTURE,
    START_FIELDS,
    STORE_CAP,
    TILE,
    TOWN_HOUSEHOLDS,
    WELL_COST,
    WELL_HOUSEHOLDS,
    WILD_FOOD,
    WILD_MIN_C,
    YEARS,
)
from .terrain import Candidate, Terrain, rng  # noqa: F401 - public compatibility imports
from .trade import Trade


def clipped(value, lower, upper):
    return max(lower, min(upper, value))


def covers_setup(provisions, cost):
    """Allow for roundoff when provisions are split between sponsor and settlers."""
    return cost - provisions <= 1e-9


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


class History(Trade):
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
