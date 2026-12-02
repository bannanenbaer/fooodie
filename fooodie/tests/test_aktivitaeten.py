"""Aktivitäten (Reste, Essen gehen …): Übernahme alter Rezepte, Bearbeiten, Verteilung im KI-Plan, nicht auf der Einkaufsliste."""
import datetime as dt
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import aktivitaeten  # noqa: E402
import einkauf  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402

B = "Alex Example"


def rezept(titel, zut=("1 Zwiebel",)):
    return db.rezept_speichern({"titel": titel, "zutaten": list(zut), "schritte": ["Kochen."]})


def montag(wochen=1):
    h = plan.heute()
    return h - dt.timedelta(days=h.weekday()) + dt.timedelta(days=7 * wochen)


class Aktivitaeten(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);")

    def test_standard_und_uebernahme(self):
        alt = rezept("Reste", [])
        doppelt = rezept("reste essen", [])
        d = (plan.heute() + dt.timedelta(days=2)).isoformat()
        plan.vorschlagen(d, doppelt, B)
        a = aktivitaeten.liste()
        self.assertEqual([x["name"] for x in a], ["Reste", "Essen gehen"])
        reste = a[0]
        self.assertIn(reste["rezept_id"], (alt, doppelt))
        # Plan zeigt weiter Reste, Rezepte sind aus der Liste verschwunden (nichts gelöscht)
        self.assertEqual(plan.gewinner_rezept(d), reste["rezept_id"])
        self.assertTrue(plan.tag(d)["vorschlaege"][0]["aktivitaet"])
        self.assertEqual(db.eins("SELECT COUNT(*) n FROM rezepte WHERE status='aktivitaet'")["n"], 3)
        self.assertEqual(db.eins("SELECT COUNT(*) n FROM rezepte WHERE status='ok'")["n"], 0)
        # nur einmal einrichten
        aktivitaeten.speichern([])
        self.assertEqual(aktivitaeten.liste(), [])

    def test_bearbeiten(self):
        a = aktivitaeten.liste()
        neu = [dict(a[0], name="Reste-Tag", haeufigkeit=2.2, wochentage=["Mo", "Xy"]),
               {"name": "Pizza bestellen", "emoji": "🍕", "haeufigkeit": 0.5, "wochentage": ["Sa"]}]
        erg = aktivitaeten.speichern(neu)["aktivitaeten"]
        self.assertEqual([(x["name"], x["haeufigkeit"], x["wochentage"]) for x in erg],
                         [("Reste-Tag", 2.0, ["Mo"]), ("Pizza bestellen", 0.5, ["Sa"])])
        self.assertEqual(db.rezept(erg[0]["rezept_id"])["titel"], "Reste-Tag")
        with self.assertRaises(ValueError):
            aktivitaeten.speichern([{"name": ""}])
        with self.assertRaises(ValueError):
            aktivitaeten.speichern([{"name": "A"}, {"name": "a"}])

    def test_ki_plan_verteilt(self):
        for i in range(30):
            rezept("Gericht %d" % i, ["%d g Nudeln" % (100 + i)])
        aktivitaeten.speichern([{"name": "Reste", "haeufigkeit": 2, "wochentage": ["Mo", "Di", "Mi", "Do", "Fr"]},
                                {"name": "Essen gehen", "haeufigkeit": 0, "wochentage": ["Sa"]}])
        ids = {a["name"]: a["rezept_id"] for a in aktivitaeten.liste()}
        start = montag()
        plan.ki_plan(B, start.isoformat(), 7, zufall=random.Random(3), suchen=False)
        woche = [plan.gewinner_rezept((start + dt.timedelta(days=i)).isoformat()) for i in range(7)]
        reste = [i for i, r in enumerate(woche) if r == ids["Reste"]]
        self.assertEqual(len(reste), 2, woche)
        self.assertTrue(all(i < 5 for i in reste))
        self.assertGreater(reste[1] - reste[0], 1)               # nicht direkt hintereinander
        self.assertNotIn(ids["Essen gehen"], woche)               # „nie“ – nur von Hand
        self.assertEqual(len([r for r in woche if r]), 7)

    def test_selten(self):
        for i in range(40):
            rezept("Gericht %d" % i, ["%d g Reis" % (100 + i)])
        aktivitaeten.speichern([{"name": "Essen gehen", "haeufigkeit": 0.5, "wochentage": ["Sa"]}])
        rid = aktivitaeten.liste()[0]["rezept_id"]
        start = montag()
        plan.ki_plan(B, start.isoformat(), 14, zufall=random.Random(1), suchen=False)
        tage = [(start + dt.timedelta(days=i)).isoformat() for i in range(14)]
        self.assertEqual(sum(1 for d in tage if plan.gewinner_rezept(d) == rid), 1)

    def test_etwas_anderes_ohne_aktivitaet(self):
        rezept("Gulasch", ["500 g Rind"])
        rezept("Linsen", ["200 g Linsen"])
        aktivitaeten.speichern([{"name": "Reste", "haeufigkeit": 3, "wochentage": aktivitaeten.TAGE}])
        d = (plan.heute() + dt.timedelta(days=3)).isoformat()
        plan.vorschlagen(d, db.eins("SELECT id FROM rezepte WHERE titel='Gulasch'")["id"], B)
        info = plan.ki_tag(B, d, suchen=False)
        self.assertEqual(db.rezept(info["tage"][0]["rezept_id"])["titel"], "Linsen")

    def test_nicht_auf_einkaufsliste(self):
        rid = aktivitaeten.liste()[0]["rezept_id"]
        g = rezept("Gulasch", ["500 g Rindergulasch"])
        d1, d2 = [(plan.heute() + dt.timedelta(days=i)).isoformat() for i in (1, 2)]
        plan.vorschlagen(d1, rid, B)
        plan.vorschlagen(d2, g, B)
        tage = einkauf.berechnen([], tage=3, nur_tage=True)["tage"]
        self.assertEqual([t["titel"] for t in tage], ["Gulasch"])


if __name__ == "__main__":
    unittest.main()
