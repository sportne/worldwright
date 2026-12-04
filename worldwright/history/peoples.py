"""Peoples: who each place descends from and who it identifies with. Record only.

Each founding group starts a people, and a refuge on marginal ground may start another (see
conflict). Every place carries two shares over those peoples. Descent follows daughter
villages, which copy their sponsor, and migrants, who blend in by household weight. Linked
places within MARRIAGE_COST exchange a share of both each decade through marriage, weighted by
size and nearness; places on marginal ground marry only each other, and other places only
each other. Identity then takes one step towards the local majority, so a minority fades over
about three generations.

Nothing here changes a decision. The trials behind these rules are summarised in
docs/research/record.md.
"""

import numpy as np
from scipy.sparse import csr_matrix

from .founding import ChoiceHistory

# Assimilation strength: a 10% minority fades in about three generations.
ASSIMILATION = 0.4
MARRIAGE_COST = 30
# Each decade 40% of households marry, half of them outside the place, and half of
# those children follow the partner's place.
MARRIAGE_EXCHANGE = 0.4 * 0.5 * 0.5


def assimilate(shares):
    """One conformist step: shares above the average share grow, the rest shrink.

    shares is one place's shares, or one row per place.
    """
    average = (shares * shares).sum(axis=-1, keepdims=True)
    shares = np.clip(shares + ASSIMILATION * shares * (shares - average), 0.0, None)
    return shares / shares.sum(axis=-1, keepdims=True)


def blend(shares, households, arrivals):
    """Mix arriving households into a place's shares by household weight.

    households is the place's size after arrivals. arrivals lists (households, shares).
    """
    total = sum(move for move, _ in arrivals)
    stay = max(0.0, households - total)
    mixed = stay * shares + sum(move * other for move, other in arrivals)
    return mixed / (stay + total)


def marriage_partners(cell, neighbors, live, households, marginal):
    """Linked places within MARRIAGE_COST on the same side of marginal ground, weighted by
    size over travel cost. marginal marks the cells of marginal sites."""
    partners = [
        (b, cost)
        for b, cost in neighbors.get(cell, {}).items()
        if cost <= MARRIAGE_COST and b in live and marginal[b] == marginal[cell]
    ]
    weights = np.array([households[b] / max(cost, 1.0) for b, cost in partners])
    if not partners or weights.sum() <= 0:
        return []
    return list(zip((b for b, _ in partners), weights / weights.sum(), strict=True))


class PeopleHistory(ChoiceHistory):
    def __init__(self, terrain):
        self.descent, self.identity = {}, {}
        self.peoples = len(terrain.founders)
        # Peoples begun at refuges: id, founding place, year, and the place and people fled.
        self.refuge_peoples = []
        self.refuge_born = set()
        super().__init__(terrain)

    def found(self, cell, parent, people, provisions):
        if parent is None:
            start = np.zeros(self.peoples)
            start[self.terrain.founders.index(cell)] = 1.0
            self.descent[cell], self.identity[cell] = start, start.copy()
        else:
            self.descent[cell] = self.descent[parent].copy()
            self.identity[cell] = self.identity[parent].copy()
        return super().found(cell, parent, people, provisions)

    def new_people(self, cell, fled_from):
        """Start a people at a refuge founded by households from fled_from. Returns its id."""
        k = self.peoples
        self.peoples += 1
        for shares in (self.descent, self.identity):
            for place in shares:
                shares[place] = np.append(shares[place], 0.0)
        self.refuge_born.add(k)
        self.refuge_peoples.append(
            {
                "id": k,
                "founder": cell,
                "year": self.year,
                "fled_from": fled_from,
                "people_fled": int(np.argmax(self.identity[fled_from])),
            }
        )
        return k

    def population(self, active, rows, neighbors, changes):
        before = {c: (self.descent[c].copy(), self.identity[c].copy()) for c in active}
        start = len(self.ledger)
        super().population(active, rows, neighbors, changes)
        arriving = {}
        for item in self.ledger[start:]:
            if item["type"] == "migration":
                destination = item["details"]["destination"]
                arriving.setdefault(destination, []).append(
                    (item["details"]["households"], before[item["site"]])
                )
        for cell, arrivals in arriving.items():
            households = self.people[cell].households
            self.descent[cell] = blend(
                before[cell][0], households, [(m, s[0]) for m, s in arrivals]
            )
            self.identity[cell] = blend(
                before[cell][1], households, [(m, s[1]) for m, s in arrivals]
            )
        self.marry(active, neighbors)

    def marry(self, active, neighbors):
        """Exchange shares with marriage partners, then take one assimilation step."""
        live = sorted(c for c, s in active.items() if not s.abandoned)
        if not live:
            return
        index = {c: k for k, c in enumerate(live)}
        households = {c: active[c].households for c in live}
        rows, cols, weights = [], [], []
        for cell in live:
            for b, w in marriage_partners(
                cell, neighbors, index, households, self.terrain.marginal
            ):
                rows.append(index[cell])
                cols.append(index[b])
                weights.append(w)
        partners = csr_matrix((weights, (rows, cols)), shape=(len(live), len(live)))
        married = (np.diff(partners.indptr) > 0)[:, None]
        exchange = MARRIAGE_EXCHANGE * married
        descent = np.array([self.descent[c] for c in live])
        identity = np.array([self.identity[c] for c in live])
        descent = (1 - exchange) * descent + exchange * (partners @ descent)
        identity = (1 - exchange) * identity + exchange * (partners @ identity)
        identity = assimilate(identity)
        for k, cell in enumerate(live):
            self.descent[cell], self.identity[cell] = descent[k], identity[k]

    def capture(self, rows, flows, extracted, newly):
        super().capture(rows, flows, extracted, newly)
        for row in self.snapshots[-1]["sites"]:
            if not row["abandoned"]:
                row["descent"] = [round(v, 4) for v in self.descent[row["id"]].tolist()]
                row["identity"] = [round(v, 4) for v in self.identity[row["id"]].tolist()]

    def run(self):
        record = super().run()
        # People i began as the founding group at founders[i].
        record["peoples"] = [
            {"id": i, "founder": c} for i, c in enumerate(self.terrain.founders)
        ] + self.refuge_peoples
        return record
