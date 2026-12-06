"""Names from each people's language: provider tongues-v2. See docs/languages.md.

A place is named in the year it was founded, from the language its founding people spoke then:
words true of the place, or meaningless roots, joined in the grammar's compound order. The name
then takes each later sound change of that language until another people holds the place or it
is abandoned, after which it is a fossil. A people's name is formed when the people arises, and a
figure's from meaningful words of its people's language as it is told.

Names are drawn from the saved history alone, with their own seeds, and change nothing in it.
"""

import numpy as np
from scipy import ndimage as ndi

from ..climate import ACTS_AS, FOREST, MARSH, SWAMP
from . import offensive
from .language import (
    AFFIXES,
    CORE_WORDS,
    EVENT_WORDS,
    FUNCTION_WORDS,
    MARKERS,
    ROOTS,
    VOWELS,
    Tongues,
    evolve,
    quality,
    repeats_syllable,
    skewed,
    speakable,
)
from .sift import TOLD_IN, seeded

PROVIDER = "tongues-v2"
# Words with a meaning, which names reuse. A place's name may use a word only where it is true
# of the place: its ground from the region's layers, or its founding from the history. Heads come
# in order of salience; town fits every place.
HEADS = {
    "mountain": "ground at least 400 m above its lowest point within 5 km, or above 1,200 m",
    "sea": "the sea within 2 km",
    "lake": "a lake within 2 km",
    "river": "a river within 1 km",
    "marsh": "marsh or swamp",
    "hill": "ground 150-400 m above its lowest point within 5 km",
    "wood": "forest, or a place founded by woodland pioneers",
    "hold": "a refuge founded by households driven out by raiders",
    "well": "a well village",
    "field": "farmland at its founding, out of the forest",
    "town": "any place",
}
QUALIFIERS = {
    "old": "one of the places the founding groups settled in year 0",
    "new": "founded in year 1000 or later from another place",
    "north": "8 km or more north of the place that founded it",
    "south": "8 km or more south of the place that founded it",
    "east": "8 km or more east of the place that founded it",
    "west": "8 km or more west of the place that founded it",
    "high": "above 800 m",
    "white": "a mean temperature below 3 °C",
    "green": "moist open country or forest",
    "red": "desert or sparse steppe",
    "black": "swamp",
    "copper": "a known copper deposit within 5 km",
    "iron": "a known bog iron deposit within 5 km",
}
MEANINGS = HEADS | QUALIFIERS
RIVER_KM2 = 128  # the drainage area from which the atlas draws a river (region.CHANNEL_AREA)
PLACE_LENGTH, PERSON_LENGTH = (4, 11), (3, 10)
PERSON_SYLLABLES = 4
# Words a figure's name may combine: a quality or a thing before a thing, as in Wolfheart.
NAME_QUALITIES = "big good bright dark grey long red white black high far deep cold".split()
NAME_THINGS = (
    "wolf bear deer oak star sun moon fire stone spear song oath gift bird horse snow storm "
    "dawn heart hand"
).split()


def vowels_in(word):
    return sum(s in VOWELS for s in word)


def root(lang, rng, year, syllables=None):
    """A meaningless root of the language as it stood in year."""
    keys = [k for k in ROOTS if syllables is None or vowels_in(lang.word(k, year)) == syllables]
    return lang.word(skewed(rng, keys or ROOTS, lang.sounds.exponent), year)


def place_name(lang, rng, year, facts, long=False):
    """A place name formed in year and what each of its words means, None for a root with no
    meaning. facts gives the heads and qualifiers true of the place."""
    heads, qualifiers = facts
    head = skewed(rng, heads, 1.5)
    pattern = "long" if long else skewed(rng, lang.grammar.patterns, 1.5)
    if pattern == "RH" and head == "town" and rng.random() < 0.6:
        # Town fits every place and tells nothing, so a root and town mostly gives way to a
        # name of roots; it would also start every name alike in a head-first language.
        pattern = "R"
    word = {m: lang.word(m, year) for m in (head, *qualifiers)}
    if pattern == "QH" and qualifiers:
        q = qualifiers[int(rng.integers(len(qualifiers)))]
        parts = lang.grammar.compound((word[q], q), (word[head], head))
    elif pattern in ("QH", "RH"):
        parts = lang.grammar.compound((root(lang, rng, year), None), (word[head], head))
    elif pattern == "R":
        parts = [(root(lang, rng, year, 2), None)]
    elif pattern == "RR":
        parts = [(root(lang, rng, year), None), (root(lang, rng, year, 1), None)]
    else:
        modifier = (lang.join([root(lang, rng, year), root(lang, rng, year)]), None)
        parts = lang.grammar.compound(modifier, (word[head], head))
    if any(p[0] is None for p in parts):
        return None, None
    return lang.join([p[0] for p in parts]), [p[1] for p in parts]


def people_name(lang, rng, year, long=False):
    """A people's name: a root, any root alike so related peoples do not share one, and the
    people affix."""
    roots = [lang.word(ROOTS[int(rng.integers(len(ROOTS)))], year) for _ in range(2 if long else 1)]
    stem = lang.join(roots) if long else roots[0]
    if stem is None:
        return None, None
    parts = lang.grammar.derive("people", stem)
    return lang.join([lang.word(p, year) if isinstance(p, str) else p for p in parts]), None


def person_name(lang, rng, year, long=False):
    """A figure's name from meaningful words, and their meanings in order."""
    thing = NAME_THINGS[int(rng.integers(len(NAME_THINGS)))]
    pick = int(rng.integers(6))
    if long or pick < 3:
        other = NAME_QUALITIES[int(rng.integers(len(NAME_QUALITIES)))]
    elif pick < 5:
        other = NAME_THINGS[int(rng.integers(len(NAME_THINGS)))]
    else:
        parts = lang.grammar.derive("person", thing)
        meaning = [p.lstrip("~") if p.startswith("~") else p for p in parts]
        return lang.join([lang.word(p, year) for p in parts]), meaning
    words = [other, NAME_THINGS[int(rng.integers(len(NAME_THINGS)))]] if long else [other]
    meaning = list(dict.fromkeys(m for part in lang.grammar.compound(words, [thing]) for m in part))
    return lang.join([lang.word(m, year) for m in meaning]), meaning


def house_name(lang, rng, year, long=False):
    """A house's name: the plural of an emblem, as in the Wolves, or of a quality and an emblem
    if long, and what each part means."""
    thing = NAME_THINGS[int(rng.integers(len(NAME_THINGS)))]
    words = [thing]
    if long:
        quality = NAME_QUALITIES[int(rng.integers(len(NAME_QUALITIES)))]
        words = [m for part in lang.grammar.compound([quality], [thing]) for m in part]
    stem = lang.join([lang.word(m, year) for m in words])
    if stem is None:
        return None, None
    parts = lang.grammar.derive("plural", stem)
    meaning = [m for p in parts for m in (["plural"] if isinstance(p, str) else words)]
    return lang.join([lang.word(p, year) if isinstance(p, str) else p for p in parts]), meaning


def realm_name(lang, rng, year, long=False):
    """A realm's name: a root, or two if long, with the place affix; the root means nothing."""
    roots = [root(lang, rng, year) for _ in range(2 if long else 1)]
    stem = lang.join(roots) if long else roots[0]
    if stem is None:
        return None, None
    parts = lang.grammar.derive("place", stem)
    word = lang.join([lang.word(p, year) if isinstance(p, str) else p for p in parts])
    return word, [p.lstrip("~") if isinstance(p, str) else None for p in parts]


class Names:
    """Draws names that do not repeat and spell no listed bad word, and remembers the figure
    names given and the slots whose draw rejected a bad word."""

    def __init__(self, w, bad=None):
        self.w, self.tongues, self.figures = w, Tongues(w), set()
        self.bad = offensive.default() if bad is None else bad
        self.rejected = {}

    def draw(self, people, make, slot, generation, length, taken=(), changes=(), syllables=99):
        """The first name make draws that, aged by changes, is within length, not taken and
        spells no bad word in its aged or first form; the form it first took; and its meaning.
        After 300 tries make is asked for long names, and after 600 any length or number of
        syllables will do."""
        lang, rng = self.tongues.of(people), seeded(self.w.seed, slot, generation)
        for tries in range(2000):
            word, meaning = make(lang, rng, tries >= 300)
            aged = evolve(changes, word) if word else None
            if not word or repeats_syllable(aged) or not speakable(aged):
                continue
            name, formed = lang.sounds.spell(aged), lang.sounds.spell(word)
            fits = length[0] <= len(name) <= (length[1] if tries < 600 else 99)
            fits = fits and (tries >= 600 or vowels_in(aged) <= syllables)
            if fits and name.lower() not in taken:
                if self.bad.flags(name, formed):
                    self.rejected[slot] = self.rejected.get(slot, 0) + 1
                    continue
                return name, formed, meaning
        raise ValueError(f"no name left for {slot}")

    def person(self, people, slot, generation, year=TOLD_IN):
        """A figure's name in its people's language as it stood in year."""
        name, _, meaning = self.draw(
            people,
            lambda lang, rng, long: person_name(lang, rng, year, long),
            slot,
            generation,
            PERSON_LENGTH,
            self.figures,
            syllables=PERSON_SYLLABLES,
        )
        self.figures.add(name.lower())
        return name, meaning


def founding_people(w, place):
    """The people a place had at its founding census, else at its first census recording one."""
    for year in [w.sites[place]["founded"], *sorted(w.rows[place])]:
        if (people := w.people(place, year)) is not None:
            return people
    return None


def ground(layers):
    """Per-cell facts a name may tell, from the region's layers."""
    elevation, ocean = layers["elevation_m"], layers["ocean"]
    lake = layers["lake_id"] >= 0
    river = (layers["contributing_km2"] >= RIVER_KM2) & ~ocean & ~lake
    return {
        "sea": ndi.maximum_filter(ocean, size=5),
        "lake": ndi.maximum_filter(lake, size=5),
        "river": ndi.maximum_filter(river, size=3),
        "relief": elevation - ndi.minimum_filter(elevation, size=11),
        "elevation": elevation,
        "biome": layers["biome_id"],
        "temperature": layers["temperature_c"],
        "moisture": layers["moisture_ratio"],
    }


def place_facts(w, land):
    """For each place, the heads and qualifiers true of it, as HEADS and QUALIFIERS define
    them. Without land, only what the history records."""
    refuges = {
        (e["details"]["refuge"], e["year"])
        for e in w.events
        if e["type"] == "raid" and e["details"].get("refuge") is not None
    }
    known = [
        (d["cell"], d["mineral"]) for d in w.record["geography"]["deposits"] if not d["hidden"]
    ]
    out = {}
    for p, site in w.sites.items():
        cell, parent, founded = site["cell"], site["parent"], site["founded"]
        row = w.row(p, founded) or {}
        true = {"town"}
        forest = False
        if land is not None:
            g = {k: v.flat[cell] for k, v in land.items()}
            biome = int(g["biome"])
            forest = int(ACTS_AS[biome]) in FOREST
            relief = float(g["relief"])
            true |= {k for k in ("sea", "lake", "river") if g[k]}
            true |= {"mountain"} if relief >= 400 or g["elevation"] >= 1200 else set()
            true |= {"hill"} if 150 <= relief < 400 else set()
            true |= {"marsh"} if biome in (MARSH, SWAMP) else set()
            true |= {"wood"} if forest else set()
            true |= {"high"} if g["elevation"] >= 800 else set()
            true |= {"white"} if g["temperature"] < 3 else set()
            true |= (
                {"green"}
                if g["moisture"] >= 1.5 and (forest or ACTS_AS[biome] in (0, 1))
                else set()
            )
            true |= {"red"} if int(ACTS_AS[biome]) == 5 else set()
            true |= {"black"} if biome == SWAMP else set()
        true |= {"wood"} if site["kind"] == "pioneer" else set()
        true |= {"hold"} if (p, founded) in refuges else set()
        true |= {"well"} if site["kind"] == "well" else set()
        if row.get("crop", 0) > row.get("grazing", 0) and not forest:
            true.add("field")
        for d, mineral in known:
            if w.km(d, p) <= 5:
                true.add("copper" if mineral == "copper" else "iron")
        if parent is None and founded == 0:
            true.add("old")
        if parent is not None:
            true |= {"new"} if founded >= 1000 else set()
            (py, px), (y, x) = divmod(w.sites[parent]["cell"], w.width), divmod(cell, w.width)
            if np.hypot(y - py, x - px) >= 8:
                if abs(y - py) >= abs(x - px):
                    true.add("north" if y < py else "south")
                else:
                    true.add("west" if x < px else "east")
        out[p] = ([h for h in HEADS if h in true], [q for q in QUALIFIERS if q in true])
    return out


def held_until(w, place, people):
    """The year a place's founding people stopped holding it, by abandonment or another
    people's census, else TOLD_IN."""
    founded = w.sites[place]["founded"]
    years = sorted(y for y in w.rows[place] if y > founded)
    for y in years:
        if not w.alive(place, y) or w.people(place, y) not in (None, people):
            return y
    return years[-1] if years and years[-1] < TOLD_IN else TOLD_IN


def name_places_and_peoples(lore):
    """Give every place and people of the history a name slot, unique among places and among
    peoples, places first founded first. Returns the place names."""
    w, names, generation = lore.w, lore.names, lore.generation
    taken, out = set(), {}
    facts = place_facts(w, None if lore.layers is None else ground(lore.layers))
    for site in sorted(w.sites.values(), key=lambda s: (s["founded"], s["id"])):
        p, people, founded = site["id"], founding_people(w, site["id"]), site["founded"]
        until = held_until(w, p, people)
        lang = names.tongues.of(people)
        changes = lang.changes_between(founded, until)
        slot = f"slot:p{p}:name"
        own = lore.generation_of.get(f"places:k{people}", generation)
        value, formed, meaning = names.draw(
            people,
            lambda lang, rng, long, f=facts[p], y=founded: place_name(lang, rng, y, f, long),
            slot,
            own,
            PLACE_LENGTH,
            taken,
            changes,
        )
        taken.add(value.lower())
        out[p] = value
        lore.slots[slot] = {
            "kind": "place_name",
            "provider": PROVIDER,
            "place": p,
            "people": people,
            "generation": own,
            "value": value,
            "meaning": meaning,
            "formed_in": founded,
            "formed_as": formed,
            "aged_until": until,
        }
    held = set()
    for people, src in enumerate(w.peoples):
        slot, born = f"slot:k{people}:name", src.get("year", 0)
        value, formed, _ = names.draw(
            people,
            lambda lang, rng, long, y=born: people_name(lang, rng, y, long),
            slot,
            generation,
            PLACE_LENGTH,
            held,
            names.tongues.of(people).changes_between(born, TOLD_IN),
        )
        held.add(value.lower())
        lore.slots[slot] = {
            "kind": "people_name",
            "provider": PROVIDER,
            "people": people,
            "generation": generation,
            "value": value,
            "formed_in": born,
            "formed_as": formed,
        }
    return out


def entry_record(lang, meaning, year=TOLD_IN):
    form, since, origin = lang.entry(meaning, year)
    out = {"word": lang.sounds.spell(form).lower(), "since": since}
    origin = dict(origin)
    if "from" in origin and origin["origin"] == "borrowed":
        origin["from"] = f"people:{origin['from']}"
    if "event" in origin:
        origin["event"] = f"event:{origin['event']}"
    return out | origin


def languages(lore):
    """Each people's language: its birth and parent, its dated sound changes, its grammar, its
    quality, how it writes each place word, and for living peoples a dictionary."""
    out = {}
    tongues = lore.names.tongues
    for people, src in enumerate(lore.w.peoples):
        lang = tongues.of(people)
        g = lang.grammar
        words = {m: lang.word(m) for m in lang_meanings()}
        record = {
            "born": lang.born,
            "parent": src.get("people_fled"),
            "sound_changes": [[y, c] for y, c in lang.changes],
            "grammar": {
                "order": g.order,
                "modifier_first": g.modifier_first,
                "affixes": {
                    a: [g.positions[a], lang.sounds.spell(lang.word("~" + a)).lower()]
                    for a in AFFIXES + MARKERS
                },
                "postpositions": g.postpositions,
            },
            "quality": quality(words, lang.sounds),
            "words": {m: lang.sounds.spell(lang.word(m)).lower() for m in MEANINGS},
        }
        if people in lore.w.living_peoples:
            record["dictionary"] = {
                m: entry_record(lang, m) for m in lang_meanings() if lang.word(m) is not None
            }
        out[people] = record
    return out


def lang_meanings():
    return CORE_WORDS + list(MEANINGS) + list(EVENT_WORDS) + FUNCTION_WORDS
