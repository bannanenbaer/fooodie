# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security fixes (scan 2026-12-01): admin only with a verified person, limits, network guard, recipe sizes."""
import datetime as dt
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"
os.environ["ADMINS"] = "Alex Example"

import server  # noqa: E402
import net  # noqa: E402
import plan  # noqa: E402
import db as db  # noqa: E402
import ingredients  # noqa: E402

B, S = "Alex Example", "Sam Example"


class Admin(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.rid = db.save_recipe({"title": "Gulasch", "ingredients": ["Rind"], "steps": ["Kochen."]})
        self.d = (plan.today() + dt.timedelta(days=2)).isoformat()

    def tearDown(self):
        plan.request_end()

    def test_sent_along_admin_name_enough_not(self):
        v = plan.suggest(self.d, self.rid, S)
        plan.request_set(None)                 # e.g. dashboard via rest_command: name only claimed
        with self.assertRaises(plan.Error):
            plan.fix(v, B)
        with self.assertRaises(plan.Error):
            plan.day_empty(self.d, B)
        plan.request_set(B)                    # sidebar: Alex is certainly Alex
        plan.fix(v, B)
        self.assertEqual(plan.day(self.d)["status"], "fixed")

    def test_without_request_stays_everything_how_so_far(self):
        v = plan.suggest(self.d, self.rid, S)
        plan.fix(v, B)                      # background jobs (no HTTP request)
        self.assertEqual(plan.day(self.d)["status"], "fixed")


class Limits(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_days_limited(self):
        self.assertEqual(plan.days_limit(2_900_000), plan.MAX_DAYS)
        self.assertEqual(plan.days_limit(None), 7)
        self.assertEqual(len(plan.overview(days=10**6)["days"]), plan.MAX_DAYS)
        with self.assertRaises(plan.Error):
            plan.days_limit("many")

    def test_manual_plan_only_few_days_from_today(self):
        rid = db.save_recipe({"title": "X", "ingredients": ["a"], "steps": ["b"]})
        with self.assertRaises(plan.Error):
            plan.manual_plan(B, {"1800-01-01": rid})
        many = {(plan.today() + dt.timedelta(days=i)).isoformat(): rid for i in range(40)}
        with self.assertRaises(plan.Error):
            plan.manual_plan(B, many)

    def test_recipe_types_and_size(self):
        rid = db.save_recipe({"title": "X", "ingredients": ["a"] * 1000, "steps": 5, "servings": "vier"})
        r = db.recipe(rid)
        self.assertEqual(r["steps"], [])
        self.assertEqual(len(r["ingredients"]), 200)
        self.assertIsNone(r["servings"])

    def test_step_mapping_fast(self):
        ingr = ["%d g x%s" % (i, "".join(chr(97 + (i * 7 + k) % 26) for k in range(8))) for i in range(200)]
        steps = [" ".join("q%s" % "".join(chr(97 + (i * 13 + j * 3 + k) % 26) for k in range(9)) for j in range(500))
                    for i in range(150)]
        t = time.time()
        ingredients.step_mapping(ingr, steps)
        self.assertLess(time.time() - t, 5)
        self.assertEqual(ingredients.step_mapping(["500 g Zwiebeln", "Salz"], ["Zwiebeln schälen.", "Mit Salz würzen."]), [[0], [1]])

    def test_long_line(self):
        t = time.time()
        ingredients.split("(" * 300000)
        self.assertLess(time.time() - t, 2)

    def test_file_marker_not_by_outside(self):
        with self.assertRaises(plan.Error):
            server.api.import_trigger(None, B, text='@@FILES@@["/data/preferences.key"]')


class Net(unittest.TestCase):
    def test_internal(self):
        for u in ("file:///etc/passwd", "http://127.0.0.1:8098/api/status", "http://192.168.1.10/", "http://supervisor/core/api",
                  "http://local-familie-essen.local:8098", "http://[::1]/", "data:text/html,x", "http://169.254.169.254/"):
            self.assertTrue(net.internal(u), u)
        self.assertFalse(net.internal("https://8.8.8.8/rezept"))


if __name__ == "__main__":
    unittest.main()
