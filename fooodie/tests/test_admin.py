"""Admin-Rechte im Plan (1.8.0): festlegen ohne Abstimmung, Tag leeren, Hand-Plan für alle genehmigen."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"
os.environ["ADMINS"] = "Alex Example"

import plan  # noqa: E402
import speicher as db  # noqa: E402

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def rezept(titel):
    return db.rezept_speichern({"titel": titel, "zutaten": ["1 Zwiebel"], "schritte": ["Kochen."]})


def tag_in(n):
    return (plan.heute() + dt.timedelta(days=n)).isoformat()


class Admin(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.a, self.b = rezept("Gulasch"), rezept("Linsensuppe")
        self.d = tag_in(3)

    def test_festlegen_schlaegt_mehrheit(self):
        va = plan.vorschlagen(self.d, self.a, S)
        plan.abstimmen(va, W, "ja")                       # Mehrheit für Gulasch
        vb = plan.vorschlagen(self.d, self.b, B)
        self.assertEqual(plan.tag(self.d)["gewinner"], va)
        t = plan.festlegen(vb, B)
        self.assertEqual((t["gewinner"], t["status"], t["fest_von"]), (vb, "fest", B))
        t = plan.festlegen(vb, B, fest=False)             # lösen: Abstimmung zählt wieder
        self.assertEqual(t["gewinner"], va)

    def test_nur_admin(self):
        v = plan.vorschlagen(self.d, self.a, S)
        with self.assertRaises(plan.Fehler):
            plan.festlegen(v, S)
        with self.assertRaises(plan.Fehler):
            plan.tag_leeren(self.d, S)

    def test_tag_leeren(self):
        v = plan.vorschlagen(self.d, self.a, S)
        plan.abstimmen(v, W, "nein")
        t = plan.tag_leeren(self.d, B)
        self.assertEqual((t["vorschlaege"], t["status"]), ([], "leer"))
        self.assertIsNone(db.eins("SELECT 1 FROM stimmen WHERE vorschlag_id=?", v))

    def test_plan_fuer_alle(self):
        p = plan.hand_plan(S, {self.d: self.a, tag_in(4): self.b})
        self.assertFalse(p["genehmigt"])
        anders = plan.aenderung(self.d, self.b, W)          # Kim will am ersten Tag etwas anderes
        plan.abstimmen(anders, S, "ja")
        p = plan.fuer_alle_genehmigen(p["id"], B)
        self.assertTrue(p["genehmigt"])
        self.assertEqual(p["fehlen"], [])
        self.assertEqual(plan.gewinner_rezept(self.d), self.a)   # Plan gilt, Änderung verliert
        self.assertEqual(plan.tag(self.d)["status"], "fest")



class WischAbstimmung(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.a, self.b = rezept("Gulasch"), rezept("Linsensuppe")

    def test_leerer_zeitraum(self):
        with self.assertRaises(plan.Fehler):
            plan.abstimmung_anlegen(S, tag_in(1), 3)

    def test_karten_pro_person(self):
        plan.vorschlagen(tag_in(1), self.a, S)               # Sam ist schon dafür
        vb = plan.vorschlagen(tag_in(2), self.b, S)
        a = plan.abstimmung_anlegen(S, tag_in(0), 7)
        self.assertEqual(a["gerichte"], 2)
        self.assertEqual(plan.offene_karten(S)["karten"], [])          # Sam hat schon für beide gestimmt
        k = plan.offene_karten(W)["karten"]
        self.assertEqual([x["titel"] for x in k], ["Gulasch", "Linsensuppe"])
        plan.abstimmen(vb, W, "nein")
        self.assertEqual([x["titel"] for x in plan.offene_karten(W)["karten"]], ["Gulasch"])
        self.assertEqual(plan.offene_karten("Kiosk")["karten"], [])

    def test_festgelegtes_braucht_keine_stimme(self):
        v = plan.vorschlagen(tag_in(1), self.a, S)
        plan.abstimmung_anlegen(S, tag_in(0), 7)
        plan.festlegen(v, B)
        self.assertEqual(plan.offene_karten(W)["karten"], [])

    def test_testrunde_nur_fuer_einen(self):
        plan.vorschlagen(tag_in(1), self.a, S)
        plan.abstimmung_anlegen(B, tag_in(0), 7, nur=B)
        self.assertEqual(len(plan.offene_karten(B)["karten"]), 1)
        self.assertEqual(plan.offene_karten(W)["karten"], [])


if __name__ == "__main__":
    unittest.main()
