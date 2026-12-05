"""Let crowded villages stay, settle nearby, or fund a longer expedition.

A village knows the sites near itself and near the places it has traded with. Islands
become known in three ways. A vessel on a boat trade route may go astray, and its
survivors come ashore on an island; word of the landing reaches home even if they die
out. Coastal towns occasionally send exploring voyages. News of islands then spreads one
trade link per decade. Villages of founding size also scout overland now and then, and
learn of the nearest free site within expedition reach that they did not know.

Island and mainland sites share one rule: the base founding screen and score, extended
past the 57-unit range with an outfitting charge that depends only on route cost.
The seed 9022 trial behind this rule is summarised in docs/research/record.md.
"""

import numpy as np
from scipy import ndimage as ndi

from .core import (
    COHORT,
    FOUNDING_INTERVAL,
    MIN_DISTANCE,
    STORE_CAP,
    TOWN_HOUSEHOLDS,
    covers_setup,
    pair,
    rng,
)
from .services import ServiceHistory

NEAR_LIMIT = 57
FAR_LIMIT = 3 * NEAR_LIMIT
MIN_COST = 9
MIN_FOOD = 13
FOOD_CAP = 34
DRAW_PASS = 1.09
SETUP = 0.6 * COHORT
BASE_CHARGE = 1.6 * COHORT
DRIFT_CHANCE = 0.01
DRIFT_RADIUS = 150
DRIFT_SURVIVORS = (3, 8)
KEEP_AT_HOME = 19
COAST_KM = 5
VOYAGE_CHANCE = 0.02
VOYAGE_KM = 200
SCOUT_HOUSEHOLDS = 28
SCOUT_CHANCE = 0.05
# An abandoned site can be settled again this many years after it was abandoned.
RESETTLE_YEARS = 20
# Cell offsets closer than the minimum settlement spacing.
_SPAN = np.arange(-MIN_DISTANCE, MIN_DISTANCE + 1)
_DY, _DX = (d.ravel() for d in np.meshgrid(_SPAN, _SPAN, indexing="ij"))
_NEAR = _DY**2 + _DX**2 < MIN_DISTANCE**2
SPACING_DY, SPACING_DX = _DY[_NEAR], _DX[_NEAR]


def charge(cost):
    """Provision equivalents a sponsor pays for one group; identical on every landmass."""
    return BASE_CHARGE + SETUP * max(0.0, cost - NEAR_LIMIT) / NEAR_LIMIT


def stores_after_departure(site, debit):
    """A sponsor's stores once a group has left with its charge and the excess has spoiled."""
    return min(site.stocks - debit, STORE_CAP * (site.households - COHORT))


class ChoiceHistory(ServiceHistory):
    def __init__(self, terrain):
        super().__init__(terrain)
        terrain.search_limit = FAR_LIMIT
        land, _ = ndi.label(~terrain.ocean)
        self.land = land.ravel()
        # The mainland is the largest landmass, wherever the founding groups happen to start.
        self.main = int(np.bincount(self.land)[1:].argmax()) + 1
        self.reach = {}
        self.near = {}
        self.partners = {}
        # Sites each place has heard of, from scouting, voyages, landings and trade news.
        self.heard = {}
        self.voyages = []
        self.scouting = []
        self.coastal = (ndi.distance_transform_edt(~terrain.ocean) <= COAST_KM).ravel()
        self.island_sites = terrain.cells[
            (self.land[terrain.cells] != self.main) & ~terrain.marginal[terrain.cells]
        ]
        self.decisions = []
        self.expedition_routes = {}

    def known(self, origin):
        """Sites a village knows within expedition reach.

        These include heard-of sites and sites within ordinary range of the village,
        its trading partners or a heard-of site.

        Returns cell IDs in ascending order, their costs, whether each is on an island,
        and the counts of known sites by band.
        """
        if origin not in self.reach:
            t = self.terrain
            t.connections(origin)
            cells, costs = t.far[origin]
            # Marginal sites are known only to places on marginal ground.
            if not t.marginal[origin]:
                keep = ~t.marginal[cells]
                cells, costs = cells[keep], costs[keep]
            reach = dict(zip(cells.tolist(), costs.tolist(), strict=True))
            self.reach[origin] = self.reach_arrays(reach)
        cells, costs, islands, _, index = self.reach[origin]
        mask = costs <= NEAR_LIMIT
        near = [self.near_mask(p) for p in sorted(self.partners.get(origin, ()))]
        if self.heard.get(origin):
            near.append(self.heard_mask(origin))
        if near:
            mask |= np.logical_or.reduce(near)[index]
        cells, costs, islands = cells[mask], costs[mask], islands[mask]
        counts = {
            "known_nearby": int((costs <= NEAR_LIMIT).sum()),
            "known_longer": int((costs > NEAR_LIMIT).sum()),
            "known_island": int(islands.sum()),
        }
        return cells, costs, islands, counts

    def heard_mask(self, place):
        """Sites a place has heard of and the sites within their ordinary range.

        Heard-of sets only grow, so the mask is kept and each new site is added once.
        """
        cache = self.__dict__.setdefault("_heard_masks", {})
        seen, mask = cache.get(place, (frozenset(), None))
        new = self.heard[place] - seen
        if new:
            parts = [self.near_mask(p) for p in sorted(new)]
            mask = np.logical_or.reduce(parts if mask is None else [mask, *parts])
            mask[np.searchsorted(self.terrain.cells, sorted(new))] = True
            cache[place] = (seen | new, mask)
        return mask

    def near_mask(self, place):
        """Candidate sites within the ordinary founding range of a place, as a mask."""
        if place not in self.near:
            t = self.terrain
            t.connections(place)
            cells, costs = t.far[place]
            mask = np.zeros(len(t.cells), dtype=bool)
            mask[np.searchsorted(t.cells, cells[costs <= NEAR_LIMIT])] = True
            self.near[place] = mask
        return self.near[place]

    def reach_arrays(self, reach):
        cells = np.array(sorted(reach), dtype=np.int64)
        costs = np.array([reach[c] for c in cells.tolist()], dtype=float)
        island = self.land[cells] != self.main
        counts = {
            "known_nearby": int((costs <= NEAR_LIMIT).sum()),
            "known_longer": int((costs > NEAR_LIMIT).sum()),
            "known_island": int(island.sum()),
        }
        return cells, costs, island, counts, np.searchsorted(self.terrain.cells, cells)

    def availability(self, occupied):
        """Grid masks of settled cells and of cells too close to an occupied place."""
        t = self.terrain
        taken = np.zeros(t.size, dtype=bool)
        taken[[c for c in self.people if not self.reopened(c)]] = True
        blocked = np.zeros(t.size, dtype=bool)
        if occupied:
            y, x = np.divmod(np.asarray(occupied, dtype=np.int64), t.width)
            yy, xx = y[:, None] + SPACING_DY, x[:, None] + SPACING_DX
            inside = (yy >= 0) & (yy < t.height) & (xx >= 0) & (xx < t.width)
            blocked[(yy * t.width + xx)[inside]] = True
        return taken, blocked

    def reopened(self, cell):
        """Whether a site was abandoned long enough ago to be settled again."""
        site = self.people.get(cell)
        return (
            site is not None and site.abandoned and self.year - site.abandoned_in >= RESETTLE_YEARS
        )

    def starter_food(self, cell, environment, fields):
        c = self.terrain.candidates[cell]
        start = sum(self.terrain.field_yield[fields]) * environment[cell]
        start += sum(c.pasture.values()) + sum(c.fish.values())
        return float(start)

    def screened(self, site, row):
        if site.households < 28:
            return "fewer than 28 households"
        if site.stocks < BASE_CHARGE:
            return "stores below 12.8"
        if site.abandoned:
            return "abandoned"
        if self.year - site.last_foundation < FOUNDING_INTERVAL:
            return "founding cooldown"
        if row["inundated"]:
            return "inundated"
        if site.households - COHORT < 19:
            return "too few would remain"
        if site.households < 0.76 * row["jobs"] and site.households < 0.75 * row["net_food"]:
            return "ample food and work at home"
        return None

    def options(self, active, rows, environment, occupied):
        """Evaluate every known site for every sponsor under one rule for all landmasses."""
        choice, sponsors = [], {}
        screen_counts = {}
        taken, blocked = self.availability(occupied)
        self._taken, self._blocked = taken, blocked
        self.partners = {}
        for a, b in sorted(self.used | self.service_routes_used):
            self.partners.setdefault(a, set()).add(b)
            self.partners.setdefault(b, set()).add(a)
        for a, site in sorted(active.items()):
            row = rows[a]
            reason = self.screened(site, row)
            if reason:
                screen_counts[reason] = screen_counts.get(reason, 0) + 1
                continue
            home = row["net_food"] / site.households
            record = {
                "sponsor": a,
                "households": site.households,
                "stores": site.stocks,
                "net_food": row["net_food"],
                "jobs": row["jobs"],
                "home_food_per_household": home,
                "rejections": {},
                "best_nearby": None,
                "best_longer": None,
                "best_island": None,
            }
            sponsors[a] = record
            cells, costs, islands, counts = self.known(a)
            record.update(counts)
            close = costs < MIN_COST
            settled = taken[cells] & ~close
            crowded = blocked[cells] & ~close & ~settled
            for reason, mask in (
                ("closer than 9 units", close),
                ("occupied", settled),
                ("too close to an occupied place", crowded),
            ):
                if mask.any():
                    record["rejections"][reason] = int(mask.sum())
            # Only free sites can found a village, so only they are scored.
            for i in np.flatnonzero(~(close | settled | crowded)).tolist():
                b, cost, island = int(cells[i]), float(costs[i]), bool(islands[i])
                band = "nearby" if cost <= NEAR_LIMIT else "longer"
                option = {"destination": b, "cost": cost, "band": band, "island": island}
                failed = None
                fields, setup = self.starter_setup(b)
                food = self.starter_food(b, environment, fields)
                option["starter_food"] = food
                if food < MIN_FOOD:
                    failed = "starter food below 13"
                if failed is None:
                    draw = float(
                        rng(self.terrain.seed, "founding", self.year, a, b).uniform(0.65, 1.35)
                    )
                    fit = min(food, FOOD_CAP) * draw / (11 + cost)
                    option.update(
                        draw=draw,
                        score=fit,
                        charge=charge(cost),
                        setup_cost=setup,
                        settler_food_per_household=min(food, FOOD_CAP) / COHORT,
                    )
                    if draw < DRAW_PASS:
                        failed = "founding draw below 1.09"
                    if failed is None and site.stocks < option["charge"]:
                        failed = "cannot fund the journey"
                    elif failed is None and not covers_setup(
                        stores_after_departure(site, option["charge"]) + COHORT, setup
                    ):
                        failed = "cannot fund site setup"
                    elif failed is None and option["settler_food_per_household"] <= home:
                        failed = "no better than staying"
                option["status"] = failed or "qualifies"
                if failed:
                    record["rejections"][failed] = record["rejections"].get(failed, 0) + 1
                else:
                    choice.append((-option["score"], a, b, cost))
                    key = f"best_{band}"
                    if record[key] is None or option["score"] > record[key]["score"]:
                        record[key] = option
                if island and "score" in option:
                    best = record["best_island"]
                    if best is None or option["score"] > best.get("score", -1):
                        record["best_island"] = option
                elif island and record["best_island"] is None:
                    record["best_island"] = option
        return choice, sponsors, screen_counts

    def allocate(self, proposals, rows, environment):
        sent, newly, chosen = set(), [], []
        claims = set(self.claims)
        for _, a, b, cost in sorted(proposals):
            if (
                a in sent
                or (b in self.people and not self.reopened(b))
                or b in newly
                or any(self.terrain.dist(b, other) < MIN_DISTANCE for other in newly)
            ):
                continue
            # Higher-ranked departures may have claimed the same starter fields.
            fields, setup = self.starter_setup(b, claims=claims)
            home = self.people[a]
            food = self.starter_food(b, environment, fields)
            if (
                not covers_setup(stores_after_departure(home, charge(cost)) + COHORT, setup)
                or food < MIN_FOOD
                or min(food, FOOD_CAP) / COHORT <= rows[a]["net_food"] / home.households
            ):
                continue
            claims.update(fields)
            newly.append(b)
            sent.add(a)
            chosen.append((a, b, cost))
        return chosen

    def spread_news(self):
        """Each place learns the islands its trading partners had heard of last decade."""
        partners = {}
        for a, b in self.used | self.service_routes_used:
            partners.setdefault(a, set()).add(b)
            partners.setdefault(b, set()).add(a)
        previous = {place: set(sites) for place, sites in self.heard.items() if sites}
        for place, sites in previous.items():
            for other in partners.get(place, ()):
                if other in self.people:
                    self.heard.setdefault(other, set()).update(sites)

    def explore(self, active):
        """Coastal towns occasionally send a voyage that finds an island they had not heard of."""
        t = self.terrain
        iy, ix = np.divmod(self.island_sites, t.width)
        for cell, site in sorted(active.items()):
            if site.households < TOWN_HOUSEHOLDS or not self.coastal[cell]:
                continue
            if rng(t.seed, "explore", self.year, cell).random() >= VOYAGE_CHANCE:
                continue
            heard = self.heard.setdefault(cell, set())
            cy, cx = divmod(cell, t.width)
            gap = np.hypot(iy - cy, ix - cx)
            found = None
            for i in np.lexsort((self.island_sites, gap)).tolist():
                if gap[i] > VOYAGE_KM:
                    break
                if int(self.island_sites[i]) not in heard:
                    found = int(self.island_sites[i])
                    break
            if found is not None:
                heard.add(found)
            self.voyages.append({"year": self.year, "from": cell, "found": found})
            self.event("exploring_voyage", cell, found=found)

    def scout(self, active, environment, occupied):
        """Villages of founding size occasionally scout overland for a site they did not know.

        A party learns of the cheapest free site within expedition reach that could feed
        settlers. The place then knows the sites near it, and the news spreads like island
        news.
        """
        t = self.terrain
        taken, blocked = self.availability(occupied)
        for cell, site in sorted(active.items()):
            if site.abandoned or site.households < SCOUT_HOUSEHOLDS:
                continue
            if rng(t.seed, "scout", self.year, cell).random() >= SCOUT_CHANCE:
                continue
            known = set(self.known(cell)[0].tolist())
            cells, costs = self.reach[cell][0], self.reach[cell][1]
            found = None
            for i in np.argsort(costs, kind="stable").tolist():
                c = int(cells[i])
                if taken[c] or blocked[c] or c in known:
                    continue
                fields, _ = self.starter_setup(c)
                if self.starter_food(c, environment, fields) >= MIN_FOOD:
                    found = c
                    break
            if found is not None:
                self.heard.setdefault(cell, set()).add(found)
            self.scouting.append({"year": self.year, "from": cell, "found": found})
            self.event("scouting_party", cell, found=found)

    def new_settlements(self, active, rows, environment):
        occupied = tuple(s for s, place in self.people.items() if not place.abandoned)
        self.scout(active, environment, occupied)
        self.spread_news()
        self.explore(active)
        choice, sponsors, screen_counts = self.options(active, rows, environment, occupied)
        choice_pick = self.allocate(choice, rows, environment)
        winners = {a: (b, cost) for a, b, cost in choice_pick}
        for a, record in sponsors.items():
            if a in winners:
                b, cost = winners[a]
                band = "nearby" if cost <= NEAR_LIMIT else "longer"
                record["choice"] = band
                record["destination"] = b
                record["why"] = (
                    "highest-scoring qualifying pair still available after higher-ranked "
                    "departures that decade"
                )
            else:
                record["choice"] = "stay"
                qualifying = record["best_nearby"] or record["best_longer"]
                record["why"] = (
                    "no site still qualified after higher-ranked departures that decade"
                    if qualifying
                    else "no known site passed all tests"
                )
        self.decisions.append(
            {
                "year": self.year,
                "screen_failures": screen_counts,
                "sponsors": list(sponsors.values()),
                "choice_departures": [list(p) for p in choice_pick],
            }
        )

        newly = []
        departures = []
        for a, b, cost in choice_pick:
            site, row = self.people[a], rows[a]
            debit = charge(cost)
            before = {"households": site.households, "stores": site.stocks}
            site.households -= COHORT
            site.stocks -= debit
            site.last_foundation = self.year
            row["founders_out"] += COHORT
            row["foundation_cost"] += debit
            # Stores the smaller village cannot keep spoil before it pays for the new site.
            spoiled = 0.0
            if site.stocks > STORE_CAP * site.households:
                spoiled = site.stocks - STORE_CAP * site.households
                row["food_spoiled"] += spoiled
                site.stocks = STORE_CAP * site.households
            self.found(b, a, COHORT, COHORT)
            setup = self.ledger[-1]["details"].get("setup_paid_by_sponsor", 0.0)
            row["foundation_cost"] += setup
            newly.append(b)
            landmass = int(self.land[b])
            band = "nearby" if cost <= NEAR_LIMIT else "longer"
            key = f"founding-{self.year}-{a}-{b}"
            self.expedition_routes[key] = self.terrain.trace(a, b, cost)
            self.ledger[-1]["details"].update(route=key, route_cost=cost)
            if band == "longer":
                self.ledger[-1]["details"]["cause"] = "funded longer expedition"
            elif landmass != self.main:
                self.ledger[-1]["details"]["cause"] = "nearby island"
            departures.append(
                {
                    "sponsor": a,
                    "destination": b,
                    "cost": cost,
                    "band": band,
                    "island": landmass != self.main,
                    "landmass": landmass,
                    "route": key,
                    "households_before": before["households"],
                    "stores_before": before["stores"],
                    "charge": debit,
                    "site_setup_paid": setup,
                    "landing_provisions": float(COHORT),
                    "setup_and_outfitting": debit - COHORT,
                    "spoiled_after_departure": spoiled,
                    "households_after": site.households,
                    "stores_after": site.stocks,
                }
            )
        departures.extend(self.drift_landings(rows, newly, environment))
        self.decisions[-1]["departures"] = departures
        return newly

    def drift_landings(self, rows, newly, environment):
        """Survivors of vessels that go astray on boat trade routes settle a nearby island."""
        t = self.terrain
        sent = {}
        for (a, b), goods in self.decade_flows.items():
            key = pair(a, b)
            if t.routes[key]["boat"]:
                totals = sent.setdefault(key, {})
                totals[a] = totals.get(a, 0.0) + sum(goods.values())
        landed = []
        for key in sorted(sent):
            draw = rng(t.seed, "drift", self.year, *key)
            if draw.random() >= DRIFT_CHANCE:
                continue
            survivors = int(draw.integers(DRIFT_SURVIVORS[0], DRIFT_SURVIVORS[1] + 1))
            sender = max(sent[key].items(), key=lambda item: (item[1], -item[0]))[0]
            home = self.people[sender]
            if home.households - survivors < KEEP_AT_HOME:
                continue
            site = self.drift_site(t.routes[key]["boat"], newly, environment, home.stocks)
            if site is None:
                continue
            provisions = min(float(survivors), home.stocks)
            before = {"households": home.households, "stores": home.stocks}
            home.households -= survivors
            home.stocks -= provisions
            rows[sender]["founders_out"] += survivors
            rows[sender]["foundation_cost"] += provisions
            self.found(site, sender, survivors, provisions)
            setup = self.ledger[-1]["details"].get("setup_paid_by_sponsor", 0.0)
            rows[sender]["foundation_cost"] += setup
            self.ledger[-1]["details"].update(cause="drift landing", route=t.routes[key]["id"])
            newly.append(site)
            # Word of the island reaches home even if the group dies out.
            self.heard.setdefault(sender, set()).add(site)
            landed.append(
                {
                    "sponsor": sender,
                    "destination": site,
                    "cost": t.routes[key]["cost"],
                    "band": "drift",
                    "route": t.routes[key]["id"],
                    "island": True,
                    "landmass": int(self.land[site]),
                    "households_before": before["households"],
                    "stores_before": before["stores"],
                    "charge": provisions,
                    "site_setup_paid": setup,
                    "landing_provisions": provisions,
                    "setup_and_outfitting": 0.0,
                    "spoiled_after_departure": 0.0,
                    "households_after": home.households,
                    "stores_after": home.stocks,
                }
            )
        return landed

    def drift_site(self, boat, newly, environment, budget):
        """The free island site nearest a boat leg, within the drift radius."""
        t = self.terrain
        islands = t.cells[(self.land[t.cells] != self.main) & ~t.marginal[t.cells]]
        free = islands[~self._taken[islands] & ~self._blocked[islands]]
        if not free.size:
            return None
        fy, fx = np.divmod(free, t.width)
        by, bx = np.divmod(np.asarray(boat, dtype=np.int64), t.width)
        gap = np.sqrt(((fy[:, None] - by) ** 2 + (fx[:, None] - bx) ** 2).min(axis=1))
        for i in np.lexsort((free, gap)).tolist():
            cell = int(free[i])
            if gap[i] > DRIFT_RADIUS:
                break
            if any(t.dist(cell, o) < MIN_DISTANCE for o in newly):
                continue
            if not covers_setup(budget, self.minimum_site_setup_cost(cell)):
                continue
            fields, _ = self.starter_setup(cell, budget=budget)
            if self.starter_food(cell, environment, fields) >= MIN_FOOD:
                return cell
        return None

    def collect(self, record):
        for key, route in self.expedition_routes.items():
            if hasattr(route, "result"):
                route = route.result()
            self.expedition_routes[key] = {**route, "id": key}
        return super().collect(record)

    def run(self):
        record = super().run()
        record["founding_choice"] = {
            "mainland_landmass": self.main,
            # Each decision's departures; the sponsors' options are not kept.
            "decisions": [
                {"year": d["year"], "departures": d["departures"]} for d in self.decisions
            ],
            "expedition_routes": [
                self.expedition_routes[k] for k in sorted(self.expedition_routes)
            ],
        }
        return record
