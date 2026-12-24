# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recipe ids are never handed out twice (follow-up of scan 2026-12-19 F24): without AUTOINCREMENT SQLite gave a new
recipe the id of the newest deleted one, and with it the plan days, votes, tags, timers and imports still naming it."""
import os
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import db
import recipe_import
from tests.test_plan_more import A, Base, day_in

OLD_SCHEMA = db.SCHEMA.replace("id INTEGER PRIMARY KEY AUTOINCREMENT, title", "id INTEGER PRIMARY KEY, title")


def old_database():
    """A database as versions before the fix made it: recipes without AUTOINCREMENT, user_version 0."""
    c = sqlite3.connect(":memory:", isolation_level=None)
    c.row_factory = sqlite3.Row
    c.executescript(OLD_SCHEMA)
    return c


def autoincrement(c):
    return "AUTOINCREMENT" in c.execute("SELECT sql FROM sqlite_master WHERE name='recipes'").fetchone()[0]


class NewDatabase(Base):
    def test_the_id_of_a_deleted_recipe_is_not_given_again(self):
        db.run("INSERT INTO suggestions (date, recipe_id, author) VALUES (?,?,?)", day_in(-3), self.curry, A)
        db.run("DELETE FROM recipes WHERE id=?", self.curry)                 # the newest one: SQLite would reuse it
        new = db.save_recipe({"title": "Neu", "ingredients": ["1 Ei"], "steps": ["x"]})
        self.assertGreater(new, self.curry)
        self.assertIsNone(db.one("SELECT r.id FROM suggestions s JOIN recipes r ON r.id=s.recipe_id"))   # history: no recipe

    def test_a_new_database_starts_with_autoincrement(self):
        self.assertTrue(autoincrement(db.con()))
        self.assertEqual(db.con().execute("PRAGMA user_version").fetchone()[0], 3)


class OlderDatabase(unittest.TestCase):
    def setUp(self):
        # no picture folders unless a test makes them (other tests leave pictures in the shared one)
        for name, value in (("IMAGES", None), ("nas_images", mock.Mock(return_value=None))):
            p = mock.patch.object(recipe_import, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_built_again_with_the_same_rows_and_a_counter_above_every_mention(self):
        c = old_database()
        c.execute("INSERT INTO recipes (id, title, image, servings) VALUES (1, 'A', 2, 4), (3, 'C', 0, NULL)")
        c.execute("INSERT INTO suggestions (date, recipe_id) VALUES ('2026-01-01', 7)")    # a recipe deleted long ago
        c.execute("INSERT INTO timers (recipe_id, end_ts) VALUES (9, 1)")
        c.execute("INSERT INTO imports (url, recipe_id) VALUES ('x', 'x')")               # no number: not counted
        db._upgrade(c)
        self.assertTrue(autoincrement(c))
        self.assertEqual([tuple(r) for r in c.execute("SELECT id, title, image, servings FROM recipes ORDER BY id")],
                         [(1, "A", 2, 4), (3, "C", 0, None)])
        self.assertIn("step_images", {r[1] for r in c.execute("PRAGMA table_info(recipes)")})   # later columns kept
        self.assertTrue(c.execute("SELECT 1 FROM sqlite_master WHERE name='recipes_status'").fetchone())
        c.execute("INSERT INTO recipes (title) VALUES ('new')")
        new = c.execute("SELECT * FROM recipes WHERE title='new'").fetchone()
        self.assertEqual((new["id"], new["ingredients"], new["status"], new["image"]), (10, "[]", "ok", 0))   # defaults
        with self.assertRaises(sqlite3.IntegrityError):
            c.execute("INSERT INTO recipes (servings) VALUES (2)")              # the title stays required
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 3)
        c.execute("DELETE FROM recipes WHERE id=10")
        db._upgrade(c)                                                          # once only: the next start changes nothing
        c.execute("INSERT INTO recipes (title) VALUES ('next')")
        self.assertEqual(c.execute("SELECT id FROM recipes WHERE title='next'").fetchone()[0], 11)

    def test_an_empty_older_database(self):
        c = old_database()
        db._upgrade(c)
        c.execute("INSERT INTO recipes (title) VALUES ('first')")
        self.assertEqual(c.execute("SELECT id FROM recipes").fetchone()[0], 1)

    def test_all_or_nothing(self):
        # the rename fails (disk full, database busy): the old table is back as it was, and the next start tries again
        real = old_database()
        real.execute("INSERT INTO recipes (id, title) VALUES (5, 'E')")

        class Broken:
            in_transaction = property(lambda self: real.in_transaction)

            def execute(self, sql, *a):
                if sql.startswith("ALTER TABLE recipes_new"):
                    raise sqlite3.OperationalError("disk I/O error")
                return real.execute(sql, *a)
        with self.assertRaisesRegex(sqlite3.OperationalError, "disk"):
            db._upgrade(Broken())
        self.assertFalse(real.in_transaction)
        self.assertFalse(autoincrement(real))
        self.assertEqual([tuple(r) for r in real.execute("SELECT id, title FROM recipes")], [(5, "E")])
        self.assertEqual(real.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertIsNone(real.execute("SELECT 1 FROM sqlite_master WHERE name='recipes_new'").fetchone())
        db._upgrade(real)
        self.assertTrue(autoincrement(real))

    def test_the_old_table_stays_when_not_every_row_was_copied(self):
        real = old_database()
        real.execute("INSERT INTO recipes (id, title) VALUES (5, 'E'), (6, 'F')")

        class Short:
            in_transaction = property(lambda self: real.in_transaction)

            def execute(self, sql, *a):
                return real.execute(sql + (" WHERE id=5" if sql.startswith("INSERT INTO recipes_new") else ""), *a)
        with self.assertRaisesRegex(sqlite3.DatabaseError, "1 of 2 recipes copied"):
            db._upgrade(Short())
        self.assertFalse(autoincrement(real))
        self.assertEqual([tuple(r) for r in real.execute("SELECT id, title FROM recipes")], [(5, "E"), (6, "F")])
        self.assertIsNone(real.execute("SELECT 1 FROM sqlite_master WHERE name='recipes_new'").fetchone())

    def test_what_the_failed_update_to_0_9_3_4_left_behind(self):
        # AppArmor refused SQLite's temporary file at DROP TABLE: every earlier step is stored, this one not at all. In a
        # file, closed and opened again as at the next start, with plan, votes and stars (tools/upgrade_check.sh: for real)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        path = os.path.join(folder, "fooodie.db")
        c = sqlite3.connect(path, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(OLD_SCHEMA)
        for n in range(1, 101):
            c.execute("INSERT INTO recipes (id, title, image, steps) VALUES (?,?,1,?)", (n, "R%d" % n, "Rühren. " * 300))
        c.execute("INSERT INTO suggestions (id, date, recipe_id, author) VALUES (4, '2026-12-24', 77, 'Anna')")
        c.execute("INSERT INTO votes VALUES (4, 'Ben', 'yes', 1)")
        c.execute("INSERT INTO ratings VALUES (77, 'Ben', '2026-12-01', 5, 1)")
        tables = ("recipes", "suggestions", "votes", "ratings")

        class Refused:
            in_transaction = property(lambda self: c.in_transaction)

            def execute(self, sql, *a):
                if sql == "DROP TABLE recipes":
                    raise sqlite3.OperationalError("unable to open database file")
                return c.execute(sql, *a)
        for _start in range(3):                                        # again and again, as the watchdog did
            with self.assertRaisesRegex(sqlite3.OperationalError, "unable to open"):
                db._upgrade(Refused())
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 2)
        before = {t: c.execute("SELECT * FROM " + t).fetchall() for t in tables}
        self.assertEqual(len(before["recipes"]), 100)
        c.close()
        with mock.patch.multiple(db, PATH=path, _con=None):
            new = db.con()
            self.addCleanup(new.close)
            self.assertTrue(autoincrement(new))
            self.assertEqual({t: [tuple(r) for r in new.execute("SELECT * FROM " + t)] for t in tables}, before)
            self.assertEqual(new.execute("PRAGMA user_version").fetchone()[0], 3)

    def test_pictures_left_behind_count_too(self):
        # a deleted recipe whose pictures could not be removed (NAS offline): a new recipe does not take them over
        local, nas = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, local, True)
        self.addCleanup(shutil.rmtree, nas, True)
        for folder, name in ((local, "4.jpg"), (local, "15_small.jpg"), (nas, "21_s3.jpg"), (local, "99.png"),
                             (local, "x.jpg"), (local, "30_small.jpg.tmp"),
                             (nas, "99999999999999999999.jpg"), (nas, "1234567890.jpg")):      # no id: too long
            open(os.path.join(folder, name), "wb").close()
        c = old_database()
        with mock.patch.object(recipe_import, "IMAGES", local), mock.patch.object(recipe_import, "nas_images",
                                                                               return_value=nas):
            db._upgrade(c)
        c.execute("INSERT INTO recipes (title) VALUES ('new')")
        self.assertEqual(c.execute("SELECT id FROM recipes").fetchone()[0], 22)

    def test_a_nas_offline_at_the_migration_counts_once_it_is_back(self):
        # CodeRabbit on #191: the migration ran without the NAS; its pictures still reserve their ids at a later start
        nas = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, nas, True)
        open(os.path.join(nas, "8.jpg"), "wb").close()
        c = old_database()
        c.execute("INSERT INTO recipes (id, title) VALUES (1, 'A')")
        db._upgrade(c)                                                          # NAS offline (setUp)
        with mock.patch.object(recipe_import, "nas_images", return_value=nas):
            db._upgrade(c)                                                      # the next start: it is back
        c.execute("INSERT INTO recipes (title) VALUES ('new')")
        self.assertEqual(c.execute("SELECT MAX(id) FROM recipes").fetchone()[0], 9)

    def test_a_missing_picture_folder_is_no_error(self):
        c = old_database()
        with mock.patch.object(recipe_import, "IMAGES", os.path.join(tempfile.gettempdir(), "fooodie-none", "x")), \
                mock.patch.object(recipe_import, "nas_images", return_value=None):
            db._upgrade(c)
        self.assertTrue(autoincrement(c))

    def test_a_default_in_brackets_and_a_view(self):
        # table_info gives a bracketed default without its brackets; a view naming recipes does not stop the rename
        c = old_database()
        c.execute("ALTER TABLE recipes ADD COLUMN rank INTEGER DEFAULT (1+1)")
        c.execute("ALTER TABLE recipes ADD COLUMN note TEXT DEFAULT 'it''s'")
        c.execute("ALTER TABLE recipes ADD COLUMN low INTEGER DEFAULT -3")
        c.execute("CREATE VIEW titles AS SELECT title FROM recipes")
        c.execute("INSERT INTO recipes (id, title) VALUES (2, 'B')")
        db._upgrade(c)
        c.execute("INSERT INTO recipes (title) VALUES ('new')")
        self.assertEqual(tuple(c.execute("SELECT id, rank, note, low FROM recipes WHERE title='new'").fetchone()),
                         (3, 2, "it's", -3))
        self.assertEqual([r[0] for r in c.execute("SELECT title FROM titles ORDER BY title")], ["B", "new"])
        self.assertEqual(c.execute("PRAGMA legacy_alter_table").fetchone()[0], 0)

if __name__ == "__main__":
    unittest.main()
