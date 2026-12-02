"""Security fixes (scan 2026-12-01): admin only with a verified person, limits, network guard, recipe sizes."""
import datetime as dt
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"
os.environ["ADMINS"] = "Alex Example"

import essen  # noqa: E402
import netz  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402
import zutaten  # noqa: E402

B, S = "Alex Example", "Sam Example"


class Admin(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.rid = db.rezept_speichern({"titel": "Gulasch", "zutaten": ["Rind"], "schritte": ["Kochen."]})
        self.d = (plan.heute() + dt.timedelta(days=2)).isoformat()

    def tearDown(self):
        plan.anfrage_ende()

    def test_mitgeschickter_admin_name_reicht_nicht(self):
        v = plan.vorschlagen(self.d, self.rid, S)
        plan.anfrage_setzen(None)                 # e.g. dashboard via rest_command: name only claimed
        with self.assertRaises(plan.Fehler):
            plan.festlegen(v, B)
        with self.assertRaises(plan.Fehler):
            plan.tag_leeren(self.d, B)
        plan.anfrage_setzen(B)                    # sidebar: Alex is certainly Alex
        plan.festlegen(v, B)
        self.assertEqual(plan.tag(self.d)["status"], "fest")

    def test_ohne_anfrage_bleibt_alles_wie_bisher(self):
        v = plan.vorschlagen(self.d, self.rid, S)
        plan.festlegen(v, B)                      # background jobs (no HTTP request)
        self.assertEqual(plan.tag(self.d)["status"], "fest")


class Grenzen(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_tage_begrenzt(self):
        self.assertEqual(plan.tage_begrenzen(2_900_000), plan.MAX_TAGE)
        self.assertEqual(plan.tage_begrenzen(None), 7)
        self.assertEqual(len(plan.uebersicht(tage=10**6)["tage"]), plan.MAX_TAGE)
        with self.assertRaises(plan.Fehler):
            plan.tage_begrenzen("viele")

    def test_hand_plan_nur_wenige_tage_ab_heute(self):
        rid = db.rezept_speichern({"titel": "X", "zutaten": ["a"], "schritte": ["b"]})
        with self.assertRaises(plan.Fehler):
            plan.hand_plan(B, {"1800-01-01": rid})
        viele = {(plan.heute() + dt.timedelta(days=i)).isoformat(): rid for i in range(40)}
        with self.assertRaises(plan.Fehler):
            plan.hand_plan(B, viele)

    def test_rezept_typen_und_groesse(self):
        rid = db.rezept_speichern({"titel": "X", "zutaten": ["a"] * 1000, "schritte": 5, "portionen": "vier"})
        r = db.rezept(rid)
        self.assertEqual(r["schritte"], [])
        self.assertEqual(len(r["zutaten"]), 200)
        self.assertIsNone(r["portionen"])

    def test_schrittzuordnung_schnell(self):
        zut = ["%d g x%s" % (i, "".join(chr(97 + (i * 7 + k) % 26) for k in range(8))) for i in range(200)]
        schritte = [" ".join("q%s" % "".join(chr(97 + (i * 13 + j * 3 + k) % 26) for k in range(9)) for j in range(500))
                    for i in range(150)]
        t = time.time()
        zutaten.schritt_zuordnung(zut, schritte)
        self.assertLess(time.time() - t, 5)
        self.assertEqual(zutaten.schritt_zuordnung(["500 g Zwiebeln", "Salz"], ["Zwiebeln schälen.", "Mit Salz würzen."]), [[0], [1]])

    def test_lange_zeile(self):
        t = time.time()
        zutaten.zerlege("(" * 300000)
        self.assertLess(time.time() - t, 2)

    def test_datei_marker_nicht_von_aussen(self):
        with self.assertRaises(plan.Fehler):
            essen.import_anstossen(None, B, text='@@DATEIEN@@["/data/vorlieben.key"]')


class Netz(unittest.TestCase):
    def test_intern(self):
        for u in ("file:///etc/passwd", "http://127.0.0.1:8098/api/status", "http://192.168.1.10/", "http://supervisor/core/api",
                  "http://local-familie-essen.local:8098", "http://[::1]/", "data:text/html,x", "http://169.254.169.254/"):
            self.assertTrue(netz.intern(u), u)
        self.assertFalse(netz.intern("https://8.8.8.8/rezept"))


if __name__ == "__main__":
    unittest.main()
