# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Rarer paths of plan, learning, preferences and shopping: decision “most votes”, the strict rules of the AI plan
(eaten recently, planned shortly before/after, vegetarian day, fish on Friday, meat days), learning from a “Why?” text,
broken preference entries, duplicates by ingredients and the shopping list with menu courses and staples."""
import contextlib
import datetime as dt
import io
import os
import random
import tempfile
import unittest
from unittest import mock

import db
import learning
import plan
import preferences
import settings
import shopping
from i18n import _

NAMES = "Alex Example,Sam Example,Kim Example"
A, B, C = NAMES.split(",")

try:
    import cryptography
    CRYPTO = bool(cryptography)
except ImportError:
    CRYPTO = False


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        p = mock.patch.dict(os.environ, {"FOOODIE_VOTERS": NAMES, "ADMINS": A})
        p.start()
        self.addCleanup(p.stop)
        plan.request_end()


# ---------------------------------------------------------------- plan: the votes of a day, fetched at once
class DayVotes(Base):
    def test_each_suggestion_gets_its_own_votes_in_time_order_with_one_query(self):
        d = day_in(3)
        dal, curry, soup = recipe("Dal", ["200 g Linsen"]), recipe("Curry", ["1 Zucchini"]), recipe("Suppe", ["1 l Brühe"])
        s1, s2, s3 = (db.run("INSERT INTO suggestions(date, recipe_id, author, ts) VALUES (?,?,?,?)", d, r, A, n)
                      for n, r in enumerate((dal, curry, soup)))
        for sid, who, value, ts in ((s1, B, "no", 30), (s1, A, "yes", 10), (s2, C, "must", 20), (s1, "Gone Guest", "yes", 5),
                                    (s2, A, "yes", 40), (s1, C, "yes", 20)):
            db.run("INSERT INTO votes(suggestion_id, who, value, ts) VALUES (?,?,?,?)", sid, who, value, ts)
        queries = []
        db.con().set_trace_callback(queries.append)
        try:
            r = plan.day(d)
        finally:
            db.con().set_trace_callback(None)
        got = {v["id"]: v for v in r["suggestions"]}
        self.assertEqual(got[s1]["votes"], [{"who": A, "value": "yes"}, {"who": C, "value": "yes"}, {"who": B, "value": "no"}])
        self.assertEqual((got[s1]["for_it"], got[s1]["against"], got[s1]["must"]), ([A, C], [B], []))
        self.assertEqual(got[s2]["votes"], [{"who": C, "value": "must"}, {"who": A, "value": "yes"}])
        self.assertEqual((got[s2]["for_it"], got[s2]["must"]), ([C, A], [C]))
        self.assertEqual(got[s3]["votes"], [])                                    # no votes: an empty list, not missing
        self.assertEqual(r["missing"], [])
        self.assertEqual(sum("FROM votes" in q for q in queries), 1)               # one query for the three suggestions

    def test_a_day_without_suggestions_asks_no_votes(self):
        queries = []
        db.con().set_trace_callback(queries.append)
        try:
            r = plan.day(day_in(4))
        finally:
            db.con().set_trace_callback(None)
        self.assertEqual((r["suggestions"], r["status"]), ([], "empty"))
        self.assertFalse(any("FROM votes" in q for q in queries))


# ---------------------------------------------------------------- plan: deciding a day
class Decision(Base):
    def setUp(self):
        super().setUp()
        self.dal = recipe("Dal", ["200 g Linsen"])
        self.curry = recipe("Curry", ["1 Zucchini"])

    def test_most_votes_wins_when_everyone_voted(self):
        d = day_in(5)
        v1 = plan.suggest(d, self.dal, A)
        plan.vote(v1, B, "no")
        v2 = plan.suggest(d, self.curry, C, ballot=False)
        plan.vote(v2, C, "no")
        t = plan.day(d)
        self.assertEqual(t["missing"], [])
        self.assertEqual((t["status"], t["winner"]), ("most", v1))

    def test_everyone_must_agree_draws_close_to_the_day(self):
        d = day_in(1)                         # not later than “draw lots 1 day before”
        with mock.patch.dict(settings.current, {"decision": "all", "draw_days_before": 1}):
            v1 = plan.suggest(d, self.dal, A)
            v2 = plan.suggest(d, self.curry, B)
            t = plan.day(d)
        self.assertEqual(t["status"], "drawn")
        self.assertIn(t["winner"], (v1, v2))

    def test_admin_delete_keeps_shopped_while_the_recipe_is_still_suggested(self):
        d = day_in(2)
        v = plan.suggest(d, self.dal, B)
        db.run("INSERT INTO suggestions (date, recipe_id, author, ts, source) VALUES (?,?,?,?,?)", d, self.dal, C, 1.0, "manual")
        db.run("INSERT INTO shopped VALUES (?,?,?)", d, self.dal, 1.0)
        plan.suggestion_delete(v, A)
        self.assertIsNotNone(db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d, self.dal))

    def test_cooked_counts_decided_past_days(self):
        plan.suggest(day_in(-4), self.dal, A)
        plan.suggest(day_in(-2), self.dal, A)
        v = plan.suggest(day_in(-3), self.curry, A)
        plan.vote(v, B, "no")
        plan.vote(v, C, "no")                 # rejected: no winner, does not count as cooked
        self.assertEqual(plan.cooked(), {self.dal: {"last_used": day_in(-2), "times": 2}})

    def test_wish_text_only_from_changes(self):
        d = day_in(3)
        plan.suggest(d, self.dal, A, source="change", note="ohne Fleisch")
        plan.suggest(d, self.curry, "HA", source="voice", note="Sprachnotiz")
        self.assertEqual(plan.wish_text(d), "ohne Fleisch")
        with mock.patch("db.rows", return_value=[{"source": "change", "note": "mag ich nicht"}, {"source": "change", "note": "vegetarisch"}]):
            self.assertTrue(learning.wish(plan.wish_text(d))["without_meat"])       # “nicht” belongs to the first note only
        with mock.patch("db.rows", return_value=[{"source": "change", "note": "vegetarisch"}, {"source": "change", "note": "mag ich nicht"}]):
            self.assertTrue(learning.wish(plan.wish_text(d))["without_meat"])       # …and to the second


# ---------------------------------------------------------------- plan: AI plan
BASE_SETTINGS = {"only_main_dishes": False, "weekday_effort": "any", "weekday_cost": "any", "same_kind_gap": 0,
                 "search_recipes": False, "repeat_after_days": 28, "max_meat_days": 7, "fish_friday": False, "veggie_day": "none"}


class AiPlan(Base):
    def plan_for(self, d, extra=None, **kw):
        """AI plan for one day; no activities (leftovers, eating out) so that only the recipes compete."""
        with mock.patch.dict(settings.current, dict(BASE_SETTINGS, **(extra or {}))), \
                mock.patch("activities.distribute", return_value={}):
            return plan.ai_plan(A, start=d, days=1, rnd=random.Random(1), **kw)

    def assert_only_loose_fit(self, info, d, rid):
        """Strict rules found nothing – the loose search still takes the recipe and says so."""
        self.assertEqual(plan.winner_recipe(d), rid)
        self.assertEqual(info["hints"], [{"days": [d], "text": _('Not enough different recipes for full variety')}])

    def test_date_too_far_and_full_days(self):
        recipe("Dal", ["200 g Linsen"])
        self.assertRaisesRegex(plan.Error, _('Date is too far away.'), plan.ai_plan, A, start=day_in(70), days=1)
        plan.suggest(day_in(1), recipe("Curry", ["1 Zucchini"]), A)
        with mock.patch.dict(settings.current, BASE_SETTINGS):
            self.assertRaisesRegex(plan.Error, _('All days already have suggestions.'), plan.ai_plan, A, start=day_in(1), days=1)

    def test_eaten_recently_and_well_rated(self):
        dal = recipe("Dal", ["200 g Linsen"])
        plan.suggest(day_in(-20), dal, A)                   # 20 days ago: more than two weeks, less than 28 days
        preferences.rate(dal, A, day_in(-20), 5)
        d = day_in(1)
        self.assert_only_loose_fit(self.plan_for(d), d, dal)

    def test_planned_shortly_afterwards(self):
        dal = recipe("Dal", ["200 g Linsen"])
        plan.suggest(day_in(20), dal, A)
        d = day_in(1)
        self.assert_only_loose_fit(self.plan_for(d), d, dal)

    def test_vegetarian_day(self):
        meat = recipe("Gulasch", ["500 g Rindergulasch"])
        d = day_in(1)
        info = self.plan_for(d, {"veggie_day": settings.DAYS[plan._date(d).weekday()]})
        self.assert_only_loose_fit(info, d, meat)

    def test_meat_days_limit(self):
        meat = recipe("Gulasch", ["500 g Rindergulasch"])
        d = day_in(1)
        self.assert_only_loose_fit(self.plan_for(d, {"max_meat_days": 0}), d, meat)

    def test_fish_on_friday(self):
        n = next(i for i in range(1, 8) if (plan.today() + dt.timedelta(days=i)).weekday() == 4)
        d = day_in(n)
        fish = recipe("Lachs", ["2 Lachsfilets"])
        dal = recipe("Dal", ["200 g Linsen"])
        plan.suggest(d, fish, A)                            # the fish was already there – “something else” is wanted
        info = self.plan_for(d, {"fish_friday": True}, replace={d})
        self.assertEqual(db.one("SELECT recipe_id FROM suggestions WHERE date=? AND source='ai'", d)["recipe_id"], dal)
        self.assertEqual(info["hints"], [{"days": [d], "text": _('Not enough different recipes for full variety')}])

    def test_nothing_left_for_a_day(self):
        dal = recipe("Dal", ["200 g Linsen"])
        d = day_in(1)
        plan.suggest(d, dal, A)
        info = self.plan_for(d, replace={d})
        self.assertEqual(info["id"], None)
        self.assertEqual(info["days"], [])
        self.assertEqual(info["hints"][0]["days"], [d])

    def test_web_search_says_no(self):
        dal = recipe("Dal", ["200 g Linsen"])
        d = day_in(1)
        plan.suggest(d, dal, A)
        search = mock.Mock(return_value=[])
        with mock.patch.object(plan, "SEARCH", search):
            info = self.plan_for(d, replace={d}, do_search=True)
        self.assertTrue(search.call_args[0][3][0]["replace"])
        self.assertEqual((info["id"], info["days"]), (None, []))
        self.assertEqual([h["days"] for h in info["hints"]], [[d]])
        self.assertIn("24", info["hints"][0]["text"])      # why nothing is searched: the limit, not the recipes

    def test_activities_failing_do_not_stop_the_plan(self):
        dal = recipe("Dal", ["200 g Linsen"])
        d = day_in(1)
        with mock.patch.dict(settings.current, BASE_SETTINGS), mock.patch("traceback.print_exc") as tb, \
                mock.patch("activities.distribute", side_effect=RuntimeError("kaputt")):
            info = plan.ai_plan(A, start=d, days=1, rnd=random.Random(1))
        self.assertTrue(tb.called)
        self.assertIsNotNone(info["id"])
        self.assertEqual(plan.winner_recipe(d), dal)

    def test_ai_day_without_a_result(self):
        recipe("Dal", ["200 g Linsen"])
        d = day_in(2)
        with mock.patch.object(plan, "ai_plan", return_value={"days": []}), mock.patch.object(plan, "vote") as vote:
            info = plan.ai_day(B, d)
        self.assertFalse(vote.called)
        self.assertEqual(info["day"]["suggestions"], [])


# ---------------------------------------------------------------- learning
class Learning(Base):
    def setUp(self):
        super().setUp()
        self.gulasch = recipe("Gulasch", ["500 g Rindergulasch"])
        self.dal = recipe("Dal", ["200 g Linsen"])

    def test_features_of_nothing(self):
        self.assertEqual(learning.features(None), [])
        self.assertEqual(learning.features({}), [])

    def test_reason_features(self):
        self.assertEqual(learning._reason_features("Das mag ich nicht", ["fl:meat"]), ["recipe"])
        self.assertEqual(learning._reason_features("kein Fleisch bitte", ["fl:veggie"]), [])
        self.assertEqual(learning._reason_features("kein Fleisch bitte", ["fl:meat"]), ["fl:meat"])

    def test_day_without_suggestions(self):
        self.assertEqual(learning._day_signals({"suggestions": []}, day_in(0), 1.5), [])

    def test_rejected_ai_suggestion_with_reason(self):
        d = day_in(3)
        v1 = plan.suggest(d, self.gulasch, "AI", source="ai", ballot=False)
        v2 = plan.change(d, self.dal, A, note="Das mag ich nicht")
        plan.vote(v1, A, "no")
        plan.vote(v1, B, "no")
        t = plan.day(d)
        self.assertEqual(t["winner"], v2)
        kinds = sorted(s["kind"] for s in learning._day_signals(t, day_in(0), 1.5))
        self.assertEqual(kinds, ["chosen", "reason", "rejected"])
        g = learning.learned()
        # rejected (-3) plus the “Why?” text against exactly this recipe (-2), the signals are brand new
        self.assertAlmostEqual(g["recipe"][self.gulasch], -5.0, places=2)
        self.assertAlmostEqual(g["recipe"][self.dal], 1.5, places=2)

    def test_rejected_ai_suggestion_without_reason(self):
        d = day_in(3)
        v1 = plan.suggest(d, self.gulasch, "AI", source="ai", ballot=False)
        plan.suggest(d, self.dal, A)
        plan.vote(v1, B, "no")
        plan.vote(v1, C, "no")
        s = learning._day_signals(plan.day(d), day_in(0), 1.5)
        self.assertEqual(sorted((x["kind"], x["recipe_id"]) for x in s), [("chosen", self.dal), ("rejected", self.gulasch)])

    def test_ai_beats_ai(self):
        d = day_in(4)
        v1 = plan.suggest(d, self.gulasch, "AI", source="ai", ballot=False)
        v2 = plan.suggest(d, self.dal, "AI", source="ai", ballot=False)
        plan.vote(v2, A, "yes")
        plan.vote(v2, B, "yes")
        t = plan.day(d)
        self.assertEqual(t["winner"], v2)
        s = learning._day_signals(t, day_in(0), 1.5)
        self.assertEqual([(x["kind"], x["recipe_id"]) for x in s], [("replaced", self.gulasch)])
        self.assertNotEqual(v1, v2)

    def test_backup_of_a_suggestion_that_is_gone(self):
        learning.backup_suggestion({"id": 999999, "date": day_in(1), "recipe_id": self.dal}, A)
        self.assertEqual(db.rows("SELECT * FROM learn_log"), [])


# ---------------------------------------------------------------- preferences
@unittest.skipUnless(CRYPTO, "cryptography fehlt")
class Preferences(Base):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        k = mock.patch.object(preferences, "KEY", os.path.join(folder.name, "v.key"))
        k.start()
        self.addCleanup(k.stop)

    def test_same_entry_twice_and_limit(self):
        vid = preferences.enter(A, "dislike", "Koriander")
        self.assertEqual(preferences.enter(A, "dislike", " koriander "), vid)
        self.assertEqual(len(preferences.owned(A)), 1)
        with mock.patch.object(preferences, "MAX_PER_KIND", 1):
            with self.assertRaises(ValueError):
                preferences.enter(A, "dislike", "Rosinen")
            self.assertTrue(preferences.enter(A, "allergy", "Nüsse"))     # the other list still has room

    def test_broken_entry_is_ignored(self):
        preferences.enter(A, "allergy", "Erdnüsse")
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", B, "dislike", "kein-fernet-token", 1.0)
        self.assertEqual(preferences.planning_entries(), [(A, "allergy", preferences._matcher("Erdnüsse"))])


class Duplicates(Base):
    def test_similar_title_with_same_ingredients(self):
        a = db.save_recipe({"title": "Linsensuppe", "ingredients": ["250 g rote Linsen"], "steps": ["Kochen."], "source": "https://a.de/1"})
        b = db.save_recipe({"title": "Linsensuppe Indisch", "ingredients": ["250 g rote Linsen"], "steps": ["Kochen."],
                            "source": "https://b.de/2"})
        db.save_recipe({"title": "Linsensuppe Persisch", "ingredients": ["1 Zwiebel"], "steps": ["Kochen."]})
        pairs = preferences.duplicates()
        self.assertEqual([(p["a"]["id"], p["b"]["id"], p["reason"]) for p in pairs], [(a, b, _('same ingredients'))])

    def test_merge_errors_and_source(self):
        a = recipe("Gulasch", ["1 kg Rind"])
        b = db.save_recipe({"title": "Gulasch 2", "ingredients": ["1 kg Rind"], "steps": ["Kochen."], "source": "https://x.de/g"})
        self.assertRaises(ValueError, preferences.merge, a, a)
        self.assertRaises(ValueError, preferences.merge, a, 999999)
        preferences.merge(a, b)
        self.assertEqual(db.one("SELECT source FROM recipes WHERE id=?", a)["source"], "https://x.de/g")
        self.assertIsNone(db.one("SELECT 1 FROM recipes WHERE id=?", b))


# ---------------------------------------------------------------- shopping
class Shopping(Base):
    def test_section_name(self):
        self.assertIsNone(shopping._section_name(None))
        self.assertIsNone(shopping._section_name(42))
        self.assertIsNone(shopping._section_name("Gibt es nicht"))

    def test_unusable_ai_answer_is_not_remembered(self):
        out = io.StringIO()
        with mock.patch("ai.question_json", return_value=({"zzzunbekannt": 42, "qqqding": "Gibt es nicht"}, "test")), \
                contextlib.redirect_stdout(out):
            remembered = shopping.sections_learn(["zzzunbekannt", "qqqding"])
        self.assertEqual(remembered, {})
        self.assertEqual(db.rows("SELECT * FROM section_memory"), [])
        self.assertIn("0", out.getvalue())

    def test_ai_preparation_failing_and_courses(self):
        today, tomorrow = day_in(0), day_in(1)
        plan.course_add(today, "dessert", A, text="Salz")
        plan.course_add(tomorrow, "starter", A, text="Brot")
        db.run("INSERT INTO pantry (name, staple) VALUES ('salz', 1)")
        out = io.StringIO()
        with mock.patch("ingredients_ai.prepare", side_effect=RuntimeError("keine KI")), \
                mock.patch("ai.question_json", side_effect=RuntimeError("off")), contextlib.redirect_stdout(out):
            e = shopping.compute([], days=2, remember=False, days_choice=[today])
        self.assertIn("keine KI", out.getvalue())
        self.assertEqual(e["left_out"], ["Salz"])                           # always at home
        self.assertEqual([x["date"] for x in e["days"]], [today])          # tomorrow was not chosen
        self.assertEqual(e["items"], [])
        self.assertEqual(db.rows("SELECT * FROM shopped"), [])              # remember=False

    def test_used_up_already_on_the_list(self):
        db.run("INSERT INTO pantry (name, staple, used_up) VALUES ('mehl', NULL, 1)")
        with mock.patch("ai.question_json", side_effect=RuntimeError("off")), contextlib.redirect_stdout(io.StringIO()):
            e = shopping.compute(["Mehl"], days=0, remember=False)
        self.assertEqual(e["items"], ["Mehl"])
        self.assertEqual(db.one("SELECT used_up FROM pantry WHERE name='mehl'")["used_up"], 1)

    def test_broken_remembered_for(self):
        db.run("INSERT OR REPLACE INTO remembered VALUES ('_system','shopping_for',?)", "{kaputt")
        self.assertEqual(shopping.for_remembered(), {})


if __name__ == "__main__":
    unittest.main()
