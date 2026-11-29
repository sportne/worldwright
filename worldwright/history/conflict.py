"""Raids between peoples by crowded frontier villages.

A village that passes every founding screen but finds no site may raid the nearest place
of another majority people within RAID_COST. A fifth of its households form the party.
A successful raid kills defenders, sends some of the rest to the nearest place of their
own people and takes half the stores. A raid that leaves a hamlet seizes it for eight of
the raiders' households, and a small place raided twice within FLIGHT_YEARS flees whole
to a larger place of its own people. The trials behind these rules are summarised in
docs/research/record.md.
"""

import numpy as np

from .core import COHORT, rng
from .peoples import PeopleHistory, blend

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


class ConflictHistory(PeopleHistory):
    def __init__(self, terrain):
        self.won = {}
        self._majority = {}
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
        blocked = sorted(
            s["sponsor"] for s in self.decisions[-1]["sponsors"] if s["choice"] == "stay"
        )
        raided = set()
        for a in blocked:
            if self.people[a].abandoned:
                continue
            own = self.majority(a)
            targets = sorted(
                (cost, b)
                for b, cost in self.terrain.connections(a).items()
                if cost <= RAID_COST
                and self.live(b)
                and b not in raided
                and self.majority(b) != own
                and self.may_raid(a, b)
            )
            if not targets:
                continue
            draw = rng(self.terrain.seed, "raid", self.year, a)
            chance = RAID_CHANCE * (2 if environment[a] < DROUGHT else 1)
            if draw.random() >= chance:
                continue
            cost, b = targets[0]
            raided.add(b)
            self.raid(a, b, draw)
        return newly

    def raid(self, a, b, draw):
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
                refuge = self.move(b, fled, self.refuge(b))
                self.seize(a, b, raider.households - raiders_killed)
            elif target.households < FLIGHT_HOUSEHOLDS and earlier:
                outcome, fled = "fled", target.households
                refuge = self.move(b, fled, self.refuge(b, larger=True) or self.refuge(b))
                self.abandon(b)
            else:
                outcome, fled = "raided", FLEE_ON_SUCCESS * target.households
                refuge = self.move(b, fled, self.refuge(b))
        else:
            killed = KILLED_ON_FAILURE * target.households
            target.households -= killed
            raiders_killed = PARTY_KILLED_ON_FAILURE * party
        raider.households -= raiders_killed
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
        )

    def refuge(self, cell, larger=False):
        """The nearest living place of the same majority people within route reach."""
        own, size = self.majority(cell), self.people[cell].households
        options = sorted(
            (cost, b)
            for b, cost in self.terrain.connections(cell).items()
            if self.live(b)
            and self.majority(b) == own
            and (not larger or self.people[b].households > size)
        )
        return options[0][1] if options else None

    def move(self, cell, households, refuge):
        """Send households from a raided place to a refuge, blending their shares there.

        With no refuge they leave the region.
        """
        self.people[cell].households -= households
        if refuge is not None:
            place = self.people[refuge]
            place.households += households
            for shares in (self.descent, self.identity):
                shares[refuge] = blend(
                    shares[refuge], place.households, [(households, shares[cell])]
                )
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
        self.descent[b], self.identity[b] = self.descent[a].copy(), self.identity[a].copy()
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
