"""Authored lore modules and the builder that applies them to sifted situations.

Each situation kind has groups of competing modules. For each group a seeded draw picks one
eligible module, which may add entities, customs, figures and claims. A claim's status is judged
from the recorded events: true, false, or unsupported where the history cannot say.
"""

from collections import Counter, defaultdict

from . import common, myth, names
from .language import people_at
from .sift import (
    BLOW_YEARS,
    CONQUERED,
    DEPOSIT_KM,
    HOUSE_REIGNS,
    LIVING_MEMORY,
    LONG_REIGN,
    NEAR_KM,
    TOLD_IN,
    World,
    blows,
    seeded,
    situations,
)

LIBRARY = {"name": "worldwright-lore", "version": "6"}
SETTINGS = {"supernatural": "none", "told_in": TOLD_IN, "living_memory_years": LIVING_MEMORY}
PROVIDERS = {
    "name": names.PROVIDER,
    "place_name": names.PROVIDER,
    "people_name": names.PROVIDER,
    "famine_name": "epithets-v4",
    "ruler_name": f"{names.PROVIDER}+reign-epithets-v1",
    "house_name": names.PROVIDER,
    "realm_name": names.PROVIDER,
    "deity_name": myth.PROVIDER,
    "common_name": common.PROVIDER,
}
HOARD_KM, HOARD_STORES = 15, 0.3
FEATURE_NAMES = [
    "the Great Hunger",
    "the Long Dry",
    "the Years of Wandering",
    "the Wide Hunger",
    "the Shared Hunger",
    "the Taking-In",
]
GENERIC_NAMES = [
    "the Thin Years",
    "the Failed Harvests",
    "the Empty Granaries",
    "the Withering",
    "the Years of Dust",
    "the Hungry Years",
]
ORDINALS = ["Second", "Third", "Fourth", "Fifth", "Sixth"]
# A ruler's epithet: the rarest on its world of those its reign earned, ties in this order.
EPITHETS = ["the Conqueror", "the Liberator", "the Restorer", "the Long", "the Last"]
# A place has had rulers since its founding if its first reign began within this many years.
SINCE_FOUNDING = 30
# Roles that refer to a recorded reign, and to a realm by its capital.
# How a reign ends when another house takes its seat.
TAKEN = ("conquered", "submitted")
RULER_ROLES = ("rulers", "founder", "reigning", "conqueror_ruler", "conquered_ruler")
RULER_ROLES += ("liberator", "last", "dead", "heir")
REALM_ROLES = ("seat", "conqueror", "conquered", "rebel", "overlord", "realm")
REALM_ROLES += ("place",)


class Lore:
    """The lore of one world as it is built."""

    def __init__(self, w, generation=0, layers=None):
        self.w, self.generation, self.layers = w, generation, layers
        self.figures, self.entities, self.customs, self.claims = [], [], [], []
        self.slots, self.applied, self.kinds_at = {}, [], set()
        self.names = names.Names(w)
        self.generation_of = {}

    def figure(self, role, people, situation):
        fid = f"f{len(self.figures) + 1}"
        slot = f"slot:{fid}:name"
        value, meaning = self.names.person(people, slot, self.generation)
        self.slots[slot] = {
            "kind": "name",
            "provider": PROVIDERS["name"],
            "people": people,
            "generation": self.generation,
            "value": value,
            "meaning": meaning,
        }
        self.figures.append(
            {"id": fid, "role": role, "people": people, "name": slot, "situation": situation}
        )
        return fid

    def entity(self, kind, situation, module, **fields):
        self.entities.append(
            {
                "id": f"n{len(self.entities) + 1}",
                "kind": kind,
                "situation": situation,
                "module": module,
                **fields,
            }
        )

    def custom(self, kind, situation, module, **fields):
        self.customs.append(
            {
                "id": f"c{len(self.customs) + 1}",
                "kind": kind,
                "situation": situation,
                "module": module,
                **fields,
            }
        )

    def claim(self, speaker, situation, about, assertion, truth, year):
        self.claims.append(
            {
                "id": f"k{len(self.claims) + 1}",
                "speaker": speaker,
                "situation": situation,
                "about": about,
                "assertion": assertion,
                "truth": truth,
                "told_in": TOLD_IN,
                "living_memory": TOLD_IN - year <= LIVING_MEMORY,
            }
        )

    def speaker(self, place, *peoples):
        """A living place tells its own claim. Once it is gone, the first of its peoples still
        living somewhere carries the claim; with none, nobody does and the claim is forgotten."""
        if self.w.alive(place):
            return {"place": place}
        return next(({"people": p} for p in peoples if p in self.w.living_peoples), None)


# Refuge origins


def raided_before(w, raider, target, event_id):
    """Whether target raided raider earlier in the ledger than event_id."""
    for e in w.events:
        if e["id"] == event_id:
            return False
        if e["type"] == "raid" and e["site"] == raider and e["details"]["raider"] == target:
            return True
    return False


def raid_claims(lore, s):
    """The raiders justify the raid; the refugees call it unprovoked."""
    w, r = lore.w, s["roles"]
    raid = s["events"][0]
    base = {
        "raid": raid,
        "raider": r["raider"],
        "target": r["home"],
        "outcome": s["outcome"],
        "year": s["year"],
    }
    provoked = s["revenge"] or raided_before(w, r["raider"], r["home"], raid)
    parent = w.sites[r["home"]]["parent"]
    founded = w.sites[r["home"]]["founded"]
    land = parent is not None and w.people(parent, founded) == r["raider_people"]
    if provoked:
        reason, truth = "retaliation", "true"
    elif land:
        reason, truth = "land", "true"
    else:
        reason, truth = "thieves", "unsupported"
    # A gone place's claim passes to the people of its last census, then to the people it had
    # when raided or fled, whichever still lives.
    raiders = lore.speaker(r["raider"], w.last_people(r["raider"]), r["raider_people"])
    if raiders is not None:
        leader = lore.figure("raid_leader", r["raider_people"], s["id"])
        lore.claim(
            raiders,
            s["id"],
            [raid],
            {"predicate": "raid_justified", "reason": reason, **base, "leader": leader},
            truth,
            s["year"],
        )
    refugees = lore.speaker(r["refuge"], w.last_people(r["refuge"]), r["home_people"])
    if refugees is not None:
        lore.claim(
            refugees,
            s["id"],
            [raid],
            {"predicate": "raid_unprovoked", **base},
            "false" if provoked else "true",
            s["year"],
        )


def m_flight_day(lore, s):
    r = s["roles"]
    leader = lore.figure("flight_leader", r["home_people"], s["id"])
    lore.custom(
        "flight_day",
        s["id"],
        "flight_day",
        people=r["refuge_people"],
        place=r["refuge"],
        about=s["events"],
        year=s["year"],
        figure=leader,
    )


def m_hill_oath(lore, s):
    r = s["roles"]
    lore.custom(
        "hill_oath",
        s["id"],
        "hill_oath",
        people=r["refuge_people"],
        place=r["refuge"],
        about=s["events"],
    )


def m_hearthstone(lore, s):
    r = s["roles"]
    lore.entity("hearthstone", s["id"], "carried_hearthstone", place=r["refuge"], origin=r["home"])


def m_trail(lore, s):
    r = s["roles"]
    lore.entity(
        "trail", s["id"], "trail_of_flight", place=r["refuge"], ends=[r["home"], r["refuge"]]
    )


# Feud chains


def m_treaty_stone(lore, s):
    r = s["roles"]
    elders = [
        lore.figure("elder", lore.w.people(p, TOLD_IN) if lore.w.alive(p) else None, s["id"])
        for p in (r["holder"], r["payer"])
    ]
    lore.entity(
        "treaty_stone",
        s["id"],
        "treaty_stone",
        place=r["holder"],
        about=[s["settled"]],
        figures=elders,
    )


def m_blood_price(lore, s):
    r = s["roles"]
    lore.custom(
        "blood_price",
        s["id"],
        "blood_price",
        places=[r["holder"], r["payer"]],
        about=[s["settled"]],
        amount=round(s["paid"], 1),
    )


def m_unhealed(lore, s):
    r = s["roles"]
    lore.custom(
        "enmity",
        s["id"],
        "unhealed_feud",
        peoples=[r["first_raider_people"], r["first_target_people"]],
        about=s["events"],
    )


def most_killed(w, s):
    killed, year = Counter(), {}
    for i in s["events"]:
        e = w.by_id[i]
        if e["type"] == "raid":
            killed[e["site"]] += e["details"]["killed"]
            year.setdefault(e["site"], e["year"])
    place = min(killed, key=lambda p: (-killed[p], p))
    return place, killed[place], year[place]


def lament_ok(w, s):
    place, killed, _ = most_killed(w, s)
    return s["settled"] is None and killed > 0 and w.alive(place)


def m_lament(lore, s):
    place, _, year = most_killed(lore.w, s)
    slain = lore.figure("slain", lore.w.people(place, year), s["id"])
    lore.custom("lament", s["id"], "lament", place=place, about=s["events"], figure=slain)


# Former mining villages


def near_deposits(w, place):
    return [d for d in w.deposits if w.km(d, place) <= DEPOSIT_KM]


def finds_near(w, place):
    return [
        e
        for e in w.finds
        if e["details"]["finder"] == place and w.km(e["details"]["deposit"], place) <= DEPOSIT_KM
    ]


def lean_rows(w, s):
    place, y = s["roles"]["place"], s["mined_until"]
    return w.row(place, y), w.row(place, y + 20)


def m_old_workings(lore, s):
    place = s["roles"]["place"]
    cell = min(near_deposits(lore.w, place), key=lambda d: (lore.w.km(d, place), d))
    lore.entity("old_workings", s["id"], "old_workings", place=place, cell=cell)


def m_slag(lore, s):
    lore.entity("slag_heaps", s["id"], "slag_heaps", place=s["roles"]["place"])


def m_worked_out(lore, s):
    w, place = lore.w, s["roles"]["place"]
    gone = sorted(w.exhausted[d] for d in near_deposits(w, place) if d in w.exhausted)
    lore.claim(
        {"place": place},
        s["id"],
        gone,
        {"predicate": "hills_gave_out", "place": place},
        "true" if gone else "false",
        s["mined_until"],
    )


def m_finding(lore, s):
    place = s["roles"]["place"]
    found = [e["id"] for e in finds_near(lore.w, place)]
    lore.claim(
        {"place": place},
        s["id"],
        found,
        {"predicate": "village_found_ore", "place": place},
        "true" if found else "false",
        s["mined_from"],
    )


def m_lean(lore, s):
    before, after = lean_rows(lore.w, s)
    lore.claim(
        {"place": s["roles"]["place"]},
        s["id"],
        [],
        {
            "predicate": "shrank_after_mine",
            "place": s["roles"]["place"],
            "last_mined": s["mined_until"],
        },
        "true" if after["households"] < before["households"] else "false",
        s["mined_until"],
    )


# Declining towns


def m_fallen_market(lore, s):
    lore.entity("market_square", s["id"], "fallen_market", place=s["roles"]["place"])


def m_empty_quarters(lore, s):
    lore.entity("ruined_quarters", s["id"], "empty_quarters", place=s["roles"]["place"])


def m_former_greatness(lore, s):
    w, place, year = lore.w, s["roles"]["place"], s["peak_year"]
    own = w.people(place, year)
    rivals = [
        r["households"]
        for p, rows in w.rows.items()
        if p != place and (r := rows.get(year)) and not r["abandoned"] and w.people(p, year) == own
    ]
    lore.claim(
        {"place": place},
        s["id"],
        [],
        {"predicate": "greatest_of_people", "place": place, "people": own, "year": year},
        "true" if all(h < s["peak"] for h in rivals) else "false",
        year,
    )


def m_pestilence(lore, s):
    w, place = lore.w, s["roles"]["place"]
    dead = sum(
        e["details"]["disease_losses"]
        for (p, y), e in w.losses.items()
        if p == place and y > s["peak_year"]
    )
    lore.claim(
        {"place": place},
        s["id"],
        [],
        {"predicate": "plague_emptied_town", "place": place, "after": s["peak_year"]},
        "true" if dead >= 0.25 * s["peak"] else "false",
        s["peak_year"],
    )


# Founding lineages


def m_mothers_day(lore, s):
    r = s["roles"]
    lore.custom("mothers_day", s["id"], "mothers_day", places=r["daughters"], origin=r["mother"])


def m_cairn(lore, s):
    r = s["roles"]
    founder = lore.figure("founder", r["people"], s["id"])
    lore.entity("founders_cairn", s["id"], "founders_cairn", place=r["mother"], figures=[founder])


# Great dyings and hunger years


def m_plague_pit(lore, s):
    lore.entity("plague_pit", s["id"], "plague_pit", place=s["roles"]["place"], about=s["events"])


def m_boundary_stone(lore, s):
    lore.entity(
        "boundary_stone", s["id"], "boundary_stone", place=s["roles"]["place"], about=s["events"]
    )


def m_vow(lore, s):
    r = s["roles"]
    maker = lore.figure("vow_maker", r["people"], s["id"])
    lore.custom(
        "plague_vow",
        s["id"],
        "plague_vow",
        place=r["place"],
        about=s["events"],
        year=s["year"],
        figure=maker,
    )


def spared_neighbour(w, s):
    place, year = s["roles"]["place"], s["year"]
    near = [
        p
        for p in w.living_places()
        if p != place and w.km(p, place) <= NEAR_KM and w.alive(p, year - 10)
    ]
    return min(near, key=lambda p: (w.km(p, place), p)) if near else None


def m_spared(lore, s):
    w = lore.w
    n = spared_neighbour(w, s)
    lore.claim(
        {"place": n},
        s["id"],
        s["events"],
        {
            "predicate": "sickness_passed_us",
            "place": n,
            "year": s["year"],
            "struck": s["roles"]["place"],
        },
        "true" if w.share(n, s["year"], "disease_losses") < 0.1 else "false",
        s["year"],
    )


def m_hunger_stone(lore, s):
    lore.entity(
        "hunger_stone", s["id"], "hunger_stone", place=s["roles"]["place"], about=s["events"]
    )


def m_granary(lore, s):
    lore.custom(
        "common_granary", s["id"], "common_granary", place=s["roles"]["place"], about=s["events"]
    )


def m_hunger_cause(lore, s):
    w, place, year = lore.w, s["roles"]["place"], s["year"]
    hits = [
        e
        for e in w.shocks[place]
        if e["details"]["hazard"] in ("drought", "flood") and year - 20 < e["year"] <= year
    ]
    shock = max(hits, key=lambda e: (e["details"]["severity"], -w.order[e["id"]])) if hits else None
    cause = shock["details"]["hazard"] if shock else "failed_harvest"
    lore.claim(
        {"place": place},
        s["id"],
        s["events"] + ([shock["id"]] if shock else []),
        {"predicate": "hunger_cause", "place": place, "year": year, "cause": cause},
        "true" if shock else "unsupported",
        year,
    )


# Lost villages


def ruins(lore, s):
    lore.entity("ruins", s["id"], "ruins", place=s["roles"]["village"], about=s["events"])
    lore.applied.append({"situation": s["id"], "module": "ruins", "group": "always"})


def m_lost_cause(lore, s):
    """The carrier blames the most memorable blow nearby: raid, then plague, then hunger."""
    w, v, year = lore.w, s["roles"]["village"], s["year"]
    regional = blows(w, v, year - BLOW_YEARS, year, near=True)
    own = blows(w, v, year - BLOW_YEARS, year, near=False)
    kinds = {k for k, _ in regional}
    cause = next((k for k in ("raid", "plague", "hunger") if k in kinds), None)
    carrier = {"place": s["roles"]["carrier"]}
    if cause is None:
        assertion = {"predicate": "village_lost_to", "village": v, "year": year, "cause": "unknown"}
        lore.claim(carrier, s["id"], s["events"], assertion, "unsupported", year)
        return
    about = s["events"] + sorted({i for k, i in regional if k == cause}, key=w.order.get)
    lore.claim(
        carrier,
        s["id"],
        about,
        {"predicate": "village_lost_to", "village": v, "year": year, "cause": cause},
        "true" if any(k == cause for k, _ in own) else "false",
        year,
    )


def m_treasure(lore, s):
    lore.claim(
        {"place": s["roles"]["carrier"]},
        s["id"],
        s["events"],
        {"predicate": "treasure_in_ruins", "village": s["roles"]["village"]},
        "unsupported",
        s["year"],
    )


# Ore finds


def m_finder(lore, s):
    r = s["roles"]
    hero = lore.figure("finder", r["people"], s["id"])
    lore.claim(
        {"place": r["finder"]},
        s["id"],
        s["events"],
        {
            "predicate": "ancestor_found_ore",
            "place": r["finder"],
            "deposit": r["deposit"],
            "finder": hero,
        },
        "true",
        s["year"],
    )


def m_beast(lore, s):
    r = s["roles"]
    lore.claim(
        {"place": r["finder"]},
        s["id"],
        s["events"],
        {"predicate": "beast_found_ore", "place": r["finder"], "deposit": r["deposit"]},
        "unsupported",
        s["year"],
    )


# Regional famines


def deaths_at(w, place, years):
    return sum(
        w.losses[(place, y)]["details"]["deprivation_losses"]
        for y in years
        if (place, y) in w.losses
    )


def mean_stores(w, place, years):
    vals = [
        r["stocks"] / r["households"]
        for y in years
        if (r := w.row(place, y)) is not None and not r["abandoned"] and r["households"] > 0
    ]
    return sum(vals) / len(vals) if vals else 0.0


def m_graves(lore, s):
    worst = s["roles"]["worst"]
    about = [i for i in s["events"] if lore.w.by_id[i]["site"] == worst]
    lore.entity("famine_graves", s["id"], "famine_graves", place=worst, about=about)


def m_memorial(lore, s):
    lore.entity(
        "memorial_stone",
        s["id"],
        "memorial_stone",
        place=s["roles"]["worst"],
        years=[s["decades"][0], s["decades"][-1]],
    )


def denial_options(w, s):
    return [p for p in s["roles"]["struck"] if p != s["roles"]["worst"]]


def m_denial(lore, s):
    w = lore.w
    options = denial_options(w, s)
    p = options[int(seeded(w.seed, "denial", s["id"]).integers(len(options)))]
    lore.claim(
        {"place": p},
        s["id"],
        [i for i in s["events"] if w.by_id[i]["site"] == p],
        {"predicate": "none_died_here", "place": p, "famine": s["id"], "decades": s["decades"]},
        "true" if deaths_at(w, p, s["decades"]) == 0 else "false",
        s["decades"][-1],
    )


def hoard_options(w, s):
    worst = s["roles"]["worst"]
    return [p for p in s["roles"]["struck"] if p != worst and w.km(p, worst) <= HOARD_KM]


def m_hoarding(lore, s):
    w, worst = lore.w, s["roles"]["worst"]
    accused = min(
        hoard_options(w, s),
        key=lambda p: (-mean_stores(w, p, s["decades"]), w.km(p, worst), p),
    )
    kept = (
        mean_stores(w, accused, s["decades"]) >= HOARD_STORES
        and deaths_at(w, accused, s["decades"]) == 0
    )
    lore.claim(
        {"place": worst},
        s["id"],
        [],
        {
            "predicate": "kept_their_grain",
            "place": worst,
            "accused": accused,
            "famine": s["id"],
            "decades": s["decades"],
        },
        "true" if kept else "false",
        s["decades"][-1],
    )


def m_took_in(lore, s):
    haven = s["roles"]["haven"]
    lore.claim(
        {"place": haven},
        s["id"],
        s["haven_events"],
        {"predicate": "took_in_hungry", "place": haven, "famine": s["id"]},
        "true" if s["haven_events"] else "false",
        s["decades"][-1],
    )


def m_bread_dole(lore, s):
    haven = s["roles"]["haven"]
    giver = lore.figure("almsgiver", lore.w.people(haven, TOLD_IN), s["id"])
    lore.custom(
        "bread_dole", s["id"], "bread_dole", place=haven, about=s["haven_events"], figure=giver
    )


def features(s, kept):
    """The feature names a famine qualifies for among its world's kept famines."""
    out = []
    if s["deaths"] == max(k["deaths"] for k in kept):
        out.append("the Great Hunger")
    if s["span"] >= 50 and s["span"] == max(k["span"] for k in kept):
        out.append("the Long Dry")
    if s["fled"] >= s["deaths"]:
        out.append("the Years of Wandering")
    if s["dying_places"] >= 25:
        out.append("the Wide Hunger")
    if len(s["roles"]["peoples"]) >= 3:
        out.append("the Shared Hunger")
    if s["haven_households"] >= 100:
        out.append("the Taking-In")
    return out


def draw_famine_name(w, slot, generation, ranked, taken, current=None):
    """The epithet: rarest feature names first, then generic names in seeded order, then
    ordinals. Never an epithet another famine holds, nor the current one on a redraw."""
    order = list(ranked)
    order += [
        GENERIC_NAMES[i]
        for i in seeded(w.seed, slot, generation, "g").permutation(len(GENERIC_NAMES))
    ]
    for name in order:
        if name not in taken and name != current:
            return name, "feature" if name in ranked else "generic"
    base = order[0]
    for ordinal in ORDINALS:
        name = base.replace("the ", f"the {ordinal} ", 1)
        if name not in taken and name != current:
            return name, "ordinal"
    raise ValueError("no famine name left")


def name_famines(lore, kept):
    """Provider epithets-v4: a famine's epithet, ranked by what sets it apart on its world,
    joined to the name of its worst-hit place, as in "the Long Dry of Kessavor". The slot stores
    the pattern and the place's id, so a renamed place renames the famine (common.render)."""
    counts = Counter(f for s in kept for f in features(s, kept))
    held = {}
    for s in sorted(kept, key=lambda s: (s["year"], s["id"])):
        slot = f"slot:{s['id']}:name"
        ranked = sorted(features(s, kept), key=lambda f: (counts[f], FEATURE_NAMES.index(f)))
        epithet, source = draw_famine_name(
            lore.w, slot, lore.generation, ranked, set(held.values())
        )
        held[s["id"]] = epithet
        worst = s["roles"]["worst"]
        lore.slots[slot] = {
            "kind": "famine_name",
            "provider": PROVIDERS["famine_name"],
            "situation": s["id"],
            "place": worst,
            "features": ranked,
            "generation": lore.generation,
            "value": None,
            "pattern": "{epithet} of {place}",
            "epithet": epithet,
            "source": source,
        }
        s["name"] = slot


# Royal houses


def unbroken(w, seat):
    """Whether no other house held seat: every reign there was of one house and none ended in a
    conquest or submission. A gap with no reign does not break the line."""
    reigns = w.reigns_at[seat]
    return len({r["house"] for r in reigns}) == 1 and not any(r["ended"] in TAKEN for r in reigns)


def house_claims(lore, s):
    """The seat of a reigning house claims one unbroken line, rulers since its founding, and
    that it was never conquered."""
    w, r = lore.w, s["roles"]
    seat, speaker = r["seat"], {"place": r["seat"]}
    first = w.reigns_at[seat][0]["start"]
    lore.claim(
        speaker,
        s["id"],
        [],
        {"predicate": "unbroken_line", "place": seat, "house": r["house"], "since": first},
        "true" if unbroken(w, seat) else "false",
        first,
    )
    founded = w.sites[seat]["founded"]
    lore.claim(
        speaker,
        s["id"],
        [],
        {"predicate": "ruled_since", "place": seat, "year": founded},
        "true" if first - founded <= SINCE_FOUNDING else "false",
        founded,
    )
    taken = w.takings(seat)
    lore.claim(
        speaker,
        s["id"],
        [e["id"] for _, e in taken],
        {"predicate": "never_conquered", "place": seat},
        "false" if taken else "true",
        s["year"],
    )


def kept_in_list(w, s):
    """A king list keeps the founder, every reign begun in a crisis and those within living
    memory, and forgets the rest."""
    reigns = [w.reigns[i] for i in s["roles"]["rulers"]]
    keep = [
        r["id"]
        for k, r in enumerate(reigns)
        if k == 0 or r["began"] == "contested" or (r["end"] or TOLD_IN) >= TOLD_IN - LIVING_MEMORY
    ]
    return keep, len(reigns) - len(keep)


def m_king_list(lore, s):
    r = s["roles"]
    keep, forgotten = kept_in_list(lore.w, s)
    lore.custom(
        "king_list",
        s["id"],
        "king_list",
        place=r["seat"],
        house=r["house"],
        rulers=keep,
        forgotten=forgotten,
    )


def m_barrows(lore, s):
    r = s["roles"]
    lore.entity("royal_barrows", s["id"], "royal_barrows", place=r["seat"], house=r["house"])


def oldest_house(w):
    """The house reigning in 1500 whose founder began first."""
    reigning = [rs for rs in w.house_reigns.values() if rs[-1]["end"] is None]
    if not reigning:
        return None
    return min(reigning, key=lambda rs: (rs[0]["start"], w.reign_order[rs[0]["id"]]))[0]["house"]


def m_inauguration(lore, s):
    r = s["roles"]
    lore.entity(
        "inauguration_stone", s["id"], "inauguration_stone", place=r["seat"], house=r["house"]
    )


def m_founders_tomb(lore, s):
    r = s["roles"]
    lore.entity(
        "founders_tomb",
        s["id"],
        "founders_tomb",
        place=r["seat"],
        house=r["house"],
        ruler=r["founder"],
    )


# Conquests


def divided(w, place, year):
    """Whether place's polity suffered a succession crisis or lost a rebellion in year."""
    return any(e["type"] == "succession_crisis" for e in w.at_year[(year, place)]) or any(
        e["type"] == "rebellion" and e["details"]["polity"] == place and e["details"]["succeeded"]
        for e in w.events
        if e["year"] == year
    )


def conquest_claims(lore, s):
    """The conqueror says the land was once its own; the conquered that it fell while divided."""
    w, r, year = lore.w, s["roles"], s["year"]
    i, j = r["conqueror"], r["conquered"]
    victors = lore.speaker(i, w.last_people(i), r["conqueror_people"])
    if victors is not None:
        ours = any(w.polity(j, y) == i for y in w.years if y < year)
        lore.claim(
            victors,
            s["id"],
            s["events"],
            {"predicate": "land_was_ours", "place": i, "conquered": j, "year": year},
            "true" if ours else "false",
            year,
        )
    fallen = lore.speaker(j, w.last_people(j), r["conquered_people"])
    if fallen is not None:
        lore.claim(
            fallen,
            s["id"],
            s["events"],
            {"predicate": "fell_while_divided", "place": j, "conqueror": i, "year": year},
            "true" if divided(w, j, year) else "false",
            year,
        )


def m_chapel(lore, s):
    r = s["roles"]
    lore.entity(
        "victory_chapel",
        s["id"],
        "victory_chapel",
        place=r["battle"],
        victor=r["conqueror"],
        about=s["events"],
    )


def m_cairn_of_fallen(lore, s):
    r = s["roles"]
    lore.entity(
        "fallen_cairn", s["id"], "cairn_of_the_fallen", place=r["battle"], about=s["events"]
    )


def m_tribute_stone(lore, s):
    r = s["roles"]
    lore.entity(
        "tribute_stone",
        s["id"],
        "tribute_stone",
        place=r["conquered"],
        overlord=r["conqueror"],
        about=s["events"],
    )


# Liberations


def liberation_claims(lore, s):
    """The rebel says its old line was restored when it threw off its lord."""
    w, r = lore.w, s["roles"]
    rebels = lore.speaker(r["rebel"], w.last_people(r["rebel"]), r["rebel_people"])
    if rebels is not None:
        lore.claim(
            rebels,
            s["id"],
            s["events"],
            {
                "predicate": "restored_line",
                "place": r["rebel"],
                "overlord": r["overlord"],
                "year": s["year"],
            },
            "true" if s["restored"] else "false",
            s["year"],
        )


def m_liberation_day(lore, s):
    r = s["roles"]
    lore.custom(
        "liberation_day",
        s["id"],
        "liberation_day",
        place=r["rebel"],
        ruler=r["liberator"],
        about=s["events"],
        year=s["year"],
    )


def m_oath_of_free(lore, s):
    r = s["roles"]
    lore.custom(
        "oath_of_the_free",
        s["id"],
        "oath_of_the_free",
        place=r["rebel"],
        overlord=r["overlord"],
        about=s["events"],
    )


def m_broken_yoke(lore, s):
    r = s["roles"]
    lore.entity(
        "broken_yoke",
        s["id"],
        "broken_yoke",
        place=r["rebel"],
        overlord=r["overlord"],
        about=s["events"],
    )


# Fallen seats


def m_empty_hall(lore, s):
    lore.entity("empty_hall", s["id"], "empty_hall", place=s["roles"]["place"])


def m_kept_crown(lore, s):
    r = s["roles"]
    lore.custom("kept_crown", s["id"], "kept_crown", place=r["place"], ruler=r["last"])


def m_fallen_barrows(lore, s):
    r = s["roles"]
    house = lore.w.reigns[r["last"]]["house"]
    lore.entity("royal_barrows", s["id"], "royal_barrows", place=r["place"], house=house)


def great_house(w, s):
    return len(w.house_reigns[w.reigns[s["roles"]["last"]]["house"]]) >= HOUSE_REIGNS


# Broken realms


def m_partition_stone(lore, s):
    r = s["roles"]
    lore.entity(
        "partition_stone",
        s["id"],
        "partition_stone",
        place=r["realm"],
        breakaways=r["breakaways"],
        about=s["events"],
    )


def cadets(w, s):
    """Living breakaways of a broken realm that started a cadet house."""
    return [
        p
        for p in s["roles"]["breakaways"]
        if w.alive(p) and any(r["start_event"] == s["events"][0] for r in w.reigns_at[p])
    ]


def m_cadet_oath(lore, s):
    r = s["roles"]
    lore.custom(
        "cadet_oath",
        s["id"],
        "cadet_oath",
        places=cadets(lore.w, s),
        realm=r["realm"],
        about=s["events"],
    )


def m_sundering(lore, s):
    r = s["roles"]
    lore.custom(
        "sundering_lament",
        s["id"],
        "sundering_lament",
        place=r["realm"],
        ruler=r["dead"],
        about=s["events"],
    )


# Names for rulers, houses and realms


def epithet_features(w):
    """The epithets each reign earned: a conquest of CONQUERED places, a throne won by
    rebellion, a restored line, a reign of LONG_REIGN years, or the last of a house that lost
    its seat."""
    out = defaultdict(list)
    for e in w.events:
        d = e["details"]
        if (
            e["type"] == "war"
            and d["annexed"]
            and w.places_of(e["site"], e["year"] - 10) >= CONQUERED
        ):
            rid = w.ruler_at(d["attacker"], e["year"])
            if rid is not None and "the Conqueror" not in out[rid]:
                out[rid].append("the Conqueror")
    for rid, r in w.reigns.items():
        if r["began"] == "rebellion":
            out[rid].append("the Liberator")
            if w.houses[r["house"]]["founder"] != rid:
                out[rid].append("the Restorer")
        if (r["end"] or TOLD_IN) - r["start"] >= LONG_REIGN:
            out[rid].append("the Long")
        if r["ended"] in ("conquered", "submitted", "fell") and w.house_reigns[r["house"]][-1] is r:
            out[rid].append("the Last")
    return out


def name_rulers(lore, found):
    """Name every reign, house and realm the lore refers to. A ruler is named in the language
    of its capital's people as it stood when the reign began, with the epithet its reign earned
    that is rarest on its world; a house as the plural of an emblem in its seat's language when
    it was founded, aged since; a realm from a root and the place affix, as the lore is told."""
    w, generation = lore.w, lore.generation
    rulers, houses, realms = set(), set(), set()
    for s in found:
        for key, value in s["roles"].items():
            if key in RULER_ROLES and value is not None:
                rulers.update(value if isinstance(value, list) else [value])
            elif key == "house":
                houses.add(value)
            elif key in REALM_ROLES and s["kind"] in POLITICAL:
                realms.add(value)
    houses |= {w.reigns[rid]["house"] for rid in rulers}
    features = epithet_features(w)
    counts = Counter(f for fs in features.values() for f in fs)
    for rid in sorted(rulers, key=w.reign_order.get):
        r = w.reigns[rid]
        people = people_at(w, r["polity"], r["start"])
        slot = f"slot:{rid}:name"
        name, meaning = lore.names.person(people, slot, generation, r["start"])
        ranked = sorted(features[rid], key=lambda f: (counts[f], EPITHETS.index(f)))
        epithet = ranked[0] if ranked else None
        lore.slots[slot] = {
            "kind": "ruler_name",
            "provider": PROVIDERS["ruler_name"],
            "ruler": rid,
            "people": people,
            "generation": generation,
            "value": f"{name} {epithet}" if epithet else name,
            "meaning": meaning,
            "epithet": epithet,
            "features": ranked,
        }
    taken = set()
    houses = sorted(houses, key=lambda h: w.reign_order[w.houses[h]["founder"]])
    for hid in houses:
        h = w.houses[hid]
        founded = w.reigns[h["founder"]]["start"]
        people = people_at(w, h["seat"], founded)
        slot = f"slot:{hid}:name"
        value, formed, meaning = lore.names.draw(
            people,
            lambda lang, rng, long, y=founded: names.house_name(lang, rng, y, long),
            slot,
            generation,
            names.PLACE_LENGTH,
            taken,
            lore.names.tongues.of(people).changes_between(founded, TOLD_IN),
        )
        taken.add(value.lower())
        lore.slots[slot] = {
            "kind": "house_name",
            "provider": PROVIDERS["house_name"],
            "house": hid,
            "people": people,
            "generation": generation,
            "value": value,
            "meaning": meaning,
            "formed_in": founded,
            "formed_as": formed,
        }
    taken = {s["value"].lower() for s in lore.slots.values() if s["kind"] == "place_name"}
    for capital in sorted(realms):
        people = people_at(w, capital, TOLD_IN)
        slot = f"slot:realm{capital}:name"
        value, _, meaning = lore.names.draw(
            people,
            lambda lang, rng, long: names.realm_name(lang, rng, TOLD_IN, long),
            slot,
            generation,
            names.PLACE_LENGTH,
            taken,
        )
        taken.add(value.lower())
        lore.slots[slot] = {
            "kind": "realm_name",
            "provider": PROVIDERS["realm_name"],
            "capital": capital,
            "people": people,
            "generation": generation,
            "value": value,
            "meaning": meaning,
        }
    return sorted(rulers, key=w.reign_order.get), houses, realms


def always(w, s):
    return True


def place_of(key):
    return lambda s: s["roles"][key]


def near(w, s):
    return bool(near_deposits(w, s["roles"]["place"]))


# (id, situation kind, group, requirement, apply, entity kind or None, entity place)
MODULES = [
    (
        "flight_day",
        "refuge_origin",
        "memory",
        lambda w, s: w.alive(s["roles"]["refuge"]),
        m_flight_day,
        None,
        None,
    ),
    (
        "hill_oath",
        "refuge_origin",
        "memory",
        lambda w, s: s["marginal"] and w.refuge_born(s["roles"]["refuge_people"]),
        m_hill_oath,
        None,
        None,
    ),
    (
        "carried_hearthstone",
        "refuge_origin",
        "relic",
        always,
        m_hearthstone,
        "hearthstone",
        place_of("refuge"),
    ),
    ("trail_of_flight", "refuge_origin", "relic", always, m_trail, "trail", place_of("refuge")),
    (
        "treaty_stone",
        "feud_chain",
        "outcome",
        lambda w, s: s["settled"] is not None,
        m_treaty_stone,
        "treaty_stone",
        place_of("holder"),
    ),
    (
        "blood_price",
        "feud_chain",
        "outcome",
        lambda w, s: s["settled"] is not None and s["paid"] > 0,
        m_blood_price,
        None,
        None,
    ),
    (
        "unhealed_feud",
        "feud_chain",
        "outcome",
        lambda w, s: s["settled"] is None,
        m_unhealed,
        None,
        None,
    ),
    ("lament", "feud_chain", "outcome", lament_ok, m_lament, None, None),
    (
        "old_workings",
        "former_mining_village",
        "remnant",
        near,
        m_old_workings,
        "old_workings",
        place_of("place"),
    ),
    (
        "slag_heaps",
        "former_mining_village",
        "remnant",
        lambda w, s: any(r.get("workshop") for r in w.rows[s["roles"]["place"]].values()),
        m_slag,
        "slag_heaps",
        place_of("place"),
    ),
    ("worked_out", "former_mining_village", "memory", near, m_worked_out, None, None),
    (
        "the_finding",
        "former_mining_village",
        "memory",
        lambda w, s: bool(finds_near(w, s["roles"]["place"])),
        m_finding,
        None,
        None,
    ),
    (
        "lean_years",
        "former_mining_village",
        "memory",
        lambda w, s: None not in lean_rows(w, s),
        m_lean,
        None,
        None,
    ),
    (
        "fallen_market",
        "declining_town",
        "remnant",
        lambda w, s: s["held_market"],
        m_fallen_market,
        "market_square",
        place_of("place"),
    ),
    (
        "empty_quarters",
        "declining_town",
        "remnant",
        lambda w, s: s["now"] <= 0.4 * s["peak"],
        m_empty_quarters,
        "ruined_quarters",
        place_of("place"),
    ),
    ("former_greatness", "declining_town", "memory", always, m_former_greatness, None, None),
    ("pestilence", "declining_town", "memory", always, m_pestilence, None, None),
    ("mothers_day", "founding_lineage", "bond", always, m_mothers_day, None, None),
    (
        "founders_cairn",
        "founding_lineage",
        "bond",
        lambda w, s: w.alive(s["roles"]["mother"]),
        m_cairn,
        "founders_cairn",
        place_of("mother"),
    ),
    ("plague_pit", "great_dying", "mark", always, m_plague_pit, "plague_pit", place_of("place")),
    (
        "boundary_stone",
        "great_dying",
        "mark",
        always,
        m_boundary_stone,
        "boundary_stone",
        place_of("place"),
    ),
    ("plague_vow", "great_dying", "memory", always, m_vow, None, None),
    (
        "spared",
        "great_dying",
        "memory",
        lambda w, s: spared_neighbour(w, s) is not None,
        m_spared,
        None,
        None,
    ),
    (
        "hunger_stone",
        "hunger_years",
        "mark",
        always,
        m_hunger_stone,
        "hunger_stone",
        place_of("place"),
    ),
    ("common_granary", "hunger_years", "mark", always, m_granary, None, None),
    ("hunger_cause", "hunger_years", "memory", always, m_hunger_cause, None, None),
    ("lost_cause", "lost_village", "memory", always, m_lost_cause, None, None),
    ("treasure", "lost_village", "memory", always, m_treasure, None, None),
    ("finder", "ore_finding", "memory", always, m_finder, None, None),
    ("beast", "ore_finding", "memory", always, m_beast, None, None),
    (
        "famine_graves",
        "regional_famine",
        "mark",
        always,
        m_graves,
        "famine_graves",
        place_of("worst"),
    ),
    (
        "memorial_stone",
        "regional_famine",
        "mark",
        always,
        m_memorial,
        "memorial_stone",
        place_of("worst"),
    ),
    (
        "denial",
        "regional_famine",
        "memory",
        lambda w, s: bool(denial_options(w, s)),
        m_denial,
        None,
        None,
    ),
    (
        "hoarding",
        "regional_famine",
        "memory",
        lambda w, s: bool(hoard_options(w, s)),
        m_hoarding,
        None,
        None,
    ),
    (
        "took_in_hungry",
        "regional_famine",
        "haven",
        lambda w, s: s["roles"]["haven"] is not None,
        m_took_in,
        None,
        None,
    ),
    (
        "bread_dole",
        "regional_famine",
        "haven",
        lambda w, s: s["roles"]["haven"] is not None,
        m_bread_dole,
        None,
        None,
    ),
    ("king_list", "royal_house", "memory", always, m_king_list, None, None),
    (
        "royal_barrows",
        "royal_house",
        "memory",
        always,
        m_barrows,
        "royal_barrows",
        place_of("seat"),
    ),
    (
        "inauguration_stone",
        "royal_house",
        "memory",
        lambda w, s: s["restored"] or s["roles"]["house"] == oldest_house(w),
        m_inauguration,
        "inauguration_stone",
        place_of("seat"),
    ),
    (
        "founders_tomb",
        "royal_house",
        "memory",
        always,
        m_founders_tomb,
        "founders_tomb",
        place_of("seat"),
    ),
    (
        "victory_chapel",
        "conquest",
        "mark",
        lambda w, s: s["kept"],
        m_chapel,
        "victory_chapel",
        place_of("battle"),
    ),
    (
        "cairn_of_the_fallen",
        "conquest",
        "mark",
        always,
        m_cairn_of_fallen,
        "fallen_cairn",
        place_of("battle"),
    ),
    (
        "tribute_stone",
        "conquest",
        "mark",
        lambda w, s: s["kept"],
        m_tribute_stone,
        "tribute_stone",
        place_of("conquered"),
    ),
    (
        "liberation_day",
        "liberation",
        "memory",
        lambda w, s: w.alive(s["roles"]["rebel"]),
        m_liberation_day,
        None,
        None,
    ),
    (
        "oath_of_the_free",
        "liberation",
        "memory",
        lambda w, s: w.alive(s["roles"]["rebel"]),
        m_oath_of_free,
        None,
        None,
    ),
    (
        "broken_yoke",
        "liberation",
        "memory",
        always,
        m_broken_yoke,
        "broken_yoke",
        place_of("rebel"),
    ),
    ("empty_hall", "fallen_seat", "memory", always, m_empty_hall, "empty_hall", place_of("place")),
    ("kept_crown", "fallen_seat", "memory", always, m_kept_crown, None, None),
    (
        "fallen_barrows",
        "fallen_seat",
        "memory",
        great_house,
        m_fallen_barrows,
        "royal_barrows",
        place_of("place"),
    ),
    (
        "partition_stone",
        "broken_realm",
        "memory",
        always,
        m_partition_stone,
        "partition_stone",
        place_of("realm"),
    ),
    (
        "cadet_oath",
        "broken_realm",
        "memory",
        lambda w, s: bool(cadets(w, s)),
        m_cadet_oath,
        None,
        None,
    ),
    ("sundering_lament", "broken_realm", "memory", always, m_sundering, None, None),
]
POLITICAL = ("royal_house", "conquest", "liberation", "fallen_seat", "broken_realm")
CLAIMS_OF = {
    "refuge_origin": raid_claims,
    "royal_house": house_claims,
    "conquest": conquest_claims,
    "liberation": liberation_claims,
}
# Every lost village keeps its ruins, outside the competing groups.
ALWAYS = {"ruins": {"situation": "lost_village", "group": "always"}}


def build(record, generation=0, layers=None, generation_of=None, common_generation=0):
    """Lore from one saved history, as plain records referring to the history's IDs. generation
    redraws every name and nothing else. layers, the region's saved layers, lets place names
    tell of the ground and gives each people its myths, which need the land; generation_of
    redraws chosen deity names (keyed k{people}:d{i}) or the place names of one founding people
    (keyed places:k{people}) with their own generation. common_generation redraws the English
    words of Common names."""
    w = World(record)
    lore = Lore(w, generation, layers)
    lore.generation_of = dict(generation_of or {})
    found = situations(w)
    for s in found:
        if s["kind"] == "lost_village" and (s["roles"]["village"], "ruins") not in lore.kinds_at:
            ruins(lore, s)
            lore.kinds_at.add((s["roles"]["village"], "ruins"))
        groups = defaultdict(list)
        for m in MODULES:
            if m[1] == s["kind"]:
                groups[m[2]].append(m)
        for group, mods in groups.items():
            eligible = [
                m
                for m in mods
                if m[3](w, s) and (m[5] is None or (m[6](s), m[5]) not in lore.kinds_at)
            ]
            if not eligible:
                continue
            mid, _, _, _, apply, kind, where = eligible[
                int(seeded(w.seed, "group", s["id"], group).integers(len(eligible)))
            ]
            if kind is not None:
                lore.kinds_at.add((where(s), kind))
            apply(lore, s)
            lore.applied.append({"situation": s["id"], "module": mid, "group": group})
        if s["kind"] in CLAIMS_OF:
            CLAIMS_OF[s["kind"]](lore, s)
    names.name_places_and_peoples(lore)
    name_famines(lore, [s for s in found if s["kind"] == "regional_famine"])
    rulers, houses, realms = name_rulers(lore, found)
    myths = []
    if layers is not None:
        told, myths = myth.tell(lore, layers, generation_of)
        found = found + told
    common_section = common.common_names(lore, layers, common_generation)
    identities = defaultdict(list)
    for s in found:
        if s["kind"] == "refuge_origin" and w.alive(s["roles"]["refuge"]):
            identities[s["roles"]["refuge"]].append("refugee_community")
        elif s["kind"] == "former_mining_village":
            identities[s["roles"]["place"]].append("former_mining_village")
        elif s["kind"] == "declining_town":
            identities[s["roles"]["place"]].append("declining_town")
    return {
        "situations": found,
        "identities": {str(p): sorted(set(v)) for p, v in sorted(identities.items())},
        "applied": lore.applied,
        "figures": lore.figures,
        "entities": lore.entities,
        "customs": lore.customs,
        "claims": lore.claims,
        "slots": lore.slots,
        "languages": names.languages(lore),
        "rulers": [w.reigns[rid] for rid in rulers],
        "houses": [w.houses[hid] for hid in houses],
        "realms": sorted(realms),
        "myths": myths,
        "common": common_section,
        "filter": lore.names.bad.record() | {"rejected": dict(sorted(lore.names.rejected.items()))},
    }
