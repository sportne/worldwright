"""Polities: chiefdoms, city-states, kingdoms and empires.

Every place belongs to a polity with a capital. Each decade a polity's structure is rebuilt
from its places. The capital, and in a kingdom each provincial seat, governs a district of
the polity's places within DISTRICT_COST travel units, about half a day, in at most two
levels of SPAN places each. If the capital is a town, every other town in the polity
becomes a seat, linked to the capital or to another seat within SEAT_COST, about a day.
Places that fit nowhere break away. In a polity with seats, districts reach LONG_REACH,
about three-quarters of a day. When a polity takes or receives the submission of a whole
neighbour of two or more places, the neighbour's capital becomes a vassal seat, whatever
its households, and keeps governing its district. A single place taken joins as an ordinary
place. Each place passes a share THETA of its households and the tribute it
receives to its superior, and a polity's power is its capital's total.

Each decade a ruler may die, which in a chiefdom always lets subordinates break away and
in a kingdom does so only in a succession crisis. Subordinates may secede. A polity under
pressure, with a blocked village or a much weaker neighbour, may attack its weakest
neighbour in stages, after Gavrilets, Anderson & Turchin (2010), with odds by power squared.
A neighbour SUBMIT_RATIO times weaker submits without battle. Battles kill people only at the
place attacked and the attacker's places near it. Places of one polity do not raid
each other. The trials behind these rules are summarised in docs/research/record.md.

Rulers are recorded, never decided: nothing in the record changes an outcome or draws a number
(docs/political-memory.md). A place's reign begins when it heads a polity with
subordinates. A reign ends when its ruler dies by that draw, when the capital is conquered or
submits, when it falls, abandoned or seized, or at a census when the capital heads no place but
itself: it is diminished, and a new house begins if it heads subordinates again. An heir
continues the house. A succession crisis in which some place breaks away makes the next reign
contested; the house keeps the capital while each breakaway of two or more places starts a cadet
house. A crisis that leaves the capital no other place crowns no one there, but the seat keeps
its house, restored when the capital heads subordinates again, unless the place falls or is
taken by war or submission first. A crisis in which
nothing breaks away is an heir's succession. A successful rebel of two or more places starts a
house, unless it was a
vassal seat, which keeps the house it had before it was taken: a restored line.
"""

import math
from collections import Counter, defaultdict

from .disease import DiseaseHistory
from .rulers import compact, expand
from .rules import TOWN_HOUSEHOLDS

THETA, SPAN = 0.2, 6
# Win probability is power to ALPHA; attack and secession weigh costs DELTA by BETA.
ALPHA, BETA, DELTA = 2.0, 1.0, 0.05
# Loser effect: a defender's chance to repel falls by this share at each later stage.
GAMMA = 0.2
DISTRICT_COST, SEAT_COST = 30, 60
# District reach in a polity with seats, where governors administer more than a chief.
LONG_REACH = 45
# A neighbour this many times weaker than an attacker submits without battle.
SUBMIT_RATIO = 3.0
DISTRICT_PLACES = SPAN + SPAN * SPAN
# A ruler's death each decade, for 20 years in power on average.
RULER_DEATH = 1 - math.exp(-10 / 20)
SUCCESSION_CRISIS = 0.3
BREAKAWAY = {"chiefdom": 0.5, "city-state": 0.5, "kingdom": 0.2, "empire": 0.2}
PRESSURE_RATIO = 2.0
INF = float("inf")


class PolityHistory(DiseaseHistory):
    def __init__(self, terrain):
        self.pid, self.members_of = {}, {}
        self.parent, self.children, self.seats = {}, defaultdict(list), {}
        self.vassals = {}
        self.total, self.total0 = {}, {}
        self._polity_seen = 0
        # Reigns and houses; each capital's open reign and last reign; the house a vassal seat
        # kept from before it was taken; the house of a seat a crisis left alone.
        self.reigns, self.houses = [], []
        self.reign, self.last_reign, self.vassal_house, self.waiting = {}, {}, {}, {}
        super().__init__(terrain)

    # Membership
    def cost(self, a, b):
        return self.terrain.connections(a).get(b, INF)

    def town(self, c):
        return self.people[c].households >= TOWN_HOUSEHOLDS

    def make(self, capital, cells):
        """Make capital the head of a polity of cells, taking them from their polities."""
        for c in cells:
            old = self.pid.get(c)
            if old is not None and old in self.members_of:
                self.members_of[old].discard(c)
            self.pid[c] = capital
        self.members_of[capital] = set(cells) | {capital}
        self.pid[capital] = capital

    def leave(self, c):
        """A place leaves its polity; a capital that leaves frees all its places."""
        p = self.pid.get(c)
        if p is None:
            return
        if p == c:
            members = self.members_of.pop(p, set())
            self.pid.pop(c, None)
            for m in sorted(members - {c}):
                if self.live(m):
                    self.make(m, [m])
        else:
            self.pid.pop(c, None)
            if p in self.members_of:
                self.members_of[p].discard(c)
            self.parent.pop(c, None)

    def found(self, cell, parent, people, provisions):
        site = super().found(cell, parent, people, provisions)
        if cell in self.pid:
            self.leave(cell)
        self.make(cell, [cell])
        return site

    def polities(self):
        return sorted(p for p in self.members_of if self.live(p) and self.pid.get(p) == p)

    def may_raid(self, a, b):
        return self.pid.get(a) != self.pid.get(b)

    # Rulers
    def crown(self, p, began, house=None, event=None, cadet_of=None):
        """A new reign at capital p, of house, or of a new house it founds."""
        rid = f"r{len(self.reigns) + 1}"
        if house is None:
            house = f"h{len(self.houses) + 1}"
            self.houses.append(
                {"id": house, "seat": p, "founder": rid}
                | ({"cadet_of": cadet_of} if cadet_of else {})
            )
        reign = {
            "id": rid,
            "polity": p,
            "house": house,
            "start": self.year,
            "end": None,
            "began": began,
            "ended": None,
            "predecessor": self.last_reign.get(p),
            "start_event": event,
            "end_event": None,
        }
        self.reigns.append(reign)
        self.reign[p] = reign
        self.last_reign[p] = rid
        self.vassal_house.pop(p, None)
        self.waiting.pop(p, None)
        return reign

    def heads(self, p):
        """A new reign at a capital that gained subordinates: its waiting house restored, or a
        new house."""
        if p in self.waiting:
            self.crown(p, "restored", self.waiting[p])
        else:
            self.crown(p, "founded")

    def unseat(self, p, how, event=None):
        """End the open reign at p, if any, and return it."""
        reign = self.reign.pop(p, None)
        if reign is not None:
            reign |= {"end": self.year, "ended": how, "end_event": event}
        return reign

    def taken(self, j, overlord, how, event):
        """After a war or submission: if j no longer heads a polity its reign ends, and its house
        lasts while j is a vassal seat."""
        if self.pid.get(j) == j:
            return
        reign = self.unseat(j, how, event)
        house = reign["house"] if reign is not None else self.waiting.pop(j, None)
        if house is not None and j in self.vassals.get(overlord, ()):
            self.vassal_house[j] = house

    def last_event(self):
        return self.ledger[-1]["id"]

    # Structure
    def rebuild(self, p):
        """Districts and seats from membership. Returns the groups that break away."""
        members = sorted(c for c in self.members_of.get(p, ()) if self.live(c))
        for c in members:
            self.parent.pop(c, None)
            self.children.pop(c, None)
        self.seats[p] = set()
        if p not in members:
            return []
        self.parent[p] = None
        member_set = set(members)
        vassals = {v for v in self.vassals.get(p, ()) if v in member_set and v != p}
        self.vassals[p] = vassals
        candidates = [
            c for c in members if c != p and (c in vassals or (self.town(p) and self.town(c)))
        ]
        centres, seat_parent, loose = [p], {}, []
        if candidates:
            placed, kids = {p}, Counter()
            pending = sorted(candidates, key=lambda t: (self.cost(p, t), t))
            progress = True
            while pending and progress:
                progress, rest = False, []
                for t in pending:
                    nearest = min(
                        (
                            (self.cost(q, t), q)
                            for q in placed
                            if kids[q] < SPAN and self.cost(q, t) <= SEAT_COST
                        ),
                        default=None,
                    )
                    if nearest:
                        q = nearest[1]
                        seat_parent[t] = q
                        kids[q] += 1
                        placed.add(t)
                        progress = True
                    else:
                        rest.append(t)
                pending = rest
            loose = pending
            centres = [p, *seat_parent]
        reach = LONG_REACH if seat_parent else DISTRICT_COST
        district = {k: [] for k in centres}
        others = sorted(
            (c for c in members if c not in district and c not in loose),
            key=lambda c: (-self.people[c].households, c),
        )
        unplaced = []
        for c in others:
            nearest = min(
                (
                    (self.cost(k, c), k)
                    for k in centres
                    if len(district[k]) < DISTRICT_PLACES and self.cost(k, c) <= reach
                ),
                default=None,
            )
            if nearest:
                district[nearest[1]].append(c)
            else:
                unplaced.append(c)
        width = self.terrain.width
        for k, places in district.items():
            subs = places[:SPAN]
            for s in subs:
                self.parent[s] = k
                self.children[k].append(s)
            load = Counter()
            for v in places[SPAN:]:
                vy, vx = divmod(v, width)
                s = min(
                    (s for s in subs if load[s] < SPAN),
                    key=lambda s: (math.hypot(s // width - vy, s % width - vx), s),
                )
                load[s] += 1
                self.parent[v] = s
                self.children[s].append(v)
        for t, q in seat_parent.items():
            self.parent[t] = q
            self.children[q].append(t)
        self.seats[p] = set(seat_parent)
        groups = {t: [t] for t in loose}
        alone = []
        for c in unplaced:
            nearest = min(
                ((self.cost(t, c), t) for t in loose if self.cost(t, c) <= DISTRICT_COST),
                default=None,
            )
            if nearest:
                groups[nearest[1]].append(c)
            else:
                alone.append(c)
        return list(groups.values()) + [[c] for c in alone]

    def settle(self, p):
        """Rebuild a polity and return the capitals of the groups that break away."""
        queue = [p]
        breakaways = set()
        while queue:
            q = queue.pop()
            for group in self.rebuild(q):
                self.make(group[0], group)
                queue.append(group[0])
                breakaways.add(group[0])
        return breakaways

    def subtree(self, c):
        out, stack = [], [c]
        while stack:
            x = stack.pop()
            out.append(x)
            stack.extend(self.children.get(x, ()))
        return out

    def split(self, c):
        """A subordinate leaves with the places under it, as a new polity."""
        group = self.subtree(c)
        old = self.pid[c]
        self.make(c, group)
        self.settle(old)
        self.settle(c)

    def totals(self, p):
        for x in reversed(self.subtree(p)):
            site = self.people[x]
            kids = self.children.get(x, ())
            self.total[x] = site.households + THETA * sum(self.total[k] for k in kids)
            self.total0[x] = max(site.households, site.previous_peak) + THETA * sum(
                self.total0[k] for k in kids
            )

    def kind(self, p):
        if self.seats.get(p):
            peoples = Counter(self.majority(c) for c in self.members_of[p])
            n = len(self.members_of[p])
            return "empire" if sum(v / n >= 0.2 for v in peoples.values()) >= 2 else "kingdom"
        return "city-state" if self.town(p) else "chiefdom"

    def role(self, c):
        p = self.pid.get(c)
        if p == c:
            return "capital"
        if c in self.seats.get(p, ()):
            return "vassal" if c in self.vassals.get(p, ()) else "seat"
        return "place"

    def battle(self, attacker, target, c, struck=None):
        """Kill a share c of the place attacked and of the attacker's places near it.

        Places that lost households are added to struck.
        """
        near = [m for m in self.members_of[attacker] if self.cost(m, target) <= DISTRICT_COST]
        lost = 0.0
        for x in {target, *near}:
            if self.live(x):
                lost += self.people[x].households * c
                self.people[x].households *= 1 - c
                if struck is not None:
                    struck.add(x)
        return lost

    # The decade's politics, after founding and raids
    def new_settlements(self, active, rows, environment):
        newly = super().new_settlements(active, rows, environment)
        self.politics()
        return newly

    def cleanup(self):
        """Abandoned places leave their polity; seized places start anew."""
        changed = {}
        for e in self.ledger[self._polity_seen :]:
            if e["type"] in ("settlement_abandoned", "place_seized"):
                changed[e["site"]] = e["id"]
        self._polity_seen = len(self.ledger)
        for c in sorted(changed):
            self.unseat(c, "fell", changed[c])
            self.vassal_house.pop(c, None)
            self.waiting.pop(c, None)
            self.leave(c)
            if self.live(c):
                self.make(c, [c])

    def politics(self):
        self.cleanup()
        for p in self.polities():
            self.settle(p)
        self.total, self.total0 = {}, {}
        for p in self.polities():
            self.totals(p)
        self.successions()
        self.secessions()
        self.total, self.total0 = {}, {}
        for p in self.polities():
            self.settle(p)
            self.totals(p)
        blocked = {s["sponsor"] for s in self.decisions[-1]["sponsors"] if s["choice"] == "stay"}
        for i in self.polities():
            if self.pid.get(i) == i and self.live(i):
                self.war(i, blocked)

    def successions(self):
        for p in self.polities():
            kids = sorted(self.children.get(p, ()))
            if not kids:
                continue
            if p not in self.reign:
                self.heads(p)
            kind = self.kind(p)
            draw = self.terrain.rng("polity", self.year, p, 0)
            if draw.random() >= RULER_DEATH:
                continue
            house = self.reign[p]["house"]
            if kind in ("kingdom", "empire") and draw.random() >= SUCCESSION_CRISIS:
                self.unseat(p, "died")
                self.crown(p, "heir", house)
                continue
            left = []
            for s in kids:
                if draw.random() < BREAKAWAY[kind] and self.pid.get(s) == p:
                    self.split(s)
                    left.append(s)
            self.event("succession_crisis", p, polity_kind=kind, broke_away=left)
            crisis = self.last_event()
            self.unseat(p, "died", crisis)
            # A ruler left with no place but the capital never held a realm: the seat waits, and
            # keeps its house.
            if len(self.members_of[p]) >= 2:
                self.crown(p, "contested" if left else "heir", house, crisis)
            else:
                self.waiting[p] = house
            for s in left:
                if self.pid.get(s) == s and len(self.members_of[s]) >= 2:
                    self.crown(s, "breakaway", event=crisis, cadet_of=house)

    def secessions(self):
        """Subordinates of each capital, judged on the decade's starting powers."""
        for p in self.polities():
            for s in sorted(self.children.get(p, ())):
                if self.pid.get(s) != p or s not in self.total or p not in self.total:
                    continue
                fs, fr = self.total[s], self.total[p] - THETA * self.total[s]
                pr = fr**ALPHA / (fr**ALPHA + fs**ALPHA)
                draw = self.terrain.rng("polity", self.year, s, 1)
                attempt = (1 - pr) * math.exp(-BETA * DELTA * pr) * fs / self.total0[s]
                if draw.random() >= attempt:
                    continue
                master = draw.random() < pr
                struck = set()
                deaths = self.battle(p, s, DELTA * (1 - pr) if master else DELTA * pr, struck)
                restored = self.vassal_house.get(s) if s in self.vassals.get(p, ()) else None
                if not master:
                    self.split(s)
                self.event(
                    "rebellion",
                    s,
                    polity=p,
                    succeeded=not master,
                    deaths=deaths,
                    struck=sorted(struck),
                )
                if not master:
                    self.vassal_house.pop(s, None)
                    if self.pid.get(s) == s and len(self.members_of[s]) >= 2:
                        self.crown(s, "rebellion", restored, self.last_event())

    def absorb(self, i, cells):
        """Polity i takes cells. The capital of a whole polity of 2+ places becomes a vassal seat."""
        cells = set(cells)
        whole = {
            c
            for c in cells
            if self.pid.get(c) == c
            and len(self.members_of.get(c, ())) >= 2
            and self.members_of[c] <= cells
        }
        self.vassals.setdefault(i, set()).update(whole)
        for c in sorted(cells):
            if self.pid.get(c) in self.members_of:
                self.members_of[self.pid[c]].discard(c)
            self.pid[c] = i
            self.members_of[i].add(c)

    def war(self, i, blocked):
        mine = self.members_of[i]
        border = sorted(
            {
                b
                for m in mine
                for b, cost in self.terrain.connections(m).items()
                if cost <= DISTRICT_COST and b not in mine and b in self.pid and self.live(b)
            }
        )
        if not border:
            return
        rivals = {self.pid[b] for b in border}
        for q in rivals | {i}:
            if q not in self.total:
                self.totals(q)
        j = min(rivals, key=lambda r: (self.total[r], r))
        # Only a polity with a blocked village, or one at least twice as strong, goes to war.
        if not mine & blocked and self.total[i] < PRESSURE_RATIO * self.total[j]:
            return
        fi, fj = self.total[i], self.total[j]
        p = fi**ALPHA / (fi**ALPHA + fj**ALPHA)
        draw = self.terrain.rng("polity", self.year, i, 2)
        if draw.random() >= p * math.exp(-BETA * DELTA * (1 - p)) * fi / self.total0[i]:
            return
        if fi >= SUBMIT_RATIO * fj:
            places = self.members_of[j].copy()
            self.absorb(i, places)
            self.members_of.pop(j, None)
            breakaways = self.settle(i)
            retained = places & self.members_of[i]
            if retained:
                kind = "submission" if j in retained else "territorial_submission"
                self.event(kind, j, overlord=i, places=len(retained))
            self.taken(j, i, "submitted", self.last_event() if retained else None)
            for q in {i, *breakaways}:
                self.totals(q)
            return
        target = max(
            (b for b in border if self.pid[b] == j), key=lambda b: (self.total.get(b, 0.0), -b)
        )
        lost, last, stage, struck, fought = 0.0, None, 0, set(), []
        while True:
            fought.append(target)
            if draw.random() >= (1 - p) * (1 - GAMMA) ** stage:
                lost += self.battle(i, target, DELTA * (1 - p), struck)
                last = target
                if self.parent.get(target) is None:
                    break
                target, stage = self.parent[target], stage + 1
            else:
                lost += self.battle(i, target, DELTA * p, struck)
                break
        taken, changed = [], {i, j}
        if last is not None:
            taken = self.subtree(last) if last != j else sorted(self.members_of[j])
            self.absorb(i, taken)
            if last == j:
                self.members_of.pop(j, None)
            changed.update(self.settle(i))
            if j in self.members_of and self.pid.get(j) == j:
                changed.update(self.settle(j))
        self.event(
            "war",
            j,
            attacker=i,
            places_taken=sum(self.pid[c] == i for c in taken),
            annexed=self.pid.get(j) == i,
            deaths=lost,
            struck=sorted(struck),
            battles=fought,
        )
        self.taken(j, i, "conquered", self.last_event())
        for q in changed:
            if q in self.members_of and self.pid.get(q) == q and self.live(q):
                self.totals(q)

    # Record
    def capture(self, rows, flows, mines, newly):
        super().capture(rows, flows, mines, newly)
        snapshot = self.snapshots[-1]
        for row in snapshot["sites"]:
            if not row["abandoned"] and row["id"] in self.pid:
                row["polity"] = self.pid[row["id"]]
                row["polity_role"] = self.role(row["id"])
        snapshot["polities"] = [
            {"capital": p, "kind": self.kind(p), "places": len(self.members_of[p])}
            for p in self.polities()
            if len(self.members_of[p]) >= 2
        ]
        capitals = {row["capital"] for row in snapshot["polities"]}
        for p in sorted(set(self.reign) - capitals):
            self.unseat(p, "diminished")
        for row in snapshot["polities"]:
            if row["capital"] not in self.reign:
                self.heads(row["capital"])

    def run(self):
        record = super().run()
        record["rulers"] = compact(self.reigns)
        # The saved form must give back every reign and house.
        if expand(record["rulers"], record["events"]) != {
            "reigns": self.reigns,
            "houses": self.houses,
        }:
            raise AssertionError("the compact rulers record loses information")
        return record
