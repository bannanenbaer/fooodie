import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["ESSEN_LOKAL_TEST"] = "1"   # requests from 127.0.0.1 count as local only in tests
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"
import speicher as db  # noqa: E402
import essen  # noqa: E402


class ImportListe(unittest.TestCase):
    def test_liste(self):
        db.neu_verbinden(":memory:")
        db.tu("INSERT INTO importe (url, wer, status, zeit, auto) VALUES (?,?,?,?,?)", "https://a", "Alex Example", "fertig", 1.0, 0)
        db.tu("INSERT INTO importe (url, wer, status, zeit, auto) VALUES (?,?,?,?,?)", "https://b", "Alex Example", "wartet", 2.0, 0)
        h = essen.Handler.__new__(essen.Handler) if hasattr(essen, "Handler") else None
        cls = [c for c in vars(essen).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        r = h._api("GET", "/import", {}, {})
        self.assertEqual([j["url"] for j in r["importe"]], ["https://b", "https://a"])
        self.assertEqual(len(r["laufend"]), 1)

    def test_doppelt(self):
        db.neu_verbinden(":memory:")
        db.tu("INSERT INTO rezepte (titel, quelle, status) VALUES (?,?,?)", "Pfeffer", "https://x.de/r", "ok")
        cls = [c for c in vars(essen).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        essen._importe.put = lambda j: None
        h._sicher_wer = "Alex Example"
        r = h._api("POST", "/import", {}, {"url": "https://x.de/r", "wer": "Alex Example"})
        self.assertEqual(r["schon_da"]["titel"], "Pfeffer")
        h._sicher_wer = "Alex Example"
        r = h._api("POST", "/import", {}, {"url": "https://x.de/r", "trotzdem": True, "wer": "Alex Example"})
        self.assertIn("job", r)

    def test_loeschen(self):
        import plan
        db.neu_verbinden(":memory:")
        rid = db.tu("INSERT INTO rezepte (titel, quelle, status) VALUES (?,?,?)", "Doppelt", "https://x.de/d", "ok")
        db.tu("INSERT INTO bewertungen (rezept_id, wer, datum, sterne, zeit) VALUES (?,?,?,?,?)", rid, "Alex Example", "2026-01-01", 5, 1.0)
        cls = [c for c in vars(essen).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        plan.admins = lambda: ["Alex Example"]
        with self.assertRaises(plan.Fehler):
            h._sicher_wer = "Sam Example"
            h._api("POST", "/rezept/%d/loeschen" % rid, {}, {"wer": "Sam Example"})
        db.tu("INSERT INTO vorschlaege (datum, rezept_id) VALUES (?,?)", "2099-01-01", rid)
        with self.assertRaises(plan.Fehler):
            h._sicher_wer = "Alex Example"
            h._api("POST", "/rezept/%d/loeschen" % rid, {}, {"wer": "Alex Example"})
        db.tu("DELETE FROM vorschlaege")
        h._sicher_wer = "Alex Example"
        h._api("POST", "/rezept/%d/loeschen" % rid, {}, {"wer": "Alex Example"})
        self.assertIsNone(db.eins("SELECT id FROM rezepte WHERE id=?", rid))
        self.assertIsNone(db.eins("SELECT 1 x FROM bewertungen WHERE rezept_id=?", rid))


if __name__ == "__main__":
    unittest.main()
