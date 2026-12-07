import unittest
from types import SimpleNamespace

from worldwright.lore.book_words import inventory
from worldwright.lore.first_hearth import PASSAGES
from worldwright.lore.language import Language
from worldwright.lore.prose import ProseTranslator


class BookTranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = Language(41, 0, 0)
        cls.lang.grammar.order = "SVO"
        cls.lang.grammar.modifier_first = True
        cls.lang.grammar.positions.update(
            to="suffix", past="suffix", plural="suffix", possessive="suffix"
        )
        cls.t = ProseTranslator(cls.lang, 1500, ["Rain", "The Red Hill"])

    def test_unseen_dialogue_has_recipient_and_speaker(self):
        result = self.t.render("“Give me bread,” Rain said.", gloss=True)
        self.assertEqual(result, "“command give bread i-TO,” Rain speak-PST.")
        self.assertEqual(
            self.t.render("Rain gave the child bread.", gloss=True),
            self.t.render("Rain gave bread to the child.", gloss=True),
        )

    def test_scope_negation_and_bound_names(self):
        self.assertEqual(
            self.t.render("As long as they kept that oath, Rain would not sleep.", gloss=True),
            "as_long_as they keep-PST that oath, Rain would not sleep.",
        )
        self.assertIn("The Red Hill", self.t.render("Rain saw The Red Hill."))
        with self.assertRaisesRegex(ValueError, "telescope"):
            self.t.parse("Rain saw a telescope.")

    def test_wordwise_book_pages_keep_names_and_repeat_unfamiliar_words(self):
        text = "“Telescope, Rain!”\n\nThe Red Hill: telescope."
        word = self.t.render("telescope")
        self.assertNotEqual(word, "telescope")
        expected = f"“{word.capitalize()}, Rain!”\n\nThe Red Hill: {word}."
        self.assertEqual(self.t.render(text), expected)
        other = ProseTranslator(self.lang, 1500, ["Rain", "The Red Hill"])
        self.assertEqual(other.render(text), expected)
        self.assertIn("[wordwise]", self.t.render(text, gloss=True))
        self.assertNotIn("[", self.t.render("The child saw a lord."))

    def test_english_book_has_no_parallel_script(self):
        self.assertTrue(all(isinstance(text, str) for text in PASSAGES.values()))
        names = {"water": "Moulming", "people": "Fezoun", "earth": "Peinkum", "sky": "Feltei"}
        lang = Language(41, 0, 0)
        lang.learn(900, "lord", lang.word("r8"), {})
        translator = ProseTranslator(lang, 1500, names.values())
        for passage in PASSAGES.values():
            english = passage.format(**names)
            native = translator.render(english)
            for name in names.values():
                self.assertEqual(native.count(name), english.count(name))
            for quote in "“”":
                self.assertEqual(native.count(quote), english.count(quote))
        self.assertIn("half", translator.render(PASSAGES["lord"], gloss=True))

    def test_inventory_is_scoped_and_keeps_incomplete_manuscripts(self):
        def book(key, year, text, people=0):
            return {
                "id": key,
                "language": people,
                "year": year,
                "names": ["Rain"],
                "passages": {"p": text},
            }

        books = [
            book("first", 1500, "Rain took twigs."),
            book("second", 1500, "The lord took a twig. Rain saw an astrolabe."),
            book("older", 0, "The child took bread."),
            book("other", 1500, "The sun was red.", people=1),
        ]
        tongues = SimpleNamespace(of=lambda _: self.lang)
        older, current, other = inventory(books, tongues)
        self.assertEqual(current["words"]["twig"]["books"], ["first", "second"])
        self.assertEqual(current["words"]["twig"]["status"], "literary")
        self.assertEqual(current["words"]["lord"]["status"], "missing")
        self.assertEqual(current["words"]["take"]["status"], "saved")
        self.assertEqual(current["names"]["Rain"], ["first", "second"])
        self.assertEqual(current["unrecognized_english"], {"astrolabe": ["second"]})
        self.assertEqual(current["english_forms"]["saw"], ["second"])
        self.assertEqual(current["unparsed"][0]["passage"], "p")
        self.assertEqual(older["books"], ["older"])
        self.assertEqual(other["books"], ["other"])
        self.assertEqual(inventory(reversed(books), tongues), [older, current, other])
