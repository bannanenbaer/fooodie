"""Filter verwalten (Admin) und Zuordnung durch die KI."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import filterliste  # noqa: E402
import speicher as db  # noqa: E402


def rezept(titel, zut, minuten=30):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."], "minuten": minuten})


class Filter(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.a = rezept("Pizza Margherita", ["Mehl", "Tomaten", "Mozzarella"])
        self.b = rezept("Chili con Carne", ["500 g Hackfleisch", "Bohnen", "Chili"], 50)
        self.c = rezept("Lachs mit Kartoffelbrei", ["2 Lachsfilets", "1 kg Kartoffeln"], 25)

    def test_standard_filter_einmal_angelegt(self):
        n = len(filterliste.alle())
        self.assertEqual(n, len(filterliste.STANDARD))
        filterliste.loeschen(filterliste.alle()[0]["id"])
        self.assertEqual(len(filterliste.alle()), n - 1)          # gelöschte Standardfilter kommen nicht zurück

    def test_regeln(self):
        import essen
        rz = {r["id"]: r for r in essen.rezepte()}
        fid = {f["regel"]: f["id"] for f in filterliste.alle()}
        self.assertIn(fid["veggie"], rz[self.a]["f"])
        self.assertIn(fid["fleisch"], rz[self.b]["f"])
        self.assertNotIn(fid["schnell"], rz[self.b]["f"])
        self.assertIn(fid["fisch"], rz[self.c]["f"])
        self.assertIn(fid["kartoffel"], rz[self.c]["f"])
        self.assertIn(fid["lange"], rz[self.a]["f"])

    def test_eigener_filter_ki_ordnet_zu(self):
        fid = filterliste.speichern({"name": "🎂 Kindergeburtstag", "beschreibung": "Mögen Kinder, nicht scharf"})
        f = next(x for x in filterliste.alle() if x["id"] == fid)
        self.assertIsNone(f["regel"])
        self.assertEqual(filterliste.offen(f), [self.a, self.b, self.c])
        with mock.patch("ki.frage_json", return_value=({"passt": [self.a, self.c, 999]}, "ollama")) as k:
            self.assertEqual(filterliste.einmal(), 3)
            self.assertIn("Kindergeburtstag", k.call_args[0][0])
        import essen
        rz = {r["id"]: r for r in essen.rezepte()}
        self.assertIn(fid, rz[self.a]["f"])
        self.assertNotIn(fid, rz[self.b]["f"])
        st = next(x for x in filterliste.liste()["filter"] if x["id"] == fid)
        self.assertEqual((st["zugeordnet"], st["passen"], st["gesamt"]), (3, 2, 3))
        # Hand-Korrektur bleibt, auch wenn die KI neu zuordnet
        filterliste.zuordnung_setzen(self.b, fid, True)
        filterliste.speichern({"id": fid, "name": "🎂 Kindergeburtstag", "beschreibung": "Kinder mögen es, mild"})
        self.assertEqual(filterliste.offen(next(x for x in filterliste.alle() if x["id"] == fid)), [self.a, self.c])
        with mock.patch("ki.frage_json", return_value=({"passt": [{"id": self.a}]}, "ollama")):
            filterliste.einmal()
        self.assertEqual({k: v["passt"] for k, v in filterliste.tags_von(self.b).items()}, {fid: 1})
        self.assertEqual(filterliste.tags_von(self.c)[fid]["passt"], 0)

    def test_antwort_nach_aenderung_wird_verworfen(self):
        fid = filterliste.speichern({"name": "Herbst", "beschreibung": "herbstlich"})
        f = next(x for x in filterliste.alle() if x["id"] == fid)

        def frage(_):
            filterliste.speichern({"id": fid, "name": "Herbst", "beschreibung": "Kürbis, Pilze"})
            return {"passt": [self.a]}, "ollama"
        with mock.patch("ki.frage_json", side_effect=frage):
            self.assertEqual(filterliste.ki_zuordnen(f, [self.a]), 0)
        self.assertEqual(filterliste.tags_von(self.a), {})

    def test_pruefungen(self):
        with self.assertRaises(filterliste.Fehler):
            filterliste.speichern({"name": ""})
        with self.assertRaises(filterliste.Fehler):
            filterliste.speichern({"name": "Ohne Text"})          # KI braucht eine Beschreibung
        with self.assertRaises(filterliste.Fehler):
            filterliste.speichern({"name": "🍝 pasta", "beschreibung": "x"})   # already exists
        regel = next(x for x in filterliste.alle() if x["regel"] == "nudeln")
        with self.assertRaises(filterliste.Fehler):
            filterliste.zuordnung_setzen(self.a, regel["id"], True)
        filterliste.speichern({"id": regel["id"], "name": "🍝 Pasta", "beschreibung": "Nudelgerichte", "ki": True})
        self.assertIsNone(next(x for x in filterliste.alle() if x["id"] == regel["id"])["regel"])
        filterliste.speichern({"id": regel["id"], "name": "🍝 Pasta", "beschreibung": "Nudelgerichte", "ki": False})
        self.assertEqual(next(x for x in filterliste.alle() if x["id"] == regel["id"])["regel"], "nudeln")     # zurück zur Regel

    def test_ki_weg_bricht_ab(self):
        filterliste.speichern({"name": "Herbst", "beschreibung": "herbstlich"})
        with mock.patch("ki.frage_json", side_effect=RuntimeError("weg")), mock.patch("time.sleep"):
            self.assertEqual(filterliste.einmal(stapel=1), 0)

    def test_verschieben(self):
        ids = [f["id"] for f in filterliste.alle()]
        filterliste.verschieben(ids[1], -1)
        self.assertEqual([f["id"] for f in filterliste.alle()][:2], [ids[1], ids[0]])
        filterliste.verschieben(ids[1], -1)                         # schon oben: bleibt
        self.assertEqual(filterliste.alle()[0]["id"], ids[1])


if __name__ == "__main__":
    unittest.main()
