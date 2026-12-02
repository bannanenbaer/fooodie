import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
import zutaten as z  # noqa: E402


class Gruppen(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(z.gruppen_normal(["Für das Gulasch:", "750 g Pilze", "##Rösti", "2 Eier", "Zum Garnieren:"]),
                         ["## Für das Gulasch", "750 g Pilze", "## Rösti", "2 Eier"])
        self.assertEqual(z.gruppen_normal(["2 EL Öl", "Salz, Pfeffer"]), ["2 EL Öl", "Salz, Pfeffer"])

    def test_keine_zutat(self):
        self.assertEqual(z.zerlege("## Für die Rösti"), [])
        self.assertEqual(z.schritt_zuordnung(["## Rösti", "2 Eier"], ["Die Eier verquirlen."]), [[1]])

    def test_einsetzen_gleiche_anzahl(self):
        ld = ["750 g Pilze", "0.5 Bund Petersilie", "2 Möhren", "2 Eier"]
        seite = ["## Für das Gulasch", "750 g Pilze", "½ Bund Petersilie", "## Für die Rösti", "2 Möhren", "2 Eier"]
        self.assertEqual(z.gruppen_einsetzen(ld, seite),
                         ["## Für das Gulasch", "750 g Pilze", "0.5 Bund Petersilie", "## Für die Rösti", "2 Möhren", "2 Eier"])

    def test_einsetzen_suchen(self):
        ld = ["750 g Pilze", "1 Zwiebel", "2 Möhren", "2 Eier", "Salz"]
        seite = ["## Gulasch", "750 g Pilze", "1 Zwiebel", "## Rösti", "2 Möhren", "2 Eier"]
        self.assertEqual(z.gruppen_einsetzen(ld, seite), ["## Gulasch", "750 g Pilze", "1 Zwiebel", "## Rösti", "2 Möhren", "2 Eier", "Salz"])

    def test_unklar_bleibt(self):
        ld = ["a", "b"]
        self.assertEqual(z.gruppen_einsetzen(ld, ["## X", "c", "## Y", "d", "e"]), ld)
        self.assertEqual(z.gruppen_einsetzen(ld, ["## X", "a", "b"]), ld)


class Grossschrift(unittest.TestCase):
    def test_neu_holen(self):
        import json, threading
        import speicher as db
        import essen
        db.neu_verbinden(":memory:")
        a = db.tu("INSERT INTO rezepte (titel, zutaten, status, gruppen_geprueft) VALUES (?,?,?,?)", "A",
                  json.dumps(["## HEFETEIG", "500 g Mehl", "## ZUM BELEGEN", "200 g Käse"]), "ok", 1)
        b = db.tu("INSERT INTO rezepte (titel, zutaten, status, gruppen_geprueft) VALUES (?,?,?,?)", "B",
                  json.dumps(["## Für die Soße", "200 g Sahne", "## Rösti", "2 Eier"]), "ok", 1)
        alt = essen.time.sleep
        essen.time.sleep = lambda s: (_ for _ in ()).throw(SystemExit)      # nach der Bereinigung anhalten
        try:
            with self.assertRaises(SystemExit):
                essen.gruppen_nachholen()
        finally:
            essen.time.sleep = alt
        ra, rb = db.eins("SELECT * FROM rezepte WHERE id=?", a), db.eins("SELECT * FROM rezepte WHERE id=?", b)
        self.assertEqual(json.loads(ra["zutaten"]), ["500 g Mehl", "200 g Käse"])
        self.assertIsNone(ra["gruppen_geprueft"])
        self.assertEqual(rb["gruppen_geprueft"], 1)


if __name__ == "__main__":
    unittest.main()
