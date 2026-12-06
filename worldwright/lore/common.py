"""Common: the trade speech of a world's largest trade network, rendered as English.

Library 6, provider common-en-v1 (docs/common-tongue.md). The network is the largest connected
set of living places joined by routes that carried goods in the year the lore is told, by
households. Common grew from the tongue of the people holding most of its households. A world
whose network holds under MIN_SHARE of living households keeps Common only as a convention of
the telling.

A name takes a Common form as follows. A place or house name still transparent to its holders,
every part meaningful and the name what its people would form from their words today, is
calqued into English, modifier first. Any other name is kept as it is. A realm is its polity's
kind and its capital's Common name, a deity keeps its name with its year-0 meaning as an
epithet, and a famine's value takes its worst-hit place's Common name. Everything reads the
saved history and the native name slots; the one draw, the choice among English words, has its
own keys.
"""

from collections import defaultdict

from .myth import QUALITIES as DEITY_QUALITIES
from .myth import SPHERE_WORDS
from .names import HEADS, QUALIFIERS, ground, place_facts
from .sift import TOLD_IN, seeded

PROVIDER = "common-en-v1"
MIN_SHARE = 0.10
# English words for the meanings a place name may use, plain modern words first. A seeded draw
# picks among them; each keeps the meaning.
PLACE_WORDS = {
    "mountain": ["mount", "peak"],
    "sea": ["sea", "shore"],
    "lake": ["lake", "water"],
    "river": ["river", "water"],
    "marsh": ["marsh", "fen"],
    "hill": ["hill", "knoll"],
    "wood": ["wood", "grove"],
    "hold": ["hold"],
    "well": ["well", "spring"],
    "field": ["field", "meadow"],
    "town": ["town"],
    "old": ["old"],
    "new": ["new"],
    "north": ["north"],
    "south": ["south"],
    "east": ["east"],
    "west": ["west"],
    "high": ["high"],
    "white": ["white"],
    "green": ["green"],
    "red": ["red"],
    "black": ["black"],
    "copper": ["copper"],
    "iron": ["iron"],
}
# A house is the plural of an emblem, as in the Grey Wolves.
PLURALS = {
    "wolf": "wolves",
    "bear": "bears",
    "deer": "deer",
    "oak": "oaks",
    "star": "stars",
    "sun": "suns",
    "moon": "moons",
    "fire": "fires",
    "stone": "stones",
    "spear": "spears",
    "song": "songs",
    "oath": "oaths",
    "gift": "gifts",
    "bird": "birds",
    "horse": "horses",
    "snow": "snows",
    "storm": "storms",
    "dawn": "dawns",
    "heart": "hearts",
    "hand": "hands",
}
KINDS = {"chiefdom": "Chiefdom", "city-state": "City", "kingdom": "Kingdom", "empire": "Empire"}
AFFIXES = ("plural", "person", "place", "people")
# Common words a filter entry wrongly catches, cleared after review. Empty at first.
ALLOW = ()

assert set(PLACE_WORDS) == set(HEADS) | set(QUALIFIERS)


# The network


def people_then(w, place, year):
    """A place's people at its last census in or before year."""
    for y in sorted((y for y in w.rows[place] if y <= year), reverse=True):
        if (k := w.people(place, y)) is not None:
            return k
    return None


def network(w):
    """The largest trade network in the told year and the people Common grew from."""
    snap = next(s for s in w.record["snapshots"] if s["year"] == TOLD_IN)
    households = {r["id"]: r["households"] for r in snap["sites"] if not r["abandoned"]}
    parent = {p: p for p in households}

    def root(p):
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    for r in snap.get("routes", []):
        a, b = r["from"], r["to"]
        carried = sum(r.get(k, 0.0) for k in ("food", "ore", "fuel", "metal"))
        if a in households and b in households and carried > 0:
            ra, rb = root(a), root(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
    groups = defaultdict(list)
    for p in households:
        groups[root(p)].append(p)
    living = sum(households.values())
    best = max(groups.values(), key=lambda g: (sum(households[p] for p in g), -min(g)))
    best = sorted(best) if len(best) > 1 else []
    held = sum(households[p] for p in best)
    by_people = defaultdict(float)
    for p in best:
        k = w.people(p, TOLD_IN)
        if k is not None:
            by_people[k] += households[p]
    share = held / living if living else 0.0
    source = None
    if by_people and share >= MIN_SHARE:
        source = max(by_people, key=lambda k: (by_people[k], -k))
    since = None
    if source is not None:
        members = set(best)
        since = next(
            (
                e["year"]
                for e in w.events
                if e["type"] in ("market_opened", "city_emerged")
                and e.get("site") in members
                and people_then(w, e["site"], e["year"]) == source
            ),
            0,
        )
    return {
        "source": source,
        "since": since,
        "places": best if source is not None else [],
        "households": round(held, 3),
        "living_households": round(living, 3),
        "share": round(share, 4),
    }


# Transparency


def reform(lang, kind, meaning, year=TOLD_IN):
    """The sounds a people would form today for a name of this kind and meaning, else None."""
    if not meaning or any(m is None for m in meaning):
        return None
    if kind == "house_name":
        stem_words = [m for m in meaning if m not in AFFIXES]
        stem = lang.join([lang.word(m, year) for m in stem_words])
        if stem is None or any(lang.word(m, year) is None for m in stem_words):
            return None
        parts = lang.grammar.derive("plural", stem)
        return lang.join([lang.word(p, year) if isinstance(p, str) else p for p in parts])
    words = [lang.word(("~" + m) if m in AFFIXES else m, year) for m in meaning]
    if any(x is None for x in words):
        return None
    return lang.join(words)


def transparent(lang, kind, value, meaning, year=TOLD_IN):
    form = reform(lang, kind, meaning, year)
    return form is not None and lang.sounds.spell(form).lower() == value.lower()


# English


def place_order(meaning):
    """A place name's meanings in English order: qualifiers before heads."""
    return sorted(meaning, key=lambda m: (m in HEADS, meaning.index(m)))


def compound(words):
    return "".join(words).capitalize()


def deity_epithet(meaning):
    """A deity's year-0 meaning as an English epithet, such as 'the Old Sky Father'."""
    things = {w for ws in SPHERE_WORDS.values() for w in ws}
    if "person" in meaning:
        thing = next(m for m in meaning if m != "person")
        return f"the One of the {thing.capitalize()}", [thing, "person"]
    order = sorted(
        meaning,
        key=lambda m: (0 if m in DEITY_QUALITIES else 1 if m in things else 2, meaning.index(m)),
    )
    return "the " + " ".join(m.capitalize() for m in order), order


def house_words(meaning):
    """A house's English name, such as 'the Grey Wolves', and its meanings in English order."""
    stem = [m for m in meaning if m != "plural"]
    thing = next(m for m in reversed(stem) if m in PLURALS)
    quality = [m for m in stem if m != thing]
    value = "the " + " ".join([*(q.capitalize() for q in quality), PLURALS[thing].capitalize()])
    return value, [*quality, thing, "plural"]


# Slots


def common_names(lore, layers=None, common_generation=0):
    """Give every place, house, realm, deity and famine a Common name slot, and return the
    common section."""
    w, slots, tongues, bad = lore.w, lore.slots, lore.names.tongues, lore.names.bad
    net = network(w)
    facts = place_facts(w, None if layers is None else ground(layers))
    taken = {s["value"].lower() for s in slots.values() if s["kind"] == "place_name"}
    out = {}

    def add(of, value, words, how, fallback=None, key=None):
        key = key or of.replace(":name", ":common")
        out[key] = {
            "kind": "common_name",
            "provider": PROVIDER,
            "of": of,
            "generation": common_generation,
            "value": value,
            "how": how,
            "words": words,
            "fallback": fallback,
        }

    place_common = {}
    order = sorted(w.sites.values(), key=lambda s: (s["founded"], s["id"]))
    for site in order:
        p = site["id"]
        of = f"slot:p{p}:name"
        slot = slots[of]
        native, meaning = slot["value"], slot["meaning"]
        held = slot["aged_until"] == TOLD_IN and w.alive(p) and slot["people"] is not None
        lang = tongues.of(slot["people"])
        if not (held and transparent(lang, "place_name", native, meaning)):
            add(of, native, [], "kept")
            place_common[p] = native
            continue
        english = place_order(meaning)
        options = [[]]
        for m in english:
            options = [o + [w_] for o in options for w_ in PLACE_WORDS[m]]
        rng = seeded(w.seed, "common", of, common_generation)
        options = [options[i] for i in rng.permutation(len(options))]
        chosen = None
        for i, words in enumerate(options):
            value = compound(words)
            if value.lower() not in taken and bad.match(value, words) is None:
                chosen = (value, words, None if i == 0 else "synonym")
                break
        if chosen is None:
            heads, qualifiers = facts[p]
            for q in qualifiers:
                if q in english:
                    continue
                value = f"{q.capitalize()} {compound(options[0])}"
                if value.lower() not in taken and bad.match(value, options[0]) is None:
                    chosen = (value, [q, *options[0]], "qualifier")
                    break
        if chosen is None:
            add(of, native, [], "kept", "kept")
            place_common[p] = native
            continue
        value, words, fallback = chosen
        taken.add(value.lower())
        place_common[p] = value
        add(of, value, words, "calque", fallback)

    for key, slot in list(slots.items()):
        if slot["kind"] == "house_name":
            lang = tongues.of(slot["people"])
            if transparent(lang, "house_name", slot["value"], slot["meaning"]):
                add(key, *house_words(slot["meaning"]), how="calque")
            else:
                add(key, slot["value"], [], "kept")
        elif slot["kind"] == "realm_name":
            capital = slot["capital"]
            kind = next(
                (
                    w.realms[(capital, y)]["kind"]
                    for y in sorted(w.years, reverse=True)
                    if (capital, y) in w.realms
                ),
                "kingdom",
            )
            value = f"the {KINDS.get(kind, 'Realm')} of {place_common[capital]}"
            add(key, value, [kind], "kind")
        elif slot["kind"] == "deity_name":
            epithet, words = deity_epithet(slot["meaning"])
            add(key, f"{slot['value']}, {epithet}", words, "epithet")
        elif slot["kind"] == "famine_name":
            value = f"{slot['epithet']} of {place_common[slot['place']]}"
            add(key, value, [], "epithet")
    slots.update(out)
    for key, slot in out.items():
        if bad.match(slot["value"]) is not None and slot["how"] != "kept":
            raise ValueError(f"{key}: a Common name spells a listed word")
    return {
        "provider": PROVIDER,
        "rendering": "English",
        "based_on": None if net["source"] is None else net["source"],
        "since": net["since"],
        "network": net["places"],
        "households": net["households"],
        "living_households": net["living_households"],
        "share": net["share"],
        "min_share": MIN_SHARE,
        "words": {"places": PLACE_WORDS, "houses": PLURALS, "realms": KINDS},
        "allow": list(ALLOW),
    }
