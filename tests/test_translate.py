import unittest

from worldwright.lore.language import Language
from worldwright.lore.translate import Translator


def translator(order="SVO", modifier_first=True, **positions):
    lang = Language(3, "a", 0)
    g = lang.grammar
    g.order, g.modifier_first, g.postpositions = order, modifier_first, order == "SOV"
    g.positions = dict(g.positions) | positions
    return Translator(lang)


def gloss(t, text):
    return t.translate(text)[0]["gloss"]


class TranslateTests(unittest.TestCase):
    def test_word_order_follows_the_grammar(self):
        for order, want in (
            ("SVO", "wolf see deer"),
            ("SOV", "wolf deer see"),
            ("VSO", "see wolf deer"),
        ):
            self.assertEqual(gloss(translator(order), "The wolf sees the deer."), want)

    def test_tense_marks_the_verb(self):
        t = translator(past="suffix", future="prefix", plural="suffix")
        self.assertEqual(gloss(t, "The wolves ate the fish."), "wolf-PL eat-PST fish")
        self.assertEqual(gloss(t, "The wolf will eat."), "wolf FUT-eat")
        self.assertEqual(gloss(t, "The wolf did not eat."), "wolf NEG eat-PST")
        self.assertEqual(gloss(translator(future="particle"), "I will go."), "i FUT go")
        self.assertEqual(gloss(translator("SOV", future="particle"), "I will go."), "i go FUT")

    def test_cases_for_to_and_at(self):
        t = translator(to="suffix", at="prefix", past="suffix")
        self.assertEqual(
            gloss(t, "I gave bread to the guest at night."), "i give-PST bread guest-TO AT-night"
        )
        self.assertEqual(
            gloss(translator(to="adposition", past="suffix"), "I came to the house."),
            "i come-PST TO house",
        )
        sov = translator("SOV", to="adposition", past="suffix")
        self.assertEqual(gloss(sov, "I came to the house."), "i house TO come-PST")

    def test_pronouns_and_possession(self):
        t = translator(possessive="suffix", past="suffix", plural="suffix")
        self.assertEqual(gloss(t, "She saw them."), "he see-PST they")
        self.assertEqual(gloss(t, "My mother sings."), "i-POSS mother sing")
        self.assertEqual(gloss(t, "The lord's men fight."), "lord-POSS man-PL fight")
        head_first = translator(modifier_first=False, possessive="particle")
        self.assertEqual(
            gloss(head_first, "The mother of the child sings."), "mother child POSS sing"
        )

    def test_names_pass_and_gaps_are_reported(self):
        t = translator(people="prefix")
        out = t.translate("The people of Xeiwir burned the stone house.")[0]
        self.assertEqual(out["unknown"], ["burn"])
        self.assertTrue(out["text"].split()[0].endswith("-Xeiwir"))
        self.assertIn("PEOPLE-Xeiwir", out["gloss"])
        self.assertIn("stone house", out["gloss"])

    def test_a_bound_proper_name_keeps_its_form_even_when_it_is_a_word(self):
        t = translator(to="suffix", past="suffix")
        line = t.translate("Rain came to Rain.", names={"Rain"})[0]
        self.assertEqual(line["gloss"], "Rain come-PST Rain-TO")
        self.assertEqual(line["text"].count("Rain"), 2)

    def test_and_joins_clauses_with_one_subject(self):
        out = translator().translate("The raiders came and took the cattle.")[0]
        self.assertEqual(len(out["clauses"]), 2)
        self.assertTrue(out["clauses"][1]["shared_subject"])
        # The second clause leaves the shared subject out.
        self.assertEqual(out["gloss"].count("raid"), 1)
        self.assertIn(" and ", out["gloss"])

    def test_the_copula_is_left_out(self):
        t = translator(past="suffix")
        self.assertEqual(gloss(t, "The hill is high."), "hill high")
        self.assertEqual(gloss(t, "The hill was high."), "hill high-PST")
        self.assertEqual(gloss(translator("VSO"), "The hill is high."), "high hill")


if __name__ == "__main__":
    unittest.main()
