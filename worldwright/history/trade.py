"""Production, barter and freight in the settlement economy."""

import heapq
import itertools
from collections import defaultdict

from ..travel import pair
from .rules import (
    MIN_SHIPMENT,
    SALT_HOUSEHOLDS,
    SALT_KINDS,
    SALT_LEGS,
    SALT_PER_CATCH,
    SALT_PER_HERD,
    SALT_PER_HOUSEHOLD,
)


class Trade:
    """Fill orders against the resources, workers and route capacity available each decade."""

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

        def ore_available(ore_site, deposit, shop):
            effort = 1 / self.ore_yield[deposit] + neighbors[ore_site].get(shop, 0.0) / 74
            amount = min(self.reserves[deposit], rows[ore_site]["labor"] / effort)
            if ore_site != shop:
                amount = min(amount, capacity[pair(ore_site, shop)])
            return effort, amount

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
                _, ore_limit = ore_available(ore_site, deposit, shop)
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
                ore_effort, ore_limit = ore_available(ore_site, deposit, shop)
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
                    ore_yield = self.ore_yield[deposit]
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
        self.deliver_food(rows, neighbors, capacity, flows, peers, available, extra, orders)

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
        self.deliver_food(
            rows,
            neighbors,
            capacity,
            flows,
            peers,
            available,
            requested,
            orders,
            supplier_shares=(0.73, 1.0),
        )
        return peers

    def deliver_food(
        self,
        rows,
        neighbors,
        capacity,
        flows,
        peers,
        available,
        requested,
        orders,
        supplier_shares=(None,),
    ):
        """Book food, freight and labour together. A capped round limits each seller's
        share of a buyer's original order. Salt makers use one uncapped round."""
        original = requested.copy()
        orders.sort()
        for share in supplier_shares:
            for _, seller, buyer in orders:
                if requested[buyer] <= MIN_SHIPMENT or available[seller] <= MIN_SHIPMENT:
                    continue
                row = rows[seller]
                route = pair(seller, buyer)
                labor = 0.019 + neighbors[seller][buyer] / 650
                amount = min(
                    requested[buyer], available[seller], capacity[route], row["labor"] / labor
                )
                if share is not None:
                    amount = min(amount, original[buyer] * share - peers[buyer].get(seller, 0.0))
                if self.send(flows, "food", seller, buyer, amount):
                    row["exports"] += amount
                    rows[buyer]["imports"] += amount
                    row["labor"] -= labor * amount
                    row["hauling"] += labor * amount
                    available[seller] -= amount
                    requested[buyer] -= amount
                    capacity[route] -= amount
                    peers[buyer][seller] = peers[buyer].get(seller, 0.0) + amount
