# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import os
import sys
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
import ingredients as z  # noqa: E402


class Groups(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(z.groups_normal(["Für das Gulasch:", "750 g Pilze", "##Rösti", "2 Eier", "Zum Garnieren:"]),
                         ["## Für das Gulasch", "750 g Pilze", "## Rösti", "2 Eier"])
        self.assertEqual(z.groups_normal(["2 EL Öl", "Salz, Pfeffer"]), ["2 EL Öl", "Salz, Pfeffer"])

    def test_no_ingredient(self):
        self.assertEqual(z.split("## Für die Rösti"), [])
        self.assertEqual(z.step_mapping(["## Rösti", "2 Eier"], ["Die Eier verquirlen."]), [[1]])

    def test_insert_same_count(self):
        ld = ["750 g Pilze", "0.5 Bund Petersilie", "2 Möhren", "2 Eier"]
        page = ["## Für das Gulasch", "750 g Pilze", "½ Bund Petersilie", "## Für die Rösti", "2 Möhren", "2 Eier"]
        self.assertEqual(z.groups_insert(ld, page),
                         ["## Für das Gulasch", "750 g Pilze", "0.5 Bund Petersilie", "## Für die Rösti", "2 Möhren", "2 Eier"])

    def test_insert_search(self):
        ld = ["750 g Pilze", "1 Zwiebel", "2 Möhren", "2 Eier", "Salz"]
        page = ["## Gulasch", "750 g Pilze", "1 Zwiebel", "## Rösti", "2 Möhren", "2 Eier"]
        self.assertEqual(z.groups_insert(ld, page), ["## Gulasch", "750 g Pilze", "1 Zwiebel", "## Rösti", "2 Möhren", "2 Eier", "Salz"])

    def test_unclear_stays(self):
        ld = ["a", "b"]
        self.assertEqual(z.groups_insert(ld, ["## X", "c", "## Y", "d", "e"]), ld)
        self.assertEqual(z.groups_insert(ld, ["## X", "a", "b"]), ld)


class Uppercase(unittest.TestCase):
    def test_new_fetch(self):
        import json
        import db as db
        import server
        db.reconnect(":memory:")
        a = db.run("INSERT INTO recipes (title, ingredients, status, groups_checked) VALUES (?,?,?,?)", "A",
                  json.dumps(["## HEFETEIG", "500 g Mehl", "## ZUM BELEGEN", "200 g Käse"]), "ok", 1)
        b = db.run("INSERT INTO recipes (title, ingredients, status, groups_checked) VALUES (?,?,?,?)", "B",
                  json.dumps(["## Für die Soße", "200 g Sahne", "## Rösti", "2 Eier"]), "ok", 1)
        old = server.time.sleep
        server.time.sleep = lambda s: (_ for _ in ()).throw(SystemExit)      # stop after the clean-up
        try:
            with self.assertRaises(SystemExit):
                server.api.groups_catch_up()
        finally:
            server.time.sleep = old
        ra, rb = db.one("SELECT * FROM recipes WHERE id=?", a), db.one("SELECT * FROM recipes WHERE id=?", b)
        self.assertEqual(json.loads(ra["ingredients"]), ["500 g Mehl", "200 g Käse"])
        self.assertIsNone(ra["groups_checked"])
        self.assertEqual(rb["groups_checked"], 1)


if __name__ == "__main__":
    unittest.main()
