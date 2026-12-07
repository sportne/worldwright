"""A rough translator from simple English into a people's language. See docs/languages.md.

English is read into clauses of meanings and roles, as Grammatical Framework translates through
a language-independent abstract syntax, and each clause is written out by the language's
grammar: its word order, compound order, pronouns, and affixes or particles for plural,
possession, agent, past and future, and the cases for "to" and "at".

It reads plain declarative sentences: a subject, a verb with will, did, not or a past form,
an object, and phrases with to, at, in, on or by. Clauses may be joined by and. Capitalised
names pass through unchanged. A word the language lacks is kept in brackets and reported.
"""

import argparse
import gzip
import json
import re
from pathlib import Path

from .language import CORE, EVENT_WORDS, PLACE_WORDS, VOWELS, tidy
from .names import Names
from .sift import TOLD_IN, World

VERBS = set(CORE["action"]) | {"raid"}
NOUNS = {m for field, words in CORE.items() if field != "action" for m in words}
NOUNS |= set(PLACE_WORDS) | set(EVENT_WORDS)
# English forms that do not follow the rules below.
PLURALS = {
    "men": "man",
    "women": "woman",
    "children": "child",
    "feet": "foot",
    "wolves": "wolf",
    "knives": "knife",
    "leaves": "leaf",
    "lives": "life",
    "cattle": "cattle",
    "fish": "fish",
    "deer": "deer",
}
PAST = {
    "ate": "eat",
    "drank": "drink",
    "slept": "sleep",
    "saw": "see",
    "heard": "hear",
    "spoke": "speak",
    "went": "go",
    "came": "come",
    "gave": "give",
    "took": "take",
    "made": "make",
    "fought": "fight",
    "sang": "sing",
    "said": "speak",
    "told": "speak",
    "built": "make",
}
SYNONYMS = {
    "say": "speak",
    "tell": "speak",
    "build": "make",
    "walk": "go",
    "travel": "go",
    "arrive": "come",
    "land": "earth",
    "king": "lord",
    "chief": "lord",
    "home": "house",
    "hall": "house",
    "village": "town",
    "fort": "hold",
    "forest": "wood",
    "ocean": "sea",
    "stream": "river",
    "swamp": "marsh",
    "raider": None,  # read as the agent of raid below
}
PRONOUNS = {
    "i": ("i", False),
    "me": ("i", False),
    "my": ("i", True),
    "you": ("you", False),
    "your": ("you", True),
    "he": ("he", False),
    "him": ("he", False),
    "his": ("he", True),
    "she": ("he", False),
    "her": ("he", True),
    "it": ("he", False),
    "its": ("he", True),
    "we": ("we", False),
    "us": ("we", False),
    "our": ("we", True),
    "they": ("they", False),
    "them": ("they", False),
    "their": ("they", True),
}
BE = {"is": "present", "are": "present", "am": "present", "was": "past", "were": "past"}
AUX = {"will": "future", "shall": "future", "did": "past", "does": "present", "do": "present"}
CASES = {"to": "to", "toward": "to", "towards": "to", "into": "to", "for": "to"}
CASES |= dict.fromkeys(("at", "in", "on", "by", "near", "beside"), "at")
DROPPED = {"the", "a", "an", "this", "that", "these", "those", "some", "be", "been"}
GLOSS = {
    "plural": "PL",
    "possessive": "POSS",
    "agent": "AGT",
    "little": "DIM",
    "people": "PEOPLE",
    "past": "PST",
    "future": "FUT",
    "to": "TO",
    "at": "AT",
}


def nominal(word):
    """(meaning, plural, agent) for an English noun form, else None."""
    word = SYNONYMS.get(word, word) or word
    if word in PLURALS:
        return PLURALS[word], word not in ("fish", "deer"), False
    if word in NOUNS:
        return word, False, False
    for stem, plural in ((word[:-3] + "y", True), (word[:-2], True), (word[:-1], True)):
        if word.endswith("s") and SYNONYMS.get(stem, stem) in NOUNS:
            return SYNONYMS.get(stem, stem), plural, False
    agent = word[:-1] if word.endswith("s") else word
    for stem in (agent[:-2], agent[:-1], agent[:-3]):  # raider, maker, runner
        if agent.endswith("er") and SYNONYMS.get(stem, stem) in VERBS:
            return SYNONYMS.get(stem, stem), agent != word, True
    return None


def verbal(word):
    """(meaning, tense) for an English verb form, else None."""
    if word in PAST:
        return PAST[word], "past"
    word = SYNONYMS.get(word, word) or word
    if word in VERBS:
        return word, "present"
    for stem, tense in ((word[:-2], "past"), (word[:-1], "past"), (word[:-2], "present")):
        if word.endswith(("ed", "d", "es")) and stem in VERBS:
            if (tense == "past") == word.endswith(("ed", "d")):
                return stem, tense
    if word.endswith("s") and SYNONYMS.get(word[:-1], word[:-1]) in VERBS:
        return SYNONYMS.get(word[:-1], word[:-1]), "present"
    return None


def tokens(text, names=()):
    """Sentences of (word, kind, value) tokens."""
    text = re.sub(r"n't\b", " not", text.replace("won't", "will not"))
    out, sentence = [], []
    for raw in re.findall(r"[A-Za-z]+|'s|[.!?;,]", text):
        if raw in ".!?;":
            out, sentence = out + ([sentence] if sentence else []), []
            continue
        word, start = raw.lower(), not sentence
        if raw == "'s":
            sentence.append((raw, "poss", None))
        elif raw == ",":
            sentence.append((raw, "and", None))
        elif raw in names:
            sentence.append((raw, "name", raw))
        elif word in DROPPED:
            continue
        elif word == "and":
            sentence.append((raw, "and", None))
        elif word in ("not", "never"):
            sentence.append((raw, "not", None))
        elif word == "of":
            sentence.append((raw, "of", None))
        elif word in PRONOUNS:
            sentence.append((raw, "pron", PRONOUNS[word]))
        elif word in BE:
            sentence.append((raw, "be", BE[word]))
        elif word in AUX:
            sentence.append((raw, "aux", AUX[word]))
        elif word in CASES:
            sentence.append((raw, "case", CASES[word]))
        elif raw[0].isupper() and not (start and (nominal(word) or verbal(word))):
            sentence.append((raw, "name", raw))
        else:
            n, v = nominal(word), verbal(word)
            if not (n or v) and word.endswith("ed") and len(word) > 4:
                v = word[:-2], "past"  # a verb the language lacks, kept as one
            kind = "noun/verb" if n and v else "noun" if n else "verb" if v else "unknown"
            sentence.append((raw, kind, (n, v)))
    return out + ([sentence] if sentence else [])


def verb_at(toks, has_subject):
    """Where a clause's verb group starts in toks, or None."""
    for i, (_, kind, _) in enumerate(toks):
        if kind in ("be", "aux", "not", "verb") and (has_subject or i > 0 or kind == "verb"):
            return i
        if kind == "noun/verb" and (i > 0 or has_subject):
            prev = toks[i - 1][1] if i else None
            if prev in (None, "pron", "noun", "name", "unknown", "noun/verb"):
                return i
        if kind == "case":
            return None
    return None


def clauses(sentence):
    """Split a sentence into clauses at an and that begins a new verb group."""
    out, current = [], []
    for i, tok in enumerate(sentence):
        if tok[1] == "and" and current:
            before = verb_at(current, False)
            rest = sentence[i + 1 :]
            after = verb_at(rest, True)
            if before is not None and after is not None:
                out.append(current)
                current = []
                continue
        current.append(tok)
    return out + ([current] if current else [])


def phrase(toks):
    """A noun phrase from tokens: a list of conjuncts, each a dict of head, modifiers, owner,
    plural, agent and people-of."""
    conjuncts, part = [], []
    for tok in toks + [("and", "and", None)]:
        if tok[1] == "and":
            if part:
                conjuncts.append(part)
            part = []
        else:
            part.append(tok)
    out = []
    for part in conjuncts:
        owner = None
        if any(t[1] == "of" for t in part):
            k = next(i for i, t in enumerate(part) if t[1] == "of")
            owner = phrase(part[k + 1 :])
            part = part[:k]
            if [t[0].lower() for t in part] == ["people"]:
                out.append({"people_of": owner})
                continue
        if any(t[1] == "poss" for t in part):
            k = max(i for i, t in enumerate(part) if t[1] == "poss")
            owner = phrase(part[:k])
            part = part[k + 1 :]
        if part and part[0][1] == "pron" and part[0][2][1]:
            owner = [{"pronoun": part[0][2][0]}]
            part = part[1:]
        if not part:
            continue
        *mods, head = part
        np = {"owner": owner, "modifiers": [modifier(t) for t in mods]}
        raw, kind, value = head
        if kind == "pron":
            np["pronoun"] = value[0]
        elif kind == "name":
            np["name"] = value
        elif kind in ("noun", "noun/verb") or (kind == "verb" and value[0]):
            meaning, plural, agent = value[0]
            np |= {"head": meaning, "plural": plural, "agent": agent}
        else:
            np["unknown"] = raw
        out.append(np)
    return out


def modifier(tok):
    raw, kind, value = tok
    if kind in ("noun", "noun/verb") and value[0] and not value[0][2]:
        return {"head": value[0][0]}
    if kind == "name":
        return {"name": value}
    return {"unknown": raw}


def read_clause(toks, subject=None):
    """A clause: subject, verb, tense, negation, object, predicate and adjuncts. A clause
    without a subject of its own takes subject, the one before it."""
    i = verb_at(toks, subject is not None)
    clause = {"subject": phrase(toks[:i]) if i else subject, "tense": "present", "not": False}
    clause["shared_subject"] = not i and subject is not None
    clause |= {"verb": None, "object": [], "predicate": None, "adjuncts": []}
    if i is None:
        clause["object"] = phrase(toks)
        return clause
    k = i
    while k < len(toks) and toks[k][1] in ("aux", "not", "be"):
        _, kind, value = toks[k]
        if kind == "not":
            clause["not"] = True
        else:
            clause["tense"] = value if value != "present" else clause["tense"]
            if kind == "be":
                clause["predicate"] = []
        k += 1
    if clause["predicate"] is None and k < len(toks) and toks[k][1] in ("verb", "noun/verb"):
        meaning, tense = toks[k][2][1]
        clause["verb"] = meaning
        clause["tense"] = tense if tense == "past" else clause["tense"]
        k += 1
    rest, group, case = toks[k:], [], None
    for tok in rest + [("", "case", "end")]:
        if tok[1] == "case":
            if group:
                np = phrase(group)
                if case is not None:
                    clause["adjuncts"].append((case, np))
                elif clause["predicate"] is not None and not clause["predicate"]:
                    clause["predicate"] = np
                elif not clause["object"]:
                    clause["object"] = np
                else:
                    clause["adjuncts"].append((None, np))
            group, case = [], tok[2]
        else:
            group.append(tok)
    return clause


class Translator:
    """Writes clauses in one language as it stood in a year."""

    def __init__(self, lang, year=TOLD_IN):
        self.lang, self.year, self.g = lang, year, lang.grammar

    def word(self, meaning):
        return self.lang.word(meaning, self.year)

    def attach(self, marker, item):
        """An item, (form, gloss), with an affix; particles and adpositions are left to the
        caller. A name takes its affix after a hyphen."""
        form, gloss = item
        affix = self.word("~" + marker)
        prefix = self.g.positions[marker] == "prefix"
        tag = GLOSS[marker]
        gloss = f"{tag}-{gloss}" if prefix else f"{gloss}-{tag}"
        if isinstance(form, str):
            spelled = self.lang.sounds.spell(affix).lower()
            return (f"{spelled}-{form}" if prefix else f"{form}-{spelled}"), gloss
        parts = [affix, form] if prefix else [form, affix]
        joined = self.lang.join(parts)
        if joined is None:
            joined = list(parts[0])
            if joined[-1] not in VOWELS and parts[1][0] not in VOWELS:
                joined.append(self.lang.sounds.link)
            joined = tidy(joined + list(parts[1]))
        return tuple(joined), gloss

    def mark(self, marker, words, verb=False):
        """A phrase marked for a marker: an affix on its first or last word, or a separate
        word, which a verb takes before it and a noun phrase by its adpositions."""
        if not words:
            return words
        position = self.g.positions[marker]
        free = (self.word("~" + marker), GLOSS[marker])
        if position == "prefix":
            return [self.attach(marker, words[0]), *words[1:]]
        if position == "suffix":
            return [*words[:-1], self.attach(marker, words[-1])]
        before = not self.g.postpositions if not verb else self.g.order != "SOV"
        return [free, *words] if before else [*words, free]

    def lexeme(self, meaning, gloss=None):
        form = self.word(meaning)
        return (f"[{meaning}]" if form is None else form), gloss or meaning

    def noun_phrase(self, np, unknown):
        out = []
        for k, part in enumerate(np):
            if k:
                out.append(self.lexeme("and"))
            out += self.conjunct(part, unknown)
        return out

    def conjunct(self, part, unknown):
        if "people_of" in part:
            return [self.attach("people", w) for w in self.noun_phrase(part["people_of"], unknown)]
        if "pronoun" in part:
            words = [self.lexeme(part["pronoun"])]
        elif "name" in part:
            words = [(part["name"], part["name"])]
        elif "unknown" in part:
            unknown.append(part["unknown"])
            words = [(f"[{part['unknown']}]", part["unknown"])]
        else:
            word = self.lexeme(part["head"])
            if isinstance(word[0], str):
                unknown.append(part["head"])
            if part.get("agent"):
                word = self.attach("agent", word)
            if part.get("plural"):
                word = self.attach("plural", word)
            words = [word]
        mods = [w for m in part.get("modifiers", []) for w in self.conjunct(m, unknown)]
        if mods:
            words = [w for side in self.g.compound(mods, words) for w in side]
        if part.get("owner"):
            owner = self.noun_phrase(part["owner"], unknown)
            if self.g.positions["possessive"] == "particle":
                owner = [*owner, (self.word("~possessive"), "POSS")]
            else:
                owner = self.mark("possessive", owner)
            words = [w for side in self.g.compound(owner, words) for w in side]
        return words

    def clause(self, c, unknown):
        # A subject shared with the clause before is left out, as many languages drop it.
        subject = [] if c["shared_subject"] else self.noun_phrase(c["subject"] or [], unknown)
        obj = self.noun_phrase(c["object"], unknown)
        adjuncts = []
        for case, np in c["adjuncts"]:
            words = self.noun_phrase(np, unknown)
            adjuncts += self.mark(case, words) if case else words
        if c["predicate"] is not None:
            predicate = self.noun_phrase(c["predicate"], unknown) or obj
            if c["tense"] != "present":
                predicate = self.mark(c["tense"], predicate, verb=True)
            if c["not"]:
                predicate = [self.lexeme("not", "NEG"), *predicate]
            first = [predicate, subject] if self.g.order == "VSO" else [subject, predicate]
            return [w for part in first for w in part] + adjuncts
        verb = []
        if c["verb"]:
            verb = [self.lexeme(c["verb"])]
            if isinstance(verb[0][0], str):
                unknown.append(c["verb"])
            if c["tense"] != "present":
                verb = self.mark(c["tense"], verb, verb=True)
        if c["not"]:
            verb = [self.lexeme("not", "NEG"), *verb]
        order = {"SOV": [subject, adjuncts, obj, verb], "SVO": [subject, verb, obj, adjuncts]}
        parts = order.get(self.g.order, [verb, subject, obj, adjuncts])
        return [w for part in parts for w in part]

    def translate(self, text, *, names=()):
        """[{"english", "text", "gloss", "unknown", "clauses"}] for each sentence."""
        out = []
        for sentence in tokens(text, names):
            unknown, words, read, subject = [], [], [], None
            for toks in clauses(sentence):
                c = read_clause(toks, subject)
                subject = c["subject"]
                read.append(c)
                if words:
                    words.append(self.lexeme("and"))
                words += self.clause(c, unknown)
            spelled = [
                w if isinstance(w, str) else self.lang.sounds.spell(w).lower() for w, _ in words
            ]
            text_out = " ".join(spelled)
            out.append(
                {
                    "english": " ".join(t[0] for t in sentence),
                    "text": text_out[:1].upper() + text_out[1:] + ".",
                    "gloss": " ".join(g for _, g in words),
                    "unknown": sorted(set(unknown)),
                    "clauses": read,
                }
            )
        return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("region", type=Path, help="a saved region folder")
    parser.add_argument(
        "people", help="a people's number, or common for the tongue Common grew from"
    )
    parser.add_argument("text", nargs="?")
    parser.add_argument(
        "--file", type=Path, help="translate literary English from a UTF-8 text file"
    )
    parser.add_argument("--prose", action="store_true", help="parse literary prose")
    parser.add_argument(
        "--name", action="append", default=[], help="additional proper name in prose"
    )
    parser.add_argument(
        "--gloss", action="store_true", help="show the prose translation's word gloss"
    )
    parser.add_argument("--year", type=int, default=TOLD_IN)
    args = parser.parse_args()
    if (args.text is None) == (args.file is None):
        parser.error("supply either text or --file PATH")
    with gzip.open(args.region / "history.json.gz", "rt", encoding="utf-8") as source:
        w = World(json.load(source))
    people = args.people
    if people == "common":
        from .common import network

        people = network(w)["source"]
        if people is None:
            parser.exit(1, "this world's Common is only a convention of the telling\n")
    language = Names(w).tongues.of(int(people))
    if args.prose or args.file is not None:
        from .prose import ProseTranslator
        from .reader import LoreFile

        names = set(args.name)
        if (args.region / "lore.json.gz").is_file():
            names.update(LoreFile(args.region).native_names())
        try:
            text = args.file.read_text(encoding="utf-8-sig") if args.file is not None else args.text
            prose = ProseTranslator(language, args.year, names)
            rendered = prose.render(text)
            print(rendered)
            if args.gloss:
                print(prose.render(text, gloss=True))
        except (OSError, ValueError) as exc:
            parser.exit(1, f"{exc}\n")
        return
    translator = Translator(language, args.year)
    for s in translator.translate(args.text):
        print(s["text"])
        print("  " + s["gloss"])
        if s["unknown"]:
            print("  not in the language:", ", ".join(s["unknown"]))


if __name__ == "__main__":
    main()
