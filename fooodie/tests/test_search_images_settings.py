# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""recipe_search (web search when the AI plan lacks recipes), image_ai (the ways to an AI picture) and settings
(choices from HA, checks of every kind of field). HA, AI services and the web are mocked."""
import io
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

import db
import image_ai
import net
import recipe_search
import settings

NAMES = os.environ["FOOODIE_VOTERS"]

A = NAMES.split(",")[0]


class Answer(io.BytesIO):
    def __init__(self, body, content_type="application/json"):
        super().__init__(body if isinstance(body, bytes) else json.dumps(body).encode())
        self.headers = {"Content-Type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code=500, body=b""):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(body))


def page(recipe):
    return '<html><script type="application/ld+json">%s</script></html>' % json.dumps(recipe)


GOOD = {"@type": "Recipe", "name": "Linsen-Dal", "recipeIngredient": ["200 g Linsen", "1 Zwiebel", "1 Dose Tomaten"],
        "aggregateRating": [{"ratingValue": "4,5", "bestRating": "5", "ratingCount": "120"}], "totalTime": "PT30M"}


class Search(unittest.TestCase):
    def test_import_hook_must_be_set(self):
        with self.assertRaisesRegex(RuntimeError, "not set"):
            recipe_search._not_set("https://a.example/dal", "Alex Example")

    def setUp(self):
        db.reconnect(":memory:")

    def test_ideas_from_the_ai_or_the_list(self):
        with mock.patch("ai.question_json", return_value=({"dishes": ["Dal", "Curry mit Reis", "x"]}, "o")) as q:
            self.assertEqual(recipe_search.ideas({"weekday": True, "vegetarian": True, "fish": True, "without": ["Reis"]}),
                             ["Dal", "Curry mit Reis"])
        self.assertIn("vegetarian", q.call_args[0][0])
        with mock.patch("ai.question_json", side_effect=RuntimeError()):
            self.assertEqual(len(recipe_search.ideas({"vegetarian": True}, 3)), 3)
            self.assertTrue(set(recipe_search.ideas({}, 5)) <= set(recipe_search.IDEAS["weekend"]))

    def test_search_google_then_duckduckgo(self):
        with mock.patch("ai.gemini_key", return_value="k"), mock.patch("ai.google_left", return_value=["https://g.example/r"]):
            self.assertEqual(recipe_search.do_search("Dal"), ["https://g.example/r"])
        with mock.patch("ai.gemini_key", return_value="k"), mock.patch("ai.google_left", side_effect=RuntimeError()), \
                mock.patch.object(recipe_search, "ddg_left", return_value=["https://d.example/r"]), mock.patch("traceback.print_exc"):
            self.assertEqual(recipe_search.do_search("Dal"), ["https://d.example/r"])
        with mock.patch("net.fetch", return_value=(b"<html/>", "text/html", "https://html.duckduckgo.com/")) as f:
            recipe_search._fetch("https://html.duckduckgo.com/html/?q=dal")
        self.assertIn("User-Agent", f.call_args[0][1])

    def test_rating_of_a_page(self):
        self.assertIsNone(recipe_search.rating("https://www.chefkoch.de/r"))
        with mock.patch.object(recipe_search, "_fetch", side_effect=OSError("unreachable")):
            self.assertIsNone(recipe_search.rating("https://a.example/r"))
        with mock.patch.object(recipe_search, "_fetch", return_value=("https://www.rewe.de/r", "")):
            self.assertIsNone(recipe_search.rating("https://a.example/r"))
        bad = '<script type="application/ld+json">{nope</script><script type="application/ld+json">{"@type": "Thing"}</script>'
        with mock.patch.object(recipe_search, "_fetch", return_value=("https://a.example/r", bad)):
            self.assertIsNone(recipe_search.rating("https://a.example/r"))
        with mock.patch.object(recipe_search, "_fetch", return_value=("https://a.example/r#top", page(GOOD))):
            k = recipe_search.rating("https://a.example/r")
        self.assertEqual((k["url"], k["stars"], k["votes"], k["minutes"]), ("https://a.example/r", 4.5, 120, 30))
        odd = dict(GOOD, aggregateRating={"ratingValue": "viel"}, recipeIngredient="1 Ei")
        with mock.patch.object(recipe_search, "_fetch", return_value=("https://a.example/r", page(odd))):
            self.assertEqual(recipe_search.rating("https://a.example/r")["stars"], 0)

    def test_fits(self):
        k = {"url": "https://a.example/r", "title": "Linsen-Dal", "stars": 4.5, "votes": 10, "minutes": 30,
             "ingredients": ["200 g Linsen", "1 Zwiebel", "1 Dose Tomaten"]}
        self.assertTrue(recipe_search.fits(k, {"weekday": True, "vegetarian": True}))
        self.assertFalse(recipe_search.fits(None, {}))
        self.assertFalse(recipe_search.fits(dict(k, minutes=90), {"weekday": True}))
        self.assertFalse(recipe_search.fits(dict(k, ingredients=k["ingredients"] + ["500 g Hackfleisch"]), {"vegetarian": True}))
        self.assertFalse(recipe_search.fits(dict(k, title="Schokoladenkuchen", ingredients=["200 g Mehl", "100 g Zucker", "3 Eier"]), {}))
        with mock.patch("classify.estimate", return_value={"kind": "main", "cost": "expensive"}):
            self.assertFalse(recipe_search.fits(k, {"weekday": True}))
        db.save_recipe({"title": "Linsen-Dal", "ingredients": ["x"], "steps": []})
        self.assertFalse(recipe_search.fits(k, {}))

    def test_best_for_and_search_in_the_background(self):
        good = {"url": "https://a.example/r", "title": "Dal", "stars": 4.5, "votes": 50, "minutes": 30, "ingredients": ["a", "b", "c"]}
        with mock.patch.object(recipe_search, "ideas", return_value=["Dal", "Curry"]), \
                mock.patch.object(recipe_search, "do_search", side_effect=[["u1", "u1"], ["u2"]]), \
                mock.patch.object(recipe_search, "rating", side_effect=[None, good]), \
                mock.patch.object(recipe_search, "fits", side_effect=lambda k, b: bool(k)):
            self.assertEqual(recipe_search.best_for({}), good)
        with mock.patch.object(recipe_search, "ideas", return_value=[]):
            self.assertIsNone(recipe_search.best_for({}))
        rid = db.save_recipe({"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."]})
        jid = db.run("INSERT INTO imports (url, who, status, ts, recipe_id) VALUES (?,?,?,?,?)", "u", A, "done", 1.0, rid)
        needed = [{"date": "2026-12-03", "weekday": True}, {"date": "2026-12-04", "replace": True}]
        sent = []
        with mock.patch.object(recipe_search, "best_for", side_effect=[good, RuntimeError()]), \
                mock.patch.object(recipe_search, "import_recipe", return_value=jid), \
                mock.patch.object(recipe_search, "report", lambda t, x: sent.append(x)), \
                mock.patch("plan.ai_day", side_effect=__import__("plan").Error("x")), \
                mock.patch("plan.ai_plan", return_value={"days": [1]}), mock.patch("classify.trigger"), \
                mock.patch("filters.trigger", side_effect=RuntimeError()), mock.patch("traceback.print_exc"):
            recipe_search._expiry(A, None, 7, needed)
        self.assertIn("Dal", sent[0])
        self.assertEqual(recipe_search.running, {})
        with mock.patch.object(recipe_search, "best_for", return_value=None), \
                mock.patch.object(recipe_search, "report", lambda t, x: sent.append(x)), \
                mock.patch("plan.ai_plan", side_effect=__import__("plan").Error("x")), mock.patch("classify.trigger"):
            recipe_search._expiry(A, None, 7, [{"date": "2026-12-05"}])
        with mock.patch("classify.trigger", side_effect=RuntimeError()), mock.patch.object(recipe_search, "best_for", return_value=None), \
                mock.patch("traceback.print_exc"):
            recipe_search._expiry(A, None, 7, [{"date": "2026-12-06"}])

    def test_search_without_report_still_fills_the_plan(self):
        plan = __import__("plan")
        for result in ({"days": [1]}, plan.Error("no free days")):
            recipe_search.running["2026-12-07"] = True
            with self.subTest(result=result), mock.patch.object(recipe_search, "report", None), \
                    mock.patch.object(recipe_search, "best_for", return_value=None), mock.patch("classify.trigger"), \
                    mock.patch("filters.trigger"), mock.patch("plan.ai_plan", side_effect=[result]) as ai_plan:
                recipe_search._expiry(A, None, 7, [{"date": "2026-12-07"}])
            ai_plan.assert_called_once_with(A, None, 7, do_search=False)
            self.assertEqual(recipe_search.running, {})

    def test_launch_and_wait(self):
        with mock.patch("threading.Thread") as th:
            self.assertEqual(recipe_search.launch(A, None, 7, [{"date": "d1"}]), ["d1"])
            self.assertEqual(recipe_search.launch(A, None, 7, [{"date": "d1"}]), [])         # already running
        th.return_value.start.assert_called_once()
        recipe_search.running.clear()
        jid = db.run("INSERT INTO imports (url, who, status, ts) VALUES (?,?,?,?)", "u", A, "running", 1.0)
        clock = iter([0, 0, 1e12])
        with mock.patch("time.time", side_effect=lambda: next(clock)), mock.patch("time.sleep"):
            self.assertEqual(recipe_search._wait([jid], 100), [])


class Images(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.dict(image_ai._counter, {"day": "", "n": 0}),
                  mock.patch.dict(os.environ, {"AI_IMAGE_ENTITY": "", "IMAGE_SERVER": "", "IMAGE_SERVER_KIND": "a1111"})):
            p.start()
            self.addCleanup(p.stop)

    def test_home_assistant(self):
        with mock.patch("ha.available", return_value=False):
            self.assertRaises(image_ai.Error, image_ai._about_ha, "x")
        states = [{"entity_id": "light.x"}, {"entity_id": "ai_task.text", "attributes": {"supported_features": 1}},
                  {"entity_id": "ai_task.google", "attributes": {"supported_features": 7}}]
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", return_value=[]):
            self.assertRaises(image_ai.Error, image_ai._about_ha, "x")
        with mock.patch("ha.available", return_value=True), mock.patch("ha.token", return_value="t"), \
                mock.patch("ha.call", side_effect=[states, {"service_response": {"url": "/api/image_proxy/x"}}]), \
                mock.patch("urllib.request.urlopen", return_value=Answer(b"jpg")) as u:
            self.assertEqual(image_ai._about_ha("x"), b"jpg")
        self.assertTrue(u.call_args[0][0].full_url.endswith("/api/image_proxy/x"))
        with mock.patch.dict(os.environ, {"AI_IMAGE_ENTITY": "ai_task.g"}), mock.patch("ha.available", return_value=True):
            with mock.patch("ha.call", side_effect=http_error(429, b"RESOURCE_EXHAUSTED")):
                self.assertRaisesRegex(image_ai.Error, "quota|Kontingent|aufgebraucht", image_ai._about_ha, "x")
            with mock.patch("ha.call", side_effect=http_error(500, b"kaputt")):
                self.assertRaisesRegex(image_ai.Error, "kaputt", image_ai._about_ha, "x")
            with mock.patch("ha.call", return_value={}):
                self.assertRaises(image_ai.Error, image_ai._about_ha, "x")

    def test_pollinations_and_providers(self):
        with mock.patch("net.fetch", return_value=(b"img", "image/jpeg", "u")) as f:
            self.assertEqual(image_ai._pollinations("x"), b"img")
        self.assertEqual(f.call_args[1]["max_bytes"], 15 * 1024 * 1024)       # through the network guard (F22)
        with mock.patch("net.fetch", return_value=(b"<html>", "text/html", "u")):
            self.assertRaises(image_ai.Error, image_ai._pollinations, "x")
        for error in (urllib.error.URLError("dns"), net.Internal("redirect to 10.0.0.1"), TimeoutError()):
            with mock.patch("net.fetch", side_effect=error):
                self.assertRaises(image_ai.Error, image_ai._pollinations, "x")
        with mock.patch("providers.items", return_value=[{"kind": "ollama"}, {"kind": "openai"}, {"kind": "gemini"}]), \
                mock.patch("providers.image", side_effect=[RuntimeError("no money"), b"png"]):
            self.assertEqual(image_ai._about_providers("x"), b"png")
        with mock.patch("providers.items", return_value=[]):
            self.assertRaises(image_ai.Error, image_ai._about_providers, "x")

    def test_own_server_kinds(self):
        self.assertRaises(image_ai.Error, image_ai._own_server, "x")
        b64 = "data:image/png;base64,aW1n"
        for kind, body in (("a1111", {"images": [b64]}), ("fooocus", [{"base64": b64}]), ("openai", {"data": [{"b64_json": b64}]})):
            with self.subTest(kind):
                with mock.patch.dict(os.environ, {"IMAGE_SERVER": "http://sd.example:7860/", "IMAGE_SERVER_KIND": kind}), \
                        mock.patch("urllib.request.OpenerDirector.open", return_value=Answer(body)):
                    self.assertEqual(image_ai._own_server("x"), b"img")
        with mock.patch.dict(os.environ, {"IMAGE_SERVER": "http://sd.example"}):
            with mock.patch("urllib.request.OpenerDirector.open", return_value=Answer({"images": []})):
                self.assertRaises(image_ai.Error, image_ai._own_server, "x")
            with mock.patch("urllib.request.OpenerDirector.open", side_effect=http_error(500)):
                self.assertRaises(image_ai.Error, image_ai._own_server, "x")
            with mock.patch("urllib.request.OpenerDirector.open", side_effect=urllib.error.URLError("refused")):
                self.assertRaises(image_ai.Error, image_ai._own_server, "x")

    def test_generate_order_and_limits(self):
        r = {"title": "Dal", "ingredients": ["## Teig", "200 g Linsen", "Salz", "1 Zwiebel, gewürfelt"]}
        with mock.patch.object(image_ai, "away", return_value="off"):
            self.assertRaises(image_ai.Error, image_ai.generate, r)
        with mock.patch.object(image_ai, "away", return_value="auto"), \
                mock.patch.object(image_ai, "_about_ha", side_effect=image_ai.Error("ha")), \
                mock.patch.object(image_ai, "_about_providers", side_effect=image_ai.Error("prov")), \
                mock.patch.object(image_ai, "_pollinations", return_value=b"p"):
            self.assertEqual(image_ai.generate(r), (b"p", "pollinations"))
        with mock.patch.object(image_ai, "away", return_value="custom"), mock.patch.object(image_ai, "_own_server", side_effect=image_ai.Error("off")):
            self.assertRaisesRegex(image_ai.Error, "off", image_ai.generate, r)
        with mock.patch.object(image_ai, "away", return_value="pollinations"), \
                mock.patch.object(image_ai, "_pollinations", side_effect=image_ai.Error("down")):
            self.assertRaisesRegex(image_ai.Error, "down", image_ai.generate, r)
        with mock.patch.object(image_ai, "away", return_value="providers"), mock.patch.object(image_ai, "_about_providers", return_value=b"x"):
            self.assertEqual(image_ai.generate(r)[1], "providers")
            image_ai._counter["n"] = image_ai.PRO_DAY
            self.assertRaises(image_ai.Error, image_ai.generate, r)


class Settings(unittest.TestCase):
    def test_choices_from_ha(self):
        services = [{"domain": "light"}, {"domain": "notify", "services": {"mobile_app_alex_phone": {}, "persistent": {}}}]
        states = [{"entity_id": "ai_task.google", "attributes": {"friendly_name": "Google"}}, {"entity_id": "todo.einkauf"}]
        def answer(path, timeout=None):
            return services if path == "/services" else states
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=answer):
            self.assertEqual(settings._phones(), [["mobile_app_alex_phone", "Alex Phone"]])
            self.assertEqual(settings._ha_ai(), [["ai_task.google", "Google"]])
            self.assertEqual(settings._todo_lists(), [["todo.einkauf", "todo.einkauf"]])
        services = [{"domain": "einkaufsliste", "services": {"get_items": {}, "add_item": {}, "check_item": {}}}]
        with mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call", side_effect=lambda path, timeout=None: services if path == "/services" else []):
            self.assertEqual(settings._todo_lists(), [["einkaufsliste", "Einkaufsliste (HACS)"]])
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", return_value=[]):
            self.assertEqual(settings._phones(), [])
        with mock.patch("ha.available", return_value=False):
            self.assertEqual((settings._phones(), settings._ha_ai(), settings._todo_lists()), ([], [], []))

    def test_todo_lists_without_services(self):
        states = [{"entity_id": "todo.einkauf", "attributes": {"friendly_name": "Einkauf"}}, {"entity_id": "light.kitchen"}]
        for error in (OSError("connection reset"), ValueError("no JSON")):
            def answer(path, timeout=None, error=error):
                if path == "/services":
                    raise error
                return states
            with self.subTest(error=error), mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=answer):
                self.assertEqual(settings._todo_lists(), [["todo.einkauf", "Einkauf"]])     # the to-do lists are still offered

    def test_storage_places_and_ollama_models(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "nas"))
            os.makedirs(os.path.join(t, ".hidden"))
            real = os.listdir
            with mock.patch("os.listdir", side_effect=lambda p: real(t) if p == "/share" else real(p)), \
                    mock.patch("os.path.isdir", side_effect=lambda p: p.replace("\\", "/").startswith("/share/nas")):
                self.assertEqual(settings._storage_places(), [["/share/nas/fooodie", "nas"]])
        with mock.patch("os.listdir", side_effect=OSError()):
            self.assertEqual(settings._storage_places(), [])
        with mock.patch.dict(os.environ, {"OLLAMA_URL": ""}), mock.patch.object(settings, "value", return_value=""):
            self.assertEqual(settings._ollama_models(), [])
        with mock.patch.dict(os.environ, {"OLLAMA_URL": "http://ollama.example/"}):
            with mock.patch("urllib.request.OpenerDirector.open", return_value=Answer({"models": [{"name": "gemma3"}]})):
                self.assertEqual(settings._ollama_models(), [["gemma3", "gemma3"]])
            with mock.patch("urllib.request.OpenerDirector.open", side_effect=OSError()):
                self.assertEqual(settings._ollama_models(), [])

    def test_entity_fields_with_friendly_names(self):
        states = [{"entity_id": "media_player.tv", "attributes": {"friendly_name": "Living room TV"}},
                  {"entity_id": "script.print_list", "attributes": {"friendly_name": "Print list"}},
                  {"entity_id": "media_player.radio", "attributes": {}}, {"entity_id": "light.kitchen", "attributes": {}}]
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", return_value=states):
            f = {x["key"]: x for x in settings.form()["fields"]}
        self.assertEqual(f["tv_cast"]["field_type"], "entity")
        self.assertEqual(f["tv_cast"]["classify"], [["media_player.tv", "Living room TV"], ["media_player.radio", "media_player.radio"]])
        self.assertEqual(f["print_script"]["classify"], [["script.print_list", "Print list"]])
        self.assertEqual(f["tv_switch_on"]["domains"], ["script", "switch", "remote", "media_player"])
        with mock.patch("ha.available", return_value=False):
            self.assertEqual(settings._entities(["script"]), [])
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=OSError()):
            f = {x["key"]: x for x in settings.form()["fields"]}
        self.assertEqual(f["tv_cast"]["classify"], [])          # HA not reachable: free text only
        self.assertEqual(settings._check("tv_cast", " media_player.other "), "media_player.other")    # free text stays possible

    def test_all_survives_a_missing_ha(self):
        with mock.patch.dict(settings.SOURCES, {"todo": mock.Mock(side_effect=OSError("HA not reachable"))}):
            f = {x["key"]: x for x in settings.form()["fields"]}
        self.assertEqual(f["shopping_list"]["classify"], [])

    def test_checks_of_every_field(self):
        c = settings._check
        self.assertRaises(ValueError, c, "unknown", 1)
        self.assertIs(c("pantry", 1), True)
        self.assertEqual(c("days", "5"), 5)
        self.assertRaises(ValueError, c, "days", 500)
        self.assertRaises(ValueError, c, "decision", "coin")
        self.assertEqual(c("vote_time", "7:5"), "07:05")
        self.assertRaises(ValueError, c, "vote_time", "25:00")
        self.assertEqual(c("no_shopping_days", ["Sun", "Xyz", "Mon"]), ["Mon", "Sun"])
        self.assertEqual(c("voters", [" A ", ""]), ["A"])
        self.assertEqual(c("print_script", None), "")
        with mock.patch("providers.merge", return_value=[]) as m:
            c("ai_providers", [])
        m.assert_called_once()
        self.assertRaises(ValueError, settings.apply, {"voters": []})
        self.assertRaises(ValueError, settings.apply, {"admins": []})

    def test_supervisor_save(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": ""}):
            self.assertFalse(settings._supervisor_save({"days": 5}))
        sent = []

        def urlopen(req, timeout=None):
            sent.append(req)
            return Answer({"data": {"options": {"days": 7, "pantry": True}}})
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch("urllib.request.urlopen", urlopen):
            settings._supervisor_save({"days": 5})
        self.assertEqual(json.loads(sent[1].data), {"options": {"days": 5, "pantry": True}})


if __name__ == "__main__":
    unittest.main()
