# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A new suggestion, allergy, package, note … never gets the number of a deleted one that a page may still show."""
import contextlib
import io
import os
import pathlib
import re
import shutil
import sqlite3
import tempfile
import time
import unittest
from unittest import mock

import db
import pantry
import plan
import preferences
import recipe_import
import server
from tests.test_plan_more import A, B, Base, day_in

ALL = set(db.NUMBERS_ONCE)
OLD_SCHEMA = re.sub(r"(CREATE TABLE IF NOT EXISTS (?:%s) \(\s*id INTEGER PRIMARY KEY) AUTOINCREMENT"
                    % "|".join(ALL), r"\1",
                    db.SCHEMA + pantry.SCHEMA)
TABLES = (*sorted(ALL), "recipes", "votes", "plans", "approvals", "ratings", "courses", "recipe_tags")


def kept(c):
    """The tables that never give a number twice."""
    return {table for table in ALL if db._numbers_kept(c, table)}


def content(c):
    return {table: [tuple(r) for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % table)] for table in TABLES}


def indexes(c):
    return sorted(tuple(r) for r in c.execute("SELECT name, sql FROM sqlite_master WHERE type='index' "
                                              "AND tbl_name IN ('%s')" % "','".join(ALL)))


class NewSuggestion(Base):
    def test_the_number_of_a_withdrawn_one_is_not_given_again(self):
        old = plan.suggest(day_in(1), self.curry, A)
        plan.withdraw(old, A)
        new = plan.suggest(day_in(1), self.dal, A)
        self.assertGreater(new, old)
        with self.assertRaises(plan.Error):                     # from a page that still shows the withdrawn dish
            plan.vote(old, B, "yes")
        self.assertIsNone(db.one("SELECT 1 FROM votes WHERE who=?", B))


class OldView(Base):
    """A second device still shows the newest entry, which is deleted meanwhile; then a new one is made."""
    def setUp(self):
        super().setUp()
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        key = mock.patch.object(preferences, "KEY", os.path.join(folder, "v.key"))
        key.start()
        self.addCleanup(key.stop)

    def test_a_new_allergy_is_not_deleted(self):
        old = preferences.enter(A, "allergy", "Kiwi")
        preferences.delete(A, old)
        new = preferences.enter(A, "allergy", "Sesam")
        preferences.delete(A, old)
        self.assertEqual([(v["id"], v["value"]) for v in preferences.owned(A)], [(new, "Sesam")])

    def test_no_table_gives_a_number_twice(self):
        pantry.setup()
        row = {"suggestions": "(date, recipe_id) VALUES ('2026-12-24', 1)", "preferences": "(who) VALUES ('Anna')",
               "stock": "(ingredient) VALUES ('milk')", "comments": "(recipe_id, text) VALUES (1, 'good')",
               "filter": "(name) VALUES ('fast')",
               "activities": "(name) VALUES ('out')", "api_keys": "(name) VALUES ('tablet')"}
        self.assertEqual(set(row), ALL)
        for table, values in row.items():
            with self.subTest(table):
                old = db.run("INSERT INTO %s %s" % (table, values))
                db.run("DELETE FROM %s WHERE id=?" % table, old)
                self.assertGreater(db.run("INSERT INTO %s %s" % (table, values)), old)


class OlderDatabase(unittest.TestCase):
    def setUp(self):
        for name, value in (("IMAGES", None), ("nas_images", mock.Mock(return_value=None))):
            patched = mock.patch.object(recipe_import, name, value)
            patched.start()
            self.addCleanup(patched.stop)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        self.path = os.path.join(folder, "fooodie.db")
        self.copy = self.path + db.COPY_SUFFIX
        with contextlib.closing(sqlite3.connect(self.path, isolation_level=None)) as c:
            c.executescript(OLD_SCHEMA)
            with mock.patch.object(db, "_numbers_once"):               # as 0.9.3.7 leaves it
                db._upgrade(c)
            c.execute("INSERT INTO recipes (id, title) VALUES (1, 'Dal'), (2, 'Curry')")
            c.execute("INSERT INTO suggestions (id, date, recipe_id, author, ts, source, plan_id, note, fixed) VALUES "
                      "(3, '2026-12-24', 1, 'Anna', 1.5, 'plan', 1, 'gern', NULL), "
                      "(8, '2026-12-25', 2, 'Ben', 2, NULL, NULL, NULL, 'Anna')")
            c.execute("INSERT INTO votes VALUES (3, 'Ben', 'yes', 1), (8, 'Anna', 'no', 2), (12, 'Ben', 'yes', 3)")
            c.execute("INSERT INTO plans (id, kind) VALUES (1, 'manual')")
            c.execute("INSERT INTO approvals VALUES (1, 'Ben', 1)")
            c.execute("INSERT INTO preferences VALUES (4, 'Anna', 'allergy', 'secret', 1.5), "
                      "(9, 'Ben', NULL, NULL, NULL)")
            c.execute("INSERT INTO stock (id, ingredient, amount, unit) VALUES (5, 'milk', 1.5, 'l')")
            c.execute("INSERT INTO comments VALUES (6, 1, 'Anna', 'less salt', 2, 1)")
            c.execute("INSERT INTO filter (id, name, rule) VALUES (7, 'fast', '{}')")
            c.execute("INSERT INTO recipe_tags VALUES (1, 7, 1, 'manual', 1), (1, 20, 1, 'ai', 1)")
            c.execute("INSERT INTO activities (id, name, frequency) VALUES (2, 'eating out', 0.5)")
            c.execute("INSERT INTO api_keys (id, name, hash, who) VALUES (3, 'tablet', 'abc', 'Anna')")
            self.before, self.indexes = content(c), indexes(c)

    def start(self):
        """The app starts with this database; what it prints is in self.said."""
        out = io.StringIO()
        with mock.patch.multiple(db, PATH=self.path, _con=None), contextlib.redirect_stdout(out):
            c = db.con()
        self.addCleanup(c.close)
        self.said = out.getvalue()
        return c

    def test_the_same_rows_numbers_and_indexes(self):
        c = self.start()
        self.assertEqual(ALL, kept(c))
        self.assertEqual(content(c), self.before)
        self.assertEqual(indexes(c), self.indexes)
        self.assertIn("sqlite_autoindex_api_keys_1", dict(self.indexes))
        with self.assertRaises(sqlite3.IntegrityError):                       # the same key twice
            c.execute("INSERT INTO api_keys (hash) VALUES ('abc')")
        self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        c.execute("INSERT INTO suggestions (date, recipe_id) VALUES ('2026-12-26', 1)")
        c.execute("INSERT INTO filter (name) VALUES ('cheap')")
        # above the vote on a suggestion, and the mark of a filter, that is gone, and what was deleted without a trace
        given = [c.execute("SELECT MAX(id) FROM " + table).fetchone()[0] for table in ("suggestions", "filter")]
        self.assertEqual(given, [13 + db.NUMBERS_GAP, 21 + db.NUMBERS_GAP])

    def test_a_pantry_never_used(self):
        with contextlib.closing(sqlite3.connect(self.path)) as c:
            c.execute("DROP TABLE stock")
        c = self.start()
        self.assertEqual({t for t in ALL - {"stock"} if db._numbers_kept(c, t)}, ALL - {"stock"})
        c.executescript(pantry.SCHEMA)
        self.assertEqual(kept(c), ALL)

    def test_only_what_is_still_missing(self):
        """A database that has its suggestions built again already."""
        with contextlib.closing(sqlite3.connect(self.path, isolation_level=None)) as c:
            db._keep_numbers(c, "suggestions")
        with mock.patch.object(db, "_keep_numbers", wraps=db._keep_numbers) as built:
            c = self.start()
        self.assertEqual({call.args[1] for call in built.call_args_list}, ALL - {"suggestions"})
        self.assertEqual((kept(c), content(c)), (ALL, self.before))

    def test_a_copy_is_made_before(self):
        self.start()
        with contextlib.closing(sqlite3.connect(self.copy)) as copy:
            self.assertEqual(kept(copy), set())
            self.assertEqual(content(copy), self.before)
        self.assertIn("copied to " + self.copy, self.said)
        self.assertEqual([name for name in os.listdir(os.path.dirname(self.path)) if ".part" in name], [])

    def test_the_copy_stays_out_of_backups(self):
        """Home Assistant matches each pattern with the whole path of a file (PurePath.match)."""
        with open(os.path.join(os.path.dirname(db.__file__), "config.yaml"), encoding="utf-8") as f:
            pattern = re.search(r'^backup_exclude:\n  - "(.+)"$', f.read(), re.MULTILINE).group(1)
        for name, out in (("fooodie.db", False), ("fooodie.db-wal", False), ("fooodie.db-shm", False),
                          ("fooodie.db" + db.COPY_SUFFIX, True),
                          ("fooodie.db" + db.COPY_SUFFIX + ".part", True)):
            self.assertEqual(pathlib.PurePosixPath("/data/" + name).match(pattern), out, name)

    def test_a_database_in_memory_has_no_copy(self):
        with contextlib.closing(sqlite3.connect(":memory:", isolation_level=None)) as c, \
                mock.patch.object(db, "_copy_made") as copied:
            c.executescript(OLD_SCHEMA)
            db._upgrade(c)
            self.assertEqual(ALL, kept(c))
        copied.assert_not_called()

    def test_a_second_start_changes_nothing(self):
        c, counters = self.start(), "SELECT name, seq FROM sqlite_sequence ORDER BY name"
        given = [tuple(row) for row in c.execute(counters)]
        c.close()
        made = os.stat(self.copy).st_mtime_ns
        c = self.start()
        self.assertEqual((content(c), self.said), (self.before, ""))
        self.assertEqual([tuple(row) for row in c.execute(counters)], given)            # the gap is left only once
        self.assertEqual(os.stat(self.copy).st_mtime_ns, made)

    def test_the_copy_goes_after_a_month(self):
        # with the hourly tidying, not at a start: an app can run for months
        c = self.start()
        # the copy lies next to the database itself, also when the name in the settings is only a link to it
        with mock.patch.multiple(db, PATH=self.path + "-link", _con=c), \
                mock.patch.object(recipe_import, "IMAGES", ""), \
                mock.patch.object(server.time, "sleep", side_effect=SystemExit):
            for copy in (self.copy, self.copy + ".part"):         # .part: a copy that could not get its name yet
                with open(copy, "ab"):
                    pass
                for days, there in ((29, True), (31, False), (31, False)):
                    if os.path.exists(copy):
                        os.utime(copy, (time.time() - days * 86400,) * 2)
                    self.assertRaises(SystemExit, server.nas_care)
                    self.assertEqual(os.path.exists(copy), there)

    def untouched(self, c):
        self.assertFalse(c.in_transaction)
        self.assertEqual(kept(c), set())
        self.assertEqual((content(c), indexes(c)), (self.before, self.indexes))
        self.assertIsNone(c.execute("SELECT 1 FROM sqlite_master WHERE name LIKE '%@_new' ESCAPE '@'").fetchone())
        self.assertIn("at the next start", self.said)
        self.assertEqual([n for n in os.listdir(os.path.dirname(self.path)) if "before-rebuild" in n], [])
        c.close()
        self.assertEqual(ALL, kept(self.start()))                     # the next start does it

    def copying_fails(self, error):
        connect = sqlite3.connect

        class Full(sqlite3.Connection):
            def backup(self, *a, **k):
                raise sqlite3.OperationalError(error)
        return mock.patch.object(db.sqlite3, "connect", lambda path, **k: connect(path, factory=Full, **k))

    def test_no_room_for_a_copy(self):
        with open(self.copy + ".part", "wb") as f:       # from a start that was cut off: it goes first
            f.write(b"half a copy")
        with mock.patch.object(recipe_import, "free_mb", return_value=64), self.copying_fails("begun"):
            c = self.start()
        self.assertNotIn("begun", self.said)
        self.assertIn("not enough free space", self.said)
        self.untouched(c)

    def test_the_disk_gets_full(self):
        with self.copying_fails("database or disk is full"):
            c = self.start()
        self.untouched(c)

    def test_the_copy_gets_its_name_at_the_next_start(self):
        with mock.patch.object(db.os, "replace", side_effect=OSError("in use")):
            self.assertEqual(ALL, kept(self.start()))
        self.assertTrue(os.path.exists(self.copy + ".part"))
        self.assertNotIn("copied to", self.said)
        self.assertIn(self.copy + ".part until the next start", self.said)
        self.test_a_copy_is_made_before()

    def test_what_a_start_cut_off_left_behind(self):
        with open(self.copy + ".part", "wb") as f:
            f.write(b"half a copy")
        self.assertEqual(ALL, kept(self.start()))
        self.assertTrue(os.path.exists(self.copy))
        self.assertFalse(os.path.exists(self.copy + ".part"))

    def test_a_new_database_has_no_copy(self):
        os.remove(self.path)
        c = self.start()
        c.executescript(pantry.SCHEMA)
        self.assertEqual(ALL, kept(c))
        self.assertFalse(os.path.exists(self.copy))

    def test_a_copy_that_cannot_be_read(self):
        connect = sqlite3.connect

        class Damaged(sqlite3.Connection):
            def execute(self, sql, *a):
                return super().execute("SELECT 'page 3 is damaged'" if sql == "PRAGMA quick_check" else sql, *a)
        with mock.patch.object(db.sqlite3, "connect", lambda path, **k: connect(path, factory=Damaged, **k)):
            c = self.start()
        self.assertIn("page 3 is damaged", self.said)
        self.untouched(c)

    def test_an_error_at_the_last_step(self):
        counter_above = db._counter_above

        def fail(c, table, ids):
            if table == list(db.NUMBERS_ONCE)[-1]:
                raise MemoryError("out of memory")              # neither an OSError nor one of SQLite's
            counter_above(c, table, ids)
        with mock.patch.object(db, "_counter_above", fail):
            c = self.start()
        self.untouched(c)

    def test_an_earlier_copy_outlives_an_error(self):
        # the way back from an earlier rebuild: it stays, whether the new copy fails or the rebuild after it
        with open(self.copy, "wb") as f:
            f.write(b"before the earlier rebuild")
        connect, left = sqlite3.connect, ["RELEASE numbers_once"]

        class NotStored(sqlite3.Connection):
            def execute(self, sql, *a):
                if sql in left:
                    left.remove(sql)               # only the first time: the one after the rollback works
                    raise sqlite3.OperationalError("disk I/O error")
                return super().execute(sql, *a)
        for broken in (self.copying_fails("database or disk is full"),
                       mock.patch.object(db.sqlite3, "connect",
                                         lambda path, **k: connect(path, factory=NotStored, **k)),
                       mock.patch.object(db, "_keep_numbers", side_effect=MemoryError("out of memory"))):
            with self.subTest(broken.attribute):
                with broken:
                    c = self.start()
                self.assertEqual(kept(c), set())
                self.assertIn("at the next start", self.said)
                c.close()
                with open(self.copy, "rb") as f:
                    self.assertEqual(f.read(), b"before the earlier rebuild")
                self.assertFalse(os.path.exists(self.copy + ".part"))
        self.assertEqual(left, [])
        self.test_a_copy_is_made_before()                     # only a rebuild that worked puts a new one in its place

    def test_an_error_that_cannot_be_undone(self):
        # a transaction left open would lose everything entered afterwards: this start fails, the next one is clean
        class Broken(sqlite3.Connection):
            def execute(self, sql, *a):
                if sql.startswith(("ROLLBACK TO numbers_once", "DROP TABLE suggestions")):
                    raise sqlite3.OperationalError("disk I/O error")
                return super().execute(sql, *a)
        connect = sqlite3.connect
        with mock.patch.object(db.sqlite3, "connect", lambda path, **k: connect(path, factory=Broken, **k)), \
                self.assertRaisesRegex(sqlite3.OperationalError, "disk I/O"):
            self.start()
        c = self.start()
        self.assertEqual(ALL, kept(c))
        self.assertEqual(content(c), self.before)


if __name__ == "__main__":
    unittest.main()
