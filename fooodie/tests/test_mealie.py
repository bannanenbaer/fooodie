# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Switch from Mealie: recipes are copied from a (fake) Mealie REST API, again without duplicates."""
import io
import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import db as db
import mealie
import recipe_import

os.environ["FOOODIE_IMAGES"] = os.path.join(os.path.dirname(__file__), "_images_mealie")

TOKEN = "secret"
RECIPES = {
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
            page = 1 if "page=1&" in self.path else 2
            items = [{"slug": "linsen-dal"}] if page == 1 else [{"slug": "pfannkuchen"}]
            body = json.dumps({"items": items, "total_pages": 2}).encode()
        elif self.path.startswith("/api/recipes/"):
            body = json.dumps(RECIPES[self.path.rsplit("/", 1)[1]]).encode()
        elif self.path.startswith("/api/media/"):
            body = _png()
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)


class Switch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Mealie)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        db.reconnect(":memory:")
        mealie.state.update(running=False, done=False)
        folder = tempfile.TemporaryDirectory()               # the pictures of the recipes: never into /data
        self.addCleanup(folder.cleanup)
        images = mock.patch.object(recipe_import, "IMAGES", folder.name)
        images.start()
        self.addCleanup(images.stop)

    def _wait(self):
        for _i in range(100):
            if mealie.state["done"]:
                return
            time.sleep(0.05)
        self.fail("Übernahme wurde nicht fertig")

    def test_takeover_and_again(self):
        mealie.launch(self.url, TOKEN, "Alex Example")
        self._wait()
        self.assertEqual((mealie.state["new"], mealie.state["already"], mealie.state["error"]), (2, 0, []))
        r = db.one("SELECT * FROM recipes WHERE mealie_slug='linsen-dal'")
        self.assertEqual(json.loads(r["ingredients"]), ["200 g rote Linsen", "1 Dose Kokosmilch"])
        self.assertEqual((r["servings"], r["minutes"], r["source"]), (4, 45, "https://example.org/dal"))
        p = db.one("SELECT * FROM recipes WHERE mealie_slug='pfannkuchen'")
        self.assertEqual((p["servings"], p["minutes"]), (3, 70))
        mealie.launch(self.url, TOKEN, "Alex Example")          # again: nothing twice
        self._wait()
        self.assertEqual((mealie.state["new"], mealie.state["already"]), (0, 2))
        self.assertEqual(db.one("SELECT COUNT(*) n FROM recipes")["n"], 2)

    def test_more_than_a_recipe_keeps(self):
        """The end of a very long ingredient is not stored: the recipe says that something is missing."""
        long = {**RECIPES["pfannkuchen"], "recipeIngredient": [{"display": "250 g Mehl, " * 30 + "50 g Erdnüsse"}]}
        with mock.patch.dict(RECIPES, pfannkuchen=long):
            mealie.launch(self.url, TOKEN, "Alex Example")
            self._wait()
        self.assertEqual({r["mealie_slug"]: r["read_partly"] for r in db.rows("SELECT * FROM recipes")},
                         {"linsen-dal": None, "pfannkuchen": "length"})

    def test_wrong_key(self):
        mealie.launch(self.url, "wrong", "Alex Example")
        self._wait()
        self.assertIn("Mealie ließ sich nicht lesen", mealie.state["text"])

    def test_inputs_check(self):
        with self.assertRaises(ValueError):
            mealie.access("ftp://x", "t")
        with self.assertRaises(ValueError):
            mealie.access("", "t")
        with self.assertRaises(ValueError):            # no token and no HA integration
            mealie.access(self.url, "")


if __name__ == "__main__":
    unittest.main()
