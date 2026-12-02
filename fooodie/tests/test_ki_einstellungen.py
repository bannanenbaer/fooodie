"""Settings: keys never leave the app, AI providers as a list (order = order asked), AI from HA, own image server."""
import base64
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

import anbieter  # noqa: E402
import bildki  # noqa: E402
import einstellungen  # noqa: E402
import ki  # noqa: E402


class Anbieter(unittest.TestCase):
    def setUp(self):
        self.alt = dict(einstellungen._werte)
        einstellungen._werte.clear()

    def tearDown(self):
        einstellungen._werte.clear()
        einstellungen._werte.update(self.alt)

    def test_schluessel_verlassen_die_app_nicht(self):
        einstellungen._werte["ki_anbieter"] = [{"id": "x", "art": "openai", "schluessel": "sk-geheim", "modell": "gpt-4.1-mini"}]
        a = einstellungen.alle()
        self.assertNotIn("sk-geheim", json.dumps(a))
        self.assertEqual(a["werte"]["ki_anbieter"][0]["gesetzt"], True)
        f = next(x for x in a["felder"] if x["schluessel"] == "ki_anbieter")
        self.assertIn("openai", f["arten"])

    def test_leerer_schluessel_bleibt(self):
        einstellungen._werte["ki_anbieter"] = [{"id": "x", "art": "claude", "schluessel": "sk-alt", "modell": "claude-haiku-5-5"}]
        neu = einstellungen._pruefen("ki_anbieter", [{"id": "x", "art": "claude", "modell": ""}, {"art": "kompatibel", "url": "http://lm:1234/v1", "modell": "qwen"}])
        self.assertEqual(neu[0]["schluessel"], "sk-alt")
        self.assertEqual(neu[0]["modell"], "claude-haiku-5-5")
        self.assertEqual(neu[1]["url"], "http://lm:1234/v1")
        with self.assertRaises(ValueError):
            einstellungen._pruefen("ki_anbieter", [{"art": "openai"}])                  # OpenAI ohne Schlüssel
        with self.assertRaises(ValueError):
            einstellungen._pruefen("ki_anbieter", [{"art": "ollama", "url": "ftp://x"}])

    def test_alte_felder_werden_uebernommen(self):
        einstellungen._werte.update(ollama_url="http://nas:11434", ollama_modell="gemma3:4b", gemini_key="AIza-x")
        self.assertEqual([a["art"] for a in anbieter.liste()], ["ollama", "gemini"])
        einstellungen._werte["ki_anbieter"] = []            # alle bewusst entfernt: bleibt leer
        self.assertEqual(anbieter.liste(), [])

    def test_reihenfolge_und_arten(self):
        einstellungen._werte["ki_anbieter"] = [
            {"id": "1", "art": "openai", "schluessel": "sk-1", "modell": "gpt-4.1-mini"},
            {"id": "2", "art": "kompatibel", "url": "http://lm:1234/v1", "modell": "qwen", "schluessel": ""}]
        aufrufe = []

        def post(url, daten, kopf=None, timeout=0):
            aufrufe.append((url, kopf))
            if "openai.com" in url:
                raise RuntimeError("HTTP 429")
            return {"choices": [{"message": {"content": '{"ok": true}'}}]}
        with mock.patch.dict(os.environ, {"KI_HA_ENTITY": ""}), mock.patch.object(anbieter, "_post", side_effect=post):
            self.assertEqual(ki.frage_json("x"), ({"ok": True}, "kompatibel"))
        self.assertEqual(aufrufe[0][1]["Authorization"], "Bearer sk-1")
        self.assertEqual(aufrufe[1][0], "http://lm:1234/v1/chat/completions")
        self.assertEqual(aufrufe[1][1], {})

    def test_claude(self):
        einstellungen._werte["ki_anbieter"] = [{"id": "c", "art": "claude", "schluessel": "sk-test", "modell": "claude-haiku-5-5"}]
        antwort = {"content": [{"type": "text", "text": '```json\n{"ok": true}\n```'}]}
        with mock.patch.dict(os.environ, {"KI_HA_ENTITY": ""}), mock.patch.object(anbieter, "_post", return_value=antwort) as post:
            self.assertEqual(ki.frage_json("x"), ({"ok": True}, "claude"))
            self.assertEqual(post.call_args[0][2]["x-api-key"], "sk-test")

    def test_ohne_alles_klare_meldung(self):
        with mock.patch.dict(os.environ, {"KI_HA_ENTITY": ""}):
            with self.assertRaises(RuntimeError):
                ki.frage_json("x")

    def test_eilig_fragt_ha_zuerst(self):
        einstellungen._werte["ki_anbieter"] = [{"id": "o", "art": "ollama", "url": "http://nas:11434", "modell": "gemma3:4b"}]
        ki._gemini.update(pause_bis=0.0, anzahl=0)
        with mock.patch.dict(os.environ, {"KI_HA_ENTITY": "ai_task.google"}), mock.patch.object(ki, "GEMINI_ABSTAND", 0):
            with mock.patch("ki.ha_gemini_json", return_value={"ok": 1}), mock.patch.object(anbieter, "frage") as f:
                self.assertEqual(ki.frage_json("x", eilig=True), ({"ok": 1}, "ha"))
                f.assert_not_called()
            with mock.patch("ki.ha_gemini_json") as g, mock.patch.object(anbieter, "frage", return_value={"ok": 2}):
                self.assertEqual(ki.frage_json("x"), ({"ok": 2}, "ollama"))
                g.assert_not_called()

    def test_ki_aus_ha(self):
        with mock.patch.dict(os.environ, {"KI_HA_ENTITY": "ai_task.claude"}), \
                mock.patch("ha.verfuegbar", return_value=True), \
                mock.patch("ha.dienst", return_value={"service_response": {"data": {"ok": 1}}}) as d, \
                mock.patch.object(ki, "GEMINI_ABSTAND", 0):
            self.assertEqual(ki.frage_json("x"), ({"ok": 1}, "ha"))
            self.assertEqual(d.call_args[0][2]["entity_id"], "ai_task.claude")


class EigenerBildserver(unittest.TestCase):
    def setUp(self):
        bildki._zaehler.update(tag="", n=0)

    def _mit(self, art, antwort):
        class A:
            def __enter__(s):
                return s

            def __exit__(s, *a):
                return False

            def read(s):
                return json.dumps(antwort).encode()
        gesehen = {}

        def oeffnen(req, timeout=0):
            gesehen["url"], gesehen["daten"] = req.full_url, json.loads(req.data)
            return A()
        with mock.patch.dict(os.environ, {"KI_BILDER": "eigener", "BILD_SERVER": "http://pc:7860", "BILD_SERVER_ART": art}), \
                mock.patch("urllib.request.urlopen", side_effect=oeffnen):
            return bildki.erzeugen({"titel": "Linsensuppe"}), gesehen

    def test_automatic1111(self):
        b = base64.b64encode(b"BILD").decode()
        (roh, weg), g = self._mit("a1111", {"images": [b]})
        self.assertEqual((roh, weg), (b"BILD", "eigener"))
        self.assertEqual(g["url"], "http://pc:7860/sdapi/v1/txt2img")

    def test_fooocus(self):
        b = base64.b64encode(b"FOO").decode()
        (roh, _), g = self._mit("fooocus", [{"base64": b}])
        self.assertEqual(roh, b"FOO")
        self.assertEqual(g["url"], "http://pc:7860/v1/generation/text-to-image")
        self.assertTrue(g["daten"]["require_base64"])

    def test_ohne_server_kein_pollinations_bei_eigener_wahl(self):
        with mock.patch.dict(os.environ, {"KI_BILDER": "eigener", "BILD_SERVER": ""}), mock.patch.object(bildki, "_pollinations") as p:
            with self.assertRaises(bildki.Fehler):
                bildki.erzeugen({"titel": "X"})
            p.assert_not_called()


if __name__ == "__main__":
    unittest.main()
