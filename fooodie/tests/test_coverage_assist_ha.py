# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Remaining paths of assist.py (cooking page, voice steps, triggers), ha.py (host addresses, Einkaufsliste rename and
tick-off), ha_users.py (WebSocket edge cases, event watcher, voice runs), keys.py (pepper creation, throttling) and
ingredients.py (foreign-language words, odd amounts, long steps) – Home Assistant and the network are mocked."""
import io
import json
import os
import shutil
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from unittest import mock

import assist as A
import assist_sentences as S
import db
import ha
import ha_users
import i18n
import ingredients
import keys


# ---------------------------------------------------------------- assist.py
class AssistBase(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        A._cook.clear()
        self.addCleanup(A._cook.clear)
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)
        self.dal = db.save_recipe({"title": "Lentil dal", "ingredients": ["200 g red lentils"],
                                   "steps": ["Cook for 10 min.", "Serve."]})
        p = mock.patch.object(A, "_cooking_event")
        self.event = p.start()
        self.addCleanup(p.stop)

    def voice(self, step=0, ts=None, who=None):
        return {"recipe_id": self.dal, "step": step, "ts": time.time() if ts is None else ts, "who": who}


class CookingEvent(unittest.TestCase):
    def test_without_person_no_who(self):
        with mock.patch("ha.available", return_value=True), mock.patch("ha.fire_event") as fire:
            A._cooking_event("start", "7", "0")
        fire.assert_called_once_with("fooodie_cooking_step", {"action": "start", "recipe_id": 7, "step": 0})

    def test_failure_does_not_break_the_answer(self):
        with mock.patch("ha.available", return_value=True), mock.patch("ha.fire_event", side_effect=OSError("down")) as fire:
            self.assertIsNone(A._cooking_event("step", 7, 1, "Alex"))
        fire.assert_called_once()


class UiCooking(AssistBase):
    def test_invalid_pages(self):
        for name, data in (("recipe id not a number", {"action": "open", "recipe_id": "x"}),
                           ("step None", {"action": "open", "recipe_id": self.dal, "step": None}),
                           ("step 3", {"action": "open", "recipe_id": self.dal, "step": 3}),
                           ("unknown recipe", {"action": "open", "recipe_id": 999999})):
            with self.subTest(name), self.assertRaises(A.Error, msg=data):
                A.ui_cooking("Alex", data)
        with self.assertRaisesRegex(A.Error, "action"):
            A.ui_cooking("Alex", {"action": "jump", "recipe_id": self.dal, "step": 1})
        self.assertEqual(A._cook, {})

    def test_close_without_open_page(self):
        A._cook["dev", None] = self.voice()
        self.assertEqual(A.ui_cooking("Alex", {"action": "close", "recipe_id": self.dal}), {"ok": True})
        self.assertEqual(list(A._cook), [("dev", None)])

    def test_open_moves_the_voice_session_along(self):
        A._cook["dev", "Alex"] = self.voice(who="Alex")
        A._cook["other", "Sam"] = self.voice(who="Sam")
        A.ui_cooking("Alex", {"action": "step", "recipe_id": self.dal, "step": 1})
        self.assertEqual(A._cook["dev", "Alex"]["step"], 1)
        self.assertEqual(A._cook["other", "Sam"]["step"], 0)               # another person's speaker stays where it is
        self.assertTrue(A._cook["ui:Alex"]["ui"])


class Cook(AssistBase):
    def test_old_sessions_dropped_and_table_bounded(self):
        A._cook["stale", None] = self.voice(ts=0)
        for n in range(50):
            A._cook["dev%d" % n, None] = self.voice(ts=time.time() - 100 + n)
        answer = A.cook("new", "Lentil dal", "", "en")
        self.assertIn("Step 1 of 2", answer)
        self.assertNotIn(("stale", None), A._cook)
        self.assertNotIn(("dev0", None), A._cook)                           # the oldest made room
        self.assertEqual(len(A._cook), 50)
        self.assertEqual(A._cook["new", None]["step"], 0)

    def test_started_anew_the_open_page_starts_anew(self):
        """Else “next” would go on from the step the page was at."""
        for person in ("Alex", None):
            with self.subTest(person=person):
                A.ui_cooking("Alex", {"action": "open", "recipe_id": self.dal, "step": 1})
                A.cook("dev", "Lentil dal", "", "en", person)
                self.assertIn("Step 2 of 2", A.step("dev", "next", person))
                A._cook.clear()

    def test_the_household_turns_every_page_of_the_recipe(self):
        """As the cards do: an event without a name is for all that have the recipe open."""
        for person in ("Alex", "Sam"):
            A.ui_cooking(person, {"action": "open", "recipe_id": self.dal, "step": 1})
        other = db.save_recipe({"title": "Curry", "ingredients": ["1 leek"], "steps": ["Cut.", "Cook."]})
        A.ui_cooking("Kim", {"action": "open", "recipe_id": other, "step": 1})

        def steps():
            return [A._cook["ui:" + person]["step"] for person in ("Alex", "Sam", "Kim")]
        A.cook("kitchen", "Lentil dal", "", "en")
        self.assertEqual(steps(), [0, 0, 1])
        A.step("kitchen", "next")
        self.assertEqual(steps(), [1, 1, 1])
        A.step("kitchen", "end")
        self.assertEqual(list(A._cook), ["ui:Kim"])

    def test_nobody_pushes_out_the_sessions_of_others(self):
        A.ui_cooking("Alex", {"action": "open", "recipe_id": self.dal, "step": 0})
        long_ago = time.time() - 99
        A._cook["kitchen", None] = self.voice(ts=long_ago)
        A._cook["phone", "Alex"] = self.voice(ts=long_ago, who="Alex")
        for n in range(A.OWN_SESSIONS + 5):
            A.cook("dev%d" % n, "Lentil dal", "", "en", "Sam")
        self.assertLessEqual({"ui:Alex", ("kitchen", None), ("phone", "Alex")}, set(A._cook))
        self.assertEqual([key for key in A._cook if key[1] == "Sam"],
                         [("dev%d" % n, "Sam") for n in range(5, A.OWN_SESSIONS + 5)])


class Steps(AssistBase):
    def test_stale_voice_session_is_forgotten(self):
        A._cook["dev", None] = self.voice(ts=0)
        with self.assertRaisesRegex(A.Error, "Nothing is being cooked"):
            A.step("dev", "next")
        self.assertNotIn(("dev", None), A._cook)

    def test_stale_page_of_the_person_is_ignored(self):
        """… and stays past its hours: nobody else's voice can drive it."""
        A._cook["dev", None] = self.voice()
        A._cook["ui:Alex"] = dict(self.voice(step=1, ts=0), ui=True, who="Alex")
        self.assertIn("Step 2 of 2", A.step("dev", "next", "Alex"))
        self.assertEqual((A._cook["dev", None]["step"], A._cook["ui:Alex"]["ts"]), (1, 0))

    def test_another_persons_session_is_left_alone(self):
        """Also for people who may plan, and whatever device is named."""
        A.ui_cooking("Alex", {"action": "open", "recipe_id": self.dal, "step": 0})
        A._cook["phone", "Alex"] = self.voice(who="Alex")
        before = {key: dict(session) for key, session in A._cook.items()}
        for device in ("ui:Alex", "phone"):
            for person, who in (("person", "Sam"), ("read", "Sam"), ("household", None)):
                for intent in ("cook", "next", "retry", "end"):
                    with self.subTest(device=device, person=person, intent=intent):
                        if (person, intent) != ("household", "cook"):
                            A.ui_cooking("Kim", {"action": "open", "recipe_id": self.dal, "step": 0})    # no single page
                            self.said(intent, device, (person, who))
                        self.assertEqual({key: A._cook[key] for key in before}, before)

    def said(self, intent, device, speaker):
        return A.answer({"intent": intent, "dish": "Lentil dal" if intent == "cook" else "", "device": device,
                         "language": "en"}, None, speaker)["answer"]

    def test_the_kitchen_speaker_goes_on_for_who_may_plan(self):
        A._cook["kitchen", None] = self.voice()
        self.assertIn("Step 2 of 2", self.said("next", "kitchen", ("person", "Sam")))
        self.assertEqual(A._cook["kitchen", None]["step"], 1)

    def test_who_goes_along_with_the_same_recipe(self):
        """The kitchen speaker moves nobody's own session; who may plan takes the kitchen's along."""
        A._cook["phone", "Alex"] = alex = self.voice(who="Alex")
        A._cook["kitchen", None] = kitchen = self.voice()
        self.said("next", "kitchen", ("household", None))
        self.assertEqual((kitchen["step"], alex["step"]), (1, 0))
        self.said("retry", "phone", ("person", "Alex"))
        self.assertEqual(kitchen["step"], 0)
        self.said("end", "kitchen", ("household", None))
        self.assertEqual(A._cook, {("phone", "Alex"): alex})

    def test_who_may_only_view_leaves_the_kitchen_speaker_alone(self):
        """Neither named, nor by a session or a page of their own with the same recipe."""
        A._cook["kitchen", None] = kitchen = self.voice()
        with mock.patch.object(A.plan, "access", return_value="read"):
            self.assertIn("Nothing is being cooked", self.said("next", "kitchen", ("read", "Sam")))
            self.said("cook", "phone", ("read", "Sam"))
            self.assertIn("Step 2 of 2", self.said("next", "phone", ("read", "Sam")))
            A.ui_cooking("Sam", {"action": "open", "recipe_id": self.dal, "step": 1})
            self.assertEqual(kitchen["step"], 0)
            self.said("end", "phone", ("read", "Sam"))
        self.assertEqual(A._cook, {("kitchen", None): kitchen})
        with mock.patch.object(A.plan, "access", return_value="full"):
            A.ui_cooking("Sam", {"action": "open", "recipe_id": self.dal, "step": 1})
        self.assertEqual(kitchen["step"], 1)

    def test_two_people_without_a_device_id(self):
        for who in ("Alex", "Sam"):
            self.said("cook", "", ("person", who))
        self.assertIn("Step 2 of 2", self.said("next", "", ("person", "Alex")))
        self.assertIn("Step 1 of 2", self.said("retry", "", ("person", "Sam")))

    def test_a_recipe_made_shorter_meanwhile_goes_on_at_its_end(self):
        for how, said in (("retry", "Step 2 of 2"), ("back", "Step 1 of 2"), ("next", "That was the last step")):
            A._cook.clear()
            A._cook["dev1", None] = self.voice(step=5)
            self.assertIn(said, A.step("dev1", how), how)

    def test_end_closes_every_speaker_of_the_recipe(self):
        A._cook["dev1", None] = self.voice()
        A._cook["dev2", None] = self.voice()
        self.assertEqual(A.step("dev1", "end"), "Enjoy your meal!")
        self.assertEqual(A._cook, {})
        self.event.assert_called_once_with("end", self.dal, 2, None)

    def test_last_step_closes_page_and_speakers(self):
        A._cook["ui:Alex"] = dict(self.voice(step=1), ui=True, who="Alex")
        A._cook["dev2", "Alex"] = self.voice(step=1, who="Alex")
        self.assertEqual(A.step("dev1", "next", "Alex"), "That was the last step. Enjoy your meal!")
        self.assertEqual(A._cook, {})
        self.event.assert_called_once_with("step", self.dal, 2, "Alex")


class Answers(AssistBase):
    def test_recipe_of_the_planned_day(self):
        with mock.patch("plan.winner_recipe", return_value=self.dal):
            self.assertEqual(A._recipe_off("", "tomorrow", "en")["id"], self.dal)

    def test_plan_days_without_winner_asks_for_votes(self):
        with mock.patch("plan.suggest") as suggest, mock.patch("plan.day", return_value={"winner": None, "suggestions": []}):
            answer = A.plan_days("Alex", "Lentil dal", "tomorrow", "en")
        self.assertIn("now everyone can vote", answer)
        suggest.assert_called_once()

    def test_without_language_the_current_one_stays(self):
        with mock.patch.object(i18n, "apply") as apply:
            res = A.answer({"intent": "nope", "language": ""}, lambda d: {}, speaker=("household", None))
        apply.assert_not_called()
        self.assertEqual(res, {"answer": "Fooodie can't do that yet."})

    def test_triggers_without_duplicates_or_invalid_sentences(self):
        intent = S.INTENTS[0]
        with mock.patch.object(A, "sentences", return_value={intent: ["good one", "good one", "bad one"]}), \
                mock.patch.object(S, "check_sentence", side_effect=lambda x: "invalid" if x == "bad one" else None):
            self.assertEqual(A.triggers(["en", "de"]), {intent: ["good one"]})


# ---------------------------------------------------------------- ha.py
class Ha(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(ha, "bridge", None)
        p.start()
        self.addCleanup(p.stop)

    def test_host_addresses_from_the_supervisor(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = json.dumps(
            {"data": {"interfaces": [{"ipv4": {"address": ["192.168.1.5/24"]}}, {"ipv4": None}]}}).encode()
        with mock.patch("ha.available", return_value=True), mock.patch("ha.token", return_value="tok"), \
                mock.patch("urllib.request.urlopen", return_value=answer) as urlopen:
            self.assertEqual(ha.host_addresses(), ["192.168.1.5/24"])
        req = urlopen.call_args[0][0]
        self.assertEqual(req.full_url, "http://supervisor/network/info")
        self.assertEqual(req.get_header("Authorization"), "Bearer tok")

    def test_host_addresses_outside_the_app(self):
        with mock.patch("ha.available", return_value=False), mock.patch("urllib.request.urlopen") as urlopen:
            self.assertEqual(ha.host_addresses(), [])
        urlopen.assert_not_called()

    def test_new_list_on_an_empty_todo_list(self):
        def call(domain, service, data=None, answer=False):
            calls.append((domain, service, data))
            if service == "add_item":
                on.append({"summary": data["item"], "uid": "1"})
            return {"service_response": {"todo.x": {"items": list(on)}}} if service == "get_items" else None
        calls: list = []
        on: list = []
        with mock.patch("ha.call_service", side_effect=call), \
                mock.patch("ha.state", return_value={"attributes": {"supported_features": 64}}), \
                mock.patch("shopping.for_remembered", return_value={}), mock.patch("shopping.for_remember") as remember, \
                mock.patch("time.sleep"):
            new = ha.shopping_list_new("todo.x", lambda pending: {"items": ["Milch"], "descriptions": {"Milch": "für Kuchen"}})
        self.assertEqual(new["items"], ["Milch"])
        self.assertNotIn("remove_item", [c[1] for c in calls])
        self.assertIn(("todo", "add_item", {"entity_id": "todo.x", "item": "Milch", "description": "für Kuchen"}), calls)
        remember.assert_called_once_with({"Milch": "für Kuchen"})

    def items(self, *entries):
        return mock.patch("ha.external_items", return_value=list(entries))

    def test_rename_ticks_off_the_entry_without_store(self):
        with self.items({"name": "Brot"}, {"name": "Milch", "quantity": "1 l"}), mock.patch("ha.call_service") as cs:
            ha.shopping_rename(ha.EINKAUFSLISTE, "1 l Milch", "2 l Milch")
        self.assertEqual(cs.call_args_list, [mock.call(ha.EINKAUFSLISTE, "add_item", {"name": "2 l Milch", "added_by": "Fooodie"}),
                                             mock.call(ha.EINKAUFSLISTE, "check_item", {"name": "Milch"})])

    def test_rename_keeps_the_old_entry_open_when_adding_fails(self):
        with self.items({"name": "Milch", "quantity": "1 l"}), \
                mock.patch("ha.call_service", side_effect=RuntimeError("HA weg")) as cs:
            self.assertRaises(RuntimeError, ha.shopping_rename, ha.EINKAUFSLISTE, "1 l Milch", "2 l Milch")
        cs.assert_called_once_with(ha.EINKAUFSLISTE, "add_item", {"name": "2 l Milch", "added_by": "Fooodie"})

    def test_rename_onto_the_entry_name_does_not_close_the_merged_entry(self):
        """The Einkaufsliste merges “Milch” into the open “Milch” entry: no check_item, the entry stays open."""
        with self.items({"name": "Milch", "quantity": "1 l"}), mock.patch("ha.call_service") as cs:
            ha.shopping_rename(ha.EINKAUFSLISTE, "1 l Milch", " milch ")
        cs.assert_called_once_with(ha.EINKAUFSLISTE, "add_item", {"name": " milch ", "added_by": "Fooodie"})

    def test_rename_onto_the_name_of_an_entry_with_store_or_note_closes_the_old_one(self):
        """With a store, a note or a person the Einkaufsliste adds a second entry: the old one is ticked off."""
        for extra, check in (({"store": "Aldi"}, {"name": "Milch", "store": "Aldi"}), ({"note": "laktosefrei"}, {"name": "Milch"}),
                             ({"for_whom": "Anna"}, {"name": "Milch"})):
            with self.items({"name": "Milch", "quantity": "1 l", **extra}), mock.patch("ha.call_service") as cs:
                ha.shopping_rename(ha.EINKAUFSLISTE, "1 l Milch", "Milch")
            self.assertEqual(cs.call_args_list[-1], mock.call(ha.EINKAUFSLISTE, "check_item", check), extra)

    def test_rename_to_the_same_name_changes_nothing(self):
        with self.items({"name": "Milch"}), mock.patch("ha.call_service") as cs:
            ha.shopping_rename(ha.EINKAUFSLISTE, "Milch", "Milch")
        cs.assert_not_called()

    def test_rename_of_an_unknown_entry_only_adds(self):
        with self.items({"name": "Brot"}), mock.patch("ha.call_service") as cs:
            ha.shopping_rename(ha.EINKAUFSLISTE, "Käse", "Bergkäse")
        cs.assert_called_once_with(ha.EINKAUFSLISTE, "add_item", {"name": "Bergkäse", "added_by": "Fooodie"})

    def test_tick_off_on_the_einkaufsliste(self):
        with self.items({"name": "Brot"}, {"name": "Milch"}), mock.patch("ha.call_service") as cs:
            self.assertEqual(ha.shopping_tick_off(ha.EINKAUFSLISTE, "-", "Frische Vollmilch"), "Milch")
        cs.assert_called_once_with(ha.EINKAUFSLISTE, "check_item", {"name": "Milch"})
        with self.items({"name": "Brot"}), mock.patch("ha.call_service") as cs:
            self.assertIsNone(ha.shopping_tick_off(ha.EINKAUFSLISTE, "-", "Vollmilch"))
        cs.assert_not_called()


# ---------------------------------------------------------------- ha_users.py
class _Socket:
    def __init__(self, data=b"", close_error=False):
        self.data, self.close_error, self.sent = data, close_error, b""

    def recv(self, n):
        d, self.data = self.data[:n], self.data[n:]
        return d

    def sendall(self, b):
        self.sent += b

    def close(self):
        if self.close_error:
            raise OSError("already closed")


def _ws(sock):
    ws = object.__new__(ha_users._WS)
    ws.s, ws.rest = sock, b""
    return ws


class WebSocketEdges(unittest.TestCase):
    def test_closed_while_reading(self):
        with self.assertRaisesRegex(ConnectionError, "closed"):
            _ws(_Socket(b"\x81")).receive()

    def test_masked_frame_from_the_server(self):
        payload, mask = json.dumps({"type": "auth_ok"}).encode(), b"\x01\x02\x03\x04"
        data = bytes([0x81, 0x80 | len(payload)]) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.assertEqual(_ws(_Socket(data)).receive(), {"type": "auth_ok"})

    def test_closing_twice_is_fine(self):
        self.assertIsNone(_ws(_Socket(close_error=True)).to())


class _ScriptedWs:
    """Stands in for ha_users._WS: every sent message queues the answers of `reply`."""

    def __init__(self, reply):
        self.reply, self.queue, self.closed = reply, [{"type": "auth_required"}], False

    def send(self, m):
        self.queue += self.reply(m)

    def receive(self):
        return self.queue.pop(0)

    def to(self):
        self.closed = True


class VoiceRuns(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.dict(ha_users._used_runs, clear=True), mock.patch("ha.available", return_value=True),
                  mock.patch("ha.token", return_value="supervisor-token")):
            p.start()
            self.addCleanup(p.stop)

    def test_run_used_once_and_old_ones_forgotten(self):
        ha_users._used_runs["old"] = time.time() - 3 * ha_users.RUN_AGE
        self.assertTrue(ha_users._use_run("r1"))
        self.assertNotIn("old", ha_users._used_runs)
        self.assertFalse(ha_users._use_run("r1"))

    def test_trigger_without_entries_and_foreign_answers(self):
        start = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())

        def reply(m):
            if m["type"] == "auth":
                return [{"type": "auth_ok"}]
            if m["type"] == "trace/list":
                return [{"id": 77, "type": "event"}, {"id": m["id"], "success": True,
                                                       "result": [{"run_id": "t1", "timestamp": {"start": start}}]}]
            return [{"id": m["id"], "success": True,
                     "result": {"context": {"id": "ctx-1"}, "trace": {"trigger/0": [], "action/0": [{}]}}}]
        ws = _ScriptedWs(reply)
        with mock.patch.object(ha_users, "_WS", return_value=ws), \
                mock.patch.object(ha_users, "STARTED", time.time() - 5):           # (start is cut to whole seconds)
            self.assertIsNone(ha_users.run("automation.fooodie", "ctx-1"))     # a trigger step with nothing in it
        self.assertTrue(ws.closed)
        self.assertIn("ctx-1", ha_users._used_runs)


# ---------------------------------------------------------------- keys.py
class Pepper(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, "key_pepper")
        p = mock.patch.multiple(keys, PEPPER_PATH=self.path, _pepper=None)
        p.start()
        self.addCleanup(p.stop)

    def test_short_file_is_not_used_on_a_pc(self):
        with open(self.path, "wb") as f:
            f.write(b"short")
        env = {k: v for k, v in os.environ.items() if k not in ("SUPERVISOR_TOKEN", "FOOODIE_KEY_PEPPER")}
        with mock.patch.dict(os.environ, env, clear=True):
            pepper = keys._load_pepper()
        self.assertEqual(len(pepper), 32)
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), b"short")                     # nothing written on a PC

    def test_other_thread_was_faster(self):
        winner = b"w" * 32

        def race(src, dst):                                       # the other one gave its pepper the name first
            with open(dst, "wb") as f:
                f.write(winner)
            raise FileExistsError(dst)
        with mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": self.path}), mock.patch("os.link", side_effect=race):
            self.assertEqual(keys._load_pepper(), winner)

    def test_not_writable_is_reported_and_tried_again(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": self.path}), \
                mock.patch("os.makedirs", side_effect=PermissionError("read-only")), redirect_stdout(out):
            self.assertRaises(OSError, keys._load_pepper)              # no substitute that later keys would need
        self.assertIsNone(keys._pepper)
        self.assertFalse(os.path.exists(self.path))
        self.assertIn("could not be stored", out.getvalue())


class Throttling(unittest.TestCase):
    def setUp(self):
        p = mock.patch.multiple(keys, _pepper=b"p" * 32)
        p.start()
        self.addCleanup(p.stop)
        f = mock.patch.dict(keys._fails, clear=True)
        f.start()
        self.addCleanup(f.stop)

    def test_many_addresses_forget_the_oldest(self):
        now = time.time()
        keys._fails.update({"10.0.%d.%d" % (n // 256, n % 256): [now] for n in range(4097)})
        keys._failed("new")
        self.assertEqual(len(keys._fails), 4098 - 1024)
        self.assertNotIn("10.0.0.0", keys._fails)
        self.assertIn("new", keys._fails)

    def test_busy_slow_hash_is_throttled(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)", "a" * 96)
        slow = mock.Mock()
        slow.acquire.return_value = False
        with mock.patch.object(keys, "_slow", slow):
            with self.assertRaises(keys.Throttled):
                keys.lookup("plausible-key-123", "1.2.3.4")
        slow.acquire.assert_called_once_with(timeout=10)
        slow.release.assert_not_called()


# ---------------------------------------------------------------- ingredients.py
class Ingredients(unittest.TestCase):
    def test_unknown_words_stay_in_other_languages(self):
        with mock.patch.object(ingredients, "_language", return_value="en"):
            self.assertEqual(ingredients._word("Schnurz"), "Schnurz")
            self.assertEqual(ingredients.section_display("Sonstiges-XY"), "Sonstiges-XY")

    def test_german_words_stay_german(self):
        with mock.patch.object(ingredients, "_language", return_value="de"):
            self.assertEqual(ingredients._t("Dose", "can"), "Dose")
            self.assertEqual(ingredients._word("Dose", 2), "Dose")

    def test_no_german_plural_in_another_language(self):
        entry = {"w": ["zucker"], "mz": "Zucker"}
        with mock.patch.object(ingredients, "_language", return_value="es"):
            self.assertIsNone(ingredients._mz(entry, "zucker"))
        with mock.patch.object(ingredients, "_language", return_value="de"):
            self.assertEqual(ingredients._mz(entry, "zucker"), "Zucker")

    def test_very_long_page_keeps_the_list(self):
        ingr = ["1 Ei"]
        page = ["## A", "1 Ei", "## B"] + ["1 Ei"] * 300
        self.assertIs(ingredients.groups_insert(ingr, page), ingr)

    def test_impossible_amounts_are_dropped(self):
        for line in ("2000000 g Zucker", "1 1/0 Zucker"):
            with self.subTest(line):
                t = ingredients.split(line)
                self.assertEqual(len(t), 1, line)
                self.assertIsNone(t[0]["amount"], line)
                self.assertEqual(t[0]["name"], "zucker", line)

    def test_unit_without_amount(self):
        t = ingredients.split("EL Zucker")
        self.assertEqual((t[0]["amount"], t[0]["unit"], t[0]["name"]), (None, "EL", "zucker"))

    def test_and_with_an_unknown_part_stays_one(self):
        t = ingredients.split("Salz und Zauberstaub")
        self.assertEqual(len(t), 1)

    def test_long_step_keeps_lowercase_continuations_together(self):
        text = "Den Teig gut kneten. " * 10 + "danach ruhen lassen. " + "Dann backen. " * 10
        parts = ingredients.split_long(text.strip())
        self.assertGreater(len(parts), 1)
        self.assertEqual(" ".join(parts), text.strip())
        self.assertTrue(any("kneten. danach ruhen lassen." in p for p in parts))


if __name__ == "__main__":
    unittest.main()
