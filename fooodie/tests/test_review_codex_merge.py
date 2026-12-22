# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 11): merging two recipes moves the day's held-back fresh things and
what was left out as at home along with the plan – they pointed at the deleted recipe before (nothing came, the day was
skipped). One the kept recipe already has for that day and name stays; nothing of the deleted one is left."""
import unittest
from unittest import mock

import api
import db
import preferences


class MergeKeepsShoppingMarks(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.keep = db.save_recipe({"title": "Curry", "ingredients": ["300 g Hähnchenbrust"], "steps": ["Kochen."]})
        self.away = db.save_recipe({"title": "Curry", "ingredients": ["300 g Hähnchenbrust"], "steps": ["Kochen."]})

    def rows(self, table):
        return sorted((r["date"], r["recipe_id"], r["name"]) for r in db.rows("SELECT date, recipe_id, name FROM %s" % table))

    def test_held_and_left_out_go_along(self):
        for rid, name in ((self.away, "hähnchenbrust"), (self.away, "koriander"), (self.keep, "koriander")):
            db.run("INSERT INTO fresh_later (date, recipe_id, name, title, ts, lang) VALUES (?,?,?,?,?,?)",
                   "2026-12-24", rid, name, "Curry", 1.0, "de")
        db.run("INSERT INTO left_out VALUES (?,?,?)", "2026-12-24", self.away, "reis")
        db.run("INSERT INTO shopped VALUES (?,?,?)", "2026-12-24", self.away, 1.0)
        preferences.merge(self.keep, self.away)
        self.assertEqual(self.rows("fresh_later"), [("2026-12-24", self.keep, "hähnchenbrust"),
                                                    ("2026-12-24", self.keep, "koriander")])
        self.assertEqual(self.rows("left_out"), [("2026-12-24", self.keep, "reis")])
        self.assertEqual([r["recipe_id"] for r in db.rows("SELECT recipe_id FROM shopped")], [self.keep])

    def test_a_day_at_home_stays_at_home(self):
        # independent review: the mark names the day's dish by its recipe – merged away, the day was shopped for again
        import plan
        day = plan.today().isoformat()
        plan.suggest(day, self.away, plan.voters()[0])
        for date, what in ((day, plan.meals_of(day)), ("2026-12-01", "%d9:1@1.0|" % self.away)):
            db.run("INSERT INTO home_days VALUES (?,?,?,?)", date, what, "A", 1.0)
        preferences.merge(self.keep, self.away)
        self.assertEqual(db.one("SELECT what FROM home_days WHERE date=?", day)["what"], plan.meals_of(day))
        self.assertEqual(db.one("SELECT what FROM home_days WHERE date='2026-12-01'")["what"], "%d9:1@1.0|" % self.away)

    def test_a_failure_moves_nothing(self):
        db.run("INSERT INTO left_out VALUES (?,?,?)", "2026-12-24", self.away, "reis")
        db.run("INSERT INTO shopped VALUES (?,?,?)", "2026-12-24", self.away, 1.0)
        db.run("CREATE TRIGGER stop BEFORE DELETE ON recipes BEGIN SELECT RAISE(ABORT, 'locked'); END")
        me = api.Caller(sidebar_who="Alex Example", sidebar_id="x", admin=True)
        with mock.patch.object(api.plan, "check_admin"), self.assertRaises(db.sqlite3.Error):
            api.route(me, "POST", "/duplicates/together", {}, {"keep": self.keep, "away": self.away})
        self.assertEqual(self.rows("left_out"), [("2026-12-24", self.away, "reis")])     # as one: all or nothing
        self.assertEqual([r["recipe_id"] for r in db.rows("SELECT recipe_id FROM shopped")], [self.away])

    def test_filters_are_judged_by_the_recipe_that_stays(self):
        # independent review: “vegetarian”, judged by the tofu curry merged away, must not stand on the chicken curry
        db.run("INSERT INTO recipe_tags (recipe_id, filter_id, fits, source, ts) VALUES (?,?,?,?,?)", self.away, 1, 1, "ai", 1.0)
        db.run("INSERT INTO recipe_tags (recipe_id, filter_id, fits, source, ts) VALUES (?,?,?,?,?)", self.away, 2, 1, "manual", 1.0)
        db.run("INSERT INTO recipe_tags (recipe_id, filter_id, fits, source, ts) VALUES (?,?,?,?,?)", self.keep, 2, 0, "ai", 1.0)
        preferences.merge(self.keep, self.away)
        self.assertEqual([(r["recipe_id"], r["filter_id"], r["fits"]) for r in db.rows("SELECT * FROM recipe_tags")], [(self.keep, 2, 0)])
        import filters
        self.assertIn(self.keep, filters.pending({"id": 1}))                         # the AI judges it itself

    def test_what_was_learned_and_reminded_goes_along(self):
        db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who) VALUES (?,?,?,?,?)", 1.0, "2026-12-20", self.away, "no", "A")
        for kind in ("prep 2026-12-24 %d start" % self.away, "prep 2026-12-24 %d9 start" % self.away, "thaw"):
            db.run("INSERT INTO reminded VALUES (?,?)", kind, "2026-12-20")
        preferences.merge(self.keep, self.away)
        self.assertEqual(db.one("SELECT recipe_id FROM learn_log")["recipe_id"], self.keep)
        self.assertEqual({r["kind"] for r in db.rows("SELECT kind FROM reminded")},
                         {"prep 2026-12-24 %d start" % self.keep, "prep 2026-12-24 %d9 start" % self.away, "thaw"})

    def test_not_while_a_list_is_written(self):
        import shopping
        me = api.Caller(sidebar_who="Alex Example", sidebar_id="x", admin=True)
        with mock.patch.object(api, "FILL_WAIT", 0.01), mock.patch.object(api.plan, "check_admin"), shopping.FILL_LOCK, \
                self.assertRaises(api.plan.Unavailable):
            api.route(me, "POST", "/duplicates/together", {}, {"keep": self.keep, "away": self.away})
        self.assertTrue(db.recipe(self.away))                                           # nothing merged
