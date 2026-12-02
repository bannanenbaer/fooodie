"""Switch from Mealie: recipes are copied from a (fake) Mealie REST API, again without duplicates."""
import io
import json
import os
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["ESSEN_BILDER"] = os.path.join(os.path.dirname(__file__), "_bilder_mealie")

import mealie  # noqa: E402
import speicher as db  # noqa: E402

TOKEN = "geheim"
REZEPTE = {
    "linsen-dal": {"id": "a1", "name": "Linsen-Dal", "orgURL": "https://example.org/dal", "recipeServings": 4, "totalTime": "45 min",
                   "recipeIngredient": [{"originalText": "200 g rote Linsen"}, {"quantity": 1.0, "unit": {"name": "Dose"},
                                                                                     "food": {"name": "Kokosmilch"}, "note": ""}],
                   "recipeInstructions": [{"text": "Linsen kochen."}, {"text": "Kokosmilch dazu."}]},
    "pfannkuchen": {"id": "b2", "name": "Pfannkuchen", "recipeYield": "3 Portionen", "totalTime": "1 hour 10 minutes",
                    "recipeIngredient": [{"display": "250 g Mehl"}, {"display": "3 Eier"}],
                    "recipeInstructions": [{"text": "Teig rühren."}]},
}


def _png():
    try:
        from PIL import Image
    except ImportError:
        return b""
    b = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 80, 0)).save(b, "PNG")
    return b.getvalue()


class Mealie(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer " + TOKEN:
            self.send_response(401)
            self.end_headers()
            return
        if self.path.startswith("/api/recipes?"):
            seite = 1 if "page=1&" in self.path else 2
            items = [{"slug": "linsen-dal"}] if seite == 1 else [{"slug": "pfannkuchen"}]
            body = json.dumps({"items": items, "total_pages": 2}).encode()
        elif self.path.startswith("/api/recipes/"):
            body = json.dumps(REZEPTE[self.path.rsplit("/", 1)[1]]).encode()
        elif self.path.startswith("/api/media/"):
            body = _png()
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)


class Umstieg(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Mealie)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        db.neu_verbinden(":memory:")
        mealie.stand.update(laeuft=False, fertig=False)

    def _warten(self):
        for _i in range(100):
            if mealie.stand["fertig"]:
                return
            time.sleep(0.05)
        self.fail("Übernahme wurde nicht fertig")

    def test_uebernahme_und_nochmal(self):
        mealie.starten(self.url, TOKEN, "Alex Example")
        self._warten()
        self.assertEqual((mealie.stand["neu"], mealie.stand["schon"], mealie.stand["fehler"]), (2, 0, []))
        r = db.eins("SELECT * FROM rezepte WHERE mealie_slug='linsen-dal'")
        self.assertEqual(json.loads(r["zutaten"]), ["200 g rote Linsen", "1 Dose Kokosmilch"])
        self.assertEqual((r["portionen"], r["minuten"], r["quelle"]), (4, 45, "https://example.org/dal"))
        p = db.eins("SELECT * FROM rezepte WHERE mealie_slug='pfannkuchen'")
        self.assertEqual((p["portionen"], p["minuten"]), (3, 70))
        mealie.starten(self.url, TOKEN, "Alex Example")          # again: nothing twice
        self._warten()
        self.assertEqual((mealie.stand["neu"], mealie.stand["schon"]), (0, 2))
        self.assertEqual(db.eins("SELECT COUNT(*) n FROM rezepte")["n"], 2)

    def test_falscher_schluessel(self):
        mealie.starten(self.url, "falsch", "Alex Example")
        self._warten()
        self.assertIn("Mealie ließ sich nicht lesen", mealie.stand["text"])

    def test_eingaben_pruefen(self):
        with self.assertRaises(ValueError):
            mealie.zugang("ftp://x", "t")
        with self.assertRaises(ValueError):
            mealie.zugang("", "t")
        with self.assertRaises(ValueError):            # no token and no HA integration
            mealie.zugang(self.url, "")


if __name__ == "__main__":
    unittest.main()
