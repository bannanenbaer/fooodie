# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""AI replacement on rejection, “AI: something else” with a wish, learning from rejections/changes, filter features."""
import datetime as dt
import random
import time
import unittest
from unittest import mock

import db as db
import learning
import plan

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def recipe(title, ingr, minutes=30):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "minutes": minutes})


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


def ai_suggestion(d, rid):
    return plan.suggest(d, rid, "AI", source="ai", ballot=False)


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.r = {
            "gulasch": recipe("Gulasch mit Kartoffeln", ["500 g Rindergulasch", "800 g Kartoffeln"]),
            "bolo": recipe("Spaghetti Bolognese", ["400 g Hackfleisch", "500 g Spaghetti"]),
            "curry": recipe("Hähnchencurry", ["500 g Hähnchenbrust", "Kokosmilch", "Reis"]),
            "risotto": recipe("Pilzrisotto", ["300 g Risottoreis", "250 g Champignons"]),
            "pasta": recipe("Pasta mit Tomaten", ["500 g Penne", "1 Dose Tomaten"]),
            "suppe": recipe("Linsensuppe", ["250 g rote Linsen", "2 Möhren"]),
            "lachs": recipe("Lachs mit Reis", ["2 Lachsfilets", "200 g Reis"]),
        }
        self.meat = {self.r["gulasch"], self.r["bolo"], self.r["curry"]}


class Fallback(Base):
    def test_rejected_becomes_replaced(self):
        d = day_in(3)
        v = ai_suggestion(d, self.r["gulasch"])
        plan.vote(v, S, "no")
        self.assertEqual(plan.day(d)["status"], "listed")       # one vote against is not enough – no replacement
        self.assertEqual(len(plan.day(d)["suggestions"]), 1)
        plan.vote(v, W, "no")
        t = plan.day(d)
        self.assertNotEqual(t["status"], "rejected")
        new = [x for x in t["suggestions"] if x["id"] != v]
        self.assertEqual(len(new), 1)
        self.assertEqual(new[0]["source"], "ai")
        self.assertNotEqual(new[0]["recipe_id"], self.r["gulasch"])
        self.assertEqual(t["winner"], new[0]["id"])
        self.assertIn("Statt „Gulasch mit Kartoffeln“", new[0]["note"])

    def test_none_duplicate_dish_one_week_before(self):
        # Saturday A is fixed, a week later a day is rejected -> A must not be the replacement (Alex, 26.11.2026)
        for n in range(8):
            recipe("Gemüsegericht %d" % n, ["300 g Zucchini", "2 Möhren"])
        for seed in range(15):
            with self.subTest(seed=seed):
                db.run("DELETE FROM suggestions")
                db.run("DELETE FROM votes")
                for i in range(2, 9):
                    if i != 7:
                        plan.suggest(day_in(i), list(self.r.values())[i % len(self.r)], B)
                d = day_in(9)
                v = ai_suggestion(d, self.r["suppe"])
                with mock.patch("random.Random", return_value=random.Random(seed)):
                    plan.vote(v, S, "no")
                    plan.vote(v, W, "no")
                t = plan.day(d)
                new = next(x for x in t["suggestions"] if x["id"] == t["winner"])
                week = {plan.winner_recipe(day_in(i)) for i in range(2, 9)}
                self.assertNotIn(new["recipe_id"], week, "seed %d" % seed)

    def test_also_by_manual_suggested(self):
        d = day_in(2)
        v = plan.suggest(d, self.r["bolo"], B)
        plan.vote(v, S, "no")
        plan.vote(v, W, "no")
        self.assertEqual(len(plan.day(d)["suggestions"]), 2)

    def test_at_most_max_fallback(self):
        d = day_in(4)
        v = ai_suggestion(d, self.r["gulasch"])
        for _ in range(10):
            t = plan.day(d)
            if t["status"] == "rejected":
                break
            g = t["winner"] if t["winner"] else v
            plan.vote(g, S, "no")
            plan.vote(g, W, "no")
        ai = db.one("SELECT COUNT(*) n FROM suggestions WHERE date=? AND source='ai'", d)["n"]
        self.assertEqual(ai, plan.MAX_FALLBACK)
        self.assertEqual(plan.day(d)["status"], "rejected")

    def test_past_day_not(self):
        d = day_in(-1)
        v = ai_suggestion(d, self.r["gulasch"])
        plan.vote(v, S, "no")
        plan.vote(v, W, "no")
        self.assertEqual(plan.day(d)["status"], "rejected")

    def test_error_in_fallback_disturbs_poll_not(self):
        d = day_in(3)
        v = ai_suggestion(d, self.r["gulasch"])
        with mock.patch("plan.ai_plan", side_effect=RuntimeError("broken")):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        self.assertEqual(plan.day(d)["status"], "rejected")

    def test_ai_plan_fills_rejected_days(self):
        d = day_in(1)
        v = plan.suggest(d, self.r["bolo"], B)
        with mock.patch("plan.fallback"):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        info = plan.ai_plan(B, day_in(1), 1, rnd=random.Random(1))
        self.assertEqual([t["date"] for t in info["days"]], [d])
        self.assertNotEqual(info["days"][0]["recipe_id"], self.r["bolo"])


class AiDay(Base):
    def test_wish_none_meat(self):
        for seed in range(15):
            with self.subTest(seed=seed):
                d = day_in(5)
                db.run("DELETE FROM suggestions")
                db.run("DELETE FROM votes")
                v = ai_suggestion(d, self.r["gulasch"])
                with mock.patch("random.Random", return_value=random.Random(seed)):
                    info = plan.ai_day(S, d, "Kein Fleisch")
                new = info["days"][0]
                self.assertNotIn(new["recipe_id"], self.meat, "seed %d" % seed)
                t = info["day"]
                self.assertIn(S, next(x for x in t["suggestions"] if x["id"] == new["suggestion_id"])["for_it"])
                self.assertIn("Wunsch: Kein Fleisch", next(x for x in t["suggestions"] if x["id"] == new["suggestion_id"])["note"])
                self.assertTrue(any(x["id"] == v for x in t["suggestions"]))

    def test_admin_fix(self):
        d = day_in(2)
        ai_suggestion(d, self.r["gulasch"])
        info = plan.ai_day(B, d, None, fixed=True)
        self.assertEqual(info["day"]["status"], "fixed")
        self.assertEqual(info["day"]["winner"], info["days"][0]["suggestion_id"])
        with self.assertRaises(plan.Error):
            plan.ai_day(S, d, None, fixed=True)          # admins only

    def test_fixed_day(self):
        d = day_in(2)
        v = ai_suggestion(d, self.r["gulasch"])
        plan.fix(v, B)
        with self.assertRaises(plan.Error):
            plan.ai_day(S, d, "Kein Fleisch")                 # only an admin may change the fixed day
        info = plan.ai_day(B, d, None, fixed=False)            # admin without fixing: the fix is dropped, there is a vote
        self.assertNotEqual(info["day"]["status"], "fixed")

    def test_concurrent_only_on_fallback(self):
        import threading
        d = day_in(3)
        v = ai_suggestion(d, self.r["gulasch"])
        plan.vote(v, S, "no")
        db.run("INSERT INTO votes VALUES (?,?,?,?)", v, W, "no", 0)      # second vote against without a trigger
        ts = [threading.Thread(target=plan.fallback, args=(d, S)) for _ in range(4)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(db.one("SELECT COUNT(*) n FROM suggestions WHERE date=?", d)["n"], 2)

    def test_not_for_past(self):
        with self.assertRaises(plan.Error):
            plan.ai_day(B, day_in(-2))

    def test_wish_stays_for_more_fallback(self):
        d = day_in(3)
        ai_suggestion(d, self.r["gulasch"])
        info = plan.ai_day(S, d, "ohne Fleisch bitte")
        new = info["days"][0]["suggestion_id"]
        plan.vote(new, W, "no")
        plan.vote(new, B, "no")
        plan.vote(new, S, "no")
        t = plan.day(d)
        last = max(t["suggestions"], key=lambda x: x["id"])
        self.assertNotIn(last["recipe_id"], self.meat)

    def test_a_long_reason_is_cut_where_it_enters(self):
        with mock.patch("learning.wish", side_effect=RuntimeError("seen")) as seen, self.assertRaisesRegex(RuntimeError, "seen"):
            plan.ai_day(B, day_in(2), "x" * 100_000)
        self.assertEqual(seen.call_args.args[0].strip("| "), "x" * 300)

    def test_wish_text(self):
        w = learning.wish("Kein Fleisch heute, zu aufwendig")
        self.assertTrue(w["without_meat"] and w["simple"])
        self.assertFalse(w["without_fish"] or w["cheap"])
        self.assertEqual(learning.wish("keine Nudeln")["without_side"], {"nudeln"})
        self.assertTrue(learning.wish("vegetarian")["without_fish"])
        self.assertFalse(learning.wish("Fleischkäse wäre toll")["without_meat"])
        self.assertFalse(any([learning.wish("")["without_meat"], learning.wish(None)["simple"]]))


class Learn(Base):
    def test_rejected_lowers_recipe_and_features(self):
        d = day_in(1)
        v = ai_suggestion(d, self.r["gulasch"])
        with mock.patch("plan.fallback"):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        g = learning.learned()
        self.assertLess(g["recipe"][self.r["gulasch"]], -2.5)
        self.assertLess(g["feature"]["fl:meat"], 0)
        self.assertLess(g["feature"]["bl:kartoffel"], 0)
        self.assertLess(learning.points(db.recipe(self.r["bolo"]), g), 0)            # meat as well -> a bit less
        self.assertAlmostEqual(learning.points(db.recipe(self.r["suppe"]), g), g["feature"].get("fl:veggie", 0)
                         + sum(g["feature"].get(m, 0) for m in learning.features(db.recipe(self.r["suppe"])) if m != "fl:veggie"))

    def test_changed_replaced_and_chosen(self):
        d = day_in(2)
        ai_suggestion(d, self.r["curry"])
        v = plan.change(d, self.r["suppe"], B, note="zu teuer und kein Fleisch")
        plan.fix(v, B)
        kinds = {(s["recipe_id"], s["kind"]) for s in learning.signals()}
        self.assertIn((self.r["curry"], "replaced"), kinds)
        self.assertIn((self.r["suppe"], "chosen"), kinds)
        g = learning.learned()
        self.assertGreater(g["recipe"][self.r["suppe"]], 0)
        self.assertLess(g["recipe"][self.r["curry"]], 0)
        # the reason strengthens meat (not fish – the curry has none)
        self.assertLess(g["feature"]["fl:meat"], -learning.WEIGHT["replaced"] * -learning.FEATURE_FACTOR - 1)
        self.assertGreaterEqual(g["feature"].get("fl:fish", 0), 0)

    def test_off_the_plan_take_becomes_remembered(self):
        d = day_in(1)
        ai_suggestion(d, self.r["lachs"])
        plan.day_empty(d, B)
        self.assertEqual(db.rows("SELECT recipe_id, kind FROM learn_log"), [{"recipe_id": self.r["lachs"], "kind": "removed"}])
        self.assertLess(learning.learned()["recipe"][self.r["lachs"]], 0)

    def test_older_day_empty_is_no_rejection(self):
        d = day_in(-3)
        ai_suggestion(d, self.r["lachs"])
        plan.day_empty(d, B)
        self.assertEqual(db.rows("SELECT * FROM learn_log"), [])

    def test_empty_keeps_rejection(self):
        d = day_in(1)
        v = ai_suggestion(d, self.r["gulasch"])
        with mock.patch("plan.fallback"):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        plan.day_empty(d, B)
        self.assertEqual([r["kind"] for r in db.rows("SELECT kind FROM learn_log")], ["rejected"])
        self.assertLess(learning.learned()["recipe"][self.r["gulasch"]], -2.5)

    def test_accepted_light_positive(self):
        d = day_in(-1)
        ai_suggestion(d, self.r["risotto"])
        self.assertGreater(learning.learned()["recipe"][self.r["risotto"]], 0)

    def test_old_signals_count_less(self):
        d = day_in(1)
        v = ai_suggestion(d, self.r["gulasch"])
        with mock.patch("plan.fallback"):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        now = learning.learned()["recipe"][self.r["gulasch"]]
        later = learning.learned(now=time.time() + 180 * 86400)["recipe"][self.r["gulasch"]]
        self.assertAlmostEqual(later, now / 4, places=1)

    def test_deleted_recipe_disturbs_not(self):
        d = day_in(1)
        ai_suggestion(d, self.r["lachs"])
        plan.day_empty(d, B)
        db.run("DELETE FROM recipes WHERE id=?", self.r["lachs"])
        self.assertNotIn(self.r["lachs"], learning.learned()["recipe"])

    def test_ai_plan_avoids_rejected(self):
        # goulash was rejected several times -> (almost) never appears in the new plan
        for i in range(3):
            v = ai_suggestion(day_in(-10 - i), self.r["gulasch"])
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        n = 0
        for seed in range(20):
            db.run("DELETE FROM suggestions WHERE date>=?", day_in(0))
            info = plan.ai_plan(B, day_in(20), 3, rnd=random.Random(seed))
            n += sum(1 for t in info["days"] if t["recipe_id"] == self.r["gulasch"])
        self.assertLessEqual(n, 1)

    def test_overview(self):
        d = day_in(1)
        v = ai_suggestion(d, self.r["gulasch"])
        with mock.patch("plan.fallback"):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        u = learning.overview()
        self.assertEqual(u["recipes_less"][0][0], "Gulasch mit Kartoffeln")
        self.assertTrue(any(k == "fl:meat" for k, _ in u["features_less"]))


class MeatDetection(unittest.TestCase):
    """Real ingredients from the recipe collection that the catalogue does not know (26.11.2026)."""
    def test_meat(self):
        for z in ["600 g Rinderfilet", "600 g Hähnchenbrüste", "300 g Salsiccia", "1,3 kg Ochsenbacken", "Hirschschulter ohne Knochen",
                  "250 g Speckstreifen", "1 kg Rinderbraten", "500 g Rinderbeinscheibe", "1,5 l Fleischbrühe", "4 Bratwürste",
                  "4 Scheiben Kassler", "250 g Mett"]:
            with self.subTest(z):
                self.assertEqual(plan.classification({"ingredients": [z], "title": ""})["meat"], "meat", z)
        for z in ["Fischstäbchen", "Thunfisch (Dose)", "200 g Garnelen"]:
            with self.subTest(z):
                self.assertEqual(plan.classification({"ingredients": [z], "title": ""})["meat"], "fish", z)

    def test_none_meat(self):
        for z in ["400 g gehackte Tomaten", "2 Fleischtomaten", "350 ml Gemüsebrühe", "200 g Räuchertofu", "4 vegetarische Würstchen",
                  "200 g vegetarisches Hack", "Wildkräuter", "Mettlacher Senf", "1 Prise Zucker", "Schwarzwurzeln"]:
            with self.subTest(z):
                self.assertIsNone(plan.classification({"ingredients": [z], "title": ""})["meat"], z)


class Filter(Base):
    def test_recipe_list_has_features(self):
        import server
        rz = {r["id"]: r for r in server.api.recipes()}
        self.assertEqual(rz[self.r["gulasch"]]["meat"], "meat")
        self.assertEqual(rz[self.r["lachs"]]["meat"], "fish")
        self.assertIsNone(rz[self.r["suppe"]]["meat"])
        self.assertEqual(rz[self.r["pasta"]]["side"], "nudeln")
        self.assertIn("champignons", rz[self.r["risotto"]]["zt"])
        self.assertEqual(rz[self.r["curry"]]["dish_kind"], "Curry")
        self.assertIn(rz[self.r["suppe"]]["effort"], ("simple", "medium", "elaborate"))
        self.assertNotIn("ingredients", rz[self.r["suppe"]])
        self.assertNotIn("steps", rz[self.r["suppe"]])


if __name__ == "__main__":
    unittest.main()


class SingleDelete(Base):
    def test_admin_deletes_suggestion_and_learns(self):
        d = day_in(3)
        v = ai_suggestion(d, self.r["gulasch"])
        v2 = plan.suggest(d, self.r["suppe"], S)
        plan.vote(v, W, "yes")
        t = plan.suggestion_delete(v, B)
        self.assertEqual([x["id"] for x in t["suggestions"]], [v2])
        self.assertEqual(db.rows("SELECT * FROM votes WHERE suggestion_id=?", v), [])
        self.assertEqual([r["kind"] for r in db.rows("SELECT kind FROM learn_log")], ["removed"])

    def test_rejected_stays_as_rejection(self):
        d = day_in(3)
        v = ai_suggestion(d, self.r["gulasch"])
        with mock.patch("plan.fallback"):
            plan.vote(v, S, "no")
            plan.vote(v, W, "no")
        plan.suggestion_delete(v, B)
        self.assertEqual([r["kind"] for r in db.rows("SELECT kind FROM learn_log")], ["rejected"])
        self.assertLess(learning.learned()["recipe"][self.r["gulasch"]], -2.5)

    def test_not_admin_only_own(self):
        d = day_in(3)
        v = ai_suggestion(d, self.r["gulasch"])
        with self.assertRaises(plan.Error):
            plan.suggestion_delete(v, S)
        own = plan.suggest(d, self.r["suppe"], S)
        plan.suggestion_delete(own, S)
        self.assertIsNone(db.one("SELECT 1 FROM suggestions WHERE id=?", own))
        with self.assertRaises(plan.Error):
            plan.suggestion_delete(9999, B)

    def test_shopping_may_new_compute(self):
        d = day_in(1)
        v = plan.suggest(d, self.r["suppe"], B)
        db.run("INSERT INTO shopped VALUES (?,?,?)", d, self.r["suppe"], 0)
        plan.suggestion_delete(v, B)
        self.assertEqual(db.rows("SELECT * FROM shopped"), [])
