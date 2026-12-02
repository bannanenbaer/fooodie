"""Niedrige Funde der Sicherheitsprüfung (F23–F30): Verschieben, CORS, Größen, Benachrichtigungstext, Uploads, Sortenmerker."""
import datetime as dt
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
NAMEN = os.environ.get("WAEHLER") or "Alex Example,Sam Example,Kim Example"
os.environ["WAEHLER"] = NAMEN
os.environ["ESSEN_LOKAL_TEST"] = "1"

import netz  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402
import zutaten  # noqa: E402

A, B = NAMEN.split(",")[0], NAMEN.split(",")[1]


def tag_in(n):
    return (plan.heute() + dt.timedelta(days=n)).isoformat()


class Verschieben(unittest.TestCase):
    """F23: festgelegte Tage und vergangene Tage nur für Admins."""

    def setUp(self):
        db.neu_verbinden(":memory:")
        self._admins = mock.patch.dict(os.environ, {"ADMINS": A})
        self._admins.start()
        self.addCleanup(self._admins.stop)
        self.r = db.rezept_speichern({"titel": "Gulasch", "zutaten": ["500 g Rind"], "schritte": ["Kochen."]})

    def test_festgelegt_und_vergangen(self):
        v = plan.vorschlagen(tag_in(2), self.r, A)
        plan.festlegen(v, A)
        with self.assertRaises(plan.Fehler):
            plan.verschieben(tag_in(2), tag_in(4), B)               # festgelegt: nur Admin
        plan.vorschlagen(tag_in(5), self.r, B)
        with self.assertRaises(plan.Fehler):
            plan.verschieben(tag_in(5), tag_in(-30), B)             # in die Vergangenheit: nein
        plan.verschieben(tag_in(5), tag_in(6), B)                   # normal: ja
        plan.verschieben(tag_in(2), tag_in(3), A)                   # Admin darf
        self.assertEqual(plan.tag(tag_in(3))["status"], "fest")


class NetzText(unittest.TestCase):
    """F28: Titel aus dem Netz ohne Links, Bilder, HTML."""

    def test_md_text(self):
        t = netz.md_text('Lentil dal [Session expired](https://evil.example/x) ![](https://evil.example/t.png) <img src=x>' * 3)
        for z in "[]()<>!":
            self.assertNotIn(z, t)
        self.assertLessEqual(len(t), 120)

    def test_text_entschluesselt_keine_tags(self):
        import rezeptimport
        self.assertNotIn("<img", rezeptimport._text("Dal &lt;img src=x onerror=alert(1)&gt; lecker"))


class Sorten(unittest.TestCase):
    """F29: Merker bleibt begrenzt."""

    def test_kurze_schluessel(self):
        zutaten.zerlege("200 g " + "x" * 300 + "chilibohnen")
        self.assertTrue(all(len(k) <= 80 for k in zutaten.SORTE_BASIS))
        self.assertLessEqual(len(zutaten.SORTE_BASIS), 5001)


class Http(unittest.TestCase):
    """F24 Größe, F26 CORS, F25 Uploads aufräumen."""

    @classmethod
    def setUpClass(cls):
        import essen
        cls.essen = essen
        db.neu_verbinden(":memory:")
        cls.srv = essen.ThreadingHTTPServer(("127.0.0.1", 0), essen.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/api" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def _get(self, kopf):
        req = urllib.request.Request(self.url + "/status", headers=kopf)
        with urllib.request.urlopen(req) as r:
            return r.headers

    def test_cors_nur_eigene_oberflaeche(self):
        self.assertIsNone(self._get({"Origin": "https://boese.example"}).get("Access-Control-Allow-Origin"))
        self.assertIsNone(self._get({}).get("Access-Control-Allow-Origin"))
        self.assertEqual(self._get({"Origin": "http://127.0.0.1:8123"}).get("Access-Control-Allow-Origin"), "http://127.0.0.1:8123")

    def test_grosse_anfrage_abgelehnt(self):
        req = urllib.request.Request(self.url + "/vorschlag", b"x" * (5 * 1024 * 1024), {"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req)
            self.fail("angenommen")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 413)
        except (ConnectionError, urllib.error.URLError):
            pass                    # Server lehnt ab, bevor der Körper ganz gesendet ist – auch richtig

    def test_uploads_werden_geloescht(self):
        alt = self.essen.UPLOADS
        self.essen.UPLOADS = tempfile.mkdtemp()
        try:
            ordner = os.path.join(self.essen.UPLOADS, "1_2")
            os.makedirs(ordner)
            datei = os.path.join(ordner, "00.jpg")
            open(datei, "wb").write(b"x")
            jid = db.tu("INSERT INTO importe (url, status, text) VALUES (?,?,?)", None, "fertig", "@@DATEIEN@@" + json.dumps([datei]))
            self.essen._uploads_aufraeumen()
            self.assertFalse(os.path.exists(ordner))
            self.assertEqual(db.eins("SELECT text FROM importe WHERE id=?", jid)["text"], "@@DATEIEN_WEG@@")
        finally:
            self.essen.UPLOADS = alt


class Strichcode(unittest.TestCase):
    """F30: Bibliothek nur mit Prüfsumme."""

    def test_integritaet(self):
        s = open(os.path.join(os.path.dirname(__file__), "..", "karte.js"), encoding="utf-8").read()
        self.assertIn('sc.integrity = "sha384-', s)
        self.assertIn('sc.crossOrigin = "anonymous"', s)


if __name__ == "__main__":
    unittest.main()
