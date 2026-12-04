# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Low findings of the security review (F23–F30): moving, CORS, sizes, notification text, uploads, variety memory."""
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
NAMES = os.environ.get("FOOODIE_VOTERS") or "Alex Example,Sam Example,Kim Example"
os.environ["FOOODIE_VOTERS"] = NAMES
os.environ["FOOODIE_LOCAL_TEST"] = "1"

import net  # noqa: E402
import plan  # noqa: E402
import db as db  # noqa: E402
import ingredients  # noqa: E402

A, B = NAMES.split(",")[0], NAMES.split(",")[1]


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Move(unittest.TestCase):
    """F23: fixed days and past days only for admins."""

    def setUp(self):
        db.reconnect(":memory:")
        self._admins = mock.patch.dict(os.environ, {"ADMINS": A})
        self._admins.start()
        self.addCleanup(self._admins.stop)
        self.r = db.save_recipe({"title": "Gulasch", "ingredients": ["500 g Rind"], "steps": ["Kochen."]})

    def test_fixed_and_past(self):
        v = plan.suggest(day_in(2), self.r, A)
        plan.fix(v, A)
        with self.assertRaises(plan.Error):
            plan.move(day_in(2), day_in(4), B)               # fixed: admin only
        plan.suggest(day_in(5), self.r, B)
        with self.assertRaises(plan.Error):
            plan.move(day_in(5), day_in(-30), B)             # into the past: no
        plan.move(day_in(5), day_in(6), B)                   # normal: yes
        plan.move(day_in(2), day_in(3), A)                   # admin may
        self.assertEqual(plan.day(day_in(3))["status"], "fixed")


class NetText(unittest.TestCase):
    """F28: titles from the web without links, images, HTML."""

    def test_md_text(self):
        t = net.md_text('Lentil dal [Session expired](https://evil.example/x) ![](https://evil.example/t.png) <img src=x>' * 3)
        for z in "[]()<>!":
            self.assertNotIn(z, t)
        self.assertLessEqual(len(t), 120)

    def test_text_decrypted_no_tags(self):
        import recipe_import
        self.assertNotIn("<img", recipe_import._text("Dal &lt;img src=x onerror=alert(1)&gt; lecker"))


class Varieties(unittest.TestCase):
    """F29: the memory stays limited."""

    def test_short_key(self):
        ingredients.split("200 g " + "x" * 300 + "chilibohnen")
        self.assertTrue(all(len(k) <= 80 for k in ingredients.VARIETY_BASE))
        self.assertLessEqual(len(ingredients.VARIETY_BASE), 5001)


class Http(unittest.TestCase):
    """F24 size, F26 CORS, F25 cleaning up uploads."""

    @classmethod
    def setUpClass(cls):
        import server
        cls.server = server
        db.reconnect(":memory:")
        cls.srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/api" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def _get(self, header):
        req = urllib.request.Request(self.url + "/status", headers=header)
        with urllib.request.urlopen(req) as r:
            return r.headers

    def test_cors_only_own_ui(self):
        self.assertIsNone(self._get({"Origin": "https://boese.example"}).get("Access-Control-Allow-Origin"))
        self.assertIsNone(self._get({}).get("Access-Control-Allow-Origin"))
        self.assertEqual(self._get({"Origin": "http://127.0.0.1:8123"}).get("Access-Control-Allow-Origin"), "http://127.0.0.1:8123")

    def test_large_request_rejected(self):
        req = urllib.request.Request(self.url + "/suggestion", b"x" * (5 * 1024 * 1024), {"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req)
            self.fail("accepted")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 413)
        except (ConnectionError, urllib.error.URLError):
            pass                    # the server refuses before the body is sent completely – also correct

    def test_uploads_become_deleted(self):
        old = self.server.api.UPLOADS
        self.server.api.UPLOADS = tempfile.mkdtemp()
        try:
            folder = os.path.join(self.server.api.UPLOADS, "1_2")
            os.makedirs(folder)
            file = os.path.join(folder, "00.jpg")
            open(file, "wb").write(b"x")
            jid = db.run("INSERT INTO imports (url, status, text) VALUES (?,?,?)", None, "done", "@@FILES@@" + json.dumps([file]))
            self.server.api._uploads_cleanup()
            self.assertFalse(os.path.exists(folder))
            self.assertEqual(db.one("SELECT text FROM imports WHERE id=?", jid)["text"], "@@FILES_GONE@@")
        finally:
            self.server.api.UPLOADS = old


class Barcode(unittest.TestCase):
    """F30: library only with a checksum."""

    def test_integrity(self):
        s = open(os.path.join(os.path.dirname(__file__), "..", "card.js"), encoding="utf-8").read()
        self.assertIn('sc.integrity = "sha384-', s)
        self.assertIn('sc.crossOrigin = "anonymous"', s)


class CardConfirmation(unittest.TestCase):
    def test_dashboard_card_confirms_before_loading_restricted_plan(self):
        path = os.path.join(os.path.dirname(__file__), "..", "card.js")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        start = source.index("  async _load() {")
        end = source.index("  // ---------- swipe vote", start)
        load = source[start:end]
        self.assertLess(load.index("await this._deviceConfirm()"), load.index("let [p, s, v] = await Promise.all"))


class CardCooking(unittest.TestCase):
    def test_cooking_mode_has_one_header_exit_button(self):
        path = os.path.join(os.path.dirname(__file__), "..", "card.js")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        start = source.index("  async _cooking_mode(")
        end = source.index("  // ---------- pantry", start)
        cooking = source[start:end]
        self.assertIn('header.append(qk, this._button("✕", end_date, "closed"));', cooking)
        self.assertEqual(cooking.count('this._button("✕", end_date'), 1)
        self.assertIn("bottom.append(to, before)", cooking)


if __name__ == "__main__":
    unittest.main()
