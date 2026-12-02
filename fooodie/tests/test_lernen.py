"""KI-Ersatz bei Ablehnung, „KI: etwas anderes“ mit Wunsch, Lernen aus Ablehnungen/Änderungen, Filter-Merkmale."""
import datetime as dt
import os
import random
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"
os.environ["ADMINS"] = "Alex Example"

import lernen  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def rezept(titel, zut, minuten=30):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."], "minuten": minuten})


def tag_in(n):
    return (plan.heute() + dt.timedelta(days=n)).isoformat()


def ki_vorschlag(d, rid):
    return plan.vorschlagen(d, rid, "KI", quelle="ki", stimme=False)


class Basis(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.r = {
            "gulasch": rezept("Gulasch mit Kartoffeln", ["500 g Rindergulasch", "800 g Kartoffeln"]),
            "bolo": rezept("Spaghetti Bolognese", ["400 g Hackfleisch", "500 g Spaghetti"]),
            "curry": rezept("Hähnchencurry", ["500 g Hähnchenbrust", "Kokosmilch", "Reis"]),
            "risotto": rezept("Pilzrisotto", ["300 g Risottoreis", "250 g Champignons"]),
            "pasta": rezept("Pasta mit Tomaten", ["500 g Penne", "1 Dose Tomaten"]),
            "suppe": rezept("Linsensuppe", ["250 g rote Linsen", "2 Möhren"]),
            "lachs": rezept("Lachs mit Reis", ["2 Lachsfilets", "200 g Reis"]),
        }
        self.fleisch = {self.r["gulasch"], self.r["bolo"], self.r["curry"]}


class Ersatz(Basis):
    def test_abgelehnt_wird_ersetzt(self):
        d = tag_in(3)
        v = ki_vorschlag(d, self.r["gulasch"])
        plan.abstimmen(v, S, "nein")
        self.assertEqual(plan.tag(d)["status"], "steht")       # eine Gegenstimme reicht nicht – kein Ersatz
        self.assertEqual(len(plan.tag(d)["vorschlaege"]), 1)
        plan.abstimmen(v, W, "nein")
        t = plan.tag(d)
        self.assertNotEqual(t["status"], "abgelehnt")
        neu = [x for x in t["vorschlaege"] if x["id"] != v]
        self.assertEqual(len(neu), 1)
        self.assertEqual(neu[0]["quelle"], "ki")
        self.assertNotEqual(neu[0]["rezept_id"], self.r["gulasch"])
        self.assertEqual(t["gewinner"], neu[0]["id"])
        self.assertIn("Statt „Gulasch mit Kartoffeln“", neu[0]["notiz"])

    def test_kein_doppeltes_gericht_eine_woche_vorher(self):
        # Samstag A steht fest, eine Woche später wird ein Tag abgelehnt -> A darf nicht der Ersatz sein (Alex, 26.11.2026)
        for n in range(8):
            rezept("Gemüsegericht %d" % n, ["300 g Zucchini", "2 Möhren"])
        for seed in range(15):
            db.tu("DELETE FROM vorschlaege")
            db.tu("DELETE FROM stimmen")
            for i in range(2, 9):
                if i != 7:
                    plan.vorschlagen(tag_in(i), list(self.r.values())[i % len(self.r)], B)
            d = tag_in(9)
            v = ki_vorschlag(d, self.r["suppe"])
            with mock.patch("random.Random", return_value=random.Random(seed)):
                plan.abstimmen(v, S, "nein")
                plan.abstimmen(v, W, "nein")
            t = plan.tag(d)
            neu = next(x for x in t["vorschlaege"] if x["id"] == t["gewinner"])
            woche = {plan.gewinner_rezept(tag_in(i)) for i in range(2, 9)}
            self.assertNotIn(neu["rezept_id"], woche, "seed %d" % seed)

    def test_auch_von_hand_vorgeschlagenes(self):
        d = tag_in(2)
        v = plan.vorschlagen(d, self.r["bolo"], B)
        plan.abstimmen(v, S, "nein")
        plan.abstimmen(v, W, "nein")
        self.assertEqual(len(plan.tag(d)["vorschlaege"]), 2)

    def test_hoechstens_max_ersatz(self):
        d = tag_in(4)
        v = ki_vorschlag(d, self.r["gulasch"])
        for _ in range(10):
            t = plan.tag(d)
            if t["status"] == "abgelehnt":
                break
            g = t["gewinner"] if t["gewinner"] else v
            plan.abstimmen(g, S, "nein")
            plan.abstimmen(g, W, "nein")
        ki = db.eins("SELECT COUNT(*) n FROM vorschlaege WHERE datum=? AND quelle='ki'", d)["n"]
        self.assertEqual(ki, plan.MAX_ERSATZ)
        self.assertEqual(plan.tag(d)["status"], "abgelehnt")

    def test_vergangener_tag_nicht(self):
        d = tag_in(-1)
        v = ki_vorschlag(d, self.r["gulasch"])
        plan.abstimmen(v, S, "nein")
        plan.abstimmen(v, W, "nein")
        self.assertEqual(plan.tag(d)["status"], "abgelehnt")

    def test_fehler_im_ersatz_stoert_abstimmung_nicht(self):
        d = tag_in(3)
        v = ki_vorschlag(d, self.r["gulasch"])
        with mock.patch("plan.ki_plan", side_effect=RuntimeError("kaputt")):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        self.assertEqual(plan.tag(d)["status"], "abgelehnt")

    def test_ki_plan_fuellt_abgelehnte_tage(self):
        d = tag_in(1)
        v = plan.vorschlagen(d, self.r["bolo"], B)
        with mock.patch("plan.ersatz"):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        info = plan.ki_plan(B, tag_in(1), 1, zufall=random.Random(1))
        self.assertEqual([t["datum"] for t in info["tage"]], [d])
        self.assertNotEqual(info["tage"][0]["rezept_id"], self.r["bolo"])


class KiTag(Basis):
    def test_wunsch_kein_fleisch(self):
        for seed in range(15):
            d = tag_in(5)
            db.tu("DELETE FROM vorschlaege")
            db.tu("DELETE FROM stimmen")
            v = ki_vorschlag(d, self.r["gulasch"])
            with mock.patch("random.Random", return_value=random.Random(seed)):
                info = plan.ki_tag(S, d, "Kein Fleisch")
            neu = info["tage"][0]
            self.assertNotIn(neu["rezept_id"], self.fleisch, "seed %d" % seed)
            t = info["tag"]
            self.assertIn(S, next(x for x in t["vorschlaege"] if x["id"] == neu["vorschlag_id"])["dafuer"])
            self.assertIn("Wunsch: Kein Fleisch", next(x for x in t["vorschlaege"] if x["id"] == neu["vorschlag_id"])["notiz"])
            self.assertTrue(any(x["id"] == v for x in t["vorschlaege"]))

    def test_admin_festlegen(self):
        d = tag_in(2)
        ki_vorschlag(d, self.r["gulasch"])
        info = plan.ki_tag(B, d, None, fest=True)
        self.assertEqual(info["tag"]["status"], "fest")
        self.assertEqual(info["tag"]["gewinner"], info["tage"][0]["vorschlag_id"])
        with self.assertRaises(plan.Fehler):
            plan.ki_tag(S, d, None, fest=True)          # nur Admins

    def test_festgelegter_tag(self):
        d = tag_in(2)
        v = ki_vorschlag(d, self.r["gulasch"])
        plan.festlegen(v, B)
        with self.assertRaises(plan.Fehler):
            plan.ki_tag(S, d, "Kein Fleisch")                 # nur ein Admin darf den festgelegten Tag ändern
        info = plan.ki_tag(B, d, None, fest=False)            # Admin ohne Festlegen: Festlegung fällt, es wird abgestimmt
        self.assertNotEqual(info["tag"]["status"], "fest")

    def test_gleichzeitig_nur_ein_ersatz(self):
        import threading
        d = tag_in(3)
        v = ki_vorschlag(d, self.r["gulasch"])
        plan.abstimmen(v, S, "nein")
        db.tu("INSERT INTO stimmen VALUES (?,?,?,?)", v, W, "nein", 0)      # zweite Gegenstimme ohne Auslöser
        ts = [threading.Thread(target=plan.ersatz, args=(d, S)) for _ in range(4)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(db.eins("SELECT COUNT(*) n FROM vorschlaege WHERE datum=?", d)["n"], 2)

    def test_nicht_fuer_vergangenes(self):
        with self.assertRaises(plan.Fehler):
            plan.ki_tag(B, tag_in(-2))

    def test_wunsch_bleibt_fuer_weiteren_ersatz(self):
        d = tag_in(3)
        ki_vorschlag(d, self.r["gulasch"])
        info = plan.ki_tag(S, d, "ohne Fleisch bitte")
        neu = info["tage"][0]["vorschlag_id"]
        plan.abstimmen(neu, W, "nein")
        plan.abstimmen(neu, B, "nein")
        plan.abstimmen(neu, S, "nein")
        t = plan.tag(d)
        letzter = max(t["vorschlaege"], key=lambda x: x["id"])
        self.assertNotIn(letzter["rezept_id"], self.fleisch)

    def test_wunsch_text(self):
        w = lernen.wunsch("Kein Fleisch heute, zu aufwendig")
        self.assertTrue(w["ohne_fleisch"] and w["einfach"])
        self.assertFalse(w["ohne_fisch"] or w["guenstig"])
        self.assertEqual(lernen.wunsch("keine Nudeln")["ohne_beilage"], {"nudeln"})
        self.assertTrue(lernen.wunsch("vegetarisch")["ohne_fisch"])
        self.assertFalse(lernen.wunsch("Fleischkäse wäre toll")["ohne_fleisch"])
        self.assertFalse(any([lernen.wunsch("")["ohne_fleisch"], lernen.wunsch(None)["einfach"]]))


class Lernen(Basis):
    def test_abgelehnt_senkt_rezept_und_merkmale(self):
        d = tag_in(1)
        v = ki_vorschlag(d, self.r["gulasch"])
        with mock.patch("plan.ersatz"):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        g = lernen.gelernt()
        self.assertLess(g["rezept"][self.r["gulasch"]], -2.5)
        self.assertLess(g["merkmal"]["fl:fleisch"], 0)
        self.assertLess(g["merkmal"]["bl:kartoffel"], 0)
        self.assertLess(lernen.punkte(db.rezept(self.r["bolo"]), g), 0)            # auch Fleisch -> etwas weniger
        self.assertAlmostEqual(lernen.punkte(db.rezept(self.r["suppe"]), g), g["merkmal"].get("fl:veggie", 0)
                         + sum(g["merkmal"].get(m, 0) for m in lernen.merkmale(db.rezept(self.r["suppe"])) if m != "fl:veggie"))

    def test_geaendert_ersetzt_und_gewaehlt(self):
        d = tag_in(2)
        ki_vorschlag(d, self.r["curry"])
        v = plan.aenderung(d, self.r["suppe"], B, notiz="zu teuer und kein Fleisch")
        plan.festlegen(v, B)
        arten = {(s["rezept_id"], s["art"]) for s in lernen.signale()}
        self.assertIn((self.r["curry"], "ersetzt"), arten)
        self.assertIn((self.r["suppe"], "gewaehlt"), arten)
        g = lernen.gelernt()
        self.assertGreater(g["rezept"][self.r["suppe"]], 0)
        self.assertLess(g["rezept"][self.r["curry"]], 0)
        # Grund verstärkt Fleisch (nicht Fisch – Curry hat keinen)
        self.assertLess(g["merkmal"]["fl:fleisch"], -lernen.GEWICHT["ersetzt"] * -lernen.MERKMAL_FAKTOR - 1)
        self.assertGreaterEqual(g["merkmal"].get("fl:fisch", 0), 0)

    def test_aus_dem_plan_nehmen_wird_gemerkt(self):
        d = tag_in(1)
        ki_vorschlag(d, self.r["lachs"])
        plan.tag_leeren(d, B)
        self.assertEqual(db.alle("SELECT rezept_id, art FROM lern_log"), [{"rezept_id": self.r["lachs"], "art": "entfernt"}])
        self.assertLess(lernen.gelernt()["rezept"][self.r["lachs"]], 0)

    def test_alter_tag_leeren_ist_keine_ablehnung(self):
        d = tag_in(-3)
        ki_vorschlag(d, self.r["lachs"])
        plan.tag_leeren(d, B)
        self.assertEqual(db.alle("SELECT * FROM lern_log"), [])

    def test_leeren_behaelt_ablehnung(self):
        d = tag_in(1)
        v = ki_vorschlag(d, self.r["gulasch"])
        with mock.patch("plan.ersatz"):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        plan.tag_leeren(d, B)
        self.assertEqual([r["art"] for r in db.alle("SELECT art FROM lern_log")], ["abgelehnt"])
        self.assertLess(lernen.gelernt()["rezept"][self.r["gulasch"]], -2.5)

    def test_angenommen_leicht_positiv(self):
        d = tag_in(-1)
        ki_vorschlag(d, self.r["risotto"])
        self.assertGreater(lernen.gelernt()["rezept"][self.r["risotto"]], 0)

    def test_alte_signale_zaehlen_weniger(self):
        d = tag_in(1)
        v = ki_vorschlag(d, self.r["gulasch"])
        with mock.patch("plan.ersatz"):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        jetzt = lernen.gelernt()["rezept"][self.r["gulasch"]]
        spaeter = lernen.gelernt(jetzt=time.time() + 180 * 86400)["rezept"][self.r["gulasch"]]
        self.assertAlmostEqual(spaeter, jetzt / 4, places=1)

    def test_geloeschtes_rezept_stoert_nicht(self):
        d = tag_in(1)
        ki_vorschlag(d, self.r["lachs"])
        plan.tag_leeren(d, B)
        db.tu("DELETE FROM rezepte WHERE id=?", self.r["lachs"])
        self.assertNotIn(self.r["lachs"], lernen.gelernt()["rezept"])

    def test_ki_plan_meidet_abgelehntes(self):
        # Gulasch wurde mehrfach abgelehnt -> taucht im neuen Plan (fast) nie auf
        for i in range(3):
            v = ki_vorschlag(tag_in(-10 - i), self.r["gulasch"])
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        n = 0
        for seed in range(20):
            db.tu("DELETE FROM vorschlaege WHERE datum>=?", tag_in(0))
            info = plan.ki_plan(B, tag_in(20), 3, zufall=random.Random(seed))
            n += sum(1 for t in info["tage"] if t["rezept_id"] == self.r["gulasch"])
        self.assertLessEqual(n, 1)

    def test_uebersicht(self):
        d = tag_in(1)
        v = ki_vorschlag(d, self.r["gulasch"])
        with mock.patch("plan.ersatz"):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        u = lernen.uebersicht()
        self.assertEqual(u["rezepte_weniger"][0][0], "Gulasch mit Kartoffeln")
        self.assertTrue(any(k == "fl:fleisch" for k, _ in u["merkmale_weniger"]))


class FleischErkennung(unittest.TestCase):
    """Echte Zutaten aus der Rezeptsammlung, die der Katalog nicht kennt (26.11.2026)."""
    def test_fleisch(self):
        for z in ["600 g Rinderfilet", "600 g Hähnchenbrüste", "300 g Salsiccia", "1,3 kg Ochsenbacken", "Hirschschulter ohne Knochen",
                  "250 g Speckstreifen", "1 kg Rinderbraten", "500 g Rinderbeinscheibe", "1,5 l Fleischbrühe", "4 Bratwürste",
                  "4 Scheiben Kassler", "250 g Mett"]:
            self.assertEqual(plan.einordnung({"zutaten": [z], "titel": ""})["fleisch"], "fleisch", z)
        for z in ["Fischstäbchen", "Thunfisch (Dose)", "200 g Garnelen"]:
            self.assertEqual(plan.einordnung({"zutaten": [z], "titel": ""})["fleisch"], "fisch", z)

    def test_kein_fleisch(self):
        for z in ["400 g gehackte Tomaten", "2 Fleischtomaten", "350 ml Gemüsebrühe", "200 g Räuchertofu", "4 vegetarische Würstchen",
                  "200 g vegetarisches Hack", "Wildkräuter", "Mettlacher Senf", "1 Prise Zucker", "Schwarzwurzeln"]:
            self.assertIsNone(plan.einordnung({"zutaten": [z], "titel": ""})["fleisch"], z)


class Filter(Basis):
    def test_rezeptliste_hat_merkmale(self):
        import essen
        rz = {r["id"]: r for r in essen.rezepte()}
        self.assertEqual(rz[self.r["gulasch"]]["fleisch"], "fleisch")
        self.assertEqual(rz[self.r["lachs"]]["fleisch"], "fisch")
        self.assertIsNone(rz[self.r["suppe"]]["fleisch"])
        self.assertEqual(rz[self.r["pasta"]]["beilage"], "nudeln")
        self.assertIn("champignons", rz[self.r["risotto"]]["zt"])
        self.assertEqual(rz[self.r["curry"]]["gerichtsart"], "Curry")
        self.assertIn(rz[self.r["suppe"]]["aufwand"], ("einfach", "mittel", "aufwendig"))
        self.assertNotIn("zutaten", rz[self.r["suppe"]])
        self.assertNotIn("schritte", rz[self.r["suppe"]])


if __name__ == "__main__":
    unittest.main()


class EinzelnLoeschen(Basis):
    def test_admin_loescht_vorschlag_und_lernt(self):
        d = tag_in(3)
        v = ki_vorschlag(d, self.r["gulasch"])
        v2 = plan.vorschlagen(d, self.r["suppe"], S)
        plan.abstimmen(v, W, "ja")
        t = plan.vorschlag_loeschen(v, B)
        self.assertEqual([x["id"] for x in t["vorschlaege"]], [v2])
        self.assertEqual(db.alle("SELECT * FROM stimmen WHERE vorschlag_id=?", v), [])
        self.assertEqual([r["art"] for r in db.alle("SELECT art FROM lern_log")], ["entfernt"])

    def test_abgelehnter_bleibt_als_ablehnung(self):
        d = tag_in(3)
        v = ki_vorschlag(d, self.r["gulasch"])
        with mock.patch("plan.ersatz"):
            plan.abstimmen(v, S, "nein")
            plan.abstimmen(v, W, "nein")
        plan.vorschlag_loeschen(v, B)
        self.assertEqual([r["art"] for r in db.alle("SELECT art FROM lern_log")], ["abgelehnt"])
        self.assertLess(lernen.gelernt()["rezept"][self.r["gulasch"]], -2.5)

    def test_nicht_admin_nur_eigene(self):
        d = tag_in(3)
        v = ki_vorschlag(d, self.r["gulasch"])
        with self.assertRaises(plan.Fehler):
            plan.vorschlag_loeschen(v, S)
        eigen = plan.vorschlagen(d, self.r["suppe"], S)
        plan.vorschlag_loeschen(eigen, S)
        self.assertIsNone(db.eins("SELECT 1 FROM vorschlaege WHERE id=?", eigen))
        with self.assertRaises(plan.Fehler):
            plan.vorschlag_loeschen(9999, B)

    def test_einkauf_darf_neu_rechnen(self):
        d = tag_in(1)
        v = plan.vorschlagen(d, self.r["suppe"], B)
        db.tu("INSERT INTO uebernommen VALUES (?,?,?)", d, self.r["suppe"], 0)
        plan.vorschlag_loeschen(v, B)
        self.assertEqual(db.alle("SELECT * FROM uebernommen"), [])
