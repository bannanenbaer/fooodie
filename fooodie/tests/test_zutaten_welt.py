"""Einkaufsliste auf Spanisch, Französisch, Niederländisch und Italienisch: erkennen, zusammenrechnen, richtig schreiben."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

import i18n  # noqa: E402
import speicher as db  # noqa: E402
import zutaten  # noqa: E402
import zutaten_ki  # noqa: E402
import zutaten_welt  # noqa: E402


def liste(code, *zeilen):
    i18n.setzen(code)
    erg = zutaten.sortieren(zutaten.zusammenfassen([x for z in zeilen for x in zutaten.zerlege(z)]))
    return [e["text"] for e in erg], [zutaten.abteilung_anzeige(e["abteilung"]) for e in erg]


class Sprachen(unittest.TestCase):
    def tearDown(self):
        i18n.setzen(None)

    def test_spanisch(self):
        t, a = liste("es", "2 cebollas", "1 cebolla", "200 g de harina", "300 g harina", "2 dientes de ajo", "1 diente de ajo",
                     "1 lata de tomate triturado", "sal al gusto", "250 ml de nata")
        self.assertIn("3 cebollas", t)
        self.assertIn("Harina: 500 g", t)
        self.assertIn("Ajo: 3 dientes", t)
        self.assertIn("1 lata de tomate triturado (de 400 g)", t)
        self.assertIn("2 tarrinas de nata (de 200 ml)", t)
        self.assertIn("Sal", t)
        self.assertIn("Fruta y verdura", a)

    def test_franzoesisch(self):
        t, a = liste("fr", "2 oignons", "1 oignon", "3 gousses d'ail", "2 c. à soupe d'huile d'olive", "sel et poivre", "3 œufs", "1 oeuf",
                     "1 c. à café de paprika", "2 poivrons")
        self.assertIn("3 oignons", t)
        self.assertIn("Ail: 3 gousses", t)
        self.assertIn("Huile d’olive: 2 c. à s.", t)
        self.assertIn("4 œufs", t)
        self.assertIn("2 poivrons", t)
        self.assertIn("Paprika", t)                    # Gewürz, keine Schote
        self.assertIn("Sel", t)
        self.assertIn("Poivre", t)
        self.assertIn("Fruits et légumes", a)

    def test_niederlaendisch(self):
        t, a = liste("nl", "2 uien", "1 ui", "3 teentjes knoflook", "1 blik tomatenblokjes", "zout en peper", "2 eieren", "1 ei",
                     "2 paprika's", "1 tl paprikapoeder")
        self.assertIn("3 uien", t)
        self.assertIn("Knoflook: 3 teentjes", t)
        self.assertIn("1 blik tomatenblokjes (à 400 g)", t)
        self.assertIn("3 eieren", t)
        self.assertIn("2 paprika's", t)                # auf Niederländisch ist „paprika“ die Schote
        self.assertIn("Paprikapoeder", t)
        self.assertIn("Groente en fruit", a)

    def test_italienisch(self):
        t, a = liste("it", "2 cipolle", "1 cipolla", "3 uova", "1 uovo", "2 spicchi d'aglio", "200 g di farina", "sale e pepe q.b.",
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

    def test_mehrzahl_regeln(self):
        m = zutaten_welt.mehrzahl
        self.assertEqual([m("es", "limón"), m("es", "lata"), m("es", "nuez")], ["limónes", "latas", "nueces"])
        self.assertEqual([m("fr", "poireau"), m("fr", "pomme")], ["poireaux", "pommes"])
        self.assertEqual([m("it", "cipolla"), m("it", "peperone"), m("it", "pesca"), m("it", "caffè")], ["cipolle", "peperoni", "pesche", "caffè"])
        self.assertEqual([m("es", "muslo de pollo"), m("fr", "cuisse de poulet"), m("nl", "rode paprika")],
                         ["muslos de pollo", "cuisses de poulet", "rode paprika's"])

    def test_deutsch_und_englisch_unveraendert(self):
        t, _a = liste("de", "2 Zwiebeln", "1 Zwiebel", "200 g Mehl")
        self.assertIn("3 Zwiebeln", t)
        t, _a = liste("en", "2 onions", "1 onion", "1 tbsp olive oil")
        self.assertIn("3 onions", t)


class FremdeZeilenNeueSprachen(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        zutaten_ki._cache.clear()

    def tearDown(self):
        i18n.setzen(None)

    def test_fremde_sprache_wird_umgeschrieben(self):
        i18n.setzen("es")
        with mock.patch("ki.frage_json", return_value=({"2 onions": "2 cebollas"}, "test")) as k:
            zutaten_ki.vorbereiten(["2 onions", "1 cebolla"])
        self.assertEqual(k.call_count, 1)              # die englische Zeile, nicht die spanische
        self.assertIn("Spanish", k.call_args[0][0])
        self.assertIn("cucharada", k.call_args[0][0])
        self.assertNotIn("- 1 cebolla", k.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
