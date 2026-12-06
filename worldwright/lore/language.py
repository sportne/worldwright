"""Languages that grow from a world's history. See docs/languages.md.

A language has three parts, each from its own seed: sounds (inventory, syllable shapes and
spelling), a vocabulary (words for meanings, and meaningless roots for names) and a grammar
(word order, compound order and affixes). A founding people's language is born in year 0, a
refuge people's in the year it arose, as a copy of its parent's then. Each language then takes a
dated regular sound change every two or three centuries and replaces each word with about 2%
chance a century. A people's first raid, war, famine and the like give it a word, borrowed from
the other party or coined from its own words, dated to the event.

Nothing here changes the history: languages are read from it after it is saved.
"""

import math
from bisect import bisect_right
from collections import Counter

from .sift import TOLD_IN, seeded

VOWELS = frozenset("aeiouEW")  # E and W are the diphthongs written ei and ou
STOPS = frozenset("ptkbdg")
OBSTRUENTS = STOPS | frozenset("fsxvzTDcj")
ROOTS = [f"r{i}" for i in range(64)]
# Words a place name may use, defined in names.HEADS and names.QUALIFIERS.
PLACE_WORDS = (
    "mountain sea lake river marsh hill wood hold well field town "
    "old new north south east west high white green red black copper iron"
).split()
# Core meanings, authored after the Swadesh lists and grouped by field.
CORE = {
    "body": "head eye ear mouth hand foot heart blood bone hair",
    "kin": "mother father child man woman brother sister friend guest elder",
    "sky": "sun moon star sky cloud rain wind snow ice storm dawn",
    "earth": "fire water earth stone sand ash smoke salt gold dust",
    "life": "tree oak leaf root seed grass flower bird fish dog wolf bear deer snake horse cattle",
    "home": "house hearth road bread pot spear knife rope boat gate wall",
    "quality": "big small long short good bad hot cold full empty dark bright grey deep far "
    "near many few",
    "number": "one two three",
    "time": "day night year winter summer death life hunger",
    "spirit": "gift name god spirit song oath peace",
    "action": "eat drink sleep die see hear speak go come give take make fight sing",
}
CORE = {field: words.split() for field, words in CORE.items()}
CORE_WORDS = [w for words in CORE.values() for w in words]
MEANINGS = CORE_WORDS + PLACE_WORDS
# Words a people gains from its history: what first gives the word, the chance it is borrowed
# from the other party (by field, after the World Loanword Database), and compounds to coin it.
# A later such event with another people may replace the word with theirs at half that chance.
EVENT_WORDS = {
    "raid": ("its first raid, made or suffered", 0.5, [("night", "fire"), ("blood", "road")]),
    "refuge": ("its first flight to a refuge", 0.0, [("far", "hearth"), ("hill", "house")]),
    "war": ("its first war between polities", 0.5, [("spear", "year"), ("blood", "year")]),
    "lord": ("its first submission to an overlord", 0.6, [("big", "man"), ("high", "father")]),
    "famine": ("its first famine", 0.1, [("hunger", "year"), ("empty", "pot")]),
    "plague": ("its first great sickness", 0.2, [("grey", "guest"), ("death", "wind")]),
    "mine": ("its first mine", 0.4, [("stone", "mouth"), ("deep", "road")]),
    "market": ("its first market", 0.4, [("many", "road"), ("gift", "house")]),
    "city": ("its first city", 0.4, [("many", "house"), ("stone", "wall")]),
}
AFFIXES = ("plural", "possessive", "agent", "place", "little", "people", "person")
# Tense on verbs and the cases for "to" and "at" on nouns, drawn after the affixes above.
MARKERS = ("past", "future", "to", "at")
# Pronouns and two particles: drawn after every other word, and like pronouns in real
# languages never replaced, though sound changes reach them.
FUNCTION_WORDS = ["i", "you", "he", "we", "they", "and", "not"]
REPLACE_PER_CENTURY = 0.021  # about 80% of basic words kept per millennium (Lees 1953)
SOUND_SAMPLES = 4
# Spellings a language may pick for sounds without one plain letter: x is sh, T th, D dh,
# N ng, c ch, j the j of judge, and E and W diphthongs. Only spellings an English reader reads
# as meant: no x for sh or c for k.
SPELLINGS = {
    "x": ["sh"],
    "T": ["th"],
    "D": ["dh", "th"],
    "N": ["ng"],
    "c": ["ch"],
    "j": ["j"],
    "E": ["ei", "ai", "ey"],
    "W": ["ou", "au"],
}
# Word-initial consonant pairs an English reader can say, and how many distinct word endings
# (last three sounds, by their entropy) count as fully varied: languages whose words read as
# monotonous, most ending alike, had 60-70 over their core and place words, others 90-130.
ONSETS = {(a, b) for a in "pbkgfv" for b in "lr"} | {(a, "r") for a in "tdT"}
ONSETS |= {("s", "l"), ("x", "r")}
NASALS = "mnN"
# Voiced and voiceless obstruents in pairs: neighbouring obstruents agree in voicing, as in
# most languages, the first taking the voicing of the second.
VOICED = dict(zip("ptkfsTxc", "bdgvzDzj", strict=True))
VOICELESS = {b: a for a, b in VOICED.items() if a != "x"}
VARIED_ENDINGS = 90
# Likewise for beginnings, the first two sounds: 35-45 read as many words starting alike, 50-67
# as varied.
VARIED_BEGINNINGS = 50
CLEAR_FLOOR = 0.25
# Core words averaging more letters than this read as long.
SHORT_LETTERS = 5.0
# Vowel shifts may turn u and i into diphthongs, written ou and ai; past this share of sounds
# a language reads as all diphthongs, so a change that would pass it is avoided.
MAX_DIPHTHONGS = 0.12
# A sound change is avoided if it would make more than this share of words sound alike, as
# contrasts that distinguish many words resist merging (Wedel, Kaplan and Jackson 2013).
MAX_MERGED = 0.01
# How a borrower replaces a sound it lacks, tried in turn.
ADAPT = {
    "T": "t", "D": "d", "x": "s", "c": "t", "j": "d", "f": "p", "v": "b", "z": "s", "N": "n",
    "E": "e", "W": "o", "w": "u", "y": "i", "b": "p", "d": "t", "g": "k", "p": "b", "t": "d",
    "k": "g", "e": "i", "o": "u", "l": "r", "r": "l", "m": "n", "n": "m", "s": "t", "h": "k",
}  # fmt: skip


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
    """A cluster that begins with a stop or a fricative other than s is opened by a copy of the
    vowel before it, as in Gaelic and Dutch, so the new vowels echo the word rather than all
    being e."""
    out, vowel = list(w[:1]), {"E": "i", "W": "u"}.get(w[0], w[0]) if w[0] in VOWELS else None
    for s in w[1:]:
        if vowel and s not in VOWELS and out[-1] not in VOWELS and out[-1] not in "mnNlrsh":
            out.append(vowel)
        out.append(s)
        vowel = {"E": "i", "W": "u"}.get(s, s) if s in VOWELS else vowel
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


def final_pair(a, b):
    """Whether a word may end in consonants a and b: after a nasal, liquid or s, never a nasal
    before a nasal or liquid, and a nasal before a stop only where they match, as in -mp, -nt
    and -nk."""
    if a in NASALS and b in STOPS:
        return b in {"m": "pb", "n": "td", "N": "kg"}[a]
    return a in "mnNlrs" and not (a in NASALS and b in NASALS + "lr")


def repair(word):
    """A word a sound change left unspeakable, mended as languages mend such words: h dropped
    before a consonant or at the end, the middle of three consonants dropped, an obstruent
    voiced or devoiced to match the one after it, a bad final consonant dropped, and a bad
    initial pair opened by the word's first vowel."""
    n = len(word)
    out = []
    for k, s in enumerate(word):
        if s == "h" and (k + 1 == n or word[k + 1] not in VOWELS):
            continue
        if len(out) >= 2 and s not in VOWELS and out[-1] not in VOWELS and out[-2] not in VOWELS:
            out.pop()
        out.append(s)
    for k in range(len(out) - 1):
        a, b = out[k], out[k + 1]
        if a in OBSTRUENTS and b in OBSTRUENTS and (a in VOICED) != (b in VOICED):
            out[k] = VOICED.get(a, a) if b in VOICELESS else VOICELESS.get(a, a)
    if len(out) >= 2 and out[-1] not in VOWELS and out[-2] not in VOWELS:
        if not final_pair(out[-2], out[-1]):
            out.pop()
    if len(out) >= 2 and out[0] not in VOWELS and out[1] not in VOWELS:
        if (out[0], out[1]) not in ONSETS:
            out.insert(1, next((s for s in out if s in VOWELS), "a"))
    return tidy(tuple(out))


def evolve(changes, word):
    for name in changes:
        new = repair(tidy(CHANGES[name](word)))
        word = new if len(new) >= 2 and any(s in VOWELS for s in new) else word
    return word


def speakable(word):
    """At most two consonants together, neighbouring obstruents agreeing in voicing, a
    word-initial pair only one of ONSETS, a word-final pair only as final_pair allows, and h
    only before a vowel."""
    if len(word) < 2:
        return False
    run = 0
    for k, s in enumerate(word):
        nxt = word[k + 1] if k + 1 < len(word) else None
        run = 0 if s in VOWELS else run + 1
        if run > 2 or (s == "h" and nxt not in VOWELS):
            return False
        if s in OBSTRUENTS and nxt in OBSTRUENTS and (s in VOICED) != (nxt in VOICED):
            return False
    first, last = word[:2], word[-2:]
    if not (first[0] in VOWELS or first[1] in VOWELS or tuple(first) in ONSETS):
        return False
    return last[0] in VOWELS or last[1] in VOWELS or final_pair(*last)


# The three parts


class Sounds:
    """An inventory, syllable shapes and a spelling."""

    def __init__(self, rng):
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
        self.spelling = {s: str(rng.choice(v)) for s, v in SPELLINGS.items()}

    def coin(self, rng, syllables):
        while True:
            word = []
            for _ in range(syllables):
                for slot in skewed(rng, self.shapes, 1.6):
                    pool = {"C": self.consonants, "L": self.liquids, "F": self.finals}
                    word.append(skewed(rng, pool.get(slot, self.vowels), self.exponent))
            word = tuple(word)
            if word == tidy(word) and speakable(word):
                return word

    def coin_new(self, rng, have, syllables=None):
        """A word unlike any in have, of one syllable or as a root of one or two; sounds with
        few syllables make more of their words two syllables long."""
        for tries in range(1000):
            chance = self.two_syllables if syllables is None else 0.0
            word = self.coin(rng, 2 if tries >= 20 or rng.random() < chance else 1)
            if len(word) > 1 and word not in have:
                return word
        return word

    def spell(self, word):
        return "".join(self.spelling.get(s, s) for s in word).capitalize()


def vocabulary(rng, sounds):
    """Words for every meaning, one syllable for place words and function words, and
    meaningless roots."""
    words = {}
    for key in ROOTS + CORE_WORDS + PLACE_WORDS + FUNCTION_WORDS:
        one = 1 if key in PLACE_WORDS or key in FUNCTION_WORDS else None
        words[key] = sounds.coin_new(rng, set(words.values()), one)
    return words


class Grammar:
    """Word order, compound order, affixes, tense and case markers, and the patterns of place
    names. Affix forms are coined from the sounds with the grammar's own seed, so a grammar can
    be swapped without touching the vocabulary."""

    def __init__(self, rng, sounds):
        self.order = str(rng.choice(["SOV", "SVO", "VSO"], p=[0.45, 0.42, 0.13]))
        self.modifier_first = bool(rng.random() < 0.6)
        self.positions, self.forms = {}, {}
        for affix in AFFIXES:
            options = ["suffix", "prefix"] + (["particle"] if affix == "possessive" else [])
            self.positions[affix] = str(rng.choice(options))
            self.forms["~" + affix] = sounds.coin_new(rng, set(self.forms.values()), 1)
        # How the language prefers to build place names: a qualifier or a root before a head
        # word first, bare roots after.
        self.patterns = [
            str(p) for p in [*rng.permutation(["QH", "RH"]), *rng.permutation(["R", "RR"])]
        ]
        # A case may be a separate word, an adposition, which comes after its noun in a
        # verb-final language and before it otherwise, as Greenberg's universals 3 and 4 have it.
        for marker in MARKERS:
            free = "adposition" if marker in ("to", "at") else "particle"
            self.positions[marker] = str(rng.choice(["suffix", "prefix", free]))
            self.forms["~" + marker] = sounds.coin_new(rng, set(self.forms.values()), 1)
        self.postpositions = self.order == "SOV"

    def compound(self, modifier, head):
        return [modifier, head] if self.modifier_first else [head, modifier]

    def derive(self, affix, stem):
        return [stem, "~" + affix] if self.positions[affix] != "prefix" else ["~" + affix, stem]


# Quality


def near_pairs(words):
    """The indices of words that differ from another word by one sound changed, added or
    dropped."""
    keys = {}
    for i, w in enumerate(words):
        keys.setdefault(w, set()).add(i)
        for k in range(len(w)):
            keys.setdefault(w[:k] + ("*",) + w[k + 1 :], set()).add(i)
            keys.setdefault(("-",) + w[:k] + w[k + 1 :], set()).add(i)
    near = set()
    for i, w in enumerate(words):
        found = set(keys.get(("-",) + w, ()))
        for k in range(len(w)):
            found |= keys.get(w[:k] + ("*",) + w[k + 1 :], set())
            found |= keys.get(w[:k] + w[k + 1 :], set())
        if any(words[j] != w for j in found):
            near.add(i)
    return near


def repeats_syllable(word):
    """Whether a word repeats a run of two or more sounds back to back, as in rauraur."""
    n = len(word)
    return any(
        word[k : k + size] == word[k + size : k + 2 * size]
        for size in (2, 3)
        for k in range(n - 2 * size + 1)
    )


def endings(forms, start=False):
    """The effective number of distinct word endings, by the entropy of their last three
    sounds, or with start of their beginnings, by their first two."""
    counts = Counter(f[:2] if start else f[-3:] for f in forms)
    n = len(forms)
    return math.exp(-sum(c / n * math.log(c / n) for c in counts.values()))


def reads_back(word, spelling, inventory):
    """Whether a reader who knows the spelling, taking the longest letter group that spells a
    sound, reads the written word as the word."""
    # Sorted, so where two sounds share a spelling the same one wins in every process.
    written = {spelling.get(s, s): s for s in sorted(inventory)}
    text, out, k = "".join(spelling.get(s, s) for s in word), [], 0
    while k < len(text):
        for size in (3, 2, 1):
            if text[k : k + size] in written:
                out.append(written[text[k : k + size]])
                k += size
                break
        else:
            return False
    return tuple(out) == tuple(word)


def quality(words, sounds):
    """Eight measures from 0 to 1 over the core and place words, and a score: 1 less the sum
    of every measure's shortfall from 1, so 1 means no defect found. Clear counts only below
    CLEAR_FLOOR, since short common words a sound apart are normal in languages and a reading
    of generated languages did not find them to matter."""
    forms = [words[m] for m in MEANINGS if words.get(m)]
    counts = Counter(forms)
    core = [words[m] for m in CORE_WORDS if words.get(m)]
    mean = sum(len(sounds.spell(w)) for w in core) / len(core)
    rng = seeded("roomy", *sounds.consonants, *sounds.vowels)
    sample = [sounds.coin(rng, 2) for _ in range(400)]
    inventory = {s for f in forms for s in f}
    out = {
        "distinct": 1 - sum(c for c in counts.values() if c > 1) / len(forms),
        "clear": 1 - len(near_pairs(forms)) / len(forms),
        "short": min(1.0, SHORT_LETTERS / mean),
        "varied": 1 - sum(map(repeats_syllable, forms)) / len(forms),
        "roomy": len(set(sample)) / len(sample),
        "endings": min(1.0, endings(forms) / VARIED_ENDINGS),
        "beginnings": min(1.0, endings(forms, start=True) / VARIED_BEGINNINGS),
        "spelling": sum(reads_back(f, sounds.spelling, inventory) for f in forms) / len(forms),
    }
    shortfall = sum(1 - v for k, v in out.items() if k != "clear")
    shortfall += 1 - min(1.0, out["clear"] / CLEAR_FLOOR)
    return {k: round(v, 3) for k, v in out.items()} | {"score": round(max(0.0, 1 - shortfall), 3)}


# Languages over time


class Language:
    """A people's language: its parts, its dated sound changes and replacements, and the words
    its history gave it."""

    def __init__(self, seed, key, born, parent=None):
        self.key, self.born, self.parent = key, born, parent
        if parent is None:
            best = None
            for i in range(SOUND_SAMPLES):
                sounds = Sounds(seeded(seed, "sounds", key, i))
                words = vocabulary(seeded(seed, "vocabulary", key), sounds)
                score = quality(words, sounds)["score"]
                if best is None or score > best[0]:
                    best = (score, sounds, words)
            _, self.sounds, self.proto = best
            self.grammar = Grammar(seeded(seed, "grammar", key), self.sounds)
            # A grammatical form that happens to be a word is coined again, from its own seed,
            # so the grammar stays independent of the vocabulary but for such clashes.
            taken = set(self.proto.values()) | set(self.grammar.forms.values())
            for form_key, form in self.grammar.forms.items():
                if form in self.proto.values():
                    new = self.sounds.coin_new(seeded(seed, "clash", key, form_key), taken, 1)
                    self.grammar.forms[form_key] = new
                    taken.add(new)
            self.proto |= self.grammar.forms
        else:
            self.sounds, self.grammar = parent.sounds, parent.grammar
        self.changes = self.drift(seeded(seed, "drift", key))
        self.years = [y for y, _ in self.changes]
        self.set = {}  # meaning -> [(year, form, origin)], in year order
        rng = seeded(seed, "replace", key)
        self.cache = {}
        for century in range(born + 100, TOLD_IN + 1, 100):
            for m in MEANINGS:
                if rng.random() < REPLACE_PER_CENTURY:
                    # A new word unlike every word the language then has.
                    have = {self.word(k, century) for k in MEANINGS}
                    for _ in range(50):
                        raw = self.sounds.coin_new(rng, (), 1 if m in PLACE_WORDS else None)
                        form = evolve(self.chain(century), raw)
                        if form not in have:
                            break
                    self.learn(century, m, form, {"origin": "replaced"})
        self.cache = {}

    def drift(self, rng):
        """Dated sound changes: the first soon after a daughter splits off, then one every 150
        to 350 years. Each alters at least a tenth of the language's roots, is not one it has
        taken before or its parent took last, makes few words sound alike, leaves its words'
        endings and beginnings varied, and leaves few of its sounds diphthongs."""
        keys = ROOTS + MEANINGS
        words = [self.parent.word(k, self.born) if self.parent else self.proto[k] for k in keys]
        used = set(self.parent.chain(self.born)[-1:]) if self.parent else set()
        year = self.born + 10 * int(rng.integers(3, 13) if self.parent else rng.integers(15, 36))
        out = []
        while year <= TOLD_IN:
            before, starts = endings(words), endings(words, start=True)
            flat = [x for w in words for x in w]
            share_before = sum(x in "EW" for x in flat) / len(flat)
            for name in map(str, rng.permutation(sorted(CHANGES))):
                if name in used:
                    continue
                after = [evolve([name], w) for w in words]
                n = len(ROOTS)
                altered = sum(a != b for a, b in zip(after[:n], words[:n], strict=True))
                merged = len(set(words)) - len(set(after))
                sounds = [x for w in after for x in w]
                diphthongs = sum(x in "EW" for x in sounds) / len(sounds)
                if (
                    altered >= len(ROOTS) // 10
                    and diphthongs <= max(MAX_DIPHTHONGS, share_before)
                    and merged <= MAX_MERGED * len(words)
                    and endings(after) >= min(before, VARIED_ENDINGS)
                    and endings(after, start=True) >= min(starts, VARIED_BEGINNINGS)
                ):
                    out.append((year, name))
                    used.add(name)
                    words = after
                    break
            year += 10 * int(rng.integers(15, 36))
        return out

    def changes_between(self, start, end):
        """This language's own changes after start, up to and including end."""
        return [c for y, c in self.changes if start < y <= end]

    def chain(self, year):
        """Every change from the first ancestor down to this language, up to year."""
        before = self.parent.chain(self.born) if self.parent else []
        return before + self.changes_between(self.born, year)

    def learn(self, year, meaning, form, origin):
        self.set.setdefault(meaning, []).append((year, form, origin))
        self.set[meaning].sort(key=lambda t: t[0])
        self.cache = {}

    def entry(self, meaning, year):
        """The word for meaning as it stood in year, the year it took its form, and its origin;
        None if the language had no such word."""
        key = (meaning, year)
        if key not in self.cache:
            own = [t for t in self.set.get(meaning, []) if t[0] <= year]
            if own:
                since, form, origin = own[-1]
            elif self.parent is not None:
                inherited = self.parent.word(meaning, self.born)
                since, form = self.born, inherited
                origin = {"origin": "inherited", "from": self.parent.key}
            else:
                since, form, origin = self.born, self.proto.get(meaning), {"origin": "native"}
            if form is not None:
                form = evolve(self.changes_between(since, year), form)
            self.cache[key] = None if form is None else (form, since, origin)
        return self.cache[key]

    def word(self, meaning, year=TOLD_IN):
        found = self.entry(meaning, year)
        return None if found is None else found[0]

    def join(self, parts):
        """Words joined into one: a vowel meeting a vowel is dropped, and the language's
        commonest vowel links consonants that would pile up. None if unspeakable."""
        if len(set(parts)) < len(parts):
            return None
        word = list(parts[0])
        for part in parts[1:]:
            if word[-1] not in VOWELS and part[0] not in VOWELS:
                if (
                    word[-2:-1]
                    and word[-2] not in VOWELS
                    or (len(part) > 1 and part[1] not in VOWELS)
                ):
                    word.append(self.sounds.link)
            word += part
        word = tidy(word)
        return word if speakable(word) else None

    def inventory(self, year):
        return {s for r in ROOTS for s in self.word(r, year)}

    def adapt(self, word, year):
        """A borrowed word fitted to the sounds this language had in year, or None."""
        have, out = self.inventory(year), []
        for s in word:
            for _ in range(4):
                if s in have or s == "":
                    break
                s = ADAPT.get(s, "")
            out.append(s if s in have else ("" if s not in VOWELS else self.sounds.link))
        fitted = tidy(tuple(s for s in out if s))
        return fitted if speakable(fitted) else None


def clip(word):
    """A word's first syllable, as compounds shorten: its sounds up to the first vowel, and a
    consonant after it unless a vowel follows that."""
    i = next(k for k, s in enumerate(word) if s in VOWELS)
    end = (
        i + 2 if i + 1 < len(word) and (i + 2 >= len(word) or word[i + 2] not in VOWELS) else i + 1
    )
    return word[:end]


def people_at(w, place, year):
    """The people of a place's census in year, else of its last census before it."""
    years = sorted(w.rows[place])
    for y in reversed(years[: bisect_right(years, year)]):
        if (people := w.people(place, y)) is not None:
            return people
    return None


def triggers(w, e):
    """(word, people, other party) for each people an event gives a word."""
    d, year, site = e["details"], e["year"], e.get("site")
    kind = e["type"]

    def at(place):
        return None if place is None else people_at(w, place, year)

    if kind == "raid":
        a, b = at(site), at(d["raider"])
        out = [("raid", a, b), ("raid", b, a)]
        return out + ([("refuge", a, None)] if d.get("refuge") is not None else [])
    if kind == "war":
        a, b = at(site), at(d["attacker"])
        return [("war", a, b), ("war", b, a)]
    if kind in ("submission", "territorial_submission"):
        return [("lord", at(site), at(d["overlord"]))]
    if kind == "population_loss" and d["before"] >= 10:
        out = []
        if d["deprivation_losses"] >= 0.2 * d["before"]:
            out.append(("famine", at(site), None))
        if d["disease_losses"] >= 0.25 * d["before"]:
            out.append(("plague", at(site), None))
        return out
    if kind in ("mine_opened", "market_opened", "city_emerged"):
        word = {"mine_opened": "mine", "market_opened": "market", "city_emerged": "city"}[kind]
        own = at(site)
        others = [p for s in d.get("suppliers", []) if (p := at(s)) not in (None, own)]
        return [(word, own, others[0] if others else None)]
    return []


class Tongues:
    """The languages of one world's peoples, with the words their history gave them, and the
    figure names already given, which do not repeat."""

    def __init__(self, w):
        self.w, self.languages, self.figures = w, {}, set()
        for people in range(len(w.peoples)):
            self.of(people)
        self.hear(w)

    def of(self, people):
        if people not in self.languages:
            src = self.w.peoples[people] if people is not None else {}
            parent = self.of(src["people_fled"]) if "people_fled" in src else None
            key = "unknown" if people is None else people
            self.languages[people] = Language(self.w.seed, key, src.get("year", 0), parent)
        return self.languages[people]

    def hear(self, w):
        """Give each people its words from its history, in the order the history records. A
        people's first such event gives it the word, borrowed from the other party or coined;
        its first such event with each other people may replace its word with theirs, at half
        the rate."""
        done = set()
        for e in w.events:
            for word, people, other in triggers(w, e):
                if people is None or (people, word, other) in done:
                    continue
                done.add((people, word, other))
                lang, year = self.of(people), e["year"]
                have = lang.word(word, year) is not None
                _, borrow, recipes = EVENT_WORDS[word]
                rng = seeded(w.seed, "word", people, word, other)
                if other not in (None, people) and rng.random() < borrow / (2 if have else 1):
                    theirs = self.of(other).word(word, year)
                    theirs = None if theirs is None else lang.adapt(theirs, year)
                    if theirs is not None and theirs != lang.word(word, year):
                        origin = {"origin": "borrowed", "from": other, "event": e["id"]}
                        lang.learn(year, word, theirs, origin)
                        continue
                if have:
                    continue
                parts = list(recipes[int(rng.integers(len(recipes)))])
                modifier, head = (lang.word(p, year) for p in parts)
                form = lang.join(lang.grammar.compound(modifier, head))
                if form is None or sum(s in VOWELS for s in form) > 3:
                    form = lang.join(lang.grammar.compound(clip(modifier), head))
                if form is not None:
                    origin = {"origin": "coined", "parts": parts, "event": e["id"]}
                    lang.learn(year, word, form, origin)
