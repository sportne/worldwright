import re
import unittest
from types import SimpleNamespace

from worldwright.lore import language as L
from worldwright.lore import names as N
from worldwright.lore.offensive import Filter


class ReadabilityTests(unittest.TestCase):
    def test_a_town_name_is_mostly_not_a_root_and_town(self):
        lang = L.Language(4, "a", 0)
        rng = L.seeded("towns")
        lang.grammar.patterns = ["RH"]
        meanings = [N.place_name(lang, rng, 0, (["town"], []))[1] for _ in range(200)]
        towns = sum("town" in m for m in meanings if m)
        self.assertLess(towns, 200 * 0.75)

    def test_clusters_an_english_reader_cannot_say_are_refused_and_repaired(self):
        self.assertFalse(L.speakable(tuple("tlak")))  # tl- at the start
        self.assertFalse(L.speakable(tuple("vunm")))  # a nasal before a nasal at the end
        self.assertFalse(L.speakable(tuple("tanp")))  # n before p does not match
        self.assertTrue(L.speakable(tuple("tamp")))
        for word in ("vunm", "tlak", "tanp", "ahrta"):
            self.assertTrue(L.speakable(L.repair(tuple(word))), word)
        self.assertEqual(L.repair(tuple("vunm")), tuple("vun"))
        self.assertEqual(L.repair(tuple("tlak")), tuple("talak"))

    def test_epenthesis_echoes_the_vowel_before_and_spares_sonorants(self):
        self.assertEqual(L.epenthesis(tuple("pakto")), tuple("pakato"))
        self.assertEqual(L.epenthesis(tuple("pilto")), tuple("pilto"))

    def test_neighbouring_obstruents_agree_in_voicing(self):
        self.assertFalse(L.speakable(tuple("magtun")))
        self.assertEqual(L.repair(tuple("makdun")), tuple("magdun"))
        self.assertEqual(L.repair(tuple("kidpo")), tuple("kitpo"))

    def test_words_and_grammar_rarely_sound_alike(self):
        for seed in range(6):
            lang = L.Language(seed, "a", 0)
            words = [lang.word(m) for m in L.MEANINGS]
            self.assertGreaterEqual(len(set(words)) / len(words), 0.97)
            forms = set(lang.grammar.forms.values())
            self.assertFalse(forms & {lang.proto[m] for m in L.MEANINGS})

    def test_a_language_never_takes_the_same_sound_change_twice(self):
        for seed in range(10):
            parent = L.Language(seed, "a", 0)
            daughter = L.Language(seed, "b", 700, parent)
            for lang in (parent, daughter):
                own = [c for _, c in lang.changes]
                self.assertEqual(len(own), len(set(own)))
            self.assertNotEqual(daughter.changes[0][1], parent.chain(700)[-1])

    def test_spellings_read_back(self):
        spelling = {"x": "sh"}
        self.assertTrue(L.reads_back(tuple("xa"), spelling, set("xash")))
        # With sh spelling one sound, s then h reads as it.
        self.assertFalse(L.reads_back(tuple("sha"), spelling, set("xash")))
        self.assertTrue(L.reads_back(tuple("sha"), spelling, set("sha")))

    def test_monotonous_endings_lower_the_score(self):
        lang = L.Language(3, "a", 0)
        words = {m: lang.word(m, 0) for m in L.MEANINGS}
        alike = {m: w[:-1] + ("l", "e") if len(w) > 2 else w for m, w in words.items()}
        self.assertGreater(L.quality(words, lang.sounds)["endings"], 0.9)
        self.assertLess(L.quality(alike, lang.sounds)["endings"], 0.6)

    def test_figure_names_have_at_most_four_syllables(self):
        lang = L.Language(12, "a", 0)
        fake = SimpleNamespace(
            w=SimpleNamespace(seed=12),
            tongues=SimpleNamespace(of=lambda p: lang),
            bad=Filter({}),
            rejected={},
        )
        for k in range(200):
            name, _, _ = N.Names.draw(
                fake,
                0,
                lambda lang, rng, long: N.person_name(lang, rng, L.TOLD_IN, long),
                f"f{k}",
                0,
                N.PERSON_LENGTH,
                syllables=N.PERSON_SYLLABLES,
            )
            self.assertLessEqual(len(re.findall("[aeiou]+", name.lower())), 4, name)


if __name__ == "__main__":
    unittest.main()
