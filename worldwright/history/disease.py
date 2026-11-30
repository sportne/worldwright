"""Epidemics that travel with trade and people, and a great plague.

Each scheduled epidemic starts at the living place nearest its centre, within its radius,
and spreads along the links places used in the previous decade: trade and service routes,
and the paths of migrants, raiders and refugees. Each link carries it with CONTAGION
chance. One great plague per history arrives at a linked port in a decade between
GREAT_PLAGUE_YEARS, and smaller waves return over the following decades. Plague also
passes between neighbours within NEAR_KM. The trials behind these rules are summarised in
docs/research/record.md.
"""

from collections import defaultdict

import numpy as np
from scipy import ndimage as ndi

from .conflict import ConflictHistory
from .core import pair, rng

CONTAGION = 0.4
# Fen fever: each decade a place this close to marsh or swamp loses this share of households.
AGUE_KM, AGUE = 2, 0.01
# Each place an epidemic reaches after the first loses its severity times this draw.
SPREAD_LOSS = (0.4, 1.0)
GREAT_PLAGUE_YEARS = (600, 900)
NEAR_KM = 12
GREAT = {"chance": 0.8, "near": 0.5, "loss": (0.3, 0.6)}
RECURRENCE = {"chance": 0.6, "near": 0.3, "loss": (0.1, 0.2)}
RECURRENCE_DECADES, RECURRENCE_ODDS = 6, 0.4


class DiseaseHistory(ConflictHistory):
    def __init__(self, terrain):
        low, high = GREAT_PLAGUE_YEARS
        self.great_year = (
            int(rng(terrain.seed, "disease", 0).integers(low // 10, high // 10 + 1)) * 10
        )
        self.waves = []
        self._seen = 0
        self.fen_fever_deaths = 0.0
        wet = terrain.biome.reshape(terrain.height, terrain.width)
        self.ague = (ndi.distance_transform_edt(~np.isin(wet, [11, 12])) <= AGUE_KM).ravel()
        super().__init__(terrain)

    def population(self, active, rows, neighbors, changes):
        for cell, site in active.items():
            if self.ague[cell] and not site.abandoned:
                lost = AGUE * site.households
                site.households -= lost
                self.fen_fever_deaths += lost
        super().population(active, rows, neighbors, changes)

    def links(self, active):
        """Places joined last decade by trade, services, migrants, raiders or refugees."""
        pairs = set(self.service_before) | {pair(f["from"], f["to"]) for f in self.service_flows}
        for e in self.ledger[self._seen :]:
            if e["type"] == "migration":
                pairs.add((e["site"], e["details"]["destination"]))
            elif e["type"] == "raid":
                pairs.update(
                    {(e["site"], e["details"]["raider"]), (e["site"], e["details"]["refuge"])}
                )
        self._seen = len(self.ledger)
        adjacency = defaultdict(set)
        for a, b in pairs:
            if a in active and b in active and a != b:
                adjacency[a].add(b)
                adjacency[b].add(a)
        return adjacency

    def spread(self, start, adjacency, chance, draw, near=None, near_chance=0.0):
        """Places infected from start, in order. Each link, and with near given each
        unlinked neighbour, is tried once."""
        infected, queue, seen = [start], [start], {start}
        while queue:
            x = queue.pop(0)
            linked = adjacency.get(x, set())
            options = [(y, chance) for y in sorted(linked)]
            if near is not None:
                options += [(y, near_chance) for y in near[x] if y not in linked]
            for y, p in options:
                if y not in seen and draw.random() < p:
                    seen.add(y)
                    infected.append(y)
                    queue.append(y)
        return infected

    def base_provisions(self, active, environment, effects):
        adjacency = self.links(active)
        effects = self.outbreaks(active, effects, adjacency)
        return super().base_provisions(active, environment, effects)

    def outbreaks(self, active, effects, adjacency):
        """Replace this decade's scheduled epidemic footprints with spread along links."""
        kept = defaultdict(list)
        for c, items in effects.items():
            kept[c] = [
                (s, w) for s, w in items if not (s["type"] == "epidemic" and s["year"] == self.year)
            ]
        scheduled = [
            s
            for s, _ in self.terrain.shocks_by_year[self.year]
            if s["type"] == "epidemic" and s["year"] == self.year
        ]
        cells = np.array(sorted(active))
        width = self.terrain.width
        for k, shock in enumerate(scheduled):
            if not len(cells):
                break
            y, x = divmod(shock["cell"], width)
            gap = np.hypot(cells // width - y, cells % width - x)
            if gap.min() > shock["radius_km"]:
                continue
            index = int(cells[int(np.argmin(gap))])
            draw = rng(self.terrain.seed, "disease", self.year, k)
            for c in self.spread(index, adjacency, CONTAGION, draw):
                loss = shock["strength"] * (1.0 if c == index else draw.uniform(*SPREAD_LOSS))
                kept[c].append((shock, float(loss)))
        draw = rng(self.terrain.seed, "disease", self.year, 9999)
        since = self.year - self.great_year
        if since == 0:
            self.plague(active, adjacency, kept, draw, "great", GREAT)
        elif 0 < since <= 10 * RECURRENCE_DECADES and draw.random() < RECURRENCE_ODDS:
            self.plague(active, adjacency, kept, draw, "recurrence", RECURRENCE)
        return kept

    def plague(self, active, adjacency, kept, draw, kind, wave):
        """A plague wave arriving at a linked port, drawn by households."""
        ports = [c for c in sorted(active) if self.coastal[c] and adjacency.get(c)]
        if not ports:
            self.waves.append({"year": self.year, "kind": kind, "entry": None, "places": 0})
            return
        cells = np.array(sorted(active))
        y, x = np.divmod(cells, self.terrain.width)
        close = np.hypot(y[:, None] - y, x[:, None] - x) <= NEAR_KM
        np.fill_diagonal(close, False)
        near = {int(c): cells[close[k]].tolist() for k, c in enumerate(cells)}
        weights = np.array([active[c].households for c in ports])
        entry = int(ports[int(draw.choice(len(ports), p=weights / weights.sum()))])
        shock = {"id": f"plague{len(self.waves) + 1}", "type": "plague", "year": self.year}
        lost = 0.0
        infected = self.spread(entry, adjacency, wave["chance"], draw, near, wave["near"])
        for c in infected:
            loss = float(draw.uniform(*wave["loss"]))
            kept[c].append((shock, loss))
            lost += active[c].households * loss
        self.waves.append(
            {
                "year": self.year,
                "kind": kind,
                "entry": entry,
                "places": len(infected),
                "of": len(active),
                "households_lost": lost,
                "share": lost / sum(s.households for s in active.values()),
            }
        )

    def run(self):
        record = super().run()
        record["disease"] = {
            "great_plague_year": self.great_year,
            "plague_waves": self.waves,
            "fen_fever_deaths": self.fen_fever_deaths,
        }
        return record
