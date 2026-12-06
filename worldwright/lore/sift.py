"""Situations sifted from a saved settlement history.

Each pattern picks out a sequence of recorded events worth telling and binds its roles to places,
peoples, events and deposits. Event situations are kept only when notable, and capped by salience.
"""

import zlib
from collections import Counter, defaultdict

import numpy as np

from ..history.rulers import recorded

TOLD_IN, LIVING_MEMORY = 1500, 80
TOWN, DEPOSIT_KM = 125, 15
CAP = 12
NEAR_KM, BLOW_KM, BLOW_YEARS = 10, 15, 50
DYING, HUNGER, MIN_HOUSEHOLDS = 0.4, 0.2, 10
REGION_PLAGUE = 0.25
FAMINE_DEATHS, FAMINE_PLACES, FAMINE_CAP = 100, 5, 5
# Political memory (docs/political-memory.md): a house of this many reigns keeps a king list, a
# conquest takes a polity of CONQUERED places, a liberation leaves the rebel FREED places, and a
# fallen seat once headed a kingdom or empire of CONQUERED places. A broken realm lost BROKEN
# breakaways at once. A reign of LONG_REIGN years or more is long.
HOUSE_REIGNS, CONQUERED, FREED, BROKEN, LONG_REIGN = 5, 10, 5, 3, 40
TAKINGS = {"war": "attacker", "submission": "overlord", "territorial_submission": "overlord"}
KINDS = [
    "refuge_origin",
    "feud_chain",
    "former_mining_village",
    "declining_town",
    "founding_lineage",
    "great_dying",
    "hunger_years",
    "lost_village",
    "ore_finding",
    "regional_famine",
    "royal_house",
    "conquest",
    "liberation",
    "fallen_seat",
    "broken_realm",
]


def seeded(*keys):
    return np.random.default_rng([zlib.crc32(str(k).encode()) for k in keys])


class World:
    """Indexes over one saved history."""

    def __init__(self, record):
        self.record = record
        self.seed = record["seed"]
        self.width = record["geography"]["shape"][1]
        self.sites = {s["id"]: s for s in record["sites"]}
        self.events = record["events"]
        self.by_id = {e["id"]: e for e in self.events}
        self.order = {e["id"]: i for i, e in enumerate(self.events)}
        self.peoples = record["peoples"]
        self.years = [snap["year"] for snap in record["snapshots"]]
        self.rows = defaultdict(dict)
        for snap in record["snapshots"]:
            for row in snap["sites"]:
                self.rows[row["id"]][snap["year"]] = row
        self.deposits = [d["cell"] for d in record["geography"]["deposits"]]
        self.exhausted = {}
        self.losses = {}  # (place, year) -> population_loss event
        self.shocks = defaultdict(list)  # place -> shock impacts
        self.raids_on = defaultdict(list)
        self.fled = defaultdict(list)  # (place, year) -> food-shortage migrations
        self.finds = []
        for e in self.events:
            kind = e["type"]
            if kind == "ore_exhausted":
                self.exhausted[e["details"]["deposit"]] = e["id"]
            elif kind == "population_loss":
                self.losses[(e["site"], e["year"])] = e
            elif kind == "shock_impact":
                self.shocks[e["site"]].append(e)
            elif kind == "raid":
                self.raids_on[e["site"]].append(e)
            elif kind == "ore_found":
                self.finds.append(e)
            elif kind == "migration" and e["details"]["cause"] == "food shortage":
                self.fled[(e["site"], e["year"])].append(e)
        self.daughters = defaultdict(list)
        for s in self.sites.values():
            if s["parent"] is not None:
                self.daughters[s["parent"]].append(s["id"])
        self.living_peoples = {self.people(p, TOLD_IN) for p in self.living_places()} - {None}
        # Rulers, recorded from generator 15 on, and each census's polities of two or more places.
        rulers = recorded(record)
        self.reigns = {r["id"]: r for r in rulers["reigns"]}
        self.houses = {h["id"]: h for h in rulers["houses"]}
        self.reign_order = {rid: i for i, rid in enumerate(self.reigns)}
        self.house_reigns, self.reigns_at = defaultdict(list), defaultdict(list)
        for r in rulers["reigns"]:
            self.house_reigns[r["house"]].append(r)
            self.reigns_at[r["polity"]].append(r)
        self.realms = {
            (row["capital"], snap["year"]): row
            for snap in record["snapshots"]
            for row in snap.get("polities", [])
        }
        self.at_year = defaultdict(list)  # (year, place) -> events there that year
        for e in self.events:
            if "site" in e:
                self.at_year[(e["year"], e["site"])].append(e)

    def row(self, place, year):
        return self.rows[place].get(year)

    def people(self, place, year):
        """The people a place mostly identifies with in a census year, if recorded."""
        row = self.row(place, year)
        return None if row is None or "identity" not in row else int(np.argmax(row["identity"]))

    def last_people(self, place):
        """The people of a place's last census that records one."""
        for year in sorted(self.rows[place], reverse=True):
            if (people := self.people(place, year)) is not None:
                return people
        return None

    def alive(self, place, year=TOLD_IN):
        row = self.row(place, year)
        return row is not None and not row["abandoned"]

    def living_places(self):
        return [p for p in self.rows if self.alive(p)]

    def km(self, a, b):
        (ay, ax), (by, bx) = divmod(a, self.width), divmod(b, self.width)
        return float(np.hypot(ay - by, ax - bx))

    def refuge_born(self, people):
        return people is not None and "year" in self.peoples[people]

    def polity(self, place, year):
        row = self.row(place, year)
        return None if row is None else row.get("polity")

    def places_of(self, capital, year):
        """How many places capital's polity held in a census, 0 if it headed none of two or more."""
        return self.realms.get((capital, year), {}).get("places", 0)

    def ruler_at(self, polity, year):
        """The reign at a polity when its wars were fought in year, after any death that year."""
        out = [
            r
            for r in self.reigns_at[polity]
            if r["start"] <= year
            and (r["end"] is None or r["end"] > year or (r["end"] == year and r["ended"] != "died"))
        ]
        return out[-1]["id"] if out else None

    def takings(self, place):
        """(year, event) for each time a census found place in another polity, taken by war or
        submission from the polity it was in the census before."""
        out = []
        years = sorted(self.rows[place])
        for a, b in zip(years, years[1:], strict=False):
            before, after = self.polity(place, a), self.polity(place, b)
            if before is None or after is None or before == after:
                continue
            for e in self.at_year[(b, before)]:
                if e["type"] in TAKINGS and e["details"][TAKINGS[e["type"]]] == after:
                    out.append((b, e))
        return out

    def share(self, place, year, key):
        e = self.losses.get((place, year))
        if e is None or e["details"]["before"] <= 0:
            return 0.0
        return e["details"][key] / e["details"]["before"]


def refuge_origins(w):
    """A raid that seized a place or drove it out, and the refuge its people founded."""
    found = []
    for e in w.events:
        d = e["details"]
        if e["type"] != "raid" or d["outcome"] not in ("seized", "fled") or d["refuge"] is None:
            continue
        refuge, year, home = d["refuge"], e["year"], e["site"]
        site = w.sites[refuge]
        founding = {"year": year, "parent": home}
        if (site["founded"], site["parent"]) != (year, home) and founding not in site.get(
            "resettlements", []
        ):
            continue
        found.append(
            {
                "id": f"refuge:{e['id']}",
                "kind": "refuge_origin",
                "year": year,
                "events": [e["id"]],
                "roles": {
                    "raider": d["raider"],
                    "home": home,
                    "refuge": refuge,
                    "raider_people": w.people(d["raider"], year),
                    "home_people": w.people(home, year - 10),
                    "refuge_people": w.people(refuge, TOLD_IN) if w.alive(refuge) else None,
                },
                "outcome": d["outcome"],
                "revenge": bool(d.get("revenge")),
                "marginal": bool(site.get("marginal")),
            }
        )
    return found


def feud_chains(w):
    """Raids of one feud, and the settlement that ended it if any."""
    raids = defaultdict(list)
    for e in w.events:
        if e["type"] == "raid":
            raids[e["details"]["feud"]].append(e)
    settles = [e for e in w.events if e["type"] == "feud_settled"]
    found = []
    for feud, chain in sorted(raids.items()):
        if len(chain) < 2:
            continue
        places = set()
        for e in chain:
            places.update({e["site"], e["details"]["raider"]})
            if e["details"]["refuge"] is not None:
                places.add(e["details"]["refuge"])
        last = chain[-1]["year"]
        settled = next(
            (
                s
                for s in settles
                if s["year"] >= last and {s["site"], s["details"]["raider"]} <= places
            ),
            None,
        )
        first = chain[0]
        found.append(
            {
                "id": f"feud:{feud}",
                "kind": "feud_chain",
                "year": first["year"],
                "events": [e["id"] for e in chain] + ([settled["id"]] if settled else []),
                "roles": {
                    "places": sorted(places),
                    "first_raider": first["details"]["raider"],
                    "first_target": first["site"],
                    "first_raider_people": w.people(first["details"]["raider"], first["year"]),
                    "first_target_people": w.people(first["site"], first["year"] - 10),
                    "holder": settled["site"] if settled else None,
                    "payer": settled["details"]["raider"] if settled else None,
                },
                "settled": settled["id"] if settled else None,
                "paid": settled["details"]["paid"] if settled else 0.0,
            }
        )
    return found


def notable_feuds(w):
    """Feud chains of four raids, a seizure or flight, or three raids over 50 years."""
    kept = []
    for s in feud_chains(w):
        raids = [w.by_id[i] for i in s["events"] if w.by_id[i]["type"] == "raid"]
        span = raids[-1]["year"] - raids[0]["year"]
        harsh = any(r["details"]["outcome"] in ("seized", "fled") for r in raids)
        if len(raids) >= 4 or harsh or (len(raids) >= 3 and span >= 50):
            s["salience"] = len(raids) + 2 * harsh + span / 25
            s["order"] = w.order[raids[0]["id"]]
            kept.append(s)
    return kept


def mining_villages(w):
    """A living place that mined for at least five censuses and stopped a century ago."""
    found = []
    late = [y for y in w.years if y > TOLD_IN - 100]
    for place, rows in w.rows.items():
        mined = [y for y, r in rows.items() if r.get("mine")]
        if len(mined) < 5 or any(rows.get(y, {}).get("mine") for y in late):
            continue
        if not w.alive(place):
            continue
        found.append(
            {
                "id": f"mining:{place}",
                "kind": "former_mining_village",
                "year": max(mined),
                "events": [],
                "roles": {"place": place, "people": w.people(place, TOLD_IN)},
                "mined_from": min(mined),
                "mined_until": max(mined),
            }
        )
    return found


def declining_towns(w):
    """A living place that was a town two centuries ago and has under half its peak."""
    found = []
    for place, rows in w.rows.items():
        if not w.alive(place):
            continue
        if not any(r["households"] >= TOWN for y, r in rows.items() if y <= TOLD_IN - 200):
            continue
        peak_year = max(rows, key=lambda y: rows[y]["households"])
        peak = rows[peak_year]["households"]
        now = rows[TOLD_IN]["households"]
        if now > 0.5 * peak:
            continue
        found.append(
            {
                "id": f"town:{place}",
                "kind": "declining_town",
                "year": peak_year,
                "events": [],
                "roles": {"place": place, "people": w.people(place, TOLD_IN)},
                "peak": peak,
                "peak_year": peak_year,
                "now": now,
                "held_market": any(r.get("market") for r in rows.values()),
            }
        )
    return found


def lineages(w):
    """A place that founded three daughters, two of them living."""
    found = []
    for mother, daughters in w.daughters.items():
        living = sorted(d for d in daughters if w.alive(d))
        if len(daughters) < 3 or len(living) < 2:
            continue
        found.append(
            {
                "id": f"lineage:{mother}",
                "kind": "founding_lineage",
                "year": w.sites[mother]["founded"],
                "events": [],
                "order": mother,
                "roles": {
                    "mother": mother,
                    "daughters": living,
                    "people": w.people(mother, w.sites[mother]["founded"] + 10),
                },
                "salience": len(living),
            }
        )
    return found


def loss_situations(w, key, threshold, kind, prefix):
    """A living place that lost a share of at least ten households in one decade."""
    found = []
    for (place, year), e in w.losses.items():
        d = e["details"]
        if d["before"] < MIN_HOUSEHOLDS or not w.alive(place):
            continue
        share = d[key] / d["before"]
        if share < threshold:
            continue
        found.append(
            {
                "id": f"{prefix}:{e['id']}",
                "kind": kind,
                "year": year,
                "events": [e["id"]],
                "order": w.order[e["id"]],
                "roles": {"place": place, "people": w.people(place, year)},
                "share": round(share, 3),
                "salience": share,
            }
        )
    return found


def blows(w, place, start, end, near):
    """Raids, plagues and hungers striking place, or anywhere within BLOW_KM if near."""
    out = []
    places = [p for p in w.rows if w.km(p, place) <= BLOW_KM] if near else [place]
    for p in places:
        for e in w.raids_on[p]:
            if start <= e["year"] <= end:
                out.append(("raid", e["id"]))
        for y in w.years:
            if start <= y <= end and (p, y) in w.losses:
                e = w.losses[(p, y)]
                if w.share(p, y, "disease_losses") >= REGION_PLAGUE:
                    out.append(("plague", e["id"]))
                if w.share(p, y, "deprivation_losses") >= HUNGER:
                    out.append(("hunger", e["id"]))
    return out


def lost_villages(w):
    """A place abandoned by 1490 with a living place within NEAR_KM to remember it."""
    found = []
    for e in w.events:
        if e["type"] != "settlement_abandoned" or e["year"] > TOLD_IN - 10 or w.alive(e["site"]):
            continue
        v = e["site"]
        near = [p for p in w.living_places() if p != v and w.km(p, v) <= NEAR_KM]
        if not near:
            continue
        carrier = min(near, key=lambda p: (w.km(p, v), p))
        peak = max(r["households"] for r in w.rows[v].values())
        found.append(
            {
                "id": f"lost:{e['id']}",
                "kind": "lost_village",
                "year": e["year"],
                "events": [e["id"]],
                "order": w.order[e["id"]],
                "roles": {"village": v, "carrier": carrier, "people": w.people(carrier, TOLD_IN)},
                "peak": round(peak, 1),
                "salience": peak,
            }
        )
    return found


def ore_finds(w):
    """An ore find whose finder still lives."""
    found = []
    for e in w.finds:
        finder = e["details"]["finder"]
        if not w.alive(finder):
            continue
        found.append(
            {
                "id": f"find:{e['id']}",
                "kind": "ore_finding",
                "year": e["year"],
                "events": [e["id"]],
                "order": w.order[e["id"]],
                "roles": {
                    "finder": finder,
                    "deposit": e["details"]["deposit"],
                    "people": w.people(finder, TOLD_IN),
                },
                "mineral": e["details"]["mineral"],
                "salience": e["details"]["stock"],
            }
        )
    return found


def decades(shock):
    return list(range(shock["year"], shock["end"] + 10, 10))


def struck_in(w, shock, y):
    """Places a shock reached in decade y that were occupied the decade before."""
    cy, cx = divmod(shock["cell"], w.width)
    out = []
    for p, rows in w.rows.items():
        r = rows.get(y - 10)
        if r is not None and not r["abandoned"]:
            py, px = divmod(p, w.width)
            if np.hypot(py - cy, px - cx) < shock["radius_km"]:
                out.append(p)
    return out


def drought_part(w, shock):
    struck, deaths, death_events, fled = set(), Counter(), [], []
    for y in decades(shock):
        for p in struck_in(w, shock, y):
            struck.add((p, y))
            e = w.losses.get((p, y))
            if e is not None and e["details"]["deprivation_losses"] > 0:
                deaths[p] += e["details"]["deprivation_losses"]
                death_events.append(e["id"])
            fled += w.fled.get((p, y), [])
    return {
        "shock": shock,
        "struck": struck,
        "deaths": deaths,
        "events": death_events,
        "fled": fled,
    }


def famines(w):
    """Droughts that starved enough households in enough places, merged where they struck a
    common place in a common decade."""
    parts = []
    for shock in w.record["geography"]["shocks"]:
        if shock["type"] != "drought":
            continue
        part = drought_part(w, shock)
        places = {p for p, _ in part["struck"]}
        if (
            sum(part["deaths"].values()) >= FAMINE_DEATHS
            and len(part["deaths"]) >= FAMINE_PLACES
            and any(w.alive(p) for p in places)
        ):
            parts.append(part)
    parent = list(range(len(parts)))

    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            if parts[i]["struck"] & parts[j]["struck"]:
                parent[find(i)] = find(j)
    groups = defaultdict(list)
    for i in range(len(parts)):
        groups[find(i)].append(parts[i])
    found = []
    for members in groups.values():
        members.sort(key=lambda m: (m["shock"]["year"], m["shock"]["id"]))
        struck, deaths, events, fled, years = set(), Counter(), set(), {}, set()
        for m in members:
            struck |= {p for p, _ in m["struck"]}
            deaths.update(m["deaths"])
            events.update(m["events"])
            fled.update({e["id"]: e for e in m["fled"]})
            years.update(decades(m["shock"]))
        living = sorted(p for p in struck if w.alive(p))
        dying = [p for p in living if deaths[p] > 0]
        worst = min(dying or living, key=lambda p: (-deaths[p], p))
        received = Counter()
        for e in fled.values():
            dest = e["details"]["destination"]
            if dest not in struck and w.alive(dest):
                received[dest] += e["details"]["households"]
        haven = min(received, key=lambda p: (-received[p], p)) if received else None
        events = sorted(events, key=w.order.get)
        total = sum(deaths.values())
        years = sorted(years)
        found.append(
            {
                "id": f"famine:{members[0]['shock']['id']}",
                "kind": "regional_famine",
                "year": years[0],
                "events": events,
                "order": w.order[events[0]],
                "roles": {
                    "shocks": [m["shock"]["id"] for m in members],
                    "struck": living,
                    "worst": worst,
                    "haven": haven,
                    "peoples": sorted({w.people(p, TOLD_IN) for p in living}),
                },
                "decades": years,
                "span": years[-1] - years[0],
                "deaths": round(total, 1),
                "dying_places": len(deaths),
                "fled": round(sum(e["details"]["households"] for e in fled.values()), 1),
                "haven_households": round(received[haven], 1) if haven else 0.0,
                "haven_events": sorted(
                    (e["id"] for e in fled.values() if e["details"]["destination"] == haven),
                    key=w.order.get,
                ),
                "salience": total,
            }
        )
    return found


def royal_houses(w):
    """A house of HOUSE_REIGNS or more reigns that still reigns in 1500: the stuff of a king list."""
    found = []
    for hid, reigns in w.house_reigns.items():
        if len(reigns) < HOUSE_REIGNS or reigns[-1]["end"] is not None:
            continue
        seat = w.houses[hid]["seat"]
        found.append(
            {
                "id": f"house:{hid}",
                "kind": "royal_house",
                "year": reigns[0]["start"],
                "events": sorted(
                    {i for r in reigns for i in (r["start_event"], r["end_event"]) if i},
                    key=w.order.get,
                ),
                "order": w.reign_order[reigns[0]["id"]],
                "roles": {
                    "house": hid,
                    "seat": seat,
                    "people": w.people(seat, TOLD_IN),
                    "rulers": [r["id"] for r in reigns],
                    "founder": reigns[0]["id"],
                    "reigning": reigns[-1]["id"],
                },
                "reigns": len(reigns),
                "contested": sum(r["began"] == "contested" for r in reigns),
                "restored": any(r["began"] == "rebellion" for r in reigns[1:]),
                "salience": len(reigns),
            }
        )
    return found


def conquests(w):
    """A war that took a polity of CONQUERED or more places whole."""
    found = []
    for e in w.events:
        d = e["details"]
        if e["type"] != "war" or not d["annexed"]:
            continue
        year, i, j = e["year"], d["attacker"], e["site"]
        places = w.places_of(j, year - 10)
        if places < CONQUERED:
            continue
        held = w.row(j, TOLD_IN)
        found.append(
            {
                "id": f"conquest:{e['id']}",
                "kind": "conquest",
                "year": year,
                "events": [e["id"]],
                "order": w.order[e["id"]],
                "roles": {
                    "conqueror": i,
                    "conquered": j,
                    "battle": d["battles"][-1],
                    "conqueror_people": w.people(i, year - 10),
                    "conquered_people": w.people(j, year - 10),
                    "conqueror_ruler": w.ruler_at(i, year),
                    "conquered_ruler": next(
                        (r["id"] for r in w.reigns_at[j] if r["end_event"] == e["id"]), None
                    ),
                },
                "places": places,
                "lone": w.places_of(i, year - 10) == 0,
                "kept": held is not None and not held["abandoned"] and held.get("polity") == i,
                "salience": places,
            }
        )
    return found


def liberations(w):
    """A successful rebellion against the polity that took the rebel, by war or submission,
    that left the rebel heading FREED or more places."""
    found = []
    for e in w.events:
        d = e["details"]
        if e["type"] != "rebellion" or not d["succeeded"]:
            continue
        year, s, p = e["year"], e["site"], d["polity"]
        places = w.places_of(s, year)
        if places < FREED:
            continue
        taken = [
            (y, x) for y, x in w.takings(s) if y < year and x["details"][TAKINGS[x["type"]]] == p
        ]
        if not taken:
            continue
        since, by = taken[-1]
        if any(w.polity(s, y) != p for y in range(since, year, 10)):
            continue
        liberator = next((r for r in w.reigns_at[s] if r["start_event"] == e["id"]), None)
        found.append(
            {
                "id": f"liberation:{e['id']}",
                "kind": "liberation",
                "year": year,
                "events": [by["id"], e["id"]],
                "order": w.order[e["id"]],
                "roles": {
                    "rebel": s,
                    "overlord": p,
                    "rebel_people": w.people(s, year),
                    "overlord_people": w.people(p, year - 10),
                    "liberator": liberator and liberator["id"],
                },
                "places": places,
                "taken_in": since,
                "restored": bool(liberator)
                and w.houses[liberator["house"]]["founder"] != liberator["id"],
                "salience": places,
            }
        )
    return found


def fallen_seats(w):
    """A living place that once headed a kingdom or empire of CONQUERED or more places and heads
    no polity of two or more in 1500."""
    found = []
    for place in w.living_places():
        if w.places_of(place, TOLD_IN):
            continue
        great = [
            (row["places"], year)
            for year in w.years
            if (row := w.realms.get((place, year)))
            and row["kind"] in ("kingdom", "empire")
            and row["places"] >= CONQUERED
        ]
        if not great:
            continue
        peak, year = max(great, key=lambda t: (t[0], -t[1]))
        last = w.reigns_at[place][-1]
        found.append(
            {
                "id": f"fallen:{place}",
                "kind": "fallen_seat",
                "year": year,
                "events": [last["end_event"]] if last["end_event"] else [],
                "order": place,
                "roles": {"place": place, "people": w.people(place, TOLD_IN), "last": last["id"]},
                "peak": peak,
                "ended": last["ended"],
                "salience": peak,
            }
        )
    return found


def broken_realms(w):
    """A kingdom's or empire's succession crisis in which BROKEN or more places broke away."""
    found = []
    for e in w.events:
        d = e["details"]
        if e["type"] != "succession_crisis" or d["polity_kind"] not in ("kingdom", "empire"):
            continue
        if len(d["broke_away"]) < BROKEN:
            continue
        p, year = e["site"], e["year"]
        found.append(
            {
                "id": f"broken:{e['id']}",
                "kind": "broken_realm",
                "year": year,
                "events": [e["id"]],
                "order": w.order[e["id"]],
                "roles": {
                    "realm": p,
                    "breakaways": d["broke_away"],
                    "people": w.people(p, year - 10),
                    "dead": next(r["id"] for r in w.reigns_at[p] if r["end_event"] == e["id"]),
                    # A crisis that left the capital alone crowned no heir there.
                    "heir": next(
                        (r["id"] for r in w.reigns_at[p] if r["start_event"] == e["id"]), None
                    ),
                },
                "places": w.places_of(p, year - 10),
                "salience": len(d["broke_away"]),
            }
        )
    return found


def select(found, cap=CAP):
    return sorted(found, key=lambda s: (-s["salience"], s["order"]))[:cap]


def situations(w):
    """Every kept situation in KINDS order. Hunger years inside a kept famine fold into it."""
    kept = {
        "refuge_origin": refuge_origins(w),
        "feud_chain": select(notable_feuds(w)),
        "former_mining_village": mining_villages(w),
        "declining_town": declining_towns(w),
        "founding_lineage": select(lineages(w)),
        "great_dying": select(loss_situations(w, "disease_losses", DYING, "great_dying", "dying")),
        "hunger_years": select(
            loss_situations(w, "deprivation_losses", HUNGER, "hunger_years", "hunger")
        ),
        "lost_village": select(lost_villages(w)),
        "ore_finding": select(ore_finds(w)),
        "regional_famine": select(famines(w), FAMINE_CAP),
    }
    # Histories before generator 15 record no rulers.
    political = {
        "royal_house": royal_houses,
        "conquest": conquests,
        "liberation": liberations,
        "fallen_seat": fallen_seats,
        "broken_realm": broken_realms,
    }
    for kind, sift in political.items():
        kept[kind] = select(sift(w)) if w.reigns else []
    in_famine = {i for s in kept["regional_famine"] for i in s["events"]}
    kept["hunger_years"] = [s for s in kept["hunger_years"] if s["events"][0] not in in_famine]
    out = [s for k in KINDS for s in kept[k]]
    for s in out:
        s.pop("order", None)
        s.pop("salience", None)
    return out
