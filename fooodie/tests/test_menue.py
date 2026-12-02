"""Menu: starter, side, dessert for the day's dish – in the plan and on the shopping list."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import einkauf  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402

B = "Alex Example"


def rezept(titel, zut):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."]})


class Menue(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);")
        self.d = (plan.heute() + dt.timedelta(days=1)).isoformat()
        self.haupt = rezept("Gulasch", ["500 g Rindergulasch"])
        self.dessert = rezept("Tiramisu", ["250 g Mascarpone"])
        plan.vorschlagen(self.d, self.haupt, B)

    def test_gaenge_im_tag(self):
        plan.gang_hinzufuegen(self.d, "nachtisch", B, rezept_id=self.dessert)
        plan.gang_hinzufuegen(self.d, "beilage", B, text="Reis")
        plan.gang_hinzufuegen(self.d, "vorspeise", B, text="Salat")
        g = plan.tag(self.d)["gaenge"]
        self.assertEqual([(x["art"], x["titel"]) for x in g], [("vorspeise", "Salat"), ("beilage", "Reis"), ("nachtisch", "Tiramisu")])
        plan.gang_hinzufuegen(self.d, "nachtisch", B, text="Obst")        # Nachtisch: nur einer, wird ersetzt
        self.assertEqual([x["titel"] for x in plan.gaenge(self.d) if x["art"] == "nachtisch"], ["Obst"])
        plan.gang_entfernen(plan.gaenge(self.d)[0]["id"], B)
        self.assertEqual(len(plan.gaenge(self.d)), 2)

    def test_pruefungen(self):
        with self.assertRaises(plan.Fehler):
            plan.gang_hinzufuegen(self.d, "hauptgang", B, text="x")
        with self.assertRaises(plan.Fehler):
            plan.gang_hinzufuegen(self.d, "beilage", B)
        with self.assertRaises(plan.Fehler):
            plan.gang_hinzufuegen(self.d, "beilage", "Kiosk", text="Reis")

    def test_einkaufsliste_mit_menue(self):
        plan.gang_hinzufuegen(self.d, "nachtisch", B, rezept_id=self.dessert)
        plan.gang_hinzufuegen(self.d, "beilage", B, text="200 g Reis")
        l = einkauf.berechnen([], tage=3)["liste"]
        self.assertTrue(any("Mascarpone" in x for x in l), l)
        self.assertTrue(any("Reis" in x for x in l), l)
        # später dazugekommen: kommt beim nächsten Mal noch drauf, Bekanntes nicht doppelt
        plan.gang_hinzufuegen(self.d, "vorspeise", B, text="1 Gurke")
        l2 = einkauf.berechnen([], tage=3)["liste"]
        self.assertTrue(any("Gurke" in x for x in l2), l2)
        self.assertFalse(any("Mascarpone" in x for x in l2), l2)


if __name__ == "__main__":
    unittest.main()
