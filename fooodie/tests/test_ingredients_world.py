# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shopping list in Spanish, French, Dutch and Italian: recognise, add up, write correctly."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

import i18n  # noqa: E402
import db as db  # noqa: E402
import ingredients  # noqa: E402
import ingredients_ai  # noqa: E402
import ingredients_world  # noqa: E402


def items(code, *lines):
    i18n.apply(code)
    res = ingredients.sort(ingredients.summarize([x for z in lines for x in ingredients.split(z)]))
    return [e["text"] for e in res], [ingredients.section_display(e["section"]) for e in res]


class Languages(unittest.TestCase):
    def tearDown(self):
        i18n.apply(None)

    def test_spanish(self):
        t, a = items("es", "2 cebollas", "1 cebolla", "200 g de harina", "300 g harina", "2 dientes de ajo", "1 diente de ajo",
                     "1 lata de tomate triturado", "sal al gusto", "250 ml de nata")
        self.assertIn("3 cebollas", t)
        self.assertIn("Harina: 500 g", t)
        self.assertIn("Ajo: 3 dientes", t)
        self.assertIn("1 lata de tomate triturado (de 400 g)", t)
        self.assertIn("2 tarrinas de nata (de 200 ml)", t)
        self.assertIn("Sal", t)
        self.assertIn("Fruta y verdura", a)

    def test_french(self):
        t, a = items("fr", "2 oignons", "1 oignon", "3 gousses d'ail", "2 c. à soupe d'huile d'olive", "sel et poivre", "3 œufs", "1 oeuf",
                     "1 c. à café de paprika", "2 poivrons")
        self.assertIn("3 oignons", t)
        self.assertIn("Ail: 3 gousses", t)
        self.assertIn("Huile d’olive: 2 c. à s.", t)
        self.assertIn("4 œufs", t)
        self.assertIn("2 poivrons", t)
        self.assertIn("Paprika", t)                    # spice, not a pod
        self.assertIn("Sel", t)
        self.assertIn("Poivre", t)
        self.assertIn("Fruits et légumes", a)

    def test_dutch(self):
        t, a = items("nl", "2 uien", "1 ui", "3 teentjes knoflook", "1 blik tomatenblokjes", "zout en peper", "2 eieren", "1 ei",
                     "2 paprika's", "1 tl paprikapoeder")
        self.assertIn("3 uien", t)
        self.assertIn("Knoflook: 3 teentjes", t)
        self.assertIn("1 blik tomatenblokjes (à 400 g)", t)
        self.assertIn("3 eieren", t)
        self.assertIn("2 paprika's", t)                # in Dutch “paprika” is the pod
        self.assertIn("Paprikapoeder", t)
        self.assertIn("Groente en fruit", a)

    def test_italian(self):
        t, a = items("it", "2 cipolle", "1 cipolla", "3 uova", "1 uovo", "2 spicchi d'aglio", "200 g di farina", "sale e pepe q.b.",
                     "1 lattina di polpa di pomodoro", "1 cucchiaino di paprika", "2 zucchine", "1 zucchina")
        self.assertIn("3 cipolle", t)
        self.assertIn("4 uova", t)
        self.assertIn("3 zucchine", t)
        self.assertIn("Aglio: 2 spicchi", t)
        self.assertIn("Farina: 200 g", t)
        self.assertIn("1 lattina di polpa di pomodoro (da 400 g)", t)
        self.assertIn("Sale", t)
        self.assertIn("Pepe", t)
        self.assertIn("Paprika", t)
        self.assertIn("Frutta e verdura", a)

    def test_plural_rules(self):
        m = ingredients_world.plural
        self.assertEqual([m("es", "limón"), m("es", "lata"), m("es", "nuez")], ["limónes", "latas", "nueces"])
        self.assertEqual([m("fr", "poireau"), m("fr", "pomme")], ["poireaux", "pommes"])
        self.assertEqual([m("it", "cipolla"), m("it", "peperone"), m("it", "pesca"), m("it", "caffè")], ["cipolle", "peperoni", "pesche", "caffè"])
        self.assertEqual([m("es", "muslo de pollo"), m("fr", "cuisse de poulet"), m("nl", "rode paprika")],
                         ["muslos de pollo", "cuisses de poulet", "rode paprika's"])

    def test_german_and_english_unchanged(self):
        t, _a = items("de", "2 Zwiebeln", "1 Zwiebel", "200 g Mehl")
        self.assertIn("3 Zwiebeln", t)
        t, _a = items("en", "2 onions", "1 onion", "1 tbsp olive oil")
        self.assertIn("3 onions", t)


class ForeignLinesNewLanguages(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        ingredients_ai._cache.clear()

    def tearDown(self):
        i18n.apply(None)

    def test_foreign_language_becomes_rewritten(self):
        i18n.apply("es")
        with mock.patch("ai.question_json", return_value=({"2 onions": "2 cebollas"}, "test")) as k:
            ingredients_ai.prepare(["2 onions", "1 cebolla"])
        self.assertEqual(k.call_count, 1)              # the English line, not the Spanish one
        self.assertIn("Spanish", k.call_args[0][0])
        self.assertIn("cucharada", k.call_args[0][0])
        self.assertNotIn("- 1 cebolla", k.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
