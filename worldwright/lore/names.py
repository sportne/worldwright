"""Naming languages, one per people, and the names they give: provider tongues-v1.

Each founding people speaks a language of its own, drawn from a seeded sound inventory, syllable
shapes and spelling, with a stock of word roots, after O'Leary's naming languages. A people begun
at a refuge speaks a daughter of the language of the people it fled from: every parent word after
two or three regular sound changes, with a quarter of the roots new, so related peoples give
related names. A place is named once, in the language of the people that founded it, and keeps
that name when it is resettled.

Names are drawn from the saved history alone, with their own seeds, and change nothing in it.
"""

from .sift import seeded

PROVIDER = "tongues-v1"
VOWELS = frozenset("aeiouEW")  # E and W are the diphthongs written ei and ou
STOPS = frozenset("ptkbdg")
OBSTRUENTS = STOPS | frozenset("fsxvzTDcj")
ROOTS = [f"r{i}" for i in range(64)]
GENERICS = ("town", "water", "well")
PLACE_LENGTH, PERSON_LENGTH = (4, 11), (3, 10)
# Spellings a language may pick for sounds without one plain letter: x is sh, T th, D dh,
# N ng, c ch and j the j of judge.
SPELLINGS = {
    "x": ["sh", "sch", "x", "sj"],
    "T": ["th"],
    "D": ["dh", "th", "dd"],
    "N": ["ng"],
    "c": ["ch", "tch", "tz"],
    "j": ["j", "dj", "dz"],
    "E": ["ei", "ey", "ai"],
    "W": ["ou", "au"],
    "k": ["k", "k", "c"],
    "y": ["y", "y", "j"],
}


def skewed(rng, items, exponent):
    """One item, early items far more often, as in O'Leary's naming languages."""
    return items[int(len(items) * rng.random() ** exponent)]


# Sound changes: each maps a word, a tuple of sounds, to its descendant.


def mapped(mapping, where=lambda w, i, n: True):
    def change(w):
        n = len(w)
        return tuple(mapping.get(s, s) if where(w, i, n) else s for i, s in enumerate(w))

    return change


def between_vowels(w, i, n):
    return 0 < i < n - 1 and w[i - 1] in VOWELS and w[i + 1] in VOWELS


def drop_final_vowel(w):
    vowels = sum(s in VOWELS for s in w)
    return w[:-1] if vowels >= 2 and w[-1] in VOWELS and w[-2] not in VOWELS else w


def drop_final_stop(w):
    return w[:-1] if len(w) > 2 and w[-1] in STOPS else w


def epenthesis(w):
    out = list(w[:1])
    for s in w[1:]:
        if s not in VOWELS and out[-1] not in VOWELS:
            out.append("e")
        out.append(s)
    return tuple(out)


CHANGES = {
    "voicing between vowels": mapped(
        {"p": "b", "t": "d", "k": "g", "f": "v", "s": "z", "T": "D"}, between_vowels
    ),
    "lenition between vowels": mapped(
        {"b": "v", "d": "D", "g": "y", "p": "f", "t": "T", "k": "h"}, between_vowels
    ),
    "final devoicing": mapped(
        {"b": "p", "d": "t", "g": "k", "v": "f", "z": "s", "D": "T", "j": "c"},
        lambda w, i, n: i == n - 1,
    ),
    "loss of final vowels": drop_final_vowel,
    "loss of final stops": drop_final_stop,
    "palatalisation": mapped(
        {"k": "c", "g": "j", "s": "x"}, lambda w, i, n: i < n - 1 and w[i + 1] in "ieE"
    ),
    "initial s to h": mapped({"s": "h"}, lambda w, i, n: i == 0),
    "loss of h": lambda w: tuple(s for s in w if s != "h"),
    "back vowel shift": mapped({"a": "o", "o": "u", "u": "W"}),
    "front vowel shift": mapped({"e": "i", "i": "E"}),
    "lowering": mapped({"i": "e", "u": "o"}),
    "a to e": mapped({"a": "e"}),
    "r to l": mapped({"r": "l"}),
    "l to r": mapped({"l": "r"}),
    "spirants": mapped({"p": "f", "t": "T", "k": "h"}),
    "devoicing": mapped({"b": "p", "d": "t", "g": "k"}),
    "w and y harden": mapped({"w": "v", "y": "j"}),
    "final vowels to e": mapped(dict.fromkeys(VOWELS, "e"), lambda w, i, n: i == n - 1 and n > 2),
    "diphthongs simplify": mapped({"E": "i", "W": "u"}),
    "epenthesis": epenthesis,
}


def tidy(word):
    """Merge a doubled sound or two vowels in a row into the first."""
    out = []
    for s in word:
        if out and (s == out[-1] or (s in VOWELS and out[-1] in VOWELS)):
            continue
        out.append(s)
    return tuple(out)


def evolve(changes, word):
    for name in changes:
        new = tidy(CHANGES[name](word))
        word = new if len(new) >= 2 and any(s in VOWELS for s in new) else word
    return word


def speakable(word):
    """At most two consonants together, a word-initial pair only a stop or fricative before a
    liquid, a word-final pair only after a nasal, liquid or s, and h only before a vowel."""
    run = 0
    for k, s in enumerate(word):
        nxt = word[k + 1] if k + 1 < len(word) else None
        run = 0 if s in VOWELS else run + 1
        if run > 2 or (s == "h" and nxt not in VOWELS):
            return False
    first, last = word[:2], word[-2:]
    if not (
        first[0] in VOWELS or first[1] in VOWELS or (first[1] in "lr" and first[0] in OBSTRUENTS)
    ):
        return False
    return last[0] in VOWELS or last[1] in VOWELS or last[0] in "mnNlrs"


class Language:
    """A people's language: its sounds and spelling, its words, and where it came from."""

    def __init__(self, seed, key, parent=None):
        self.seed, self.key, self.parent = seed, key, parent
        rng = seeded(seed, "tongue", key)
        if parent is None:
            self.changes = []
            self.draw_sounds(rng)
            self.words = {}
            self.add_roots(rng, ROOTS)
            self.words |= {g: self.coin(rng, 1) for g in GENERICS}
            self.words["folk"] = self.coin(rng, 1)
            self.words["person"] = self.coin(rng, 1)
        else:
            self.spelling, self.patterns, self.link = parent.spelling, parent.patterns, parent.link
            self.exponent, self.two_syllables = parent.exponent, parent.two_syllables
            self.changes = self.pick_changes(rng, parent.words)
            self.words = {k: evolve(self.changes, w) for k, w in parent.words.items()}
            self.add_roots(rng, [str(k) for k in rng.choice(ROOTS, len(ROOTS) // 4, False)])

    def add_roots(self, rng, keys):
        """New roots, each unlike every other root and more than one sound long; a language
        with few syllables makes more of its roots two syllables long."""
        for k in keys:
            have = {w for key, w in self.words.items() if key != k}
            for tries in range(1000):
                two = tries >= 20 or rng.random() < self.two_syllables
                word = self.coin(rng, 2 if two else 1)
                if len(word) > 1 and word not in have:
                    break
            self.words[k] = word

    def draw_sounds(self, rng):
        def some(options, low, high):
            return [str(s) for s in rng.choice(list(options), rng.integers(low, high + 1), False)]

        consonants = ["t", "k", "m", "n"] + some("pbdg", 1, 4) + some("sssfxhvzT", 1, 3)
        consonants += some("lr", 1, 2) + some("wy", 0, 2) + some("cj", 0, 1)
        self.consonants = list(dict.fromkeys(consonants))
        rng.shuffle(self.consonants)
        self.vowels = ["a", "i", "u"] + [v for v in "eo" if rng.random() < 0.7]
        rng.shuffle(self.vowels)
        # Diphthongs, if any, come last and so are the rarest vowels.
        self.vowels += [v for v in "EW" if rng.random() < 0.25]
        self.link = self.vowels[0]
        self.liquids = [c for c in self.consonants if c in "lr"]
        self.finals = [
            [],
            [c for c in self.consonants if c in "mnlr"],
            [c for c in self.consonants if c in "mnlrs"] + ["N"],
            [c for c in self.consonants if c not in "hwycj"],
        ][int(rng.integers(4))]
        self.shapes = ["CV"] + (["CVF", "CVF"] if self.finals else [])
        self.shapes += ["V"] if rng.random() < 0.4 else []
        self.shapes += ["CLV"] if self.liquids and rng.random() < 0.4 else []
        self.exponent = float(rng.uniform(1.2, 2.0))
        self.two_syllables = float(rng.uniform(0.3, 0.7))
        self.patterns = [str(p) for p in rng.permutation(["RG", "RR", "R"])] + ["RRG"]
        self.spelling = {s: str(rng.choice(v)) for s, v in SPELLINGS.items()}
        if self.spelling["k"] == "c" and self.spelling["c"] != "ch":
            self.spelling["c"] = "ch"
        if self.spelling["y"] == "j":
            self.spelling["j"] = "dj"

    def coin(self, rng, syllables):
        """A new word of the given syllables, in this language's own sounds."""
        if self.parent is not None:
            return evolve(self.changes, self.parent.coin(rng, syllables))
        while True:
            word = []
            for _ in range(syllables):
                for slot in skewed(rng, self.shapes, 1.6):
                    pool = {"C": self.consonants, "L": self.liquids, "F": self.finals}
                    word.append(skewed(rng, pool.get(slot, self.vowels), self.exponent))
            word = tuple(word)
            if word == tidy(word) and speakable(word):
                return word

    def pick_changes(self, rng, words):
        """Two or three changes, each altering at least a tenth of the parent's roots."""
        want, chosen = int(rng.integers(2, 4)), []
        current = [words[k] for k in ROOTS]
        for name in rng.permutation(sorted(CHANGES)):
            after = [evolve([name], w) for w in current]
            if sum(a != b for a, b in zip(after, current, strict=True)) >= len(ROOTS) // 10:
                chosen.append(str(name))
                current = after
            if len(chosen) == want:
                break
        return chosen

    def join(self, parts):
        """Words joined into one name: a vowel meeting a vowel is dropped, and the language's
        commonest vowel links consonants that would pile up. None if the name is unspeakable."""
        if len(set(parts)) < len(parts):
            return None
        word = list(parts[0])
        for part in parts[1:]:
            if word[-1] not in VOWELS and part[0] not in VOWELS:
                if word[-2] not in VOWELS or (len(part) > 1 and part[1] not in VOWELS):
                    word.append(self.link)
            word += part
        word = tidy(word)
        return word if speakable(word) else None

    def spell(self, word):
        return "".join(self.spelling.get(s, s) for s in word).capitalize()

    def root(self, rng, syllables=None):
        keys = [k for k in ROOTS if syllables is None or vowels_in(self.words[k]) == syllables]
        return self.words[skewed(rng, keys or ROOTS, self.exponent)]

    def place(self, rng, generic, long=False):
        if long:
            return self.join([self.root(rng), self.root(rng), self.words[generic]])
        pattern = skewed(rng, self.patterns, 1.5)
        if pattern == "R":
            return self.join([self.root(rng, 2)])
        if pattern == "RR":
            return self.join([self.root(rng), self.root(rng, 1)])
        if pattern == "RRG":
            return self.join([self.root(rng, 1), self.root(rng, 1), self.words[generic]])
        return self.join([self.root(rng), self.words[generic]])

    def person(self, rng, long=False):
        if long:
            return self.join([self.root(rng), self.root(rng), self.words["person"]])
        pick = int(rng.integers(3))
        if pick == 0:
            return self.join([self.root(rng, 2)])
        if pick == 1:
            return self.join([self.root(rng, 1), self.root(rng, 1)])
        return self.join([self.root(rng), self.words["person"]])

    def folk(self, rng, long=False):
        roots = [self.root(rng), self.root(rng)] if long else [self.root(rng)]
        return self.join([*roots, self.words["folk"]])


def vowels_in(word):
    return sum(s in VOWELS for s in word)


class Tongues:
    """The languages of one world's peoples, built as first asked for, and the figure names
    already given, which do not repeat."""

    def __init__(self, w):
        self.w, self.languages, self.figures = w, {}, set()

    def of(self, people):
        if people not in self.languages:
            src = self.w.peoples[people] if people is not None else {}
            parent = self.of(src["people_fled"]) if "people_fled" in src else None
            key = "unknown" if people is None else people
            self.languages[people] = Language(self.w.seed, key, parent)
        return self.languages[people]

    def draw(self, people, make, slot, generation, length, taken=()):
        """The first name make draws within length and not taken. After 300 tries make is asked
        for long names, and after 600 any length will do."""
        lang, rng = self.of(people), seeded(self.w.seed, slot, generation)
        for tries in range(2000):
            word = make(lang, rng, tries >= 300)
            name = lang.spell(word) if word else ""
            fits = length[0] <= len(name) <= (length[1] if tries < 600 else 99)
            if fits and name.lower() not in taken:
                return name
        raise ValueError(f"no name left for {slot}")

    def person(self, people, slot, generation):
        name = self.draw(people, Language.person, slot, generation, PERSON_LENGTH, self.figures)
        self.figures.add(name.lower())
        return name


def founding_people(w, place):
    """The people a place had at its founding census, else at its first census recording one."""
    for year in [w.sites[place]["founded"], *sorted(w.rows[place])]:
        if (people := w.people(place, year)) is not None:
            return people
    return None


def generic(w, place):
    """The word a place's name may end in: water for a fishing place, well for a well village."""
    row = w.row(place, w.sites[place]["founded"]) or {}
    if row.get("fishing"):
        return "water"
    return "well" if w.sites[place]["kind"] == "well" else "town"


def name_places_and_peoples(lore):
    """Give every place and people of the history a name slot, unique among places and among
    peoples, places first founded first. Returns the place names."""
    w, tongues, generation = lore.w, lore.tongues, lore.generation
    taken, names = set(), {}
    for site in sorted(w.sites.values(), key=lambda s: (s["founded"], s["id"])):
        p, people = site["id"], founding_people(w, site["id"])
        slot, end = f"slot:p{p}:name", generic(w, p)
        value = tongues.draw(
            people,
            lambda lang, rng, long, end=end: lang.place(rng, end, long),
            slot,
            generation,
            PLACE_LENGTH,
            taken,
        )
        taken.add(value.lower())
        names[p] = value
        lore.slots[slot] = {
            "kind": "place_name",
            "provider": PROVIDER,
            "place": p,
            "people": people,
            "generation": generation,
            "value": value,
        }
    held = set()
    for people in range(len(w.peoples)):
        slot = f"slot:k{people}:name"
        value = tongues.draw(
            people,
            lambda lang, rng, long: lang.folk(rng, long),
            slot,
            generation,
            PLACE_LENGTH,
            held,
        )
        held.add(value.lower())
        lore.slots[slot] = {
            "kind": "people_name",
            "provider": PROVIDER,
            "people": people,
            "generation": generation,
            "value": value,
        }
    return names


def languages(lore):
    """Each people's language: the people whose language it descends from, and its changes."""
    return {
        people: {"parent": src.get("people_fled"), "sound_changes": lore.tongues.of(people).changes}
        for people, src in enumerate(lore.w.peoples)
    }
