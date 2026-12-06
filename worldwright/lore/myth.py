"""Myths held from year 0: lore library 5. See docs/mythology.md.

Each founding people holds a creation myth and an origin myth, built from what existed at year 0:
the land around its founding site, read from the region's layers, and its founding. A refuge
people inherits its parent's myths as they stood in the year it split off, changed by dated
rules from its refuge's land and its recorded flight. Deities are figures, the main anchors are
holy places whose power is belief, and the covenant each origin myth makes is judged in the year
the lore is told. Nothing here reads the history beyond a myth's own year except those
judgements, and nothing changes the history.
"""

import numpy as np
from scipy import ndimage as ndi

from ..climate import BIOMES
from .language import Language, evolve, repeats_syllable, speakable
from .names import PERSON_LENGTH, PERSON_SYLLABLES, RIVER_KM2, vowels_in
from .sift import TOLD_IN, seeded

PROVIDER = "tongues-v2"
HOMELAND_KM = 25  # a homeland is the land within this distance of a people's first hearth
NEAR_KM = 2  # a shore or lakeside anchor has the water within this distance
KEPT_KM = 10  # a holy place is kept while a living place of its people lies within this
HIGH_M = 800  # relief above the hearth that makes a homeland high
COLD_C, DRY, WET = 6.0, 0.5, 2.0  # annual mean below; moisture ratio below; above
COVER, MARSH = 0.5, 0.15  # share of homeland land that makes it forest or grass; marsh
# Homeland facts, in the fixed order that breaks ties of salience.
FACTS = ("sea", "high", "cold", "dry", "wet", "marsh", "forest", "grass", "lake", "river")
FAMILY = {"grass": 0, "forest": 1, "alpine": 2, "marsh": 3}
SPHERE_OF = {
    "sea": "sea",
    "high": "peak",
    "cold": "snow",
    "dry": "sun",
    "wet": "rain",
    "marsh": "water",
    "forest": "forest",
    "grass": "grass",
    "lake": "water",
    "river": "water",
}
# A deity's name joins words of its sphere with a title or a quality.
SPHERE_WORDS = {
    "sky": ["sky", "star", "cloud"],
    "sea": ["sea", "salt"],
    "water": ["water", "lake", "river"],
    "earth": ["earth", "stone"],
    "peak": ["mountain", "stone"],
    "snow": ["snow", "ice", "winter"],
    "sun": ["sun", "dawn"],
    "rain": ["rain", "cloud", "storm"],
    "forest": ["tree", "oak", "root"],
    "grass": ["grass", "horse", "cattle"],
}
TITLES = ["father", "mother", "elder", "god", "spirit"]
QUALITIES = ["old", "bright", "dark", "high", "deep", "white", "big"]
# Spheres one deity may hold together, after Dwarf Fortress's friend spheres. A myth names at
# most MAX_DEITIES; a further sphere joins a deity holding a friend of it, else the chief.
FRIENDS = {
    "sky": {"sun", "rain", "snow"},
    "sun": {"sky"},
    "rain": {"sky", "water"},
    "snow": {"sky", "peak"},
    "water": {"rain", "sea"},
    "sea": {"water"},
    "earth": {"peak", "grass", "forest"},
    "peak": {"earth", "snow"},
    "forest": {"earth"},
    "grass": {"earth"},
}
MAX_DEITIES = 5
ANIMALS = {
    "sea": ["fish"],
    "lake": ["fish"],
    "forest": ["deer", "bear"],
    "cold": ["wolf", "bear"],
    "grass": ["horse", "bull"],
    "dry": ["horse", "snake"],
    "wet": ["snake", "bird"],
    "marsh": ["snake"],
    "high": ["bird"],
}


def motif(part, gloss, requires=(), anchor=None, sphere=None, time="before"):
    """requires: facts of which at least one must hold. anchor: the feature an episode binds,
    '?' after it if it binds only where the feature is high ground. time: before year 0, or
    'founding' for an episode at the founding itself."""
    return {
        "part": part,
        "gloss": gloss,
        "requires": list(requires),
        "anchor": anchor,
        "sphere": sphere,
        "time": time,
    }


# Authored motifs, original wording. Thompson's motif index (A600-A1699) served as a checklist.
MOTIFS = {
    # Beginnings: how the world came to be.
    "raised_from_waters": motif(
        "beginning", "{deity} raised the land out of the salt waters", ["sea"], "shore", "sea"
    ),
    "earth_diver": motif(
        "beginning",
        "{deity} sent a diving bird to the bottom of the lake for mud, and the land grew from it",
        ["lake"],
        "lake",
        "water",
    ),
    "first_body": motif(
        "beginning",
        "the world was made from the body of {deity}: the mountains are its bones",
        ["high"],
        "peak",
        "earth",
    ),
    "parted_parents": motif(
        "beginning", "sky and earth lay joined until {deity} pushed them apart", sphere="sky"
    ),
    "thawed_from_ice": motif(
        "beginning", "all was ice until {deity} breathed on it", ["cold"], "peak?", "snow"
    ),
    "baked_by_sun": motif(
        "beginning", "the land was mud until {deity}, the sun, baked it hard", ["dry"], None, "sun"
    ),
    "first_tree": motif(
        "beginning",
        "a first tree grew out of nothing, and {deity} hung the world from its branches",
        ["forest", "wet"],
        None,
        "forest",
    ),
    "always_was": motif("beginning", "the world always was; only people had a beginning"),
    # Shaping: why the homeland's land is as it is.
    "sea_of_tears": motif(
        "shaping", "the sea is salt with the tears of {deity}", ["sea"], "shore", "sea"
    ),
    "sky_pillar": motif(
        "shaping", "the peak holds up the sky where {deity} stood", ["high"], "peak", "peak"
    ),
    "first_hill": motif(
        "shaping", "{deity} first set foot on the highest ground", (), "peak", "earth"
    ),
    "winter_home": motif(
        "shaping",
        "winter comes down from the heights where {deity} lives",
        ["cold"],
        "peak",
        "snow",
    ),
    "scorched_quarrel": motif(
        "shaping",
        "the dry land is scorched where {deity} quarrelled with the rain",
        ["dry"],
        None,
        "sun",
    ),
    "weeping_rain": motif(
        "shaping", "the rain is {deity} weeping for the dead", ["wet"], None, "rain"
    ),
    "unfinished_land": motif(
        "shaping", "the marsh is land {deity} left unfinished", ["marsh"], "marsh", "water"
    ),
    "forest_kin": motif(
        "shaping", "the trees are the children of {deity}", ["forest"], None, "forest"
    ),
    "grass_hair": motif("shaping", "the grass is the hair of {deity}", ["grass"], None, "grass"),
    "footprint_lake": motif(
        "shaping", "the lake is the footprint of {deity}", ["lake"], "lake", "water"
    ),
    "river_path": motif(
        "shaping", "the river is the path {deity} walked to the sea", ["river"], "river", "water"
    ),
    # People: where the first people came from.
    "risen_from_water": motif(
        "people",
        "the first people rose out of the lake, called up by {deity}",
        ["lake"],
        "lake",
        "water",
    ),
    "from_clay": motif(
        "people",
        "{deity} shaped the first people from the clay of the riverbank",
        ["river"],
        "river",
        "earth",
    ),
    "born_of_tree": motif(
        "people",
        "the first people were born from a tree {deity} planted",
        ["forest", "wet"],
        None,
        "forest",
    ),
    "climbed_from_ground": motif(
        "people",
        "the first people climbed out of a cleft in the mountain",
        ["high"],
        "peak",
        "earth",
    ),
    "down_from_sky": motif(
        "people", "{deity} let the first people down from the sky", (), "peak?", "sky"
    ),
    "animal_ancestor": motif("people", "the people descend from the first {animal}"),
    # Journey: how the people came to the first hearth.
    "always_here": motif("journey", "the people were always here"),
    "over_the_sea": motif(
        "journey",
        "{deity} brought the people over the sea to land on this shore",
        ["sea"],
        "shore",
        "sea",
    ),
    "over_the_mountains": motif(
        "journey",
        "the people came down from beyond the mountains by the pass",
        ["high"],
        "peak",
        "peak",
    ),
    "down_the_river": motif(
        "journey",
        "the people followed the river until {deity} bade them stop",
        ["river"],
        "river",
        "water",
    ),
    "sign": motif(
        "sign",
        "a {animal} showed the people where to build the first hearth",
        (),
        "hearth",
        None,
        "founding",
    ),
    "flight": motif(
        "journey",
        "{deity} led the people out of {fled_from} to a new hearth",
        (),
        "hearth",
        None,
        "founding",
    ),
    # Gift: what the people were given to live on.
    "gift_of_fish": motif(
        "gift", "{deity} filled the waters with fish for the people", ["fishing"], "water", "water"
    ),
    "gift_of_herds": motif(
        "gift", "{deity} gave the people their herds", ("grass", "dry"), None, "grass"
    ),
    "gift_of_grain": motif("gift", "{deity} gave the people grain to sow", (), "field", "earth"),
    # Covenant: a promise and a duty.
    "covenant": motif(
        "covenant", "{deity} promised {promise} while the people {duty}", time="founding"
    ),
}
PARTS = {
    "creation": ("beginning", "shaping"),
    "origin": ("people", "journey", "sign", "gift", "covenant"),
}
PROMISES = {
    "no_conqueror": "that no stranger would rule the first hearth",
    "no_hunger": "that hunger would never come to the homeland",
    "no_sickness": "that the great sickness would pass the first hearth by",
}
DUTIES = {
    "keep_hearth": "kept the first hearth inhabited",
    "take_no_lord": "took no lord",
    "keep_holy_place": "kept the holy place",
}
# Holy places: the main anchor of a creation myth, the place of emergence, the landing or resting
# place of a journey, and the first hearth.
HOLY = {
    "creation_place": "where {people}'s world began, a {feature} at {x}, {y}",
    "emergence_place": "where {people}'s first people came into the world, a {feature} at {x}, {y}",
    "landing": "where {people} first came ashore, at {x}, {y}",
    "resting_stone": "where {people} rested on its journey, a {feature} at {x}, {y}",
    "sign_place": "where a sign showed {people} its first hearth, at {x}, {y}",
}
CHANGES = {
    "re_anchor": "an anchored episode moved to a like feature of the new homeland",
    "drop": "a shaping episode with no like feature in the new homeland was forgotten",
    "unmoor": "an episode with no like feature in the new homeland kept no place",
    "remember": "a beginning the new homeland cannot support is told of the old homeland",
    "add_flight": "the recorded flight became the journey",
    "promote": "the deity of the new homeland's most salient fact became chief",
    "demote": "a deity with no episode left faded to a spirit",
    "invert": "the chief deity of the parent people, whose people drove this one out, became the one "
    "who cast it out",
}
EMERGENCE = {"risen_from_water", "from_clay", "climbed_from_ground", "down_from_sky"}


# The land


def disk(radius):
    y, x = np.ogrid[-radius : radius + 1, -radius : radius + 1]
    return x * x + y * y <= radius * radius


class Land:
    """Per-cell facts from the region's layers that myths may read."""

    def __init__(self, layers):
        self.elevation = layers["elevation_m"]
        self.ocean = layers["ocean"]
        self.lake = layers["lake_id"] >= 0
        self.land = ~self.ocean
        self.river = (layers["contributing_km2"] >= RIVER_KM2) & self.land & ~self.lake
        self.drainage = layers["contributing_km2"]
        self.temperature = layers["temperature_c"]
        self.moisture = layers["moisture_ratio"]
        codes = layers["biome_id"]
        families = np.full(256, -1)
        for i, b in enumerate(BIOMES):
            families[i] = b[2]
        self.family = families[codes]
        size = 2 * NEAR_KM + 1
        self.shore = self.land & ~self.lake & ndi.maximum_filter(self.ocean, size=size)
        self.lakeside = self.land & ~self.lake & ndi.maximum_filter(self.lake, size=size)
        self.height, self.width = self.ocean.shape

    def homeland(self, cell):
        """The facts and anchor cells of the homeland around cell."""
        y, x = divmod(int(cell), self.width)
        r = HOMELAND_KM
        y0, y1 = max(0, y - r), min(self.height, y + r + 1)
        x0, x1 = max(0, x - r), min(self.width, x + r + 1)
        mask = disk(r)[r - (y - y0) : r + (y1 - y), r - (x - x0) : r + (x1 - x)]
        win = (slice(y0, y1), slice(x0, x1))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dist = np.hypot(yy - y, xx - x)
        land = mask & self.land[win]

        def nearest(where):
            where = where & mask
            if not where.any():
                return None
            k = int(np.argmin(np.where(where, dist, np.inf)))
            return int((y0 + k // where.shape[1]) * self.width + x0 + k % where.shape[1])

        def biggest(values, where):
            where = where & mask
            if not where.any():
                return None
            k = int(np.argmax(np.where(where, values, -np.inf)))
            return int((y0 + k // where.shape[1]) * self.width + x0 + k % where.shape[1])

        def share(family):
            return float((self.family[win] == family)[land].mean()) if land.any() else 0.0

        peak = biggest(self.elevation[win], land)
        anchors = {
            "hearth": int(cell),
            "peak": peak,
            "shore": nearest(self.shore[win]),
            "lake": nearest(self.lakeside[win]),
            "river": biggest(self.drainage[win], self.river[win]),
            "marsh": nearest((self.family[win] == FAMILY["marsh"]) & self.land[win]),
            "water": nearest(self.lakeside[win] | self.shore[win]),
        }
        facts = {
            "sea": bool((self.ocean[win] & mask).any()),
            "high": peak is not None
            and float(self.elevation.flat[peak] - self.elevation[y, x]) >= HIGH_M,
            "cold": bool(self.temperature[y, x] < COLD_C)
            or bool(((self.family[win] == FAMILY["alpine"]) & land).any()),
            "dry": bool(self.moisture[y, x] < DRY),
            "wet": bool(self.moisture[y, x] > WET),
            "marsh": share(FAMILY["marsh"]) >= MARSH,
            "forest": share(FAMILY["forest"]) >= COVER,
            "grass": share(FAMILY["grass"]) >= COVER,
            "lake": bool((self.lake[win] & mask).any()),
            "river": bool((self.river[win] & mask).any()),
        }
        # Fish need water within reach of the hearth itself.
        facts["fishing"] = (
            anchors["water"] is not None
            and dist.flat[
                (anchors["water"] // self.width - y0) * dist.shape[1]
                + anchors["water"] % self.width
                - x0
            ]
            <= NEAR_KM
        )
        return {"facts": facts, "anchors": anchors}


def salience(facts, counts):
    """True facts, rarest among the world's founding homelands first, ties in FACTS order."""
    true = [f for f in FACTS if facts[f]]
    return sorted(true, key=lambda f: (counts[f], FACTS.index(f)))


def eligible(name, facts):
    m = MOTIFS[name]
    return not m["requires"] or any(facts[f] for f in m["requires"])


# Design 52c: beginnings and journeys are drawn evenly among eligible motifs, except these, which
# take a fixed small weight, half an ordinary motif's.
RARE = {"always_was": 0.5, "over_the_sea": 0.5}


def weight(name, ranked):
    """A motif expressing one of the homeland's three most salient facts is likelier."""
    ranks = [ranked.index(f) for f in MOTIFS[name]["requires"] if f in ranked]
    return {0: 8.0, 1: 4.0, 2: 2.0}.get(min(ranks), 1.0) if ranks else 1.0


def pick(rng, names, ranked):
    w = np.array([weight(n, ranked) for n in names])
    return names[int(rng.choice(len(names), p=w / w.sum()))]


def pick_evenly(rng, names):
    w = np.array([RARE.get(n, 1.0) for n in names])
    return names[int(rng.choice(len(names), p=w / w.sum()))]


def anchor_cell(name, home):
    """The cell an episode of motif name binds in a homeland, or None."""
    feature = MOTIFS[name]["anchor"]
    if feature is None:
        return None, None
    if feature.endswith("?"):
        feature = feature[:-1]
        if not home["facts"]["high"]:
            return None, None
    return feature, home["anchors"].get(feature)


def at(cell, width):
    return {"x": int(cell % width), "y": int(cell // width)}


# Deities and names


def deity_name(lang, rng, year, long, sphere):
    """A deity's name from a word of its sphere and a title, a quality or the person affix,
    and what each part means."""
    words = SPHERE_WORDS[sphere]
    word = words[int(rng.integers(len(words)))]
    pick_ = int(rng.integers(6))
    title = TITLES[int(rng.integers(len(TITLES)))]
    quality = QUALITIES[int(rng.integers(len(QUALITIES)))]
    if long:
        parts = lang.grammar.compound([quality, word], [title])
    elif pick_ < 3:
        parts = lang.grammar.compound([word], [title])
    elif pick_ < 5:
        parts = lang.grammar.compound([quality], [word])
    else:
        forms = lang.grammar.derive("person", word)
        return lang.join([lang.word(p, year) for p in forms]), [p.lstrip("~") for p in forms]
    meaning = list(dict.fromkeys(m for part in parts for m in part))
    forms = [lang.word(m, year) for m in meaning]
    if any(f is None for f in forms):
        return None, None
    return lang.join(forms), meaning


def draw_deity(lang, seed, people, sphere, generation, taken, changes, bad=None, cognates=()):
    """The first name that, aged by changes, reads well and is not taken, and that spells no bad
    word in its first or aged form or as any descendant people would say it: its aged spelling,
    the sounds it was formed with, its meaning, and how many bad words it rejected. cognates
    gives each descendant's (spelling, changes)."""
    rng = seeded(seed, "myth", "deity", people, sphere, generation)
    rejected = 0
    for tries in range(2000):
        raw, meaning = deity_name(lang, rng, 0, tries >= 300, sphere)
        if not raw:
            continue
        aged = evolve(changes, raw)
        if repeats_syllable(aged) or not speakable(aged):
            continue
        name = lang.sounds.spell(aged)
        fits = PERSON_LENGTH[0] <= len(name) <= (PERSON_LENGTH[1] if tries < 600 else 99)
        fits = fits and (tries >= 600 or vowels_in(aged) <= PERSON_SYLLABLES)
        if fits and name.lower() not in taken:
            if bad is not None and bad.flags(
                name, lang.sounds.spell(raw), *(spell(evolve(c, raw)) for spell, c in cognates)
            ):
                rejected += 1
                continue
            return name, raw, meaning, rejected
    raise ValueError(f"no deity name left for people {people}")


# Building


class Myths:
    """The myths of one world's peoples. Structure reads only what existed in each myth's year;
    the year-1500 judgements are made by tell()."""

    def __init__(
        self, record, layers, language_of=None, generation=0, generation_of=None, bad=None
    ):
        self.record, self.seed = record, record["seed"]
        self.width = record["geography"]["shape"][1]
        self.land = Land(layers)
        self.generation, self.generation_of = generation, generation_of or {}
        self.sites = {s["id"]: s for s in record["sites"]}
        self.peoples = record["peoples"]
        self.founders = [p["founder"] for p in record["peoples"] if "people_fled" not in p]
        self.homes = {
            k: self.land.homeland(self.cell(self.hearth(k))) for k in range(len(self.peoples))
        }
        counts = {
            f: sum(self.homes[k]["facts"][f] for k in range(len(self.founders))) for f in FACTS
        }
        self.counts = counts
        self.languages = {}
        self.language_of = language_of or self.language
        self.taken = set()
        self.built = {}
        self.bad = bad

    def language(self, people):
        if people not in self.languages:
            src = self.peoples[people]
            parent = self.language(src["people_fled"]) if "people_fled" in src else None
            self.languages[people] = Language(self.seed, people, src.get("year", 0), parent)
        return self.languages[people]

    def hearth(self, people):
        return self.peoples[people]["founder"]

    def cell(self, place):
        return self.sites[place]["cell"]

    def born(self, people):
        return self.peoples[people].get("year", 0)

    def all(self):
        for k in range(len(self.peoples)):
            self.of(k)
        return [self.built[k] for k in range(len(self.peoples))]

    def of(self, people):
        if people not in self.built:
            src = self.peoples[people]
            if "people_fled" in src:
                self.built[people] = self.inherit(people, self.of(src["people_fled"]))
            else:
                self.built[people] = self.found(people)
        return self.built[people]

    # Founding peoples

    def episode(self, name, home, **values):
        feature, cell = anchor_cell(name, home)
        m = MOTIFS[name]
        return {
            "part": m["part"],
            "motif": name,
            "time": m["time"],
            "sphere": m["sphere"],
            "anchor": None if cell is None else {"feature": feature, "cell": cell},
            "values": values,
        }

    def found(self, people):
        home = self.homes[people]
        facts, ranked = home["facts"], salience(home["facts"], self.counts)
        rng = lambda part: seeded(self.seed, "myth", people, part)  # noqa: E731
        animal_options = sorted({a for f in ranked for a in ANIMALS.get(f, [])} | {"bird"})

        def animal(part):
            r = rng(part)
            return animal_options[int(r.integers(len(animal_options)))]

        beginning = pick_evenly(
            rng("beginning"),
            [n for n in MOTIFS if MOTIFS[n]["part"] == "beginning" and eligible(n, facts)],
        )
        creation = [self.episode(beginning, home)]
        # Shaping: the most salient facts that have a shaping motif, then anchored ones until the
        # creation myth holds three anchored episodes.
        by_fact = {
            MOTIFS[n]["requires"][0]: n
            for n in MOTIFS
            if MOTIFS[n]["part"] == "shaping" and MOTIFS[n]["requires"]
        }
        chosen = [by_fact[f] for f in ranked if f in by_fact][:3]
        anchored = sum(e["anchor"] is not None for e in creation) + sum(
            anchor_cell(n, home)[1] is not None for n in chosen
        )
        for n in [by_fact[f] for f in ranked if f in by_fact][3:] + ["first_hill"]:
            if anchored >= 3:
                break
            if n not in chosen and anchor_cell(n, home)[1] is not None:
                chosen.append(n)
                anchored += 1
        creation += [self.episode(n, home) for n in chosen]
        origin = []
        people_part = pick(
            rng("people"),
            [n for n in MOTIFS if MOTIFS[n]["part"] == "people" and eligible(n, facts)],
            ranked,
        )
        origin.append(
            self.episode(
                people_part,
                home,
                **({"animal": animal("ancestor")} if people_part == "animal_ancestor" else {}),
            )
        )
        journeys = [
            n
            for n in MOTIFS
            if MOTIFS[n]["part"] == "journey" and n != "flight" and eligible(n, facts)
        ]
        origin.append(self.episode(pick_evenly(rng("journey"), journeys), home))
        origin.append(self.episode("sign", home, animal=animal("sign")))
        gifts = (
            (["gift_of_fish"] if eligible("gift_of_fish", facts) else [])
            + (["gift_of_herds"] if eligible("gift_of_herds", facts) else [])
            + (["gift_of_grain"] if self.fields(people) else [])
        )
        gifts = gifts or ["gift_of_grain"]
        gift = gifts[int(rng("gift").integers(len(gifts)))]
        origin.append(
            self.episode(
                gift,
                dict(
                    home,
                    anchors=home["anchors"]
                    | {"field": self.fields(people)[0] if self.fields(people) else None},
                ),
            )
        )
        r = rng("covenant")
        promise = sorted(PROMISES)[int(r.integers(len(PROMISES)))]
        duty = sorted(DUTIES)[int(r.integers(len(DUTIES)))]
        origin.append(self.episode("covenant", home, promise=promise, duty=duty))
        deities = self.deities(people, creation + origin)
        self.name_founding(people, deities)
        return {
            "people": people,
            "born": 0,
            "parent": None,
            "hearth": self.hearth(people),
            "creation": creation,
            "origin": origin,
            "deities": deities,
            "changes": [],
        }

    def fields(self, people):
        """The founding event's field cells: year-0 facts."""
        hearth = self.hearth(people)
        for e in self.record["events"]:
            if e["year"] > self.born(people):
                break
            if e["type"] == "settlement_founded" and e.get("site") == hearth:
                return list(e["details"].get("field_cells", []))
        return []

    def deities(self, people, episodes):
        """One deity per sphere in order of first appearance, at most MAX_DEITIES; a further
        sphere joins a deity holding a friend of it, else the chief. The chief is the deity of
        the beginning, else of the first episode with one."""
        deities = []
        for e in episodes:
            s = e["sphere"]
            if s is None:
                e["deity"] = None
                continue
            held = next((i for i, d in enumerate(deities) if s in d["spheres"]), None)
            if held is None and len(deities) < MAX_DEITIES:
                deities.append({"spheres": [s], "chief": False, "fate": "god", "cognate_of": None})
                held = len(deities) - 1
            elif held is None:
                held = next(
                    (i for i, d in enumerate(deities) if FRIENDS.get(s, set()) & set(d["spheres"])),
                    0,
                )
                if len(deities[held]["spheres"]) < 2:
                    deities[held]["spheres"].append(s)
            e["deity"] = held
        if deities:
            deities[0]["chief"] = True
        for e in episodes:
            if e["motif"] == "covenant":
                e["deity"] = 0 if deities else None
        return deities

    def name_founding(self, people, deities):
        lang = self.language_of(people)
        for i, d in enumerate(deities):
            key = f"k{people}:d{i}"
            generation = self.generation_of.get(key, self.generation)
            name, raw, meaning, rejected = draw_deity(
                lang,
                self.seed,
                people,
                d["spheres"][0],
                generation,
                self.taken,
                lang.chain(TOLD_IN),
                self.bad,
                self.cognates(people),
            )
            self.taken.add(name.lower())
            d |= {
                "key": key,
                "value": name,
                "formed_in": 0,
                "formed_as": lang.sounds.spell(raw),
                "formed_sounds": "".join(raw),
                "meaning": meaning,
                "generation": generation,
                "rejected": rejected,
            }

    def cognates(self, people):
        """Each descendant people's spelling and sound changes from year 0, for its cognates."""
        out = []
        for k in range(len(self.peoples)):
            p = k
            while "people_fled" in self.peoples[p]:
                p = self.peoples[p]["people_fled"]
            if p == people and k != people:
                lang = self.language_of(k)
                out.append((lang.sounds.spell, lang.chain(TOLD_IN)))
        return out

    # Daughter peoples

    def inherit(self, people, parent):
        src = self.peoples[people]
        born, hearth = src["year"], src["founder"]
        home = self.homes[people]
        facts, ranked = home["facts"], salience(home["facts"], self.counts)
        changes = []

        def remember(e, index):
            """A beginning the refuge cannot support, told of the homeland it was first told in:
            its place there, or that homeland's first hearth if it had none."""
            if e["anchor"] is None or "homeland" not in e["anchor"]:
                anchor = e["anchor"] or {"feature": "hearth", "cell": self.cell(parent["hearth"])}
                e["anchor"] = dict(anchor, homeland=parent["people"])
                changes.append(
                    {"year": born, "change": "remember", "myth": "creation", "episode": index}
                )
            return e

        def move(e, index, myth):
            e = dict(e, values=dict(e["values"]))
            if e["part"] == "beginning" and (
                (e["anchor"] is not None and "homeland" in e["anchor"])
                or not eligible(e["motif"], facts)
            ):
                return remember(e, index)
            if e["anchor"] is None:
                return e
            feature = e["anchor"]["feature"]
            cell = home["anchors"].get(feature)
            if feature in ("hearth", "field"):
                cell = hearth if feature == "hearth" else None
            optional = (MOTIFS[e["motif"]]["anchor"] or "").endswith("?")
            if cell is not None and eligible(e["motif"], facts) and (facts["high"] or not optional):
                e["anchor"] = {"feature": feature, "cell": cell}
                changes.append(
                    {"year": born, "change": "re_anchor", "myth": myth, "episode": index}
                )
                return e
            if e["part"] == "shaping":
                changes.append({"year": born, "change": "drop", "myth": myth, "episode": index})
                return None
            if e["part"] == "beginning":
                return remember(e, index)
            e["anchor"] = None
            changes.append({"year": born, "change": "unmoor", "myth": myth, "episode": index})
            return e

        creation = [x for i, e in enumerate(parent["creation"]) if (x := move(e, i, "creation"))]
        origin = []
        for i, e in enumerate(parent["origin"]):
            if e["part"] in ("journey", "sign"):
                continue
            x = move(e, i, "origin")
            if x is not None:
                origin.append(x)
        flight = {
            "part": "journey",
            "motif": "flight",
            "time": "founding",
            "sphere": None,
            "anchor": {"feature": "hearth", "cell": hearth},
            "values": {"fled_from": f"place:{src['fled_from']}", "year": born},
            "deity": None,
        }
        origin.insert(1, flight)
        changes.append({"year": born, "change": "add_flight", "myth": "origin", "episode": 1})
        deities = [
            {
                "spheres": list(d["spheres"]),
                "chief": d["chief"],
                "fate": d["fate"],
                "cognate_of": d["key"],
                "key": f"k{people}:d{i}",
                "root": d.get("root", d["key"]),
                "formed_in": d["formed_in"],
                "formed_as": d["formed_as"],
                "formed_sounds": d["formed_sounds"],
                "meaning": d["meaning"],
                "generation": d["generation"],
            }
            for i, d in enumerate(parent["deities"])
        ]
        lang = self.language_of(people)
        for d in deities:
            d["value"] = lang.sounds.spell(evolve(lang.chain(TOLD_IN), tuple(d["formed_sounds"])))
        used = {e["deity"] for e in creation + origin if e.get("deity") is not None}
        # Invert: the parent's chief, if the parent people drove this one out.
        chief = next((i for i, d in enumerate(deities) if d["chief"]), None)
        raider = self.raider_people(people)
        if chief is not None and raider is not None and raider == src["people_fled"]:
            deities[chief] |= {"fate": "cast_out", "chief": False}
            changes.append({"year": born, "change": "invert", "deity": chief})
            chief = None
        # Promote: the deity of the new homeland's most salient fact, if it is not chief.
        for f in ranked[:1]:
            sphere = SPHERE_OF[f]
            i = next(
                (
                    i
                    for i, d in enumerate(deities)
                    if sphere in d["spheres"] and d["fate"] != "cast_out"
                ),
                None,
            )
            if i is not None and i != chief:
                for d in deities:
                    d["chief"] = False
                deities[i]["chief"] = True
                chief = i
                changes.append({"year": born, "change": "promote", "deity": i})
        # Demote: a deity with no episode left fades to a spirit.
        for i, d in enumerate(deities):
            if i not in used and d["fate"] == "god" and not d["chief"]:
                d["fate"] = "spirit"
                changes.append({"year": born, "change": "demote", "deity": i})
        if chief is None:
            chief = next((i for i, d in enumerate(deities) if d["fate"] == "god"), None)
            if chief is not None:
                deities[chief]["chief"] = True
        flight["deity"] = chief
        for e in origin:
            if e["motif"] == "covenant":
                e["deity"] = chief
        return {
            "people": people,
            "born": born,
            "parent": src["people_fled"],
            "hearth": hearth,
            "creation": creation,
            "origin": origin,
            "deities": deities,
            "changes": changes,
        }

    def raider_people(self, people):
        """The people of the place whose raid drove this people's founders to their refuge, as of
        the census before the raid, if the history records the raid."""
        src = self.peoples[people]
        for e in self.record["events"]:
            if e["year"] > src["year"]:
                break
            d = e["details"]
            if (
                e["type"] == "raid"
                and d.get("refuge") == src["founder"]
                and e["year"] == src["year"]
            ):
                return census_people(self.record, d["raider"], e["year"] - 10)
        return None


def census_people(record, place, year):
    for snap in record["snapshots"]:
        if snap["year"] == year:
            for r in snap["sites"]:
                if r["id"] == place and "identity" in r:
                    return int(np.argmax(r["identity"]))
    return None


# Telling, in 1500


def judge_covenant(w, people, hearth, born, promise, land):
    """Whether the covenant's promise held from born to TOLD_IN, and the event and year that broke
    it if not."""
    if promise == "no_conqueror":
        for y in sorted(w.rows[hearth]):
            r = w.rows[hearth][y]
            if y >= born and r.get("polity", hearth) != hearth:
                before = w.rows[hearth].get(y - 10, {})
                was = before.get("polity", hearth)
                events = [
                    e["id"]
                    for yy in range(y - 9, y + 1)
                    for site in {hearth, was}
                    for e in w.at_year.get((yy, site), [])
                    if e["type"] in ("war", "submission", "territorial_submission")
                ]
                return False, events, y
        return True, [], None
    if promise == "no_hunger":
        hy, hx = divmod(w.sites[hearth]["cell"], w.width)
        for e in w.events:
            if e["type"] != "population_loss" or e["year"] < born:
                continue
            if e["details"]["deprivation_losses"] > 0.5:
                ey, ex = divmod(w.sites[e["site"]]["cell"], w.width)
                if np.hypot(ey - hy, ex - hx) <= HOMELAND_KM:
                    return False, [e["id"]], e["year"]
        return True, [], None
    waves = sorted(v["year"] for v in w.record.get("disease", {}).get("plague_waves", []))
    for y in waves:
        e = w.losses.get((hearth, y))
        if y >= born and e is not None and e["details"]["disease_losses"] > 0:
            return False, [e["id"]], y
    return True, [], None


# Design 52d: the ways the people's own record shows a duty lapsed, in the order checked.
LAPSES = {
    "abandoned": "the first hearth was abandoned",
    "dwindled": "the first hearth fell below half its households",
    "place_abandoned": "a place of the people was abandoned",
    "hearth_ruled": "the first hearth was in another's polity",
    "homeland_ruled": "a place of the people in its homeland was ruled by a capital not its own",
    "place_ruled": "a place of the people was ruled by a capital not its own",
    "holy_unkept": "no place of the people kept its holy place",
}


def duty_lapsed(w, people, hearth, born, duty, year, holy_cell):
    """How the people had failed its duty at a census from born up to before year, by its own
    record, or None."""
    years = [y for y in sorted(w.rows[hearth]) if born <= y < year]
    rows = w.rows[hearth]
    if duty == "keep_holy_place":
        if holy_cell is not None and any(not keeps(w, people, holy_cell, y) for y in years):
            return "holy_unkept"
        return None
    if duty == "keep_hearth":
        if any(rows[y]["abandoned"] for y in years):
            return "abandoned"
        peak = 0.0
        for y in years:
            peak = max(peak, rows[y]["households"])
            if rows[y]["households"] < peak / 2:
                return "dwindled"
        held = set()
        for y in years:
            now = set()
            for p, by_year in w.rows.items():
                r = by_year.get(y)
                if r is None:
                    continue
                if r["abandoned"] and p in held:
                    return "place_abandoned"
                if not r["abandoned"] and w.people(p, y) == people:
                    now.add(p)
            held = now
        return None
    if any(rows[y].get("polity", hearth) != hearth for y in years):
        return "hearth_ruled"
    hy, hx = divmod(w.sites[hearth]["cell"], w.width)
    for near in (True, False):
        for y in years:
            for p, by_year in w.rows.items():
                r = by_year.get(y)
                if r is None or r["abandoned"] or w.people(p, y) != people:
                    continue
                py, px = divmod(w.sites[p]["cell"], w.width)
                if near and np.hypot(py - hy, px - hx) > HOMELAND_KM:
                    continue
                capital = r.get("polity", p)
                if capital != p and w.people(capital, y) != people:
                    return "homeland_ruled" if near else "place_ruled"
    return None


def keeps(w, people, cell, year):
    """Whether a living place of people lies within KEPT_KM of cell in year."""
    cy, cx = divmod(cell, w.width)
    for p, rows in w.rows.items():
        r = rows.get(year)
        if r is None or r["abandoned"] or w.people(p, year) != people:
            continue
        py, px = divmod(w.sites[p]["cell"], w.width)
        if np.hypot(py - cy, px - cx) <= KEPT_KM:
            return True
    return False


def holy_kind(myth, e):
    if myth == "creation":
        return "creation_place"
    if e["part"] == "people":
        return "emergence_place"
    if e["motif"] in ("sign", "flight"):
        return "sign_place"
    if e["motif"] == "over_the_sea":
        return "landing"
    if e["part"] == "journey":
        return "resting_stone"
    return None


def tell(lore, layers, generation_of=None):
    """Build every people's myths, add their deities, holy places and claims to lore, and return
    the situations and myth records."""
    w = lore.w
    myths = Myths(
        w.record, layers, lore.names.tongues.of, lore.generation, generation_of, lore.names.bad
    )
    built = myths.all()
    living = w.living_peoples
    descendants = {}
    for k in range(len(w.peoples)):
        p = k
        while True:
            descendants.setdefault(p, set()).add(k)
            src = w.peoples[p]
            if "people_fled" not in src:
                break
            p = src["people_fled"]
    situations, records = [], []
    for m in built:
        k = m["people"]
        sid = f"myths:{k}"
        told = "living" if k in living else ("carried" if descendants[k] & living else "lost")
        # Deities as figures, with name slots.
        figure_of = {}
        for i, d in enumerate(m["deities"]):
            fid = f"f{len(lore.figures) + 1}"
            slot = f"slot:{fid}:name"
            figure_of[i] = fid
            d["figure"] = fid
            lore.figures.append(
                {"id": fid, "role": "deity", "people": k, "name": slot, "situation": sid}
            )
            if d.get("rejected"):
                lore.names.rejected[slot] = d["rejected"]
            lore.slots[slot] = {
                "kind": "deity_name",
                "provider": PROVIDER,
                "people": k,
                "generation": d["generation"],
                "value": d["value"],
                "meaning": d["meaning"],
                "formed_in": d["formed_in"],
                "formed_as": d["formed_as"],
                "formed_sounds": d["formed_sounds"],
                "cognate_of": None,
            }
        for i, d in enumerate(m["deities"]):
            if d["cognate_of"] is not None:
                parent = built[m["parent"]]
                j = int(d["cognate_of"].rsplit(":d", 1)[1])
                lore.slots[f"slot:{figure_of[i]}:name"]["cognate_of"] = (
                    f"slot:{parent['deities'][j]['figure']}:name"
                )
        out = {}
        holy_cell = None
        own_holy = None  # the creation place in the people's own homeland, if it has one
        for name in ("creation", "origin"):
            episodes = []
            for e in m[name]:
                entity = None
                kind = holy_kind(name, e) if e["anchor"] else None
                if kind == "creation_place" and holy_cell is not None:
                    kind = None
                if kind is not None:
                    cell = e["anchor"]["cell"]
                    nid = f"n{len(lore.entities) + 1}"
                    deity = figure_of.get(e.get("deity"))
                    lore.entity(
                        kind,
                        sid,
                        "myth",
                        people=k,
                        deity=deity,
                        myth=f"k{k}:{name}",
                        feature=e["anchor"]["feature"],
                        x=int(cell % w.width),
                        y=int(cell // w.width),
                        kept=keeps(w, k, cell, TOLD_IN),
                    )
                    entity = nid
                    if kind == "creation_place":
                        holy_cell = cell
                        if "homeland" not in e["anchor"]:
                            own_holy = cell
                episodes.append(
                    {
                        "part": e["part"],
                        "motif": e["motif"],
                        "time": e["time"],
                        "status": "belief" if e["time"] == "before" else "told",
                        "deity": figure_of.get(e.get("deity")),
                        "anchor": None
                        if e["anchor"] is None
                        else {"feature": e["anchor"]["feature"]}
                        | at(e["anchor"]["cell"], w.width)
                        | (
                            {"homeland": f"people:{e['anchor']['homeland']}"}
                            if "homeland" in e["anchor"]
                            else {}
                        ),
                        "entity": entity,
                        "values": e["values"],
                    }
                )
            out[name] = episodes
        for name in ("creation", "origin"):
            records.append(
                {
                    "id": f"k{k}:{name}",
                    "people": k,
                    "kind": name,
                    "born": m["born"],
                    "parent": None if m["parent"] is None else f"k{m['parent']}:{name}",
                    "hearth": m["hearth"],
                    "told": told,
                    "changes": [
                        {key: v for key, v in c.items() if key != "myth"}
                        | ({"deity": figure_of[c["deity"]]} if "deity" in c else {})
                        for c in m["changes"]
                        if c.get("myth", "creation") == name
                    ],
                    "episodes": out[name],
                    "deities": [
                        {
                            "figure": figure_of[i],
                            "spheres": d["spheres"],
                            "chief": d["chief"],
                            "fate": d["fate"],
                        }
                        for i, d in enumerate(m["deities"])
                    ]
                    if name == "creation"
                    else [],
                }
            )
        situations.append(
            {
                "id": sid,
                "kind": "people_myths",
                "roles": {
                    "people": k,
                    "hearth": m["hearth"],
                    "parent": m["parent"],
                },
                "myths": [f"k{k}:creation", f"k{k}:origin"],
                "deities": [figure_of[i] for i in range(len(m["deities"]))],
                "born": m["born"],
                "told": told,
            }
        )
        if k not in living:
            continue
        cov = next(e for e in m["origin"] if e["motif"] == "covenant")["values"]
        hearth = m["hearth"]
        kept, basis, year = judge_covenant(w, k, hearth, m["born"], cov["promise"], myths.land)
        about = {"people": k, "place": hearth, "promise": cov["promise"], "duty": cov["duty"]}
        lore.claim(
            {"people": k},
            sid,
            [],
            {"predicate": "covenant_kept", **about, "since": m["born"]},
            "true" if kept else "false",
            m["born"],
        )
        # Design 52b: the people blames the breaking on its lapsed duty only where the record
        # shows the duty lapsed; the gods' part in it stays unsupported.
        # Design 52c: a holy place remembered in an earlier homeland is not the people's to keep.
        # Design 52d: a lapse is anything in the people's own record the duty speaks to.
        lapse = None if kept else duty_lapsed(w, k, hearth, m["born"], cov["duty"], year, own_holy)
        if lapse is not None:
            lore.claim(
                {"people": k},
                sid,
                basis,
                {"predicate": "punished_for", **about, "year": year, "lapse": lapse},
                "unsupported",
                year,
            )
        people_episode = next((e for e in m["origin"] if e["part"] == "people"), None)
        journey = next(e for e in m["origin"] if e["part"] == "journey")
        emerged_here = (
            people_episode is not None
            and people_episode["anchor"] is not None
            and (people_episode["motif"] in EMERGENCE)
        )
        if emerged_here or journey["motif"] == "always_here":
            founding = "people_fled" not in w.peoples[k]
            lore.claim(
                {"people": k},
                sid,
                [],
                {"predicate": "here_from_the_first", "people": k, "place": hearth},
                "true" if founding and hearth == w.peoples[k]["founder"] else "false",
                m["born"],
            )
    return situations, records
