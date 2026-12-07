"""Offline English prose translation for lore books. See docs/languages.md."""

import re
from functools import cache
from pathlib import Path

from lark import Lark, Token, UnexpectedInput

from .language import CORE, EVENT_WORDS, MEANINGS, evolve
from .sift import seeded
from .translate import PAST, PLURALS, PRONOUNS, Translator

# Entries describe words and constructions shared by books. Proper nouns come
# from the world and are bound before English words are classified.
NOUNS = (
    set(MEANINGS) - set(CORE["action"])
    | set(EVENT_WORDS)
    | set(
        "girl parent people twig beak underside harvest grain loaf half share piece family "
        "sickness rock baking time part".split()
    )
)
ADJECTIVES = set(CORE["quality"] + CORE["number"]) | set(
    "first next flat dry enough little great same old ready other another every all "
    "new high white green red black north south east west".split()
)
VERBS = set(CORE["action"]) | set(
    "call need try build seep search land drop pick gather light show "
    "have grind bake brush hold guard decide agree know cost sit feed break "
    "get tend do promise take keep pass tell end become be shiver say".split()
)
IRREGULAR = {
    **{k: (v, "past") for k, v in PAST.items()},
    "knew": ("know", "past"),
    "had": ("have", "past"),
    "broke": ("break", "past"),
    "held": ("hold", "past"),
    "kept": ("keep", "past"),
    "became": ("become", "past"),
    "did": ("do", "past"),
    "has": ("have", ""),
    "is": ("be", ""),
    "am": ("be", ""),
    "are": ("be", ""),
    "was": ("be", "past"),
    "were": ("be", "past"),
}
ALIASES = {
    "loaf": "bread",
    "rock": "stone",
    "little": "small",
    "great": "big",
    "tell": "speak",
    "say": "speak",
    "build": "make",
}
DETERMINERS = {"the", "a", "an"}
PARTS = {
    "PREP": "at in on by around through with from to for about as of out_of",
    "SUB": "when as everywhere as_long_as if while because",
    "COMP": "that",
    "REL": "who which",
    "WH": "what where who how",
    "AUX": "will would can do does did had",
    "NEG": "not no",
    "ADV": "ashore together later in_return there here",
    "PARTICLE": "up off out over by",
    "JOIN": "and but or",
    "INDEF": "something some one half that this",
    "TIME": "day night winter time year years days nights",
}
MULTIWORD = {"as long as": "as_long_as", "out of": "out_of", "in return": "in_return"}
PROSE_BOUNDARIES = re.compile(r'([“”".!?;]+)')
PRON = {w for w, (_, owner) in PRONOUNS.items() if not owner} | {"her"}
POSS = {w for w, (_, owner) in PRONOUNS.items() if owner}


def verb_forms():
    forms = {}
    for verb in VERBS:
        stem = verb[:-1] if verb.endswith("e") and not verb.endswith("ee") else verb
        if verb in {"drop", "sit", "get"}:
            stem = verb + verb[-1]
        past = verb + "d" if verb.endswith("e") else stem + "ed"
        third = verb + ("es" if verb.endswith(("sh", "ch", "ss", "o")) else "s")
        if verb.endswith("ry"):
            past, third = verb[:-1] + "ied", verb[:-1] + "ies"
        forms.update(
            {
                verb: (verb, ""),
                third: (verb, ""),
                past: (verb, "past"),
                stem + "ing": (verb, "ongoing"),
            }
        )
    return forms | IRREGULAR


FORMS = verb_forms()
NOMINALS = {n: (n, False) for n in NOUNS | set(PARTS["TIME"].split())}
NOMINALS.update({n + ("es" if n.endswith(("sh", "ch")) else "s"): (n, True) for n in NOUNS})
NOMINALS.update({k: (v, k not in {"fish", "deer"}) for k, v in PLURALS.items()})
NOMINALS.update({"families": ("family", True), "loaves": ("loaf", True)})


@cache
def english_vocabulary():
    vocab = {kind: words.split() for kind, words in PARTS.items()}
    vocab.update(
        DET=DETERMINERS | {"that", "this", "no"},
        NOUN=NOMINALS.keys() - ADJECTIVES | set(CORE["number"]),
        MOD=ADJECTIVES,
        VERB=FORMS,
        BARE=VERBS,
        GERUND=[w for w in FORMS if w.endswith("ing")],
        PRON=PRON,
        POSS=POSS,
    )
    return vocab


@cache
def grammar():
    source = Path(__file__).with_name("prose.lark").read_text(encoding="utf-8")
    for kind, words in english_vocabulary().items():
        choices = "|".join(sorted(words, key=lambda w: (-len(w), w)))
        source += f"\n{kind}: /(?:{choices})\\b/"
    return Lark(
        source + "\nNAME: /@\\d+/", parser="earley", start=["sentence", "np"], ambiguity="resolve"
    )


class ProseTranslator(Translator):
    """Render parsed constituents with the dated target grammar and vocabulary."""

    def __init__(self, lang, year, names=()):
        super().__init__(lang, year)
        self.bind_names(names)
        # A reading vocabulary for this experiment. Seed each meaning separately
        # and resolve collisions in fixed order, independent of the input book.
        meanings = NOUNS | VERBS | ADJECTIVES | {"ongoing", "perfect", "command", "infinitive"}
        meanings |= {w for words in PARTS.values() for w in words.split()} | {"that", "this", "no"}
        self.extra = {}
        fingerprint = lang.word("r0", lang.born)
        taken = {
            lang.word(k, year)
            for k in set(MEANINGS)
            | set(lang.set)
            | set(lang.grammar.forms)
            | set(PRONOUNS)
            | {"and", "not"}
        }
        chain = lang.chain(year)
        for meaning in sorted(meanings - set(EVENT_WORDS)):
            if not lang.word(meaning, year):
                rng = seeded("literary vocabulary", fingerprint, lang.key, meaning)
                for attempt in range(1000):
                    form = evolve(chain, lang.sounds.coin(rng, 2 if attempt < 50 else 3))
                    if form and form not in taken:
                        break
                else:
                    raise ValueError(f"No distinct literary word available for {meaning!r}")
                self.extra[meaning] = form
                taken.add(form)

    def bind_names(self, names):
        self.names = tuple(sorted(set(names), key=lambda s: (-len(s), s)))
        self.name_pattern = (
            re.compile(r"(?<!\w)(?:" + "|".join(re.escape(s) for s in self.names) + r")(?!\w)")
            if self.names
            else None
        )
        word = r"[^\W\d_]+(?:['’][^\W\d_]+)*"
        self.surface_tokens = re.compile(
            f"(?P<name>{self.name_pattern.pattern})|{word}" if self.name_pattern else word
        )

    def word(self, meaning):
        return super().word(meaning) or self.extra.get(meaning)

    def atom(self, token):
        kind, value = token.type, str(token)
        if kind == "NAME":
            name = self.names[int(value[1:])]
            return [(name, name)]
        if kind == "DET" and value in DETERMINERS:
            return []
        if kind in {"PRON", "POSS"}:
            return [self.lexeme(PRONOUNS[value][0])]
        if kind in {"VERB", "BARE", "GERUND"}:
            root, tense = FORMS[value]
            word = [self.lexeme(ALIASES.get(root, root))]
            if tense == "past":
                return self.mark("past", word, verb=True)
            return [*word, self.lexeme("ongoing")] if tense else word
        root, plural = (
            NOMINALS.get(value, (value, False)) if kind in {"NOUN", "TIME"} else (value, False)
        )
        word = [self.lexeme(ALIASES.get(root, root))]
        return self.mark("plural", word) if plural else word

    def predicate(self, kids, subject):
        group, *arguments = kids
        verb = group.children[-1]
        root, tense = FORMS[str(verb)]
        parts = [self.units(arg) for arg in arguments]
        # English permits "gave her bread". Make the recipient explicit in the
        # target, just as for "gave bread to her".
        if root in {"give", "tell", "show", "say"} and len(arguments) >= 2:
            nominal = {"nominal", "owned", "relative", "PRON", "NAME", "INDEF"}
            if all(
                (arg.type if isinstance(arg, Token) else arg.data) in nominal
                for arg in arguments[:2]
            ):
                recipient = self.mark("to", parts[0])
                parts[:2] = [parts[1], recipient]
        obj = [word for part in parts for word in part]
        auxiliaries = list(map(str, group.children[:-1]))
        # As in the inscription grammar, a nominal predicate takes tense itself.
        copula = root == "be" and bool(obj)
        words = obj if copula else [self.lexeme(ALIASES.get(root, root))]
        if tense == "past" or "did" in auxiliaries:
            words = self.mark("past", words, verb=True)
        if tense == "ongoing":
            words = [*words, self.lexeme("ongoing")]
        for aux in reversed(auxiliaries):
            if aux == "will":
                words = self.mark("future", words, verb=True)
            elif aux not in {"did", "do", "does"}:
                words = [self.lexeme("perfect" if aux == "had" else aux), *words]
        if copula:
            return words + subject if self.g.order == "VSO" else subject + words
        if self.g.order == "VSO":
            return words + subject + obj
        if self.g.order == "SOV":
            return subject + obj + words
        return subject + words + obj

    def units(self, node, subject=()):
        if isinstance(node, Token):
            return self.atom(node)
        rule, kids = node.data, node.children
        if rule == "finite":
            return self.units(kids[1], self.units(kids[0]))
        if rule == "predicate":
            return self.predicate(kids, list(subject))
        if rule == "sequence" and subject:
            return self.units(kids[0], subject) + [w for c in kids[1:] for w in self.units(c)]
        pieces = [self.units(child) for child in kids]
        if rule == "owned":
            owner = self.mark("possessive", pieces[0])
            pieces = self.g.compound(owner, pieces[1])
        elif rule == "nominal" and not self.g.modifier_first:
            pieces = [pieces[-1], *pieces[:-1]]
        elif rule == "pp":
            prep = str(kids[0])
            if prep in {"to", "at"}:
                return self.mark(prep, pieces[1])
            if self.g.postpositions:
                pieces.reverse()
        elif rule == "imperative":
            pieces.insert(0, [self.lexeme("command")])
        elif rule == "infinitive":
            pieces.insert(0, [self.lexeme("infinitive")])
        elif rule == "subordinate":
            pieces.insert(2, [(",", ",")])
        return [word for piece in pieces for word in piece]

    def normalize(self, source):
        if "@" in source:
            raise ValueError("Unsupported character '@' in English prose")
        chunk = source.strip(", ").replace("’", "'")
        if self.name_pattern:
            chunk = self.name_pattern.sub(lambda m: f"@{self.names.index(m[0])}", chunk)
        chunk = re.sub(
            r"\b(won't|can't)\b",
            lambda m: {"won't": "will not", "can't": "can not"}[m[0].lower()],
            chunk,
            flags=re.I,
        )
        chunk = re.sub(r"n't\b", " not", chunk.lower())
        chunk = re.sub(r"'ll\b", " will", chunk)
        for phrase, term in MULTIWORD.items():
            chunk = re.sub(rf"\b{phrase}\b", term, chunk)
        return chunk

    def parse(self, source, title=False):
        chunk = self.normalize(source)
        try:
            return grammar().parse(chunk, start="np" if title else "sentence")
        except UnexpectedInput as exc:
            raise ValueError(
                f"Unsupported English in {source!r} near {exc.get_context(chunk).strip()}"
            ) from exc

    def render(self, text, *, title=False, gloss=False):
        """Render each span with the grammar or a word-by-word native reading."""
        parts = PROSE_BOUNDARIES.split(text)
        for i in range(0, len(parts), 2):
            source = parts[i].strip()
            if not source.strip(", "):
                continue
            try:
                tree = self.parse(source, title)
            except ValueError:
                tree = None
            words = self.units(tree) if tree is not None else []
            if tree is None or any(isinstance(f, str) and "[" in f for f, _ in words):
                parts[i] = self._wordwise(parts[i], gloss)
                continue
            rendered = " ".join(
                tag
                if gloss
                else (form if isinstance(form, str) else self.lang.sounds.spell(form).lower())
                for form, tag in words
            )
            if not gloss and source[0].isupper():
                rendered = rendered[:1].upper() + rendered[1:]
            parts[i] = parts[i].replace(source.strip(", "), rendered.replace(" ,", ","), 1)
        return "".join(parts)

    def _wordwise(self, span, gloss):
        def replace(match):
            raw = match[0]
            if match.lastgroup == "name":
                return raw
            key = raw.casefold().replace("’", "'")
            if key in PRONOUNS:
                key = PRONOUNS[key][0]
            elif key in NOMINALS:
                key = NOMINALS[key][0]
            elif key in FORMS:
                key = FORMS[key][0]
            key = ALIASES.get(key, key)
            if gloss:
                return key
            form = self.word(key)
            if form is None:
                rng = seeded("book word", self.lang.word("r0", self.lang.born), self.lang.key, key)
                form = evolve(self.lang.chain(self.year), self.lang.sounds.coin(rng, 2))
            spelling = self.lang.sounds.spell(form)
            return spelling if raw[0].isupper() else spelling.lower()

        rendered = self.surface_tokens.sub(replace, span)
        if gloss and self.surface_tokens.search(span):
            return re.sub(r"^(\s*)", r"\1[wordwise] ", rendered, count=1)
        return rendered
