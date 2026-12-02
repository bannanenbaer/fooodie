"""Befunde aus der Komplettprüfung (1.17.8) – damit sie nicht wiederkommen."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
import zutaten as z  # noqa: E402
import plan  # noqa: E402


class Mengen(unittest.TestCase):
    def test_mengen(self):
        for t, menge, einheit in [("ca. 200 g Mehl", 200, "g"), ("1.000 g Mehl", 1000, "g"), ("2 x 200 g Tofu", 400, "g"),
                                  ("1 1/2 TL Salz", 1.5, "TL"), ("Ca. 1 Liter Wasser", 1000, "ml")]:
            d = z.zerlege(t)[0]
            self.assertEqual((d["menge"], d["einheit"]), (menge, einheit), t)


class Gerichtsarten(unittest.TestCase):
    def test_wortgrenzen(self):
        # früher stand hier ein unsichtbares Rückschritt-Zeichen statt \\b – „Dal“ und „Wok“ wurden nie erkannt
        muster = dict(plan.GERICHTSARTEN)
        import re
        self.assertTrue(re.search(muster["Curry"], "linsen-dal", re.I))
        self.assertTrue(re.search(muster["Pfanne/Wok"], "hähnchen im wok", re.I))
        with open(plan.__file__, "rb") as f:
            self.assertNotIn(b"\x08", f.read())


class NurPost(unittest.TestCase):
    def test_get_loescht_nicht(self):
        import speicher as db
        import essen
        db.neu_verbinden(":memory:")
        rid = db.tu("INSERT INTO rezepte (titel, status) VALUES (?,?)", "Bleibt", "ok")
        cls = [c for c in vars(essen).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        for akt in ("loeschen", "verwerfen", "uebernehmen", "neu_importieren"):
            with self.assertRaises(plan.Fehler):
                h._api("GET", "/rezept/%d/%s" % (rid, akt), {"wer": "Alex Example"}, {})
        self.assertIsNotNone(db.eins("SELECT id FROM rezepte WHERE id=?", rid))


if __name__ == "__main__":
    unittest.main()
