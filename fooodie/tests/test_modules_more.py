# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ha, i18n, options, net, providers, classify, reminders and mealie: the paths the other tests do not reach.
Home Assistant, the AI services, DNS and the network are mocked."""
import base64
import datetime as dt
import io
import json
import os
import shutil
import tempfile
import unittest
import urllib.error
from unittest import mock

import classify
import db
import ha
import i18n
import mealie
import net
import options
import plan
import providers
import reminders
import settings

NAMES = os.environ["FOOODIE_VOTERS"]

A, B = NAMES.split(",")[:2]


class Answer(io.BytesIO):
    def __init__(self, body):
        super().__init__(body if isinstance(body, bytes) else json.dumps(body).encode())

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code=500, body=b"nope"):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(body))


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Ha(unittest.TestCase):
    def test_call_state_and_lists(self):
        seen = []

        def urlopen(req, timeout=None):
            seen.append(req)
            return Answer(b"" if req.full_url.endswith("/empty") else {"ok": 1})
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch("urllib.request.urlopen", urlopen):
            self.assertTrue(ha.available())
            self.assertEqual(ha.call("/x", {"a": 1}), {"ok": 1})
            self.assertIsNone(ha.call("/empty"))
            self.assertEqual(ha.call_service("todo", "get_items", answer=True), {"ok": 1})
            self.assertEqual(ha.state("todo.x"), {"ok": 1})
        self.assertTrue(seen[2].full_url.endswith("/services/todo/get_items?return_response"))
        self.assertEqual(seen[0].get_header("Authorization"), "Bearer t")
        with mock.patch.object(ha, "call", side_effect=OSError()):
            self.assertIsNone(ha.state("todo.x"))

    def test_shopping_list_new_and_tick_off(self):
        db.reconnect(":memory:")
        items = {"service_response": {"todo.e": {"items": [{"summary": "Milch", "uid": "u1", "description": "für Kuchen"},
                                                           {"summary": "2 Zwiebeln", "uid": "u2"}]}}}
        calls = []

        def call_service(domain, service, data=None, answer=False):
            calls.append((service, data))
            return items if service == "get_items" else None
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={"attributes": {"supported_features": 64}}):
            new = ha.shopping_list_new("todo.e", lambda pending: {"items": pending + ["Brot"], "descriptions": {"Brot": "für Toast"}})
            self.assertEqual(new["items"], ["Milch", "2 Zwiebeln", "Brot"])
            added = {d["item"]: d.get("description") for s, d in calls if s == "add_item"}
            self.assertEqual(added, {"Milch": "für Kuchen", "2 Zwiebeln": None, "Brot": "für Toast"})
            self.assertEqual(ha.shopping_tick_off("todo.e", "zwiebel"), "2 Zwiebeln")
            self.assertEqual(ha.shopping_tick_off("todo.e", "x", name="Vollmilch 1 l"), "Milch")
            self.assertIsNone(ha.shopping_tick_off("todo.e", "nichts"))

    def test_shopping_list_new_reports_each_entry_once_it_is_on_the_list(self):
        # #194: written(text) after each entry – removed first, then added one by one; a failure stops the reports there
        items = {"service_response": {"todo.e": {"items": [{"summary": "Milch", "uid": "u1"}]}}}
        order, written = [], []

        def call_service(domain, service, data=None, answer=False):
            order.append(service if service != "add_item" else data["item"])
            if service == "add_item" and data["item"] == "Lachs":
                raise RuntimeError("down")
            return items if service == "get_items" else None
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}), self.assertRaises(RuntimeError):
            ha.shopping_list_new("todo.e", lambda pending: {"items": pending + ["Brot", "Lachs", "Dill"]},
                                 written=lambda t: written.append((t, list(order))))
        # added first, the old ones would come off at the end; after the failure the list is read again and the new
        # entries come off (the old “Milch” stays as it was)
        self.assertEqual(order, ["get_items", "Milch", "Brot", "Lachs", "get_items"])     # (this list shows none of them)
        self.assertEqual([t for t, _ in written], ["Milch", "Brot"])
        self.assertEqual(written[0][1][-1], "Milch")                           # reported after it was added

        seen = []
        response = {"service_response": {"items": [{"name": "Milch"}]}}
        with mock.patch.object(ha, "call_service", return_value=response):
            ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": pending + ["Brot"]}, written=seen.append)
        self.assertEqual(seen, ["Milch", "Brot"])                              # already there counts as on the list

    @staticmethod
    def fake_list(entries, fail=(), error=OSError, arrives=False, reread=True, meanwhile=(), remove_fails=False,
                  remove_all_then_fails=False, merges=False):
        """A To-do list as Home Assistant keeps it: remove/add change it; adding one of fail raises error (arrives: it is
        on the list all the same – a timeout with a late success); reread False: get_items fails after the removal."""
        box = {"items": [dict(e) for e in entries], "added": [], "reads": 0}

        def call_service(domain, service, data=None, answer=False):
            if service == "get_items":
                box["reads"] += 1
                if box["reads"] > 1 and not reread:
                    raise OSError("down")
                return {"service_response": {"todo.e": {"items": [dict(e) for e in box["items"]]}}}
            if service == "remove_item":
                if remove_all_then_fails and not box.get("failed"):   # carried out, but the answer times out
                    box["failed"] = True
                    box["items"] = [e for e in box["items"] if e["uid"] not in data["item"]]
                    raise TimeoutError("late")
                if remove_fails and not box.get("failed"):       # takes the first one off, then fails
                    box["failed"] = True
                    box["items"] = [e for e in box["items"] if e["uid"] != data["item"][0]]
                    raise error("down")
                box["items"] = [e for e in box["items"] if e["uid"] not in data["item"]]
            if service == "add_item":
                if data["item"] in fail:
                    box["items"] += [{"summary": m, "uid": "m" + m} for m in meanwhile]    # added by someone meanwhile
                    if arrives:
                        box["items"].append({"summary": data["item"], "uid": "late"})
                    raise error("down")
                if merges and any(e["summary"] == data["item"] for e in box["items"]):    # merged into that one (Bring!)
                    box["added"].append((data["item"], data.get("description")))
                    return None
                box["items"].append({"summary": data["item"], "uid": "n%d" % len(box["added"])})
                box["added"].append((data["item"], data.get("description")))
            return None
        return box, call_service

    def test_a_write_failing_half_way_leaves_the_list_as_it_was(self):
        # Codex 2, Copilot: the new entries go on first, then the old ones come off; a failure in between leaves the
        # list as it was – what was written comes off again, the old ones never left
        db.reconnect(":memory:")
        box, call_service = self.fake_list([{"summary": "Milch: 1 l", "uid": "u1"},
                                            {"summary": "Batterien", "uid": "u2", "description": "Rauchmelder"},
                                            {"summary": "2 Zwiebeln", "uid": "u3"}], fail={"Brot"})
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={"attributes": {"supported_features": 64}}), self.assertRaises(OSError):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Milch: 2 l", "Brot", "Batterien", "2 Zwiebeln"]})
        self.assertEqual([e["summary"] for e in box["items"]], ["Milch: 1 l", "Batterien", "2 Zwiebeln"])
        self.assertEqual(box["items"][1].get("description"), "Rauchmelder")      # never off the list, note kept

        # the old ones fail to come off half-way: the one taken off comes back with its note
        box, call_service = self.fake_list([{"summary": "Batterien", "uid": "u2", "description": "Rauchmelder"},
                                            {"summary": "Salz", "uid": "u3"}], remove_fails=True)
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={"attributes": {"supported_features": 64}}), self.assertRaises(OSError):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Eier"]})
        self.assertEqual(sorted(e["summary"] for e in box["items"]), ["Batterien", "Eier", "Salz"])   # more, never less
        self.assertIn(("Batterien", "Rauchmelder"), box["added"])

        # Home Assistant gone during the write: nothing more can be done – more on the list than before, never less
        box, call_service = self.fake_list([{"summary": "Milch: 1 l", "uid": "u1"}], fail={"Brot"}, reread=False)
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}), self.assertRaises(OSError):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Kaffee", "Brot"]})
        self.assertEqual([e["summary"] for e in box["items"]], ["Milch: 1 l", "Kaffee"])

    def test_after_a_failed_write_the_list_is_as_before(self):
        db.reconnect(":memory:")

        class Refused(Exception):                       # a remote list's own error (HomeAssistantError in the integration)
            pass

        def write(pending, new, error, failing, **kw):
            box, call_service = self.fake_list([{"summary": p, "uid": str(i)} for i, p in enumerate(pending)],
                                               fail={failing}, error=error, **kw)
            with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                    mock.patch.object(ha, "state", return_value={}), self.assertRaises(error):
                ha.shopping_list_new("todo.e", lambda p: {"items": new})
            return sorted(e["summary"] for e in box["items"])
        # someone else's entry (Codex 2: “Kaffee” on the list, the first add fails) is back, nothing new stays
        self.assertEqual(write(["Kaffee"], ["Brot", "Kaffee"], Refused, "Brot"), ["Kaffee"])
        self.assertEqual(write(["Unbekanntes Produkt 4000"], ["Hafermilch", "Brot"], Refused, "Brot"), ["Unbekanntes Produkt 4000"])
        # a timeout that arrived after all: left on the list (it cannot be told from someone else's entry of the same
        # text – once more rather than one less, Copilot); one that did not arrive: the same list
        self.assertEqual(write(["Milch: 1 l", "Brot"], ["Milch: 2 l", "Brot"], TimeoutError, "Milch: 2 l", arrives=True),
                         ["Brot", "Milch: 1 l", "Milch: 2 l"])
        # ticked off during the additions, then the removal fails: not taken as this write's and not put back (Copilot)
        box, call_service = self.fake_list([{"summary": "Brot", "uid": "u1"}, {"summary": "Salz", "uid": "u2"}],
                                           remove_fails=True)
        real2 = call_service

        def ticks2(domain, service, data=None, answer=False):
            if service == "add_item" and data["item"] == "Eier":
                box["items"] = [e for e in box["items"] if e["uid"] != "u1"]      # Brot bought just now
            return real2(domain, service, data, answer)
        with mock.patch.object(ha, "call_service", ticks2), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}), self.assertRaises(OSError):
            ha.shopping_list_new("todo.e", lambda p: {"items": ["Eier"]})
        self.assertNotIn("Brot", [e["summary"] for e in box["items"]])
        # the old ones never taken off, someone ticks one off meanwhile: it is not put back (Copilot)
        box, call_service = self.fake_list([{"summary": "Brot", "uid": "u1"}, {"summary": "Salz", "uid": "u2"}],
                                           fail={"Eier"}, error=Refused)
        real = call_service

        def ticks(domain, service, data=None, answer=False):
            if service == "add_item" and data["item"] == "Eier":
                box["items"] = [e for e in box["items"] if e["uid"] != "u1"]      # Brot bought just now
            return real(domain, service, data, answer)
        with mock.patch.object(ha, "call_service", ticks), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}), self.assertRaises(Refused):
            ha.shopping_list_new("todo.e", lambda p: {"items": ["Milch", "Eier"]})
        self.assertEqual(sorted(e["summary"] for e in box["items"]), ["Salz"])
        # an old one taken off cannot be put back: the new ones stay (never less on the list)
        box, call_service = self.fake_list([{"summary": "Brot", "uid": "u1"}], remove_all_then_fails=True, fail={"Brot"})
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}), self.assertRaises(TimeoutError):
            ha.shopping_list_new("todo.e", lambda p: {"items": ["Milch"]})
        self.assertEqual([e["summary"] for e in box["items"]], ["Milch"])
        self.assertEqual(write(["Milch: 1 l", "Brot"], ["Milch: 2 l", "Brot"], TimeoutError, "Milch: 2 l"), ["Brot", "Milch: 1 l"])
        # the same entry in the old and the new list: once, not twice
        self.assertEqual(write(["Brot", "Salz"], ["Brot", "Salz", "Eier"], Refused, "Eier"), ["Brot", "Salz"])
        # the old entries fail to come off half-way: the old one taken off comes back, the new one stays (the removal may
        # still be carried out later – Copilot)
        self.assertEqual(write(["Brot", "Salz"], ["Eier"], Refused, None, remove_fails=True), ["Brot", "Eier", "Salz"])
        # the removal carried out but timed out: the old ones come back, the new ones go
        self.assertEqual(write(["Brot", "Kaffee"], ["Eier"], TimeoutError, None, remove_all_then_fails=True), ["Brot", "Eier", "Kaffee"])
        # added by someone while the list was written: stays
        self.assertEqual(write(["Brot"], ["Brot", "Milch"], Refused, "Milch", meanwhile=["Eier"]), ["Brot", "Eier"])

    def test_a_list_that_merges_same_names_keeps_them(self):
        # review: Bring!/Einkaufsliste merge an added entry into one of the same name – its old uid must stay
        db.reconnect(":memory:")
        box, call_service = self.fake_list([{"summary": "Milch", "uid": "u1"}, {"summary": "Brot", "uid": "u2"},
                                            {"summary": "Salz", "uid": "u3"}], merges=True)
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Brot", "Milch", "Eier"]})   # sorted, Salz bought
        self.assertEqual(sorted(e["summary"] for e in box["items"]), ["Brot", "Eier", "Milch"])
        # a list that adds a second entry: the old copy comes off, each once, in the new (shop) order
        box, call_service = self.fake_list([{"summary": "Milch", "uid": "u1"}, {"summary": "Brot", "uid": "u2"}])
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Brot", "Milch"]})
        self.assertEqual([e["summary"] for e in box["items"]], ["Brot", "Milch"])
        # an old duplicate goes (the new list wants it once); a merging list keeps its one entry for a text wanted twice
        box, call_service = self.fake_list([{"summary": "Milch", "uid": "u1"}, {"summary": "Milch", "uid": "u2"}])
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Milch"]})
        self.assertEqual([e["summary"] for e in box["items"]], ["Milch"])
        box, call_service = self.fake_list([{"summary": "Milch", "uid": "u1"}], merges=True)
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Milch", "Milch"]})
        self.assertEqual([e["uid"] for e in box["items"]], ["u1"])
        # not readable again after adding: only what the new list does not have comes off – nothing is lost
        box, call_service = self.fake_list([{"summary": "Milch", "uid": "u1"}, {"summary": "Salz", "uid": "u3"}],
                                           reread=False)
        with mock.patch.object(ha, "call_service", call_service), mock.patch("time.sleep"), \
                mock.patch.object(ha, "state", return_value={}):
            ha.shopping_list_new("todo.e", lambda pending: {"items": ["Milch"]})
        self.assertEqual(sorted(e["summary"] for e in box["items"]), ["Milch", "Milch"])

    def test_einkaufsliste_failing_half_way_checks_off_what_it_added(self):
        # the integration merges an added entry into one of the same name: that one is someone's and stays
        items = [{"name": "Kaffee"}, {"name": "Hackfleisch", "quantity": "1 kg", "store": "A"}]
        calls = []

        def call_service(domain, service, payload=None, answer=False):
            calls.append((service, payload))
            if service == "get_items":
                return {"service_response": {"items": [dict(x) for x in items]}}
            if service == "add_item":
                if payload["name"] == "Reis":
                    raise OSError("down")
                if payload["name"] == "Brot":
                    items.append({"name": "Brot", "store": "B"})
            return None
        with mock.patch.object(ha, "call_service", side_effect=call_service), self.assertRaises(OSError):
            ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": pending + ["Brot", "500 g Hackfleisch", "Reis"]})
        self.assertEqual([p for s, p in calls if s == "check_item"], [{"name": "Brot", "store": "B"}])   # not the Hackfleisch
        # a check-off failing does not stop the others; the list not readable again: nothing checked off
        calls.clear()
        items[:] = [{"name": "Kaffee"}]

        def failing(domain, service, payload=None, answer=False):
            calls.append((service, payload))
            if service == "get_items":
                return {"service_response": {"items": [dict(x) for x in items]}}
            if service == "add_item":
                if payload["name"] == "Reis":
                    raise OSError("down")
                items.append({"name": payload["name"]})
            if service == "check_item":
                raise OSError("not found")
            return None
        with mock.patch.object(ha, "call_service", side_effect=failing), self.assertRaises(OSError):
            ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": ["Brot", "Eier", "Reis"]})
        self.assertEqual([p["name"] for s, p in calls if s == "check_item"], ["Brot", "Eier"])
        calls.clear()
        with mock.patch.object(ha, "call_service", side_effect=failing), \
                mock.patch.object(ha, "external_items", side_effect=[[{"name": "Kaffee"}], OSError("gone")]), self.assertRaises(OSError):
            ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": ["Tee", "Reis"]})
        self.assertFalse([c for c in calls if c[0] == "check_item"])          # not readable again: nothing checked off
        # the add that failed may have arrived: checked off too – but two of that text (another store): left alone
        for there, want in (([{"name": "Kaffee"}, {"name": "Reis", "store": "A"}], [{"name": "Reis", "store": "A"}]),
                            ([{"name": "Kaffee"}, {"name": "Reis", "store": "A"}, {"name": "Reis", "store": "B"}], [])):
            calls.clear()
            with mock.patch.object(ha, "call_service", side_effect=failing), \
                    mock.patch.object(ha, "external_items", side_effect=[[{"name": "Kaffee"}], there]), self.assertRaises(OSError):
                ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": ["Reis"]})
            self.assertEqual([p for s, p in calls if s == "check_item"], want)

    def test_optional_einkaufsliste_adapter(self):
        calls = []
        response = {"service_response": {"items": [{"name": "Milch", "quantity": "2 l", "store": "A"}]}}

        def call_service(domain, service, payload=None, answer=False):
            calls.append((domain, service, payload, answer))
            return response if service == "get_items" else None

        with mock.patch.object(ha, "call_service", side_effect=call_service):
            result = ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": pending + ["Brot"]})
            self.assertEqual(result["items"], ["2 l Milch", "Brot"])
            self.assertEqual(ha.shopping_tick_off(ha.EINKAUFSLISTE, "milch"), "2 l Milch")
            ha.add_shopping_item(ha.EINKAUFSLISTE, "Kaffee")

        self.assertIn(("einkaufsliste", "add_item", {"name": "Brot", "added_by": "Fooodie"}, False), calls)
        self.assertIn(("einkaufsliste", "check_item", {"name": "Milch", "store": "A"}, False), calls)
        self.assertIn(("einkaufsliste", "add_item", {"name": "Kaffee", "added_by": "Fooodie"}, False), calls)

    def test_tick_off_needs_a_whole_word(self):
        self.assertFalse(ha._name_matches("Ei", "Weizenmehl 1 kg"))
        self.assertTrue(ha._name_matches("Ei", "Bio Ei Größe M"))
        self.assertTrue(ha._name_matches("Milch", "Vollmilch 1 l"))
        self.assertTrue(ha._name_matches("rote Linsen", "Bio rote Linsen 500 g"))
        self.assertFalse(ha._name_matches("", "Milch"))
        self.assertFalse(ha._name_matches("Milch", None))

    def test_tick_off_entries_with_punctuation(self):
        self.assertTrue(ha._name_matches("Coca-Cola", "Coca-Cola 1 l"))
        self.assertTrue(ha._name_matches("Vitamin-C", "Vitamin-C"))
        self.assertFalse(ha._name_matches("Coca-Cola", "Coca-Colas"))

    def test_einkaufsliste_rename_ticks_off_the_old_entry(self):
        calls = []
        response = {"service_response": {"items": [{"name": "Milch", "quantity": "", "store": "A"}]}}

        def call_service(domain, service, payload=None, answer=False):
            calls.append((service, payload))
            return response if service == "get_items" else None

        with mock.patch.object(ha, "call_service", side_effect=call_service):
            ha.shopping_rename(ha.EINKAUFSLISTE, "Milch", "Hafermilch")
        self.assertIn(("check_item", {"name": "Milch", "store": "A"}), calls)
        self.assertIn(("add_item", {"name": "Hafermilch", "added_by": "Fooodie"}), calls)


class Language(unittest.TestCase):
    def test_default_from_settings(self):
        with mock.patch.dict(os.environ, {"FOOODIE_LANGUAGE": ""}):
            for value, expected in (("de", "de"), ("auto", "en"), ("en", "en")):
                with self.subTest(value):
                    with mock.patch("settings.value", return_value=value):
                        self.assertEqual(i18n.default(), expected)
            with mock.patch("settings.value", return_value="auto"), mock.patch("i18n._ha_language", return_value="de"):
                self.assertEqual(i18n.default(), "de")
            with mock.patch("settings.value", return_value="fr"), mock.patch("translation.present", return_value=["fr"]):
                self.assertEqual(i18n.default(), "fr")
            with mock.patch("settings.value", return_value="xx"), mock.patch("translation.present", side_effect=RuntimeError()):
                self.assertEqual(i18n.default(), "en")
            with mock.patch("settings.value", side_effect=RuntimeError()):
                self.assertEqual(i18n.default(), "en")
        with mock.patch.dict(os.environ, {"FOOODIE_LANGUAGE": "english"}):
            self.assertEqual(i18n.default(), "en")

    def test_ha_language_when_ha_does_not_answer(self):
        for error in (OSError("connection refused"), ValueError("no JSON")):
            with self.subTest(error=error), mock.patch.dict(i18n._ha_language_cache, {"ts": 0, "value": "de"}), \
                    mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=error) as call:
                self.assertIsNone(i18n._ha_language())
                self.assertIsNone(i18n._ha_language_cache["value"])
                self.assertIsNone(i18n._ha_language())          # remembered for five minutes: HA is not asked again
                call.assert_called_once()


class Options(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_opt_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(options, "PATH", os.path.join(self.tmp, "settings.json"))
        p.start()
        self.addCleanup(p.stop)

    def test_taken_over_from_the_supervisor_once(self):
        old = os.path.join(self.tmp, "options.json")
        with open(old, "w", encoding="utf-8") as f:
            json.dump({"days": 5, "pantry": None}, f)
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch("urllib.request.urlopen", return_value=Answer({"data": {"options": {"voters": [A]}}})), \
                mock.patch("builtins.print"):
            d = options.read(old)
        self.assertEqual((d["voters"], d["days"]), ([A], 5))
        self.assertTrue(os.path.exists(options.PATH))
        self.assertEqual(options.read(old)["days"], 5)                  # now from its own file
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}):
            self.assertTrue(options.save({"days": 6}))
        self.assertEqual(options.read(old)["days"], 6)

    def test_errors(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch("urllib.request.urlopen", side_effect=OSError("down")), \
                mock.patch("builtins.print"):
            self.assertEqual(options.read(os.path.join(self.tmp, "none.json")), {})
        self.assertFalse(os.path.exists(options.PATH))                 # Supervisor unknown: nothing stored
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch("urllib.request.urlopen", return_value=Answer({"data": {"options": {}}})), \
                mock.patch.object(options, "_write", side_effect=OSError("full")), mock.patch("builtins.print"):
            options.read(os.path.join(self.tmp, "none.json"))
            self.assertFalse(options.save({"x": 1}))
        with open(options.PATH, "w", encoding="utf-8") as f:
            f.write("{broken")
        self.assertEqual(options.read(), {})
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "", "FOOODIE_SETTINGS": ""}):
            self.assertFalse(options.save({"x": 1}))


class Net(unittest.TestCase):
    def setUp(self):
        net._cache.clear()

    def test_resolve_and_cache(self):
        with mock.patch("socket.getaddrinfo", return_value=[(0, 0, 0, "", ("93.184.216.34", 0))]) as g:
            self.assertEqual(net.resolve("example.org"), ["93.184.216.34"])
            net.resolve("example.org")
        self.assertEqual(g.call_count, 1)                              # cached
        with mock.patch("socket.getaddrinfo", side_effect=OSError()):
            self.assertRaises(net.Internal, net.resolve, "gone.example")
        with mock.patch("socket.getaddrinfo", return_value=[(0, 0, 0, "", ("192.168.1.2", 0))]):
            self.assertRaises(net.Internal, net.resolve, "rebind.example")
        with mock.patch.dict(net._cache, {str(i): (0, []) for i in range(2001)}), \
                mock.patch("socket.getaddrinfo", return_value=[(0, 0, 0, "", ("93.184.216.34", 0))]):
            net.resolve("other.example")
            self.assertLess(len(net._cache), 5)
        self.assertTrue(net.internal("http://[bad"))
        self.assertTrue(net.internal("file:///etc/passwd"))

    def test_request_and_fetch_follow_checked_redirects(self):
        class Response:
            def __init__(self, status, headers, body=b""):
                self.status, self._h, self._b = status, headers, body

            def getheaders(self):
                return self._h

            def read(self, n):
                return self._b[:n]

            def read1(self, n):            # net.request reads piece by piece (overall deadline, 0.9.2)
                b, self._b = self._b[:n], self._b[n:]
                return b

        answers = []

        class Conn:
            def __init__(self, host, ip, end=None, port=None, timeout=None):
                self.host, self.ip = host, ip

            def request(self, method, path, body=None, headers=None):
                self.path = path

            def getresponse(self):
                return answers.pop(0)

            def close(self):
                pass
        with mock.patch.object(net, "resolve", return_value=["93.184.216.34"]), \
                mock.patch.object(net, "_FixedHTTP", Conn), mock.patch.object(net, "_FixedHTTPS", Conn):
            answers[:] = [Response(302, [("Location", "/b")]), Response(200, [("Content-Type", "text/html")], b"ok")]
            self.assertEqual(net.fetch("https://a.example/a?x=1"), (b"ok", "text/html", "https://a.example/b"))
            answers[:] = [Response(302, [])]
            self.assertRaises(urllib.error.HTTPError, net.fetch, "https://a.example/")
            answers[:] = [Response(404, [])]
            self.assertRaises(urllib.error.HTTPError, net.fetch, "https://a.example/")
            answers[:] = [Response(301, [("Location", "/x")])] * 3
            self.assertRaises(urllib.error.HTTPError, net.fetch, "http://a.example/", redirects=2)
            answers[:] = [Response(200, [], b"x" * 20)]
            self.assertRaises(ValueError, net.request, "https://a.example/", max_bytes=10)
        self.assertRaises(net.Internal, net.request, "ftp://a.example/")

    def test_fixed_connections_use_the_checked_address(self):
        with mock.patch("socket.create_connection") as cc:
            c = net._FixedHTTP("a.example", "93.184.216.34", port=80, timeout=5)
            c.connect()
        cc.assert_called_once_with(("93.184.216.34", 80), 5)
        with mock.patch("socket.create_connection") as cc:
            c = net._FixedHTTPS("a.example", "93.184.216.34", port=443, timeout=5)
            with mock.patch.object(c, "_context") as ctx:
                c.connect()
        ctx.wrap_socket.assert_called_once_with(cc.return_value, server_hostname="a.example", do_handshake_on_connect=False)
        ctx.wrap_socket.return_value.do_handshake.assert_called_once_with()          # the handshake, started by us

    def test_same_host_redirects_only(self):
        h = net._OnlySameHost()
        req = urllib.request.Request("http://mealie.local:9000/a")
        self.assertRaises(urllib.error.HTTPError, h.redirect_request, req, None, 302, "x", {}, "http://evil.example/")
        self.assertIsNotNone(h.redirect_request(req, None, 302, "x", {}, "http://mealie.local:9000/b"))
        self.assertTrue(net.host_local(""))
        self.assertTrue(net.host_local("[::1]:8098"))


class Providers(unittest.TestCase):
    def test_old_fields_and_merge(self):
        with mock.patch.dict(settings.current, {"ollama_url": "http://o", "gemini_key": "g", "claude_key": "c"}, clear=True):
            self.assertEqual([a["kind"] for a in providers.items()], ["ollama", "gemini", "claude"])
            self.assertEqual(providers.for_browser()[1], {"id": "a2", "kind": "gemini", "model": "gemini-2.5-flash", "is_set": True})
        self.assertRaises(ValueError, providers.merge, "x", [])
        self.assertRaises(ValueError, providers.merge, [{"kind": "evil"}], [])
        self.assertRaises(ValueError, providers.merge, [{"kind": "ollama", "url": "ftp://x"}], [])
        self.assertRaises(ValueError, providers.merge, [{"kind": "gemini"}], [])
        self.assertRaises(ValueError, providers.merge, [{"kind": "compatible", "url": "https://x"}], [])
        kept = providers.merge([{"id": "a2", "kind": "gemini", "key": ""}], [{"id": "a2", "key": "old"}])
        self.assertEqual(kept[0]["key"], "old")

    def test_question_every_kind(self):
        seen = []

        def post(url, data, header=None, timeout=None):
            seen.append((url, data, header))
            if "generativelanguage" in url:
                return {"candidates": [{"content": {"parts": [{"text": '{"k": "gemini"}'}]}}]}
            if "anthropic" in url:
                return {"content": [{"text": '```json\n{"k": "claude"}\n```'}]}
            if url.endswith("/api/generate"):
                return {"response": '{"k": "ollama"}'}
            return {"choices": [{"message": {"content": 'Here: {"k": "openai"}'}}]}
        with mock.patch.object(providers, "_post", post), mock.patch("ai.BusyLock"):
            for kind, extra in (("ollama", {"url": "http://o"}), ("gemini", {"key": "g"}), ("claude", {"key": "c"}),
                                ("openai", {"key": "k"}), ("compatible", {"url": "http://lm", "model": "m"})):
                with self.subTest(kind):
                    expected = "openai" if kind == "compatible" else kind
                    self.assertEqual(providers.question(dict(kind=kind, **extra), "p", images=["b64"]), {"k": expected})
        self.assertEqual(seen[-1][2], {})                    # compatible without a key: no Authorization
        self.assertIn("response_format", seen[-2][1])

    def test_post_errors_and_images(self):
        with mock.patch("urllib.request.urlopen", side_effect=http_error(401, b"bad key")):
            self.assertRaisesRegex(RuntimeError, "401 bad key", providers._post, "https://x", {})
        with mock.patch("urllib.request.urlopen", return_value=Answer({"a": 1})):
            self.assertEqual(providers._post("https://x", {}), {"a": 1})
        png = base64.b64encode(b"png").decode()
        with mock.patch.object(providers, "_post", return_value={"data": [{"b64_json": png}]}):
            self.assertEqual(providers.image({"kind": "openai", "key": "k"}, "t"), b"png")
        with mock.patch.object(providers, "_post", return_value={"candidates": [{"content": {"parts": [{"text": "x"}, {"inlineData": {"data": png}}]}}]}):
            self.assertEqual(providers.image({"kind": "gemini", "key": "k"}, "t"), b"png")
        with mock.patch.object(providers, "_post", return_value={"candidates": [{"content": {"parts": [{"text": "x"}]}}]}):
            self.assertRaises(RuntimeError, providers.image, {"kind": "gemini", "key": "k"}, "t")
        self.assertRaises(RuntimeError, providers.image, {"kind": "claude"}, "t")
        with mock.patch("urllib.request.urlopen", return_value=Answer({"models": [{"name": "gemma3"}]})):
            self.assertEqual(providers.models("http://o/"), ["gemma3"])
        with mock.patch("urllib.request.urlopen", side_effect=OSError()):
            self.assertEqual(providers.models("http://o"), [])


class Classify(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def recipe(self, title, ingr, **kw):
        return db.save_recipe(dict({"title": title, "ingredients": ingr, "steps": ["x"]}, **kw))

    def test_plausible_and_estimate(self):
        self.assertEqual(classify.plausible("sweet", {"title": "Pfannkuchen", "ingredients": ["Mehl", "Zucker"]}), "main")
        self.assertEqual(classify.plausible("snack", {"title": "Burger", "ingredients": ["Hackfleisch", "Brötchen"]}), "main")
        self.assertEqual(classify.plausible("sweet", {"title": "Gulasch", "ingredients": ["Rindfleisch"]}), "main")
        self.assertEqual(classify.estimate({"title": "Reste"})["kind"], "other")
        self.assertEqual(classify.estimate({"title": "Rührei zum Frühstück"})["kind"], "breakfast")
        e = classify.estimate({"title": "Rinderrouladen", "minutes": 120, "ingredients": ["Rinderrouladen"]})
        self.assertEqual((e["effort"], e["cost"]), ("elaborate", "expensive"))
        self.assertEqual(classify.estimate({"title": "Dal", "minutes": 20, "steps": ["x"] * 13})["effort"], "medium")
        self.assertEqual(classify.author({"kind": "main", "effort": "simple", "cost": "cheap"}), {"kind": "main", "effort": "simple", "cost": "cheap"})
        classify.save(1, {"kind": "nonsense"}, "ai")                   # nothing valid: nothing written

    def test_manual_recheck_and_ai(self):
        rid = self.recipe("Gulasch", ["500 g Rindfleisch"])
        self.assertRaises(ValueError, classify.by_manual, 999, {})
        self.assertEqual(classify.by_manual(rid, {"effort": "simple"})["effort"], "simple")
        sweet = self.recipe("Gulasch süß", ["500 g Rindfleisch"])
        db.run("UPDATE recipes SET kind='sweet', classification='ai' WHERE id=?", sweet)
        self.assertEqual(classify.recheck(), 1)
        other = self.recipe("Dal", ["200 g Linsen"])
        classify.rules_catch_up()
        answer = {"recipes": [{"id": other, "kind": "main", "effort": "simple", "cost": "cheap"}, {"id": "x"}, {"id": rid, "kind": "sweet"}]}
        with mock.patch("ai.question_json", return_value=(answer, "o")):
            self.assertEqual(classify.ai_classify([other, 999]), 1)
        self.assertEqual(db.one("SELECT classification FROM recipes WHERE id=?", other)["classification"], "ai")

    def test_background_round(self):
        self.recipe("Dal", ["200 g Linsen"])
        for _i in range(9):
            self.recipe("R%d" % _i, ["1 Ei"])
        with mock.patch("time.sleep"), mock.patch.object(classify, "ai_classify", side_effect=RuntimeError("down")), \
                mock.patch.object(classify.wake, "wait", side_effect=SystemExit), mock.patch("traceback.print_exc"):
            self.assertRaises(SystemExit, classify.background)
        with mock.patch("time.sleep"), mock.patch.object(classify, "rules_catch_up", side_effect=RuntimeError()), \
                mock.patch.object(classify.wake, "wait", side_effect=SystemExit), mock.patch("traceback.print_exc"):
            self.assertRaises(SystemExit, classify.background)

    def test_round_stops_after_two_failed_ai_batches(self):
        for _i in range(17):                       # three batches of up to eight
            self.recipe("R%d" % _i, ["1 Ei"])
        down = RuntimeError("AI down")
        for answers, calls in (([down, 8, down], 3), ([down, down, 8], 2)):     # two failures in all: no third batch
            with self.subTest(answers=answers), mock.patch("time.sleep") as sleep, mock.patch("traceback.print_exc"), \
                    mock.patch.object(classify, "ai_classify", side_effect=answers) as ai, \
                    mock.patch("ai.configured", return_value=True):
                classify.once(pause=1)
            self.assertEqual(ai.call_count, calls)
            self.assertEqual(sleep.call_count, calls - 1)       # no pause after the second failure

    def test_background_waits_and_starts_again(self):
        classify.wake.set()
        with mock.patch("time.sleep"), mock.patch("traceback.print_exc"), \
                mock.patch.object(classify, "once", side_effect=[RuntimeError("AI down"), None]) as once, \
                mock.patch.object(classify.wake, "wait", side_effect=[True, SystemExit]):
            self.assertRaises(SystemExit, classify.background)
        self.assertEqual(once.call_count, 2)
        self.assertFalse(classify.wake.is_set())


class Reminders(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        p = mock.patch.dict(settings.current, {"vote_remind": True, "thaw_remind": True, "shopping_check": True,
                                               "vote_time": "18:00", "thaw_time": "18:00", "shopping_time": "18:00",
                                               "no_shopping_days": ["Sun"]})
        p.start()
        self.addCleanup(p.stop)

    def test_all_three_reminders(self):
        today = plan.today()
        rid = db.save_recipe({"title": "Gulasch", "ingredients": ["800 g Rindfleisch", "2 Zwiebeln"], "steps": ["x"]})
        for n in range(4):
            v = plan.suggest(day_in(n), rid, A)
            plan.vote(v, B, "yes")
        db.run("INSERT INTO shopped (date, recipe_id) VALUES (?,?)", day_in(2), rid)
        sent = []
        now = dt.datetime.combine(today, dt.time(19, 0))
        with mock.patch.object(reminders, "open_poll", return_value={A: 1, B: 3}):
            reminders.check(now, lambda n, t, x, z: sent.append((t, x)), lambda: ["2 Zwiebeln"])
        titles = [t for t, _x in sent]
        self.assertEqual(len([t for t in titles if "abstimm" in t.lower() or "vote" in t.lower()]), 2)
        self.assertTrue(any("Auftauen" in t or "thaw" in t for t in titles))
        reminders.check(now, lambda n, t, x, z: sent.append((t, x)), list)
        self.assertEqual(len(sent), len(titles))                       # only once a day
        self.assertIsNone(reminders.thaw(today + dt.timedelta(days=30)))

    def test_open_poll_and_days_without_shopping(self):
        with mock.patch("plan.open_cards", side_effect=lambda w: {"cards": [1, 2] if w == A else []}):
            self.assertEqual(reminders.open_poll(), {A: 2})
        saturday = dt.date(2026, 12, 5)
        self.assertEqual([d.weekday() for d in reminders.to_to_check_days(saturday)], [6, 0])

    def test_run_survives_errors(self):
        with mock.patch.object(reminders, "check", side_effect=RuntimeError()), mock.patch("traceback.print_exc"), \
                mock.patch("time.sleep", side_effect=SystemExit):
            self.assertRaises(SystemExit, reminders.run, None, None)


class Mealie(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        mealie.state.update(running=False)

    def test_rest_api(self):
        pages = {"/api/recipes?page=1&perPage=100&orderBy=name": {"items": [{"slug": "dal"}], "total_pages": 2},
                 "/api/recipes?page=2&perPage=100&orderBy=name": {"items": [{"slug": "curry"}], "totalPages": 2},
                 "/api/recipes/dal": {"name": "Dal", "id": "r1", "orgURL": "https://a.example/dal",
                                      "recipeIngredient": [{"quantity": 2.0, "unit": {"name": "EL"}, "food": {"name": "Öl"}},
                                                           {"title": "Soße"}, {"originalText": "200.0 g Linsen"}],
                                      "recipeInstructions": [{"text": " Kochen. "}], "recipeYield": "4", "totalTime": "1 Stunde 30 min"}}
        opener = mock.Mock()
        opener.open.side_effect = lambda req, timeout=None: Answer(pages.get(req.full_url.replace("http://m", ""), b"img"))
        with mock.patch("net.opener_same_host", return_value=opener):
            z = mealie.access("http://m", " tok ")
            self.assertEqual(z.items(), ["dal", "curry"])
            r = z.recipe("dal")
            self.assertEqual(z.image("r1"), b"img")
        self.assertEqual((r["minutes"], r["ingredients"]), (90, ["2 EL Öl", "## Soße", "200 g Linsen"]))
        self.assertEqual(opener.open.call_args_list[0][0][0].get_header("Authorization"), "Bearer tok")
        self.assertRaises(ValueError, mealie.access, "ftp://m", "t")
        self.assertRaises(ValueError, mealie.access, "", "t")
        self.assertIsNone(mealie._minutes(""))
        self.assertEqual(mealie._minutes("PT45M"), 45)

    def test_ha_integration(self):
        with mock.patch("ha.available", return_value=False):
            self.assertIsNone(mealie.ha_integration())
            self.assertRaises(ValueError, mealie.access, "", "")
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=OSError("connection refused")):
            self.assertIsNone(mealie.ha_integration())
        entries = [{"domain": "mealie", "state": "loaded", "entry_id": "e1"}]
        answers = {"get_recipes": {"recipes": {"items": [{"slug": "dal"}]}},
                   "get_recipe": {"recipe": {"name": "Dal", "recipe_id": "r1", "ingredients": [{"display": "1 Ei"}],
                                             "instructions": [{"text": "Kochen."}], "total_time_seconds": 1800}}}
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", return_value=entries), \
                mock.patch("ha.call_service", side_effect=lambda d, s, data, answer: {"service_response": answers[s]}):
            z = mealie.access("http://m/", "")
            self.assertEqual(z.items(), ["dal"])
            self.assertEqual(z.recipe("dal")["minutes"], 30)
        self.assertIsNone(mealie._HA("e1", "").image("r1"))
        opener = mock.Mock()
        opener.open.return_value = Answer(b"webp")
        with mock.patch("net.opener_same_host", return_value=opener):
            self.assertEqual(z.image("r 1"), b"webp")

    def test_run_copies_and_reports(self):
        class Source:
            def items(self):
                return ["dal", "kaputt", "da"]

            def recipe(self, slug):
                if slug == "kaputt":
                    raise RuntimeError("404")
                return {"name": "Dal", "id": "r1", "ingredients": ["1 Ei"], "steps": [], "source": " "}

            def image(self, rid):
                raise RuntimeError("no picture")
        db.save_recipe({"title": "Da", "ingredients": ["x"], "steps": [], "mealie_slug": "da"})
        with mock.patch.object(mealie, "access", return_value=Source()), mock.patch("threading.Thread") as th:
            mealie.launch("http://m", "t", A)
            self.assertRaises(ValueError, mealie.launch, "http://m", "t", A)    # already running
        target, args = th.call_args[1]["target"], th.call_args[1]["args"]
        with mock.patch("traceback.print_exc"), mock.patch("classify.trigger", side_effect=RuntimeError()):
            target(*args)
        self.assertEqual((mealie.state["new"], mealie.state["already"], len(mealie.state["error"])), (1, 1, 1))
        self.assertIsNotNone(db.one("SELECT hint FROM recipes WHERE mealie_slug='dal'")["hint"])
        broken = mock.Mock()
        broken.items.side_effect = RuntimeError("down")
        with mock.patch("traceback.print_exc"):
            mealie._expiry(broken, A)
        self.assertFalse(mealie.state["running"])

    def test_ha_integration_only_a_loaded_mealie_entry(self):
        loaded = {"domain": "mealie", "state": "loaded", "entry_id": "e2"}
        for entries, expected in (([{"domain": "mealie", "state": "setup_error", "entry_id": "e1"}, "junk",
                                    {"domain": "shopping_list", "state": "loaded", "entry_id": "s1"}], None),
                                  ([{"domain": "mealie", "state": "not_loaded", "entry_id": "e1"}, loaded], "e2"),
                                  (None, None)):
            with self.subTest(entries=entries), mock.patch("ha.available", return_value=True), \
                    mock.patch("ha.call", return_value=entries):
                self.assertEqual(mealie.ha_integration(), expected)

    def test_run_without_picture(self):
        class Source:
            def items(self):
                return ["dal", "curry"]

            def recipe(self, slug):
                r = {"name": slug.title(), "ingredients": ["1 Ei"], "steps": ["Kochen."]}
                if slug == "curry":
                    r["id"] = "r2"
                return r

            image = mock.Mock(return_value=b"")             # Mealie has no picture for this recipe
        z = Source()
        mealie.state.update(running=True, new=0, already=0, completed=0, error=[])
        with mock.patch("classify.trigger"), mock.patch("recipe_import.image_save") as save:
            mealie._expiry(z, A)
        self.assertEqual((mealie.state["new"], mealie.state["error"]), (2, []))
        z.image.assert_called_once_with("r2")          # only the recipe with an id is asked for its picture
        save.assert_not_called()
        self.assertEqual([r["image"] for r in db.rows("SELECT image FROM recipes ORDER BY id")], [0, 0])

    def test_run_with_picture(self):
        class Source:
            def items(self):
                return ["dal"]

            def recipe(self, slug):
                return {"id": "r1", "name": "Dal", "ingredients": ["1 Ei"], "steps": ["Kochen."]}

            image = mock.Mock(return_value=b"JPEG picture")
        mealie.state.update(running=True, new=0, already=0, completed=0, error=[])
        with mock.patch("classify.trigger"), mock.patch("recipe_import.image_save") as save:
            mealie._expiry(Source(), A)
        rid = db.one("SELECT id FROM recipes")["id"]
        save.assert_called_once_with(rid, b"JPEG picture")
        self.assertEqual((mealie.state["new"], mealie.state["error"]), (1, []))
        self.assertEqual(db.one("SELECT image FROM recipes WHERE id=?", rid)["image"], 1)

    def test_run_when_the_picture_fails(self):
        class Source:
            def items(self):
                return ["dal"]

            def recipe(self, slug):
                return {"id": "r1", "name": "Dal", "ingredients": ["1 Ei"], "steps": ["Kochen."]}

            image = mock.Mock(side_effect=OSError("picture not reachable"))
        mealie.state.update(running=True, new=0, already=0, completed=0, error=[])
        with mock.patch("classify.trigger"), mock.patch("recipe_import.image_save") as save, \
             mock.patch("sys.stderr", new_callable=io.StringIO) as log:
            mealie._expiry(Source(), A)
        save.assert_not_called()
        self.assertIn("picture not reachable", log.getvalue())      # keep_going: in the log, the recipe still comes along
        self.assertEqual((mealie.state["new"], mealie.state["error"]), (1, []))
        self.assertEqual(db.one("SELECT image FROM recipes")["image"], 0)


if __name__ == "__main__":
    unittest.main()
