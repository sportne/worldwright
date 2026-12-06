"""Common: the trade speech of a world's largest trade network, rendered as English.

Library 6, provider common-en-v2 (docs/common-tongue.md). The network is the largest connected
set of living places joined by routes that carried goods in the year the lore is told, by
households. Common grew from the tongue of the people holding most of its households. A world
whose network holds under MIN_SHARE of living households keeps Common only as a convention of
the telling.

A name takes a Common form as follows. A place or house name still transparent to its holders,
every part meaningful and the name what its people would form from their words today, is
calqued into English, modifier first. A living place whose name means a feature but is no
longer transparent keeps its native name with the feature in English, as in Tzom Hill. Any
other name is kept. A realm is its polity's kind and its capital's Common name, a deity keeps
its name with its year-0 meaning as an epithet, and a famine takes its worst-hit place's Common
name. A Common name made from another name stores a pattern and that name's id, and is rendered
from the slots (render). Everything reads the saved history and the native name slots; the one
draw, the choice among English words, has its own keys.
"""

from collections import defaultdict

from .myth import QUALITIES as DEITY_QUALITIES
from .myth import SPHERE_WORDS
from .names import HEADS, QUALIFIERS, ground, place_facts
from .sift import TOLD_IN, seeded

PROVIDER = "common-en-v2"
MIN_SHARE = 0.10
# English words for the meanings a place name may use, plain modern words first. A seeded draw
# picks among them; each keeps the meaning.
PLACE_WORDS = {
    "mountain": ["mount", "peak", "fell", "crag"],
    "sea": ["sea", "shore", "strand"],
    "lake": ["lake", "water", "mere", "pool"],
    "river": ["river", "water", "brook", "ford"],
    "marsh": ["marsh", "fen", "moss", "mire"],
    "hill": ["hill", "knoll", "down", "rise"],
    "wood": ["wood", "grove", "holt", "shaw"],
    "hold": ["hold", "keep", "fort"],
    "well": ["well", "spring", "fount"],
    "field": ["field", "meadow", "lea"],
    "town": ["town", "stead", "ton"],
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
    "black": ["black", "dark"],
    "copper": ["copper"],
    "iron": ["iron"],
}
# English-only words a fallback may put before a calque, each true of the place by its own
# ground or history. They translate nothing in the native name.
EXTRA = {
    "upper": "at least 100 m above the place that founded it",
    "lower": "at least 100 m below the place that founded it",
    "market": "held a market at some census",
    "royal": "the capital of a realm at some census",
    "great": "a city in the told year",
    "little": "under 20 households in the told year",
    "dry": "moisture below half of what plants need",
}
# Fallback qualifiers used only when nothing more particular to the place is left.
LAST = ("green", "north", "south", "east", "west")
# Heads a half-translated name does not add, since nearly every place is a town.
NOT_PARTIAL = ("town",)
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


def extra_facts(w, land):
    """For each place, the EXTRA words true of it."""
    markets = {e["site"] for e in w.events if e["type"] == "market_opened"}
    capitals = {capital for capital, _ in w.realms}
    out = {}
    for p, site in w.sites.items():
        true = set()
        if land is not None and site["parent"] is not None:
            rise = float(land["elevation"].flat[site["cell"]]) - float(
                land["elevation"].flat[w.sites[site["parent"]]["cell"]]
            )
            true |= {"upper"} if rise >= 100 else {"lower"} if rise <= -100 else set()
        if land is not None and float(land["moisture"].flat[site["cell"]]) < 0.5:
            true.add("dry")
        true |= {"market"} if p in markets else set()
        true |= {"royal"} if p in capitals else set()
        row = w.row(p, TOLD_IN) if w.alive(p) else None
        if row:
            if row.get("city"):
                true.add("great")
            elif row.get("households", 0) < 20:
                true.add("little")
        out[p] = [q for q in EXTRA if q in true]
    return out


def fallback_qualifiers(qualifiers, extra, english):
    """Qualifiers to try before a calque, most particular first and LAST at the end."""
    first = [q for q in qualifiers if q not in LAST and q not in english]
    last = [q for q in qualifiers if q in LAST and q not in english]
    return [*first, *extra, *last]


def literal(pattern):
    """A pattern's fixed words, with its {fields} removed."""
    out, depth = [], 0
    for ch in pattern:
        depth += ch == "{"
        out.append(" " if depth else ch)
        depth -= ch == "}"
    return "".join(out)


def common_names(lore, layers=None, common_generation=0):
    """Give every place, house, realm, deity and famine a Common name slot, and return the
    common section. A Common name made from another name stores a pattern and the id of what it
    names, never that name's text: kept and half-translated names name their own native slot,
    realms their capital, famines their worst-hit place."""
    w, slots, tongues, bad = lore.w, lore.slots, lore.names.tongues, lore.names.bad
    net = network(w)
    land = None if layers is None else ground(layers)
    facts = place_facts(w, land)
    extras = extra_facts(w, land)
    taken = {s["value"].lower() for s in slots.values() if s["kind"] == "place_name"}
    out = {}

    def add(of, value, words, how, fallback=None, pattern=None, place=None, capital=None):
        out[of.replace(":name", ":common")] = {
            "kind": "common_name",
            "provider": PROVIDER,
            "of": of,
            "place": place,
            "capital": capital,
            "generation": common_generation,
            "value": value,
            "pattern": pattern,
            "how": how,
            "words": words,
            "fallback": fallback,
        }

    def calque(p, of, english):
        options = [[]]
        for m in english:
            options = [o + [w_] for o in options for w_ in PLACE_WORDS[m]]
        rng = seeded(w.seed, "common", of, common_generation)
        options = [options[i] for i in rng.permutation(len(options))]
        for i, words in enumerate(options):
            value = compound(words)
            if value.lower() not in taken and bad.match(value, words) is None:
                return value, words, None if i == 0 else "synonym"
        for q in fallback_qualifiers(facts[p][1], extras[p], english):
            for words in options:
                value = f"{q.capitalize()} {compound(words)}"
                if value.lower() not in taken and bad.match(value, [q, *words]) is None:
                    return value, [q, *words], "qualifier"
        return None

    def partial(p, of, native, meaning):
        heads = [m for m in meaning or [] if m in HEADS and m not in NOT_PARTIAL]
        if not heads or not w.alive(p):
            return None
        head = heads[0]
        choices = PLACE_WORDS[head]
        rng = seeded(w.seed, "common", of, common_generation, "partial")
        for i in rng.permutation(len(choices)):
            word = choices[i]
            value = f"{native} {word.capitalize()}"
            if value.lower() not in taken and bad.match(word) is None:
                return value, [word]
        return None

    order = sorted(w.sites.values(), key=lambda s: (s["founded"], s["id"]))
    for site in order:
        p = site["id"]
        of = f"slot:p{p}:name"
        slot = slots[of]
        native, meaning = slot["value"], slot["meaning"]
        held = slot["aged_until"] == TOLD_IN and w.alive(p) and slot["people"] is not None
        lang = tongues.of(slot["people"])
        clear = held and transparent(lang, "place_name", native, meaning)
        if clear and (chosen := calque(p, of, place_order(meaning))):
            value, words, fallback = chosen
            taken.add(value.lower())
            add(of, value, words, "calque", fallback)
            continue
        if half := partial(p, of, native, meaning):
            value, words = half
            taken.add(value.lower())
            pattern = "{of} " + words[0].capitalize()
            add(of, None, words, "partial", "partial" if clear else None, pattern)
            continue
        add(of, None, [], "kept", "kept" if clear else None, "{of}")

    for key, slot in list(slots.items()):
        if slot["kind"] == "house_name":
            lang = tongues.of(slot["people"])
            if transparent(lang, "house_name", slot["value"], slot["meaning"]):
                add(key, *house_words(slot["meaning"]), how="calque")
            else:
                add(key, None, [], "kept", pattern="{of}")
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
            pattern = f"the {KINDS.get(kind, 'Realm')} of {{capital}}"
            add(key, None, [kind], "kind", pattern=pattern, capital=capital)
        elif slot["kind"] == "deity_name":
            epithet, words = deity_epithet(slot["meaning"])
            add(key, None, words, "epithet", pattern=f"{{of}}, {epithet}")
        elif slot["kind"] == "famine_name":
            pattern = f"{slot['epithet']} of {{place}}"
            add(key, None, [], "epithet", pattern=pattern, place=slot["place"])
    slots.update(out)
    for key, slot in out.items():
        text = slot["value"] if slot["value"] is not None else literal(slot["pattern"])
        if bad.match(text, slot["words"]) is not None:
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
        "words": {"places": PLACE_WORDS, "extra": EXTRA, "houses": PLURALS, "realms": KINDS},
        "allow": list(ALLOW),
    }


def render(slots, key, common=False):
    """A slot's text: its value, or its pattern filled from the slots it names. In a Common
    slot, a place is named by its Common name."""
    slot = slots[key]
    if slot.get("value") is not None:
        return slot["value"]
    fields = {k: v for k, v in slot.items() if isinstance(v, str)}
    if slot.get("of") is not None:
        fields["of"] = render(slots, slot["of"])
    for role in ("place", "capital"):
        if slot.get(role) is not None:
            suffix = "common" if slot["kind"] == "common_name" else "name"
            fields[role] = render(slots, f"slot:p{slot[role]}:{suffix}")
    return slot["pattern"].format(**fields)
