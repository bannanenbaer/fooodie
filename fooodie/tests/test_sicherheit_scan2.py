"""Sicherheitsscan 2: Netz-Schutz (Umleitungen, Rebinding, CGNAT), Identität beim Ändern, Grenzen für Mengen, Daten, Listen."""
import os
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")
os.environ.setdefault("WAEHLER", "Anna Test,Bert Test")

import essen  # noqa: E402
import netz  # noqa: E402
import plan  # noqa: E402
import rezeptimport  # noqa: E402
import speicher as db  # noqa: E402
import vorrat  # noqa: E402


class NetzSchutz(unittest.TestCase):
    def test_interne_ziele(self):
        for u in ("http://100.64.1.2/x", "http://10.0.0.1/", "http://[::1]/", "file:///etc/passwd", "http://foo.localhost/",
                  "http://homeassistant:8123/", "http://169.254.169.254/latest", "http://[::ffff:192.168.1.1]/"):
            self.assertTrue(netz.intern(u), u)

    def test_nicht_aufloesbar_zaehlt_als_intern(self):
        with mock.patch("socket.getaddrinfo", side_effect=OSError("nx")):
            netz._cache.clear()
            self.assertTrue(netz.intern("https://gibt-es-nicht.example/"))

    def test_cache_laeuft_ab(self):
        netz._cache.clear()
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0))]):
            self.assertFalse(netz.intern("https://a.example/"))
        netz._cache["a.example"] = (time.time() - 3600, ["93.184.216.34"])
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("192.168.1.5", 0))]):
            self.assertTrue(netz.intern("https://a.example/"))        # umgebunden: neu geprüft

    def test_umleitung_ins_heimnetz(self):
        antworten = [(302, [("Location", "http://192.168.1.20/kamera.jpg")], b""), (200, [("Content-Type", "image/jpeg")], b"GEHEIM")]
        with mock.patch.object(netz, "anfrage", side_effect=lambda url, *a, **k: (_ for _ in ()).throw(netz.Intern(url))
                               if "192.168." in url else antworten[0]):
            with self.assertRaises(netz.Intern):
                netz.holen("https://angreifer.example/r")
            self.assertIsNone(rezeptimport.bild_laden("https://angreifer.example/r"))

    def test_verbindung_an_gepruefte_adresse(self):
        netz._cache.clear()
        gesehen = {}

        class S:
            def __init__(self, *a, **k):
                pass

        def verbinden(adr, timeout=None):
            gesehen["adr"] = adr
            raise OSError("stop")
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0))]), \
                mock.patch("socket.create_connection", side_effect=verbinden):
            with self.assertRaises(OSError):
                netz.anfrage("http://bild.example/a.jpg")
        self.assertEqual(gesehen["adr"], ("93.184.216.34", 80))

    def test_host_kopf(self):
        self.assertTrue(netz.host_lokal("192.168.1.10:8098"))
        self.assertTrue(netz.host_lokal("local-familie-essen:8098"))
        self.assertTrue(netz.host_lokal("homeassistant.local:8098"))
        self.assertFalse(netz.host_lokal("rebind.angreifer.example:8098"))
        self.assertTrue(netz.host_lokal("ha.meinedomain.de", ["ha.meinedomain.de"]))

    def test_markdown_weg(self):
        self.assertNotIn("](", netz.md_text("![x](https://böse.example/p.png) [klick](https://x)"))


class Identitaet(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.wer = plan.waehler()[0]
        self.h = essen.Handler.__new__(essen.Handler)
        self.h._ingress_wer = None
        self.h._sicher_wer = None

    def test_name_mitschicken_reicht_nicht(self):
        for p, d in (("/plan/genehmigen", {"plan_id": 1}), ("/rezept/neu", {"titel": "X"}), ("/bestand", {"name": "Milch"}),
                     ("/vorschlag/loeschen", {"id": 1}), ("/produkte/unbekannt", {"ean": "4001", "name": "X"}), ("/merken", {"name": "ansicht"})):
            with self.assertRaises(plan.Fehler, msg=p):
                self.h._api("POST", p, {}, dict(d, wer=self.wer))

    def test_anderer_name_als_bestaetigt(self):
        self.h._sicher_wer = self.wer
        with self.assertRaises(plan.Fehler):
            self.h._api("POST", "/merken", {}, {"wer": plan.waehler()[1], "name": "ansicht", "wert": "x"})

    def test_merken_nur_eigene(self):
        self.assertEqual(self.h._api("GET", "/merken", {"wer": self.wer}, {}), {})
        self.h._sicher_wer = self.wer
        if "sprache" not in essen.MERKBAR:          # deutsche App: keine Sprachwahl
            return
        with self.assertRaises(plan.Fehler):
            self.h._api("POST", "/merken", {}, {"name": "sprache", "wert": "__proto__"})
        self.h._api("POST", "/merken", {}, {"name": "sprache", "wert": "fr"})
        self.assertEqual(self.h._api("GET", "/merken", {}, {})["sprache"], "fr")

    def test_automation_einkaufsliste_ohne_person(self):
        with mock.patch.object(essen, "einkauf_fuellen", return_value={"ok": True}) as f:
            self.assertEqual(self.h._api("POST", "/einkauf/fuellen", {}, {"nur_sortieren": True, "wer": "Fremd"}), {"ok": True})
            f.assert_called_once()


class Grenzen(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_unendliche_menge(self):
        w = plan.waehler()[0]
        for m in ("inf", "nan", "1e400", -1):
            with self.assertRaises(plan.Fehler):
                vorrat.mindest_setzen("milch", m, "ml", w)

    def test_datum_weit_weg(self):
        with self.assertRaises(plan.Fehler):
            plan.datum_nah("9999-12-31")
        with self.assertRaises(plan.Fehler):
            plan.datum_nah("0001-01-01")
        plan.datum_nah(plan.heute().isoformat())

    def test_schrittbilder_linear(self):
        n = 20000
        t = time.time()
        urls = rezeptimport.schritt_bild_urls(["Schritt %d" % i for i in range(n)], dom_urls=["https://b.example/%d.jpg" % (i % 3) for i in range(n)])
        self.assertLess(time.time() - t, 3)
        self.assertEqual(sum(1 for u in urls if u), 3)

    def test_langer_mengentext(self):
        t = time.time()
        vorrat._menge_aus("1" * 50000 + " x")
        self.assertLess(time.time() - t, 1)


if __name__ == "__main__":
    unittest.main()
