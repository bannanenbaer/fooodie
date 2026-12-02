# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import os
import sys
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["FOOODIE_LOCAL_TEST"] = "1"   # requests from 127.0.0.1 count as local only in tests
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"
import db as db  # noqa: E402
import server  # noqa: E402


class ImportList(unittest.TestCase):
    def test_list(self):
        db.reconnect(":memory:")
        db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,?,?,?)", "https://a", "Alex Example", "done", 1.0, 0)
        db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,?,?,?)", "https://b", "Alex Example", "waiting", 2.0, 0)
        h = server.Handler.__new__(server.Handler) if hasattr(server, "Handler") else None
        cls = [c for c in vars(server).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        r = h._api("GET", "/import", {}, {})
        self.assertEqual([j["url"] for j in r["imports"]], ["https://b", "https://a"])
        self.assertEqual(len(r["running"]), 1)

    def test_duplicate(self):
        db.reconnect(":memory:")
        db.run("INSERT INTO recipes (title, source, status) VALUES (?,?,?)", "Pfeffer", "https://x.de/r", "ok")
        cls = [c for c in vars(server).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        server.api._imports.put = lambda j: None
        h._safe_who = "Alex Example"
        r = h._api("POST", "/import", {}, {"url": "https://x.de/r", "who": "Alex Example"})
        self.assertEqual(r["already_there"]["title"], "Pfeffer")
        h._safe_who = "Alex Example"
        r = h._api("POST", "/import", {}, {"url": "https://x.de/r", "anyway": True, "who": "Alex Example"})
        self.assertIn("job", r)

    def test_delete(self):
        import plan
        db.reconnect(":memory:")
        rid = db.run("INSERT INTO recipes (title, source, status) VALUES (?,?,?)", "Doppelt", "https://x.de/d", "ok")
        db.run("INSERT INTO ratings (recipe_id, who, date, stars, ts) VALUES (?,?,?,?,?)", rid, "Alex Example", "2026-01-01", 5, 1.0)
        cls = [c for c in vars(server).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        plan.admins = lambda: ["Alex Example"]
        with self.assertRaises(plan.Error):
            h._safe_who = "Sam Example"
            h._api("POST", "/recipe/%d/delete" % rid, {}, {"who": "Sam Example"})
        db.run("INSERT INTO suggestions (date, recipe_id) VALUES (?,?)", "2099-01-01", rid)
        with self.assertRaises(plan.Error):
            h._safe_who = "Alex Example"
            h._api("POST", "/recipe/%d/delete" % rid, {}, {"who": "Alex Example"})
        db.run("DELETE FROM suggestions")
        h._safe_who = "Alex Example"
        h._api("POST", "/recipe/%d/delete" % rid, {}, {"who": "Alex Example"})
        self.assertIsNone(db.one("SELECT id FROM recipes WHERE id=?", rid))
        self.assertIsNone(db.one("SELECT 1 x FROM ratings WHERE recipe_id=?", rid))


if __name__ == "__main__":
    unittest.main()
