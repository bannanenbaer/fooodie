# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Activities (leftovers, eating out …): taking over old recipes, editing, distribution in the AI plan, not on the shopping list."""
import datetime as dt
import random
import unittest

import activities
import db as db
import plan
import shopping

B = "Alex Example"


def recipe(title, ingr=("1 Zwiebel",)):
    return db.save_recipe({"title": title, "ingredients": list(ingr), "steps": ["Kochen."]})


def monday(weeks=1):
    h = plan.today()
    return h - dt.timedelta(days=h.weekday()) + dt.timedelta(days=7 * weeks)


class Activities(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")

    def test_default_and_takeover(self):
        old = recipe("Reste", [])
        duplicate = recipe("reste essen", [])
        d = (plan.today() + dt.timedelta(days=2)).isoformat()
        plan.suggest(d, duplicate, B)
        a = activities.items()
        self.assertEqual([x["name"] for x in a], ["Reste", "Essen gehen"])
        leftovers = a[0]
        self.assertIn(leftovers["recipe_id"], (old, duplicate))
        # the plan still shows leftovers, the recipes are gone from the list (nothing deleted)
        self.assertEqual(plan.winner_recipe(d), leftovers["recipe_id"])
        self.assertTrue(plan.day(d)["suggestions"][0]["activity"])
        self.assertEqual(db.one("SELECT COUNT(*) n FROM recipes WHERE status='activity'")["n"], 3)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM recipes WHERE status='ok'")["n"], 0)
        # set up only once
        activities.save([])
        self.assertEqual(activities.items(), [])

    def test_edit(self):
        a = activities.items()
        new = [dict(a[0], name="Reste-Tag", frequency=2.2, weekdays=["Mon", "Xy"]),
               {"name": "Pizza bestellen", "emoji": "🍕", "frequency": 0.5, "weekdays": ["Sat"]}]
        res = activities.save(new)["activities"]
        self.assertEqual([(x["name"], x["frequency"], x["weekdays"]) for x in res],
                         [("Reste-Tag", 2.0, ["Mon"]), ("Pizza bestellen", 0.5, ["Sat"])])
        self.assertEqual(db.recipe(res[0]["recipe_id"])["title"], "Reste-Tag")
        with self.assertRaises(ValueError):
            activities.save([{"name": ""}])
        with self.assertRaises(ValueError):
            activities.save([{"name": "A"}, {"name": "a"}])
        # an invalid entry after a new one: nothing stored, not even the new one
        with self.assertRaises(ValueError):
            activities.save(res + [{"name": "Sushi"}, {"name": " "}])
        self.assertEqual([x["name"] for x in activities.items()], ["Reste-Tag", "Pizza bestellen"])
        # wrong types (weekdays not a list, id not a number) are refused before anything is written
        for bad in ({"name": "Grill", "weekdays": 1}, {"name": "Grill", "weekdays": False}, {"name": "Grill", "weekdays": 0},
                    {"name": "Grill", "weekdays": ""}, {"name": "Grill", "weekdays": {}},
                    {"name": "Grill", "id": []}, {"name": "Grill", "id": True}, {"name": "Grill", "id": "3"}):
            with self.assertRaises(ValueError):
                activities.save([dict(res[0], frequency=1.0, weekdays=["Sun"]), res[1], {"name": "Sushi"}, bad])
            self.assertEqual(activities.items(), res)          # nor the change of one that was there before

    def test_a_save_from_an_older_list_overwrites_nothing(self):
        # #152 review: two admins editing at once – the second save from the older list does not undo the first
        start = activities.save([{"name": "Reste"}])
        rev = start["revision"]
        first = activities.save(start["activities"] + [{"name": "Pizza"}], rev)
        self.assertNotIn("conflict", first)
        self.assertNotEqual(first["revision"], rev)
        late = activities.save(start["activities"] + [{"name": "Sushi"}], rev)       # read before the first save
        self.assertTrue(late["conflict"])
        self.assertEqual([a["name"] for a in late["activities"]], ["Reste", "Pizza"])
        self.assertEqual(late["revision"], first["revision"])
        self.assertEqual(activities.save(late["activities"], late["revision"])["revision"], first["revision"])   # nothing new
        self.assertEqual([a["name"] for a in activities.save([{"name": "X"}])["activities"]], ["X"])   # an older card: as before
        self.assertEqual(activities.listing()["revision"], activities.revision())
        # independent review: what is read inside the transaction never takes activities._lock (held by a planner that
        # waits for the database, it would deadlock)
        import threading
        done = []
        with activities._lock:
            t = threading.Thread(target=lambda: done.append(activities._listing()), daemon=True)
            t.start()
            t.join(5)
        self.assertEqual(len(done), 1)

    def test_ai_plan_distributed(self):
        for i in range(30):
            recipe("Gericht %d" % i, ["%d g Nudeln" % (100 + i)])
        activities.save([{"name": "Reste", "frequency": 2, "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri"]},
                                {"name": "Essen gehen", "frequency": 0, "weekdays": ["Sat"]}])
        ids = {a["name"]: a["recipe_id"] for a in activities.items()}
        start = monday()
        plan.ai_plan(B, start.isoformat(), 7, rnd=random.Random(3), do_search=False)
        week = [plan.winner_recipe((start + dt.timedelta(days=i)).isoformat()) for i in range(7)]
        leftovers = [i for i, r in enumerate(week) if r == ids["Reste"]]
        self.assertEqual(len(leftovers), 2, week)
        self.assertTrue(all(i < 5 for i in leftovers))
        self.assertGreater(leftovers[1] - leftovers[0], 1)               # not directly after each other
        self.assertNotIn(ids["Essen gehen"], week)               # “never” – only by hand
        self.assertEqual(len([r for r in week if r]), 7)

    def test_rare(self):
        for i in range(40):
            recipe("Gericht %d" % i, ["%d g Reis" % (100 + i)])
        activities.save([{"name": "Essen gehen", "frequency": 0.5, "weekdays": ["Sat"]}])
        rid = activities.items()[0]["recipe_id"]
        start = monday()
        plan.ai_plan(B, start.isoformat(), 14, rnd=random.Random(1), do_search=False)
        days = [(start + dt.timedelta(days=i)).isoformat() for i in range(14)]
        self.assertEqual(sum(1 for d in days if plan.winner_recipe(d) == rid), 1)

    def test_something_other_without_activity(self):
        recipe("Gulasch", ["500 g Rind"])
        recipe("Linsen", ["200 g Linsen"])
        activities.save([{"name": "Reste", "frequency": 3, "weekdays": activities.DAYS}])
        d = (plan.today() + dt.timedelta(days=3)).isoformat()
        plan.suggest(d, db.one("SELECT id FROM recipes WHERE title='Gulasch'")["id"], B)
        info = plan.ai_day(B, d, do_search=False)
        self.assertEqual(db.recipe(info["days"][0]["recipe_id"])["title"], "Linsen")

    def test_not_on_shopping_list(self):
        rid = activities.items()[0]["recipe_id"]
        g = recipe("Gulasch", ["500 g Rindergulasch"])
        d1, d2 = [(plan.today() + dt.timedelta(days=i)).isoformat() for i in (1, 2)]
        plan.suggest(d1, rid, B)
        plan.suggest(d2, g, B)
        days = shopping.compute([], days=3, only_days=True)["days"]
        self.assertEqual([t["title"] for t in days], ["Gulasch"])


if __name__ == "__main__":
    unittest.main()
