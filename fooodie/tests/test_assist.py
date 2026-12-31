# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Voice assistant (HA Assist): answers in the language of the conversation, cooking by voice, speaker = household,
votes only for a person HA itself recorded, sentences valid for HA, automation built for all languages."""
import datetime as dt
import os
import time
import unittest
from unittest import mock

import api
import assist as A
import assist_sentences as S
import db as db
import i18n
import plan
import settings

P = os.environ["FOOODIE_VOTERS"].split(",")[0]


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Reason(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.lasagne = db.save_recipe({"title": "Spinach lasagne", "servings": 4,
                                            "ingredients": ["500 g minced beef", "2 tbsp olive oil", "## For the sauce", "200 ml cream"],
                                            "steps": ["Brown the mince.", "Simmer the sauce for 10 minutes.", "Bake for 30 min."]})
        self.curry = db.save_recipe({"title": "Vegetable curry", "ingredients": ["1 courgette"], "steps": ["Cook."]})
        plan.suggest(day_in(0), self.lasagne, P)
        A._cook.clear()
        run = mock.patch("ha_users.run", return_value={"user_id": None})        # real run of a speaker
        self.run = run.start()
        self.addCleanup(run.stop)

    def tearDown(self):
        i18n.apply(None)

    def ask(self, **d):
        """The run that HA's trace shows carries what was said: the same intent and slots as the request."""
        base = self.run.return_value
        if isinstance(base, dict) and "intent" not in base:
            self.run.return_value = dict(base, intent=d.get("intent", ""),
                                         slots={k: d[k] for k in ("day", "dish", "ingredient") if k in d})
        try:
            return A.answer(d, lambda date: {"entries": 7})["answer"]
        finally:
            if self.run.return_value is not base and isinstance(base, dict) and "intent" not in base:
                self.run.return_value = base


class Days(Reason):
    def test_all_languages(self):
        h = dt.date(2026, 12, 2)                                       # Wednesday
        for text, code, should in [("tomorrow", "en", 1), ("day after tomorrow", "en", 2), ("übermorgen", "de", 2), ("tomorrow", "de", 1),
                                 ("mañana", "es", 1), ("pasado mañana", "es", 2), ("après-demain", "fr", 2), ("demain", "fr", 1),
                                 ("overmorgen", "nl", 2), ("dopodomani", "it", 2), ("el viernes", "es", 2), ("vendredi", "fr", 2),
                                 ("vrijdag", "nl", 2), ("venerdì", "it", 2), ("next wednesday", "en", 7), ("mittwoch", "de", 0), ("on friday", None, 2)]:
            with self.subTest(text, lang=code):
                self.assertEqual(A.date_off(text, code, h), h + dt.timedelta(days=should), text)
        self.assertIsNone(A.date_off("lasagne", "en", h))


class Answer(Reason):
    def test_english(self):
        self.assertEqual(self.ask(intent="meal", day="today", language="en"), "Today there is Spinach lasagne.")
        self.assertIn("Nothing is planned for tomorrow", self.ask(intent="meal", day="tomorrow", language="en"))
        a = self.ask(intent="ingredients", dish="lasagne", language="en")
        self.assertIn("500 grams minced beef", a)
        self.assertIn("2 tablespoons olive oil", a)
        self.assertNotIn("##", a)

    def test_answer_in_conversation_language(self):
        self.assertEqual(self.ask(intent="meal", day="today", language="de"), "Heute gibt es Spinach lasagne.")
        self.assertEqual(self.ask(intent="meal", day="hoy", language="es"), "Hoy hay Spinach lasagne.")
        self.assertIn("Aujourd’hui, il y a", self.ask(intent="meal", day="aujourd'hui", language="fr"))
        self.assertIn("Vandaag eten we", self.ask(intent="meal", day="vandaag", language="nl"))
        self.assertIn("Oggi c’è", self.ask(intent="meal", day="oggi", language="it"))

    def test_cook(self):
        self.assertIn("Step 1 of 3", self.ask(intent="cook", dish="spinach lasagne", device="k", language="en"))
        a = self.ask(intent="next", device="k", language="en")
        self.assertIn("Step 2 of 3", a)
        self.assertIn("10 minutes", a)
        self.assertIn("Schritt 2 von 3", self.ask(intent="retry", device="k", language="de"))
        self.assertIn("Nothing is being cooked", self.ask(intent="next", device="other", language="en"))

    def test_voice_steps_follow_the_open_cooking_page(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
        with mock.patch("ha.available", return_value=True), mock.patch("ha.fire_event") as fire:
            self.assertIn("Step 2 of 3", self.ask(intent="next", device="kitchen", language="en"))
            self.assertEqual(A._cook["ui:" + P]["step"], 1)
            fire.assert_called_once_with("fooodie_cooking_step", {"action": "step", "recipe_id": self.lasagne,
                                                                    "step": 1, "who": P})
            A.ui_cooking(P, {"action": "step", "recipe_id": self.lasagne, "step": 2})
            self.assertIn("Step 2 of 3", self.ask(intent="back", device="kitchen", language="en"))
            self.assertEqual(A._cook["ui:" + P]["step"], 1)
            A.ui_cooking(P, {"action": "close", "recipe_id": self.lasagne, "step": 1})
            self.assertNotIn("ui:" + P, A._cook)

    def test_a_late_close_ends_nothing_opened_after_it(self):
        """Closed without a connection, opened again on another card or device: the close, told later, is an old one (CodeRabbit)."""
        close = {"action": "close", "recipe_id": self.lasagne, "step": 1}
        for ago, stays in ((None, False), (0, False), (-60, False), ("4", False), (60, True), (1e400, True)):
            with self.subTest(ago=ago):
                A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
                A.ui_cooking(P, dict(close, ago=ago))
                self.assertEqual("ui:" + P in A._cook, stays)
        A._cook["ui:" + P]["ts"] -= 61                             # opened before it was closed
        A.ui_cooking(P, dict(close, ago=60))
        self.assertNotIn("ui:" + P, A._cook)
        with self.assertRaises(A.Error):
            A.ui_cooking(P, dict(close, ago="x"))

    def test_a_late_close_ends_only_the_cooking_mode_it_belongs_to(self):
        """Opened on another card two seconds after the close: by the time alone the two cannot be told apart."""
        page = {"recipe_id": self.lasagne, "step": 0}
        for opened, closed, stays in (("b", "a", True), ("a", "a", False), ("", "a", False), ("b", "", False)):
            with self.subTest(opened=opened, closed=closed), mock.patch.dict(A._closed, clear=True):
                A.ui_cooking(P, {**page, "action": "open", "session": opened})
                A._cook["ui:" + P]["ts"] -= 28
                A.ui_cooking(P, {**page, "action": "close", "session": closed, "ago": 30})
                self.assertEqual("ui:" + P in A._cook, stays)

    def test_a_step_slower_than_the_close_after_it_opens_nothing(self):
        page = {"recipe_id": self.lasagne, "step": 0}
        with mock.patch.dict(A._closed, clear=True):
            now = A.ui_cooking(P, {**page, "action": "open", "session": "a"})["now"]
            A.ui_cooking(P, {**page, "action": "close", "session": "a"})
            for tapped in ({}, {"at": now - 1}, {"at": now + 0.3}):    # without the clock of the answers, by it, ahead
                with self.subTest(tapped=tapped):
                    self.assertTrue(A.ui_cooking(P, {**page, "action": "step", "session": "a", **tapped})["ok"])
                    self.assertNotIn("ui:" + P, A._cook)
            A.ui_cooking(P, {**page, "action": "open", "session": "b"})
            A.ui_cooking(P, {**page, "action": "step", "step": 1, "session": "a"})
            self.assertEqual((A._cook["ui:" + P]["session"], A._cook["ui:" + P]["step"]), ("b", 0))
            A.ui_cooking(P, {**page, "action": "close", "session": "b"})
            self.assertNotIn("ui:" + P, A._cook)
            # the same cooking mode in a doubled tab goes on: tapped after the close, or long after it
            A.ui_cooking(P, {**page, "action": "step", "session": "a", "at": time.monotonic() + 1})
            self.assertEqual(A._cook["ui:" + P]["session"], "a")
            A._closed["ui:" + P, "b"] -= A.ON_ITS_WAY
            A.ui_cooking(P, {**page, "action": "step", "session": "b"})
            self.assertEqual(A._cook["ui:" + P]["session"], "b")
            for i in range(210):
                A.ui_cooking(P, {**page, "action": "close", "session": "s%d" % i})
            self.assertEqual((len(A._closed), ("ui:" + P, "b") in A._closed), (200, False))

    def test_a_slow_report_does_not_undo_what_was_said_after_the_tap(self):
        """The card says when it was tapped by the clock of the answers: the way of the request does not count."""
        page = {"action": "step", "recipe_id": self.lasagne, "step": 0}
        A._said.clear()
        tapped = A.ui_cooking(P, {**page, "action": "open"})["now"]
        A._keep_said("step", self.lasagne, 1, P)
        # (the clock of before a restart may be far ahead: then only “ago” counts)
        for at, ago, step in ((tapped, 0, 1), (time.monotonic() + 900, 30, 1), (time.monotonic() + 0.001, 0, 0),
                              (time.monotonic() + 900, 0, 0)):
            with self.subTest(at=at):
                time.sleep(0.02)
                A.ui_cooking(P, {**page, "at": at - 0.0001, "ago": ago})
                self.assertEqual(A._cook["ui:" + P]["step"], step)
        with self.assertRaises(A.Error):
            A.ui_cooking(P, {**page, "at": "x"})

    def test_a_card_asks_what_was_said(self):
        """Home Assistant lets only administrators follow the event: everybody else's card asks, and hears only its
        own person."""
        A._said.clear()                                                          # (what other tests said)

        def heard(since="", who=P):
            return api.handle(api.Caller(safe_who=who), "GET", "/assist/cooking", {"since": since}, {})
        status, first = heard()
        self.assertEqual((status, first["events"], first["on"]), (200, [], False))
        on = mock.patch.dict(settings.current, {"voice_assistant": "on"})
        on.start()
        self.addCleanup(on.stop)
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
        self.ask(intent="next", device="kitchen", language="en")          # (kept without Home Assistant, too)
        said = {"action": "step", "recipe_id": self.lasagne, "step": 1, "who": P}
        _status, now = heard(first["last"])
        self.assertEqual(now, {"on": True, "last": A._place(A._last_said()), "events": [said], "now": mock.ANY})
        self.assertEqual(heard()[1]["events"], [said])                           # asked late: all since it was opened
        self.assertEqual(heard(now["last"])[1]["events"], [])
        self.assertEqual(heard(first["last"], "Sam")[1]["events"], [])       # somebody else's page
        A._keep_said("step", self.curry, 0)                                  # the household: whoever has it open
        self.assertEqual([e["recipe_id"] for e in heard(now["last"], "Sam")[1]["events"]], [self.curry])
        self.assertEqual((heard(A._run + "-x")[0], heard(who=None)[0]), (400, 400))
        self.assertEqual(api.handle(api.Caller(safe_who=P, api_key=True), "GET", "/assist/cooking", {}, {})[0], 400)
        self.assertEqual(heard("another-1000", "Sam")[1]["events"][-1]["recipe_id"], self.curry)   # restarted
        A._keep_said("step", self.curry, 1, P)
        self.assertEqual(heard("", "Sam")[1]["last"], A._place(A._last_said() - 1))    # not even that somebody spoke
        page = {"action": "open", "recipe_id": self.lasagne, "step": 0}
        mine, theirs = A.ui_cooking(P, page)["last"], A.ui_cooking("Sam", page)["last"]
        self.assertEqual((mine, theirs), (heard()[1]["last"], heard("", "Sam")[1]["last"]))
        A._cook.pop("ui:Sam")                                                    # (one page: that is the one meant)
        self.ask(intent="end", device="kitchen", language="en")                  # before the page has asked at all
        self.assertEqual([e["action"] for e in heard(str(mine))[1]["events"]], ["end"])

    def test_nobody_pushes_out_what_others_have_not_heard_yet(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
        A._keep_said("step", self.lasagne, 1, P)
        for step in range(60):
            A._keep_said("step", self.lasagne, step, "Sam")
        self.assertEqual([e["step"] for e in A.heard(P, None)["events"]], [1])
        self.assertEqual(len(A._said["Sam"]), 50)

    def test_a_tap_right_after_a_spoken_step_is_the_later_one(self):
        """… also when the event of Home Assistant for the step is still on its way."""
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})

        def tap(*_event):
            A.ui_cooking(P, {"action": "step", "recipe_id": self.lasagne, "step": 0})
        with mock.patch.object(A, "_cooking_event", side_effect=tap):
            self.ask(intent="next", device="kitchen", language="en")
        self.assertEqual(A.heard(P, None)["events"], [])

    def test_what_was_said_before_the_page_was_turned_is_over(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
        since = A.heard(P, None)["last"]
        A._keep_said("step", self.lasagne, 1, P)
        self.assertEqual([e["step"] for e in A.heard(P, None)["events"]], [1])     # the first question came late
        A.ui_cooking(P, {"action": "step", "recipe_id": self.lasagne, "step": 0})
        self.assertEqual(A.heard(P, since)["events"], [])
        A._keep_said("step", self.lasagne, 1, P)
        self.assertEqual([e["step"] for e in A.heard(P, since)["events"]], [1])

    def test_after_a_restart_a_card_hears_what_was_said_since(self):
        """Its number is of before the restart, and the numbers begin anew: also when the end has just the number that
        the card holds already."""
        with mock.patch.dict(A._said, clear=True), mock.patch.dict(A._cook, clear=True):
            for step in (0, 1):
                A._keep_said("step", self.lasagne, step, P)
            held = A.heard(P, None)["last"]
            A._said.clear()
            with mock.patch.object(A, "_run", "another"):
                A._keep_said("start", self.lasagne, 0, P)
                A._keep_said("end", self.lasagne, 3, P)
                now = A.heard(P, held)
                self.assertEqual(held.split("-")[1], now["last"].split("-")[1])
                self.assertEqual([e["action"] for e in now["events"]], ["start", "end"])
                self.assertEqual(A.heard(P, now["last"])["events"], [])

    def test_a_report_told_late_does_not_undo_what_was_said_after_the_tap(self):
        def tell(ago, action="step"):
            return A.ui_cooking(P, {"action": action, "recipe_id": self.lasagne, "step": 0, "ago": ago})["last"]
        for action in ("step", "open"):
            with self.subTest(action):
                A._said.clear()                                                        # (what other tests said)
                tell(0, "open")
                A._keep_said("step", self.lasagne, 1, P)
                A._keep_said("step", self.curry, 0, P)                                 # (another dish does not count)
                since = tell(30, action)
                self.assertEqual(A._cook["ui:" + P]["step"], 1)
                self.assertEqual([e["step"] for e in A.heard(P, since)["events"]
                                  if e["recipe_id"] == self.lasagne], [1])
                since = tell(-5, action)                                               # tapped after it: the tap counts
                self.assertEqual((A._cook["ui:" + P]["step"], A.heard(P, since)["events"]), (0, []))
        with mock.patch.object(A.time, "time", return_value=time.time() - 3600):       # the clock was set back since
            tell(0)
        self.assertEqual(A._cook["ui:" + P]["step"], 0)
        A.ui_cooking(P, {"action": "close", "recipe_id": self.lasagne, "step": 0})
        A._keep_said("end", self.lasagne, 3, P)
        since = tell(30)
        self.assertNotIn("ui:" + P, A._cook)                                           # ended by voice: stays so
        self.assertEqual(A.heard(P, since)["events"][-1]["action"], "end")

    def test_a_page_that_slept_stays_open_when_the_dish_was_started_again(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 1})
        A._keep_said("end", self.lasagne, 3)
        A._keep_said("end", self.curry, 2)
        self.assertEqual([e["action"] for e in A.heard(P, None)["events"]], ["end", "end"])
        A._keep_said("start", self.lasagne, 0, P)
        A._keep_said("step", self.lasagne, 1, P)
        self.assertEqual([(e["action"], e["recipe_id"]) for e in A.heard(P, None)["events"]],
                         [("end", self.curry), ("start", self.lasagne), ("step", self.lasagne)])

    def test_household_voice_uses_only_unambiguous_open_page(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
        A.ui_cooking("Another person", {"action": "open", "recipe_id": self.curry, "step": 0})
        self.assertIn("Nothing is being cooked", self.ask(intent="next", device="kitchen", language="en"))

    def test_voice_end_closes_the_visible_cooking_page(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 1})
        with mock.patch("ha.available", return_value=True), mock.patch("ha.fire_event") as fire:
            self.assertEqual(self.ask(intent="end", device="kitchen", language="en"), "Enjoy your meal!")
            self.assertNotIn("ui:" + P, A._cook)
            fire.assert_called_once_with("fooodie_cooking_step", {"action": "end", "recipe_id": self.lasagne,
                                                                    "step": 3, "who": P})

    def test_household_plans_matches_but_not(self):
        a = self.ask(intent="plan_days", dish="vegetable curry", day="tomorrow", language="en")
        self.assertIn("Vegetable curry is planned for tomorrow", a)
        v = db.one("SELECT * FROM suggestions WHERE date=?", day_in(1))
        self.assertEqual((v["author"], v["source"]), (A.HOUSEHOLD, "voice"))
        self.assertFalse(db.rows("SELECT * FROM votes WHERE suggestion_id=?", v["id"]))

    def test_vote_only_with_ha_expiry(self):
        self.assertIn("Home Assistant app", self.ask(intent="vote_against", dish="lasagne", language="en", user_id="u1"))
        self.run.return_value = {"user_id": "u1"}
        with mock.patch("ha_users.user", return_value=[{"id": "u1", "name": P}]):
            a = self.ask(intent="vote_against", dish="lasagne today", language="en", run="ctx")
        self.run.assert_called_with(A.AUTOMATION, "ctx")
        self.assertIn("You're against it", a)
        self.assertEqual(db.one("SELECT value FROM votes WHERE who=?", P)["value"], "no")

    def test_without_real_run_nothing(self):
        self.run.return_value = None                     # rest_command called by hand
        self.assertIn("only answers its voice assistant", self.ask(intent="meal", day="today", language="en"))
        self.assertIn("only answers its voice assistant", self.ask(intent="plan_days", dish="curry", day="tomorrow", language="en"))
        self.assertFalse(db.one("SELECT 1 FROM suggestions WHERE date=?", day_in(1)))

    def test_rights_the_person(self):
        self.run.return_value = {"user_id": "g1"}
        with mock.patch("ha_users.user", return_value=[{"id": "g1", "name": "Guest"}]), \
                mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Guest", "FOOODIE_ONLY_LISTED_USERS": "true"}):
            self.assertIn("Today there is", self.ask(intent="meal", day="today", language="en"))       # read may ask
            self.assertIn("only look things up", self.ask(intent="plan_days", dish="curry", day="tomorrow", language="en"))
        with mock.patch("ha_users.user", return_value=[{"id": "g1", "name": "Stranger"}]), \
                mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}):
            self.assertIn("only answers", self.ask(intent="meal", day="today", language="en"))         # no access

    def test_shopping_and_unknown(self):
        self.assertIn("7 items", self.ask(intent="shopping", day="today", language="en"))
        self.assertIn("can't do that", self.ask(intent="hack", language="en"))

    def test_swap_as_household(self):
        with mock.patch("ai.question_json", side_effect=RuntimeError("off")):
            a = self.ask(intent="swap", day="today", language="en")
        self.assertTrue(a.startswith("New suggestion") or "anything else" in a, a)


class Hardening(Reason):
    """Security scan of 2026-12-12: F1, F3, F4/F16/F23/F30 and F33."""

    def test_a_long_run_of_digits_in_a_step_is_read_at_once(self):
        r = {"steps": ["1" * 20000, "Simmer for 10-15 min.", "Rest 5 Min."]}
        start = time.monotonic()
        self.assertEqual(A._step_sentence(r, 0), A._("Step %d of %d: %s") % (1, 3, r["steps"][0]))   # no timer offered
        self.assertLess(time.monotonic() - start, 1)                       # was cubic: about 10^12 steps (F1)
        self.assertEqual(A._MINUTES.search(r["steps"][1]).groups(), ("10", "15"))
        self.assertEqual(A._MINUTES.search(r["steps"][2]).groups(), ("5", None))
        self.assertIsNone(A._MINUTES.search("Bake 12345 min."))           # five digits are no minutes

    def test_a_very_long_dish_is_cut_before_the_fuzzy_search(self):
        start = time.monotonic()
        self.assertIsNone(A.recipe_find("x" * 1_000_000))
        self.assertLess(time.monotonic() - start, 1)                       # F3
        self.assertEqual(A.recipe_find("Spinach lasagne" + " " * 300 + "x" * 5000)["id"], self.lasagne)

    def test_a_long_dish_keeps_its_day(self):
        title = "L" + "a" * 199                                            # a title as long as titles may be
        rid = db.save_recipe({"title": title, "ingredients": ["1 egg"], "steps": ["Cook."]})
        self.assertIn("planned", self.ask(intent="plan_days", dish=title + " the day after tomorrow", language="en"))
        self.assertTrue(db.one("SELECT 1 FROM suggestions WHERE date=? AND recipe_id=?", day_in(2), rid))

    def test_a_run_counts_only_for_what_was_said_in_it(self):
        self.run.return_value = {"user_id": None, "intent": "meal", "slots": {"day": "today"}}
        self.assertIn("Today there is", A.answer({"intent": "meal", "day": "today", "language": "en", "run": "c"},
                                                 lambda date: {})["answer"])
        for d in ({"intent": "swap", "day": "today"},                           # another intent on the same run
                  {"intent": "meal", "day": "tomorrow"},                        # another day
                  {"intent": "meal", "day": "today", "dish": "curry"}):         # a slot that was never said
            with self.subTest(d):
                self.assertEqual(A.who_speaks(dict(d, run="c")), ("no", None))
        self.run.return_value = None                                            # started by hand: no run at all
        self.assertEqual(A.who_speaks({"intent": "meal", "run": "c"}), ("no", None))

    def test_a_read_only_speaker_drives_only_their_own_cooking_page(self):
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 0})
        self.run.return_value = {"user_id": "g1"}
        with mock.patch("ha_users.user", return_value=[{"id": "g1", "name": "Guest"}]), \
                mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Guest", "FOOODIE_ONLY_LISTED_USERS": "true"}), \
                mock.patch.object(A, "_cooking_event") as fired:
            self.assertIn("Nothing is being cooked", self.ask(intent="end", device="phone", language="en"))
        self.assertIn("ui:" + P, A._cook)                                        # Alex's page stays open (F33)
        fired.assert_not_called()

    def test_a_read_only_speaker_leaves_another_persons_session_on_the_same_speaker(self):
        A._cook["phone", P] = {"recipe_id": self.lasagne, "step": 1, "ts": time.time(), "who": P}
        A.ui_cooking(P, {"action": "open", "recipe_id": self.lasagne, "step": 1})
        self.run.return_value = {"user_id": "g1"}
        guest = mock.patch("ha_users.user", return_value=[{"id": "g1", "name": "Guest"}])
        rights = mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Guest", "FOOODIE_ONLY_LISTED_USERS": "true"})
        with guest, rights, mock.patch.object(A, "_cooking_event") as fired:
            for intent in ("next", "end"):
                self.assertIn("Nothing is being cooked", self.ask(intent=intent, device="phone", language="en"))
            fired.assert_not_called()
            A.ui_cooking("Guest", {"action": "open", "recipe_id": self.lasagne, "step": 0})
            self.ask(intent="end", device="phone", language="en")                 # the guest's own page ends
        self.assertEqual(A._cook["phone", P]["step"], 1)                             # Alex's voice session is untouched
        self.assertNotIn("ui:Guest", A._cook)
        n = len(db.recipe(self.lasagne)["steps"])
        A._cook["ui:Guest"] = {"recipe_id": self.lasagne, "step": n - 1, "ts": time.time(), "who": "Guest", "ui": True}
        with guest, rights, mock.patch.object(A, "_cooking_event"):
            self.ask(intent="next", device="phone", language="en")                 # past the last step: own page closes
        self.assertIn(("phone", P), A._cook)


class Sentences(unittest.TestCase):
    def test_bundled_sentences_valid(self):
        for c, d in S.SENTENCES.items():
            with self.subTest(c):
                self.assertEqual(set(d), set(S.INTENTS), c)
                for k, items in d.items():
                    space = set().union(*[set(S.PLACEHOLDER.findall(v)) for v in S.SENTENCES["en"][k]])
                    for x in items:
                        self.assertEqual(S.check_sentence(x), [], (c, x))
                        self.assertLessEqual(set(S.PLACEHOLDER.findall(x)), space, (c, x))
                self.assertTrue(S.check_days(S.DAYS[c]), c)

    def test_check_findet_error(self):
        self.assertIn("brackets", S.check_sentence("what is [for (dinner"))
        self.assertIn("placeholder", S.check_sentence("cook {food}"))
        self.assertIn("adjacent", S.check_sentence("we eat {dish} {day}"))

    def test_slots_must_match_the_template(self):
        for sentence, template, expected in (("cook {dish}", "cook {dish} today", []),
                                             ("cook {dish}", "what is on {day}", ["placeholder"]),
                                             ("cook something", "cook {dish}", ["placeholder"])):
            with self.subTest(sentence=sentence, template=template):
                self.assertEqual(S.check_sentence(sentence, template), expected)

    def test_automation_all_languages(self):
        a = A.automation(["en", "de", "es"])
        server = next(t for t in a["triggers"] if t["id"] == "meal")
        self.assertIn("what's for (dinner|lunch|food) [today]", server["command"])
        self.assertTrue(any("qué" in x for x in server["command"]))
        self.assertIn("{{ context.id }}", str(a["actions"]))
        self.assertIn("rest_command.fooodie_post", str(a["actions"]))

    def test_ai_language(self):
        import tempfile

        import translation
        answer = {"sentences": {k: ["co {dish}" if "{dish}" in v[0] else "po {day}" if "{day}" in v[0] else "slovo"]
                              for k, v in S.SENTENCES["en"].items()},
                   "days": ["dnes", "zítra", "pozítří", "včera", "příští", ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]]}
        answer["sentences"]["meal"].append("kaputt [satz")
        with mock.patch.object(translation, "FOLDER", tempfile.mkdtemp()):
            good = A._ai_generate("cs", question=lambda p: answer)
            self.assertNotIn("kaputt [satz", good["meal"])
            self.assertEqual(A.date_off("zítra", "cs", dt.date(2026, 12, 2)), dt.date(2026, 12, 3))
            self.assertTrue(A.sentences("cs"))
        with self.assertRaises(A.Error):
            A._ai_generate("cs", question=lambda p: {"sentences": {}, "days": ["x"]})


class Endpoint(unittest.TestCase):
    def test_only_by_ha(self):
        import server
        db.reconnect(":memory:")
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = None, None
        h.client_address = ("192.168.1.50", 1234)
        with self.assertRaises(plan.Error):
            h._api("POST", "/assist", {}, {"intent": "week"})
        h.client_address = (server.HA_CORE, 1234)
        with mock.patch("ha_users.run", return_value={"user_id": None, "intent": "week", "slots": {}}) as run:
            with mock.patch.dict(server.settings.current, {"voice_assistant": "off"}):    # switched off: no look-up in HA
                self.assertIn("answer", h._api("POST", "/assist", {}, {"intent": "week", "language": "en", "run": "r1"}))
            run.assert_not_called()
            with mock.patch.dict(server.settings.current, {"voice_assistant": "on"}):
                self.assertIn("answer", h._api("POST", "/assist", {}, {"intent": "week", "language": "en"}))
        i18n.apply(None)


if __name__ == "__main__":
    unittest.main()
