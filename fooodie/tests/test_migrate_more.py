# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""migrate: the cases test_migrate.py does not reach – both old and new table present, a failing migration is rolled
back, unreadable files and folders, settings where the current name wins."""
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import migrate


class Database(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(migrate, "_log")
        p.start()
        self.addCleanup(p.stop)

    def test_old_and_new_table(self):
        con = sqlite3.connect(":memory:", isolation_level=None)
        con.execute("CREATE TABLE rezepte (id INTEGER PRIMARY KEY, titel TEXT)")
        con.execute("CREATE TABLE recipes (id INTEGER PRIMARY KEY, title TEXT)")
        con.execute("INSERT INTO recipes (title) VALUES ('neu')")
        con.execute("CREATE TABLE bewertungen (rezept_id INTEGER)")
        con.execute("CREATE TABLE ratings (recipe_id INTEGER)")              # empty: replaced by the old one
        self.assertTrue(migrate.database(con))
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("rezepte", tables)                                    # new one not empty: left unchanged
        self.assertNotIn("bewertungen", tables)

    def test_failure_is_rolled_back(self):
        con = sqlite3.connect(":memory:", isolation_level=None)
        con.execute("CREATE TABLE rezepte (id INTEGER PRIMARY KEY, titel TEXT)")
        con.execute("CREATE TABLE erinnert (wer TEXT, name TEXT, wert TEXT)")
        with mock.patch.object(migrate, "_columns", side_effect=sqlite3.OperationalError("disk")):
            self.assertRaises(sqlite3.OperationalError, migrate.database, con)
        self.assertIn("rezepte", {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")})

    def test_remembered_view_with_broken_value(self):
        con = sqlite3.connect(":memory:", isolation_level=None)
        con.execute("CREATE TABLE rezepte (id INTEGER PRIMARY KEY, titel TEXT)")
        con.execute("CREATE TABLE remembered (who TEXT, name TEXT, value TEXT)")
        con.execute("INSERT INTO remembered VALUES ('a', 'view', '{broken'), ('b', 'view', '\"woche\"'), ('c', 'view', '\"x\"')")
        migrate.database(con)
        self.assertEqual(con.execute("SELECT value FROM remembered WHERE who='b'").fetchone()[0], '"week"')
        self.assertEqual(migrate.old_key_hashes(sqlite3.connect(":memory:")), 0)


class Settings(unittest.TestCase):
    def test_current_name_wins(self):
        self.assertEqual(migrate.settings_dict("x"), "x")
        self.assertEqual(migrate.settings_dict({"tage": 5, "days": 7}), {"days": 7})
        self.assertEqual(migrate.assist_dict([1]), [1])


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_mig_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(migrate, "_log")
        p.start()
        self.addCleanup(p.stop)

    def test_unreadable_things_are_skipped(self):
        migrate._thumbnails(os.path.join(self.tmp, "missing"))
        bad = os.path.join(self.tmp, "x.json")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("{broken")
        migrate._rewrite_json(bad, lambda d: d)
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": ""}):
            migrate.files()                                                  # on a PC: never /data
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch("os.path.isdir", return_value=False):
            migrate.files()
        migrate.files(self.tmp)                                              # no languages folder
        migrate.nas(None)
        migrate.nas(self.tmp)                                                # no backup folder

    def test_settings_file_is_copied_and_converted(self):
        with open(os.path.join(self.tmp, "einstellungen.json"), "w", encoding="utf-8") as f:
            json.dump({"tage": 5}, f)
        migrate.files(self.tmp)
        with open(os.path.join(self.tmp, "settings.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"days": 5})

    def test_file_held_open_for_a_moment(self):
        # Windows: a virus scanner holds the just copied settings.json open – os.replace fails once (flaky test before)
        real = os.replace
        calls = []

        def replace(a, b):
            calls.append(a)
            if len(calls) == 1:
                raise PermissionError(13, "in use")
            return real(a, b)
        with open(os.path.join(self.tmp, "einstellungen.json"), "w", encoding="utf-8") as f:
            json.dump({"tage": 5}, f)
        with mock.patch("os.replace", side_effect=replace), mock.patch("time.sleep"):
            migrate.files(self.tmp)
        # the held file is tried again (a real virus scanner may hold it once more: then a third try, also fine)
        self.assertGreaterEqual(len(calls), 2)
        self.assertEqual(calls[1], calls[0])
        with open(os.path.join(self.tmp, "settings.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"days": 5})
        with mock.patch("os.replace", side_effect=PermissionError(13, "in use")), mock.patch("time.sleep"):
            with self.assertRaises(PermissionError):           # held open for good: the error stays visible
                migrate._replace(os.path.join(self.tmp, "x"), os.path.join(self.tmp, "y"))


if __name__ == "__main__":
    unittest.main()
