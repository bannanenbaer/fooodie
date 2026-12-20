# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recipe ids are never handed out twice (follow-up of scan 2026-12-19 F24): without AUTOINCREMENT SQLite gave a new
recipe the id of the newest deleted one, and with it the plan days, votes, tags, timers and imports still naming it."""
import sqlite3
import unittest

import db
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


if __name__ == "__main__":
    unittest.main()
