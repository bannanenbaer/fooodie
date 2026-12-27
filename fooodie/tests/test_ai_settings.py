# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Settings: keys never leave the app, AI providers as a list (order = order asked), AI from HA, own image server."""
import base64
import json
import os
import unittest
import urllib.parse
from unittest import mock

import ai
import image_ai
import providers
import settings


class Providers(unittest.TestCase):
    def setUp(self):
        self.old = dict(settings.current)
        settings.current.clear()

    def tearDown(self):
        settings.current.clear()
        settings.current.update(self.old)

    def test_key_leave_the_app_not(self):
        settings.current["ai_providers"] = [{"id": "x", "kind": "openai", "key": "sk-secret", "model": "gpt-4.1-mini"}]
        a = settings.form()
        self.assertNotIn("sk-secret", json.dumps(a))
        self.assertEqual(a["values"]["ai_providers"][0]["is_set"], True)
        f = next(x for x in a["fields"] if x["key"] == "ai_providers")
        self.assertIn("openai", f["kinds"])

    def test_the_form_shows_ai_images_in_force(self):
        with mock.patch("ha.available", return_value=False), mock.patch("ha_users.people", return_value=[]):
            settings.current["ai_images"] = "off"
            with mock.patch.dict(os.environ, {"AI_IMAGES": "auto"}):        # in the app's environment: that one, not the stored
                self.assertEqual(settings.form()["values"]["ai_images"], "auto")
            with mock.patch.dict(os.environ, {"AI_IMAGES": ""}):            # not in the environment: the stored one
                self.assertEqual(settings.form()["values"]["ai_images"], "off")

    def test_the_form_asks_home_assistant_once_per_list(self):
        asked = []

        def call(path, data=None, timeout=30):
            asked.append(path)
            return [] if path in ("/states", "/services") else {}
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=call), \
                mock.patch("ha_users.people", return_value=[]):
            settings.form()
            self.assertLessEqual(asked.count("/states"), 1)                 # speakers, TVs, scripts, AI, lists: one look
            self.assertLessEqual(asked.count("/services"), 1)
            asked.clear()
            settings._ha_get("/states")
            settings._ha_get("/states")
        self.assertEqual(asked, ["/states", "/states"])                       # outside the form nothing is kept

    def test_a_failed_home_assistant_list_is_asked_once_per_form(self):
        asked = []

        def call(path, data=None, timeout=30):
            asked.append(path)
            raise OSError("HA does not answer")
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=call), \
                mock.patch("ha_users.people", return_value=[]):
            settings.form()
        self.assertLessEqual(asked.count("/states"), 1)                     # not once more per field (10 s each)
        self.assertLessEqual(asked.count("/services"), 1)

    def test_empty_key_stays(self):
        settings.current["ai_providers"] = [{"id": "x", "kind": "claude", "key": "sk-alt", "model": "claude-haiku-5-5"}]
        new = settings._check("ai_providers", [{"id": "x", "kind": "claude", "model": ""}, {"kind": "compatible", "url": "http://lm:1234/v1", "model": "qwen"}])
        self.assertEqual(new[0]["key"], "sk-alt")
        self.assertEqual(new[0]["model"], "claude-haiku-5-5")
        self.assertEqual(new[1]["url"], "http://lm:1234/v1")
        with self.assertRaises(ValueError):
            settings._check("ai_providers", [{"kind": "openai"}])                  # OpenAI without a key
        with self.assertRaises(ValueError):
            settings._check("ai_providers", [{"kind": "ollama", "url": "ftp://x"}])

    def test_old_fields_become_shopped(self):
        settings.current.update(ollama_url="http://nas:11434", ollama_model="gemma3:4b", gemini_key="AIza-x")
        self.assertEqual([a["kind"] for a in providers.items()], ["ollama", "gemini"])
        settings.current["ai_providers"] = []            # all removed on purpose: stays empty
        self.assertEqual(providers.items(), [])

    def test_order_and_kinds(self):
        settings.current["ai_providers"] = [
            {"id": "1", "kind": "openai", "key": "sk-1", "model": "gpt-4.1-mini"},
            {"id": "2", "kind": "compatible", "url": "http://lm:1234/v1", "model": "qwen", "key": ""}]
        calls = []

        def post(url, data, header=None, timeout=0):
            calls.append((url, header))
            if urllib.parse.urlparse(url).hostname == "api.openai.com":
                raise RuntimeError("HTTP 429")
            return {"choices": [{"message": {"content": '{"ok": true}'}}]}
        with mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}), mock.patch.object(providers, "_post", side_effect=post):
            self.assertEqual(ai.question_json("x"), ({"ok": True}, "compatible"))
        self.assertEqual(calls[0][1]["Authorization"], "Bearer sk-1")
        self.assertEqual(calls[1][0], "http://lm:1234/v1/chat/completions")
        self.assertEqual(calls[1][1], {})

    def test_claude(self):
        settings.current["ai_providers"] = [{"id": "c", "kind": "claude", "key": "sk-test", "model": "claude-haiku-5-5"}]
        answer = {"content": [{"type": "text", "text": '```json\n{"ok": true}\n```'}]}
        with mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}), mock.patch.object(providers, "_post", return_value=answer) as post:
            self.assertEqual(ai.question_json("x"), ({"ok": True}, "claude"))
            self.assertEqual(post.call_args[0][2]["x-api-key"], "sk-test")

    def test_without_everything_clear_message(self):
        with mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}):
            with self.assertRaises(RuntimeError):
                ai.question_json("x")

    def test_urgent_asks_ha_first(self):
        settings.current["ai_providers"] = [{"id": "o", "kind": "ollama", "url": "http://nas:11434", "model": "gemma3:4b"}]
        ai._gemini.update(pause_until=0.0, count=0)
        with mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.google"}), mock.patch.object(ai, "GEMINI_GAP", 0):
            with mock.patch("ai.ha_gemini_json", return_value={"ok": 1}), mock.patch.object(providers, "question") as f:
                self.assertEqual(ai.question_json("x", urgent=True), ({"ok": 1}, "ha"))
                f.assert_not_called()
            with mock.patch("ai.ha_gemini_json") as g, mock.patch.object(providers, "question", return_value={"ok": 2}):
                self.assertEqual(ai.question_json("x"), ({"ok": 2}, "ollama"))
                g.assert_not_called()

    def test_ai_off_ha(self):
        with mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.claude"}), \
                mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call_service", return_value={"service_response": {"data": {"ok": 1}}}) as d, \
                mock.patch.object(ai, "GEMINI_GAP", 0):
            self.assertEqual(ai.question_json("x"), ({"ok": 1}, "ha"))
            self.assertEqual(d.call_args[0][2]["entity_id"], "ai_task.claude")


class OwnImageServer(unittest.TestCase):
    def setUp(self):
        image_ai._counter.update(day="", n=0)

    def _with_(self, kind, answer):
        class A:
            def __enter__(s):
                return s

            def __exit__(s, *a):
                return False

            def read(s, _most=None):
                return json.dumps(answer).encode()
        seen = {}

        def fake_urlopen(req, timeout=0):
            seen["url"], seen["data"] = req.full_url, json.loads(req.data)
            return A()
        with mock.patch.dict(os.environ, {"AI_IMAGES": "custom", "IMAGE_SERVER": "http://pc:7860", "IMAGE_SERVER_KIND": kind}), \
                mock.patch("urllib.request.OpenerDirector.open", side_effect=fake_urlopen):
            return image_ai.generate({"title": "Linsensuppe"}), seen

    def test_automatic1111(self):
        b = base64.b64encode(b"BILD").decode()
        (raw, away), g = self._with_("a1111", {"images": [b]})
        self.assertEqual((raw, away), (b"BILD", "custom"))
        self.assertEqual(g["url"], "http://pc:7860/sdapi/v1/txt2img")

    def test_fooocus(self):
        b = base64.b64encode(b"FOO").decode()
        (raw, _), g = self._with_("fooocus", [{"base64": b}])
        self.assertEqual(raw, b"FOO")
        self.assertEqual(g["url"], "http://pc:7860/v1/generation/text-to-image")
        self.assertTrue(g["data"]["require_base64"])

    def test_without_server_none_pollinations_at_own_choice(self):
        with mock.patch.dict(os.environ, {"AI_IMAGES": "custom", "IMAGE_SERVER": ""}), mock.patch.object(image_ai, "_pollinations") as p:
            with self.assertRaises(image_ai.Error):
                image_ai.generate({"title": "X"})
            p.assert_not_called()


if __name__ == "__main__":
    unittest.main()
