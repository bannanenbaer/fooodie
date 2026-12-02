"""Erinnerungen und einstellbare Regeln (1.13.0)."""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import einstellungen  # noqa: E402
import erinnerung  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402

B, S, W = "Alex Example", "Sam Example", "Kim Example"
SAMSTAG = dt.date(2026, 11, 21)


def rezept(titel, zut):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."]})


class Erinnerung(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);")
        einstellungen._werte.clear()

    def tearDown(self):
        einstellungen._werte.clear()

    def test_samstag_prueft_auch_montag(self):
        self.assertEqual(erinnerung.zu_pruefende_tage(SAMSTAG), [dt.date(2026, 11, 22), dt.date(2026, 11, 23)])
        self.assertEqual(erinnerung.zu_pruefende_tage(dt.date(2026, 11, 18)), [dt.date(2026, 11, 19)])

    def test_einkauf_fehlt(self):
        mo = "2026-11-23"
        rid = rezept("Albondigas", ["500 g Hackfleisch", "1 Paprika"])
        with mock.patch.object(plan, "heute", return_value=SAMSTAG):
            plan.vorschlagen(mo, rid, B)
            f = erinnerung.fehlender_einkauf(SAMSTAG, [])
            self.assertEqual((f[0]["titel"], f[0]["art"]), ("Albondigas", "nicht_auf_liste"))
            db.tu("INSERT INTO uebernommen VALUES (?,?,?)", mo, rid, 0)
            f = erinnerung.fehlender_einkauf(SAMSTAG, ["500 g Hackfleisch", "Milch"])
            self.assertEqual((f[0]["art"], f[0]["zutaten"]), ("offen", ["500 g Hackfleisch"]))
            self.assertEqual(erinnerung.fehlender_einkauf(SAMSTAG, ["Milch"]), [])

    def test_auftauen(self):
        morgen = dt.date.today() + dt.timedelta(days=1)
        plan.vorschlagen(morgen.isoformat(), rezept("Gulasch", ["800 g Rindfleisch", "2 Zwiebeln"]), B)
        a = erinnerung.auftauen(morgen)
        self.assertEqual(a["titel"], "Gulasch")
        self.assertTrue(any("Rind" in z for z in a["zutaten"]))
        db.neu_verbinden(":memory:")
        plan.vorschlagen(morgen.isoformat(), rezept("Linsensuppe", ["250 g Linsen"]), B)
        self.assertIsNone(erinnerung.auftauen(morgen))

    def test_nur_einmal_am_tag(self):
        gesendet = []
        jetzt = dt.datetime.combine(dt.date.today(), dt.time(19, 5))
        morgen = (jetzt.date() + dt.timedelta(days=1)).isoformat()
        plan.vorschlagen(morgen, rezept("Gulasch", ["800 g Rindfleisch"]), B)
        einstellungen._werte.update(abstimmen_erinnern=False, einkauf_pruefen=False)
        erinnerung.pruefen(jetzt, lambda n, t, x, z: gesendet.append(t), lambda: [])
        erinnerung.pruefen(jetzt, lambda n, t, x, z: gesendet.append(t), lambda: [])
        self.assertEqual(gesendet, ["🧊 Ans Auftauen denken"])

    def test_regel_alle_muessen_zustimmen(self):
        d = (plan.heute() + dt.timedelta(days=5)).isoformat()
        v = plan.vorschlagen(d, rezept("Suppe", ["1 Zwiebel"]), B)
        plan.abstimmen(v, S, "ja")
        self.assertEqual(plan.tag(d)["status"], "mehrheit")
        einstellungen._werte["entscheidung"] = "alle"
        self.assertEqual(plan.tag(d)["status"], "offen")
        plan.abstimmen(v, W, "ja")
        self.assertEqual(plan.tag(d)["status"], "mehrheit")

    def test_einstellung_pruefen(self):
        with self.assertRaises(ValueError):
            einstellungen.setzen({"max_fleisch_tage": 9})
        with self.assertRaises(ValueError):
            einstellungen.setzen({"waehler": []})
        r = einstellungen.setzen({"auftauen_uhrzeit": "7:5", "kein_einkauf_tage": ["So", "Sa", "xx"]})
        self.assertEqual(r["werte"]["auftauen_uhrzeit"], "07:05")
        self.assertEqual(r["werte"]["kein_einkauf_tage"], ["Sa", "So"])
        self.assertFalse(r["gespeichert"])           # ohne Supervisor nur im Speicher


if __name__ == "__main__":
    unittest.main()
