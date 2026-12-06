"""Authored lore modules and the builder that applies them to sifted situations.

Each situation kind has groups of competing modules. For each group a seeded draw picks one
eligible module, which may add entities, customs, figures and claims. A claim's status is judged
from the recorded events: true, false, or unsupported where the history cannot say.
"""

from collections import Counter, defaultdict

from . import names
from .sift import (
    BLOW_YEARS,
    DEPOSIT_KM,
    LIVING_MEMORY,
    NEAR_KM,
    TOLD_IN,
    World,
    blows,
    seeded,
    situations,
)

LIBRARY = {"name": "worldwright-lore", "version": "3"}
SETTINGS = {"supernatural": "none", "told_in": TOLD_IN, "living_memory_years": LIVING_MEMORY}
PROVIDERS = {
    "name": names.PROVIDER,
    "place_name": names.PROVIDER,
    "people_name": names.PROVIDER,
    "famine_name": "epithets-v3",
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
    "the Bitter Harvests",
    "the Empty Granaries",
    "the Withering",
    "the Years of Dust",
    "the Hungry Years",
]
ORDINALS = ["Second", "Third", "Fourth", "Fifth", "Sixth"]


class Lore:
    """The lore of one world as it is built."""

    def __init__(self, w, generation=0, layers=None):
        self.w, self.generation, self.layers = w, generation, layers
        self.figures, self.entities, self.customs, self.claims = [], [], [], []
        self.slots, self.applied, self.kinds_at = {}, [], set()
        self.names = names.Names(w)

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


def name_famines(lore, kept, place_names):
    """Provider epithets-v3: a famine's epithet, ranked by what sets it apart on its world,
    joined to the name of its worst-hit place, as in "the Long Dry of Kessavor"."""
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
            "value": f"{epithet} of {place_names[worst]}",
            "epithet": epithet,
            "source": source,
        }
        s["name"] = slot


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
]
# Every lost village keeps its ruins, outside the competing groups.
ALWAYS = {"ruins": {"situation": "lost_village", "group": "always"}}


def build(record, generation=0, layers=None):
    """Lore from one saved history, as plain records referring to the history's IDs. generation
    redraws every name and nothing else. layers, the region's saved layers, lets place names
    tell of the ground."""
    w = World(record)
    lore = Lore(w, generation, layers)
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
        if s["kind"] == "refuge_origin":
            raid_claims(lore, s)
    place_names = names.name_places_and_peoples(lore)
    name_famines(lore, [s for s in found if s["kind"] == "regional_famine"], place_names)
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
    }
