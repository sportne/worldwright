"""Raids between peoples by crowded frontier villages.

A village that passes every founding screen but finds no site may raid the nearest place
of another majority people within RAID_COST. A fifth of its households form the party.
A successful raid kills defenders, sends some of the rest to the nearest place of their
own people and takes half the stores. A raid that leaves a hamlet seizes it for eight of
the raiders' households, and a small place raided twice within FLIGHT_YEARS flees whole.

Households leaving a seized or fleeing place found a refuge at the nearest free site, ordinary
or marginal, beyond RAID_COST of a place held by another people at the time of flight,
including the place they leave if it is seized. Households that cannot pay for a refuge's
well dig it themselves, at the cost of a lean first decade. A refuge on marginal ground takes a
refuge-born people: that of the nearest such place within MARRIAGE_COST, or else a new one.
With no such site they go to the nearest place of their own people, a larger one if their
place fled.

Every raid gives the place raided a grievance against the raider for GRIEVANCE_YEARS, held by
the place its households fled to if it was seized or fled. Each decade, after the frontier
raids, a grievance is settled with SETTLE_CHANCE, the raider repaying its plunder up to its
available stores. Otherwise a place may raid the raider of its oldest grievance with
REVENGE_CHANCE, whether or not it is crowded. Revenge that succeeds ends the grievance, and
every revenge raid gives its target a grievance in turn. The chain of raids from one frontier
raid is a feud. The trials behind these rules are summarised in docs/research/record.md.
"""

import numpy as np

from .core import covers_setup
from .peoples import MARRIAGE_COST, PeopleHistory
from .rules import COHORT, WELL_COST

RAID_CHANCE = 0.10
# A harvest multiplier below this doubles the chance of a raid.
DROUGHT = 0.85
RAID_COST = 30
# Defenders' advantage: a raid succeeds with probability A / (A + DEFENCE * D).
DEFENCE = 1.5
PARTY_SHARE = 0.2
KILLED_ON_SUCCESS, FLEE_ON_SUCCESS, PLUNDER = 0.10, 0.25, 0.5
KILLED_ON_FAILURE = 0.02
PARTY_KILLED_ON_SUCCESS, PARTY_KILLED_ON_FAILURE = 0.05, 0.20
SEIZE_HOUSEHOLDS = 12
FLIGHT_HOUSEHOLDS = 30
FLIGHT_YEARS = 30
# A grievance lasts a generation. About half of those that can be pursued lead to revenge,
# as in the Icelandic sagas, and settlement ends about two fifths.
GRIEVANCE_YEARS, REVENGE_CHANCE, SETTLE_CHANCE = 30, 0.2, 0.15


class ConflictHistory(PeopleHistory):
    def __init__(self, terrain):
        self.won = {}
        self._majority = {}
        # holder -> {raiding place: [year, feud, plunder]}
        self.grievances, self.feud_count = {}, 0
        self.refuges = []
        super().__init__(terrain)

    def majority(self, cell):
        if cell not in self._majority:
            self._majority[cell] = int(np.argmax(self.identity[cell]))
        return self._majority[cell]

    def live(self, cell):
        return cell in self.people and not self.people[cell].abandoned

    def may_raid(self, a, b):
        """Whether village a may raid place b, beyond being a living foreign neighbour."""
        return True

    def new_settlements(self, active, rows, environment):
        newly = super().new_settlements(active, rows, environment)
        self._majority = {}
        self.refuges = []
        blocked = sorted(
            s["sponsor"] for s in self.decisions[-1]["sponsors"] if s["choice"] == "stay"
        )
        raided = set()
        for a in blocked:
            if self.people[a].abandoned:
                continue
            own = self.majority(a)
            target = min(
                (
                    (cost, b)
                    for b, cost in self.raid_reach(a).items()
                    if self.live(b)
                    and b not in raided
                    and self.majority(b) != own
                    and self.may_raid(a, b)
                ),
                default=None,
            )
            if target is None:
                continue
            draw = self.terrain.rng("raid", self.year, a)
            chance = RAID_CHANCE * (2 if environment[a] < DROUGHT else 1)
            if draw.random() >= chance:
                continue
            cost, b = target
            raided.add(b)
            self.raid(a, b, draw)
        self.feuds()
        return list(newly) + self.refuges

    def feuds(self):
        """Settle or avenge grievances. A place raids at most once a decade, and is raided at most
        once."""
        raided, raiders = set(), set()
        for e in reversed(self.ledger):
            if e["year"] != self.year:
                break
            if e["type"] == "raid":
                raided.add(e["site"])
                raiders.add(e["details"]["raider"])
        for holder in sorted(self.grievances):
            items = self.grievances[holder]
            for target in sorted(items, key=lambda t: (items[t][0], t)):
                if (
                    self.year - items[target][0] > GRIEVANCE_YEARS
                    or not self.live(holder)
                    or not self.live(target)
                    or self.majority(holder) == self.majority(target)
                    or not self.may_raid(holder, target)
                ):
                    del items[target]
            if items:
                draw = self.terrain.rng("revenge", self.year, holder, 1)
                for target in sorted(items):
                    if draw.random() < SETTLE_CHANCE:
                        payer = self.people[target]
                        _, feud, plunder = items.pop(target)
                        paid = min(plunder, max(0.0, payer.stocks))
                        payer.stocks -= paid
                        self.people[holder].stocks += paid
                        self.event("feud_settled", holder, raider=target, feud=feud, paid=paid)
            if not items:
                del self.grievances[holder]
                continue
            if holder in raiders:
                continue
            connections = self.terrain.connections(holder)
            options = [
                t
                for t in sorted(items, key=lambda t: (items[t][0], t))
                if items[t][0] < self.year
                and connections.get(t, float("inf")) <= RAID_COST
                and t not in raided
            ]
            if not options:
                continue
            draw = self.terrain.rng("revenge", self.year, holder)
            if draw.random() >= REVENGE_CHANCE:
                continue
            target = options[0]
            outcome = self.raid(holder, target, draw, feud=items[target][1])
            raided.add(target)
            raiders.add(holder)
            if outcome != "repelled":
                self.grievances.get(holder, {}).pop(target, None)

    def raid(self, a, b, draw, feud=None):
        """Raid place b from village a, as part of feud if this is revenge. Returns the outcome."""
        raider, target = self.people[a], self.people[b]
        success = bool(
            draw.random() < raider.households / (raider.households + DEFENCE * target.households)
        )
        party = PARTY_SHARE * raider.households
        fled, plunder, refuge, outcome = 0.0, 0.0, None, "repelled"
        if success:
            killed = KILLED_ON_SUCCESS * target.households
            target.households -= killed
            raiders_killed = PARTY_KILLED_ON_SUCCESS * party
            plunder = PLUNDER * target.stocks
            target.stocks -= plunder
            raider.stocks += plunder
            earlier = [y for y in self.won.get(b, []) if self.year - y <= FLIGHT_YEARS]
            self.won.setdefault(b, []).append(self.year)
            if target.households <= SEIZE_HOUSEHOLDS:
                outcome, fled = "seized", target.households
                refuge = self.flee(b, fled, seized_by=a)
                self.seize(a, b, raider.households - raiders_killed)
            elif target.households < FLIGHT_HOUSEHOLDS and earlier:
                outcome, fled = "fled", target.households
                refuge = self.flee(b, fled, larger=True)
                self.abandon(b)
            else:
                outcome, fled = "raided", FLEE_ON_SUCCESS * target.households
                refuge = self.move(b, fled, self.refuge(b))
        else:
            killed = KILLED_ON_FAILURE * target.households
            target.households -= killed
            raiders_killed = PARTY_KILLED_ON_FAILURE * party
        raider.households -= raiders_killed
        revenge = feud is not None
        if not revenge:
            self.feud_count += 1
            feud = self.feud_count
        self.event(
            "raid",
            b,
            raider=a,
            outcome=outcome,
            killed=killed,
            raiders_killed=raiders_killed,
            fled=fled,
            refuge=refuge,
            plunder=plunder,
            feud=feud,
            revenge=revenge,
        )
        holder = b if outcome in ("raided", "repelled") else refuge
        if holder is not None:
            self.grievances.setdefault(holder, {})[a] = [self.year, feud, plunder]
        return outcome

    def refuge(self, cell, larger=False):
        """The nearest living place of the same majority people within route reach."""
        own, size = self.majority(cell), self.people[cell].households
        nearest = min(
            (
                (cost, b)
                for b, cost in self.terrain.connections(cell).items()
                if self.live(b)
                and self.majority(b) == own
                and (not larger or self.people[b].households > size)
            ),
            default=None,
        )
        return nearest and nearest[1]

    def refuge_site(self, cell, seized_by=None):
        """The nearest free site from cell that no living place of another people can raid."""
        occupied = [c for c, s in self.people.items() if not s.abandoned]
        taken, blocked = self.availability(occupied)
        own = self.majority(cell)
        exposed = set()
        for p in occupied:
            occupant = seized_by if p == cell and seized_by is not None else p
            if self.majority(occupant) != own:
                exposed.update(self.raid_reach(p))
        nearest = min(
            (
                (cost, s)
                for s, cost in self.terrain.connections(cell).items()
                if not taken[s] and not blocked[s] and s not in exposed
            ),
            default=None,
        )
        return nearest and nearest[1]

    def raid_reach(self, place):
        """Sites within raiding range of a place and their travel costs, which never change."""
        cache = self.__dict__.setdefault("_raid_reach", {})
        if place not in cache:
            cache[place] = {
                x: cost for x, cost in self.terrain.connections(place).items() if cost <= RAID_COST
            }
        return cache[place]

    def flee(self, cell, households, larger=False, seized_by=None):
        """Households leaving a seized or fleeing place found a refuge, or else join their people.

        Returns the place they went to, if any.
        """
        site = self.refuge_site(cell, seized_by)
        if site is None:
            refuge = self.refuge(cell, larger=True) if larger else None
            if refuge is None:
                refuge = self.refuge(cell)
            return self.move(cell, households, refuge)
        home = self.people[cell]
        provisions = min(float(households), max(0.0, home.stocks))
        home.households -= households
        home.stocks -= provisions
        if self.terrain.candidates[site].kind == "well" and not covers_setup(
            max(0.0, home.stocks) + provisions, WELL_COST
        ):
            self.digging = site
        try:
            self.found(site, cell, households, provisions)
        finally:
            self.digging = None
        self.refuges.append(site)
        if self.terrain.marginal[site]:
            kin = sorted(
                (cost, p)
                for p, cost in self.terrain.connections(site).items()
                if p != site
                and self.live(p)
                and cost <= MARRIAGE_COST
                and self.majority(p) in self.refuge_born
            )
            people = self.majority(kin[0][1]) if kin else self.new_people(site, cell)
            self.identity[site] = np.eye(self.peoples)[people]
            self._majority = {}
        return site

    def move(self, cell, households, refuge):
        """Send households from a raided place to a refuge, blending their shares there.

        With no refuge they leave the region.
        """
        self.people[cell].households -= households
        if refuge is not None:
            self.people[refuge].households += households
            self.mix_arrivals({refuge: [(cell, households)]})
            self._majority.pop(refuge, None)
        return refuge

    def seize(self, a, b, raiders_left):
        raider, target = self.people[a], self.people[b]
        before = self.majority(b)
        settlers = min(COHORT, raiders_left)
        raider.households -= settlers
        target.households = settlers
        target.weak = 0
        target.previous_households = target.previous_peak = settlers
        self.inherit_households(b, a)
        self._majority.pop(b, None)
        self.event("place_seized", b, raider=a, settlers=settlers, people_before=before)

    def abandon(self, cell):
        site = self.people[cell]
        site.households = 0.0
        site.abandoned = True
        site.abandoned_in = self.year
        self.claims.difference_update(site.fields)
        site.fields.clear()
        self.event("settlement_abandoned", cell, cause="flight after repeated raids")
