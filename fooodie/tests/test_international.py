"""English ingredients, AI rewriting of foreign lines, AI translation, HA admin check over WebSocket."""
import base64
import hashlib
import json
import os
import socket
import struct
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import hauser  # noqa: E402
import i18n  # noqa: E402
import speicher as db  # noqa: E402
import uebersetzung  # noqa: E402
import zutaten  # noqa: E402
import zutaten_ki  # noqa: E402


def liste(*zeilen, ki=False):
    z = zutaten_ki.zerlege if ki else zutaten.zerlege
    return {e["text"] for e in zutaten.zusammenfassen([x for l in zeilen for x in z(l)])}


class Englisch(unittest.TestCase):
    def setUp(self):
        i18n.setzen("en")

    def tearDown(self):
        i18n.setzen(None)

    def test_zusammenlegen(self):
        l = liste("2 onions, finely chopped", "1 onion", "3 garlic cloves, crushed", "2 cloves garlic", "400g can chopped tomatoes",
                  "1 x 400g tin plum tomatoes", "1 lb ground beef", "500g beef mince", "2 chicken breasts", "1 chicken breast",
                  "1 bunch cilantro", "2 tbsp olive oil", "1 tbsp olive oil")
        for t in ("3 onions", "Garlic: 5 cloves", "2 cans chopped tomatoes (400 g each)", "Ground beef: 1 kg", "3 chicken breasts",
                  "Olive oil: 50 ml"):
            self.assertIn(t, l)
        self.assertTrue(any(x.startswith("Coriander") for x in l), l)

    def test_echte_rezepte(self):
        # BBC Good Food „Easy chicken curry“ + RecipeTin Eats „Spaghetti Bolognese“ (Zutatenzeilen wie importiert)
        l = liste("400g can chopped tomatoes", "1 lb / 500g beef mince (ground beef) (OR half pork, half beef (Note 1))",
                  "2 beef bouillon cubes (, crumbled OR granulated beef bouillon (Note 2))",
                  "800g / 28 oz can crushed tomato ((or tomato passata))", "1 onion thinly sliced",
                  "1 onion (, finely chopped (brown, yellow or white))", "1/2 cup (125 ml) dry red wine ((sub water or beef broth/stock))",
                  "400 g / 13 oz spaghetti (, dried)", "6 chicken thighs boneless and skinless")
        for t in ("3 cans chopped tomatoes (400 g each)", "Ground beef: 500 g", "2 stock cubes", "2 onions", "Red wine: 120 ml",
                  "1 pack spaghetti (500 g each)", "6 chicken thighs"):
            self.assertIn(t, l)

    def test_paprika_ist_gewuerz_und_pepper(self):
        l = liste("1 tsp paprika", "1 red pepper", "salt and pepper")
        self.assertEqual(l, {"Paprika", "1 bell pepper", "Salt", "Pepper"})

    def test_abteilung_englisch(self):
        self.assertEqual(zutaten.abteilung_anzeige(zutaten.KUEHL), "Chilled & dairy")
        i18n.setzen("de")
        self.assertEqual(zutaten.abteilung_anzeige(zutaten.KUEHL), "Kühlregal")

    def test_deutsch_bleibt(self):
        i18n.setzen("de")
        self.assertIn("3 Zwiebeln", liste("2 Zwiebeln", "1 Zwiebel"))


class FremdeZeilen(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        zutaten_ki._cache.clear()
        i18n.setzen("en")

    def tearDown(self):
        i18n.setzen(None)

    def test_ki_schreibt_um_und_merkt(self):
        antwort = {"2 oignons": "2 onions", "1 cebolla grande": "1 onion", "3 gousses d'ail": "3 cloves garlic"}
        with mock.patch("ki.frage_json", return_value=(antwort, "test")) as k:
            zutaten_ki.vorbereiten(list(antwort) + ["1 onion"])
            zutaten_ki.vorbereiten(list(antwort))
        self.assertEqual(k.call_count, 1)                       # gemerkt, „1 onion“ kennt der Katalog selbst
        self.assertNotIn("- 1 onion\n", k.call_args[0][0])
        l = liste("2 oignons", "1 cebolla grande", "1 onion", "3 gousses d'ail", ki=True)
        self.assertIn("4 onions", l)
        self.assertIn("Garlic: 3 cloves", l)

    def test_ohne_ki_bleibt_es(self):
        with mock.patch("ki.frage_json", side_effect=RuntimeError("keine KI")):
            self.assertEqual(zutaten_ki.vorbereiten(["2 oignons"]), 0)
        self.assertIn("2 oignons", liste("2 oignons", ki=True))


class Uebersetzung(unittest.TestCase):
    def setUp(self):
        self.ordner = tempfile.mkdtemp()
        uebersetzung.ORDNER = self.ordner
        self._mit = uebersetzung.MIT
        uebersetzung.MIT = tempfile.mkdtemp()               # ohne mitgelieferte Sprachen
        self.addCleanup(setattr, uebersetzung, "MIT", self._mit)
        uebersetzung._cache.clear()
        uebersetzung._stand.clear()

    def test_pruefung(self):
        p = uebersetzung.pruefe
        self.assertEqual(p("fr", "Save your recipe", "Enregistre ta recette"), [])
        self.assertIn("anrede", p("fr", "Save your recipe", "Enregistrez votre recette"))
        self.assertIn("schrift", p("ja", "Save the plan", "Save the plan"))
        self.assertIn("unuebersetzt", p("es", "Save the plan now", "Save the plan now"))
        self.assertEqual(p("es", "Chili sin carne", "Chili sin carne"), [])           # Eigenname
        self.assertEqual(set(p("es", "Hello {0} 👍", "Hola")), {"platzhalter", "emoji"})
        self.assertEqual(p("es", 'Answer ONLY as JSON {"a": 1}', 'Answer ONLY as JSON {"a": 1}'), [])   # Anweisung an die KI

        # KI-Lauf: hart Falsches wird nicht übernommen und einmal mit Hinweis neu gefragt; Weiches bleibt mit Hinweis
        fragen = []

        def frage(prompt):
            fragen.append(prompt)
            if "Terms:\n" in prompt:
                return {}, "t"
            texte = json.loads(prompt.split("Texts:\n", 1)[1])
            if "failed a check" in prompt:
                return {t: "Bonjour {0}" for t in texte}, "t"
            return {"Hello {0}": "Bonjour", "Save your recipe": "Enregistrez votre recette"}, "t"
        with mock.patch.object(uebersetzung, "quellen", return_value=["Hello {0}", "Save your recipe"]):
            uebersetzung._stand["fr"] = {"laeuft": True}
            uebersetzung._laufen("fr", ["Hello {0}", "Save your recipe"], frage)
            self.assertEqual(uebersetzung.texte("fr")["Hello {0}"], "Bonjour {0}")
            self.assertTrue(any("failed a check" in x for x in fragen))
            h = uebersetzung.pruefung("fr")
            self.assertEqual([(x["en"], x["gruende"]) for x in h], [("Save your recipe", ["anrede"])])
            self.assertEqual(uebersetzung.stand("fr")["hinweise"], 1)

    def test_mitgelieferte_sprachen(self):
        uebersetzung.MIT = self._mit
        self.assertIn("es", uebersetzung.vorhanden())
        es = uebersetzung.texte("es")
        self.assertEqual(es["Save"], "Guardar")
        self.assertEqual(es[" and "], " y ")                  # Ränder bleiben
        fehlt = [t for t in uebersetzung.quellen() if t not in es]
        self.assertEqual(fehlt, [], "Spanisch unvollständig: %s" % fehlt[:5])
        uebersetzung.bearbeiten("es", {"Save": "Guardar ya"})  # von Hand geht darüber
        self.assertEqual(uebersetzung.texte("es")["Save"], "Guardar ya")
        # alle mitgelieferten Sprachen: gleiche Texte wie Spanisch, Platzhalter und Ränder unverändert
        import re
        platz = re.compile(r"\{\d+\}|%\(\w+\)[sd]|%\.\d+f|%[sd]")
        self.assertEqual(sorted(uebersetzung.vorhanden()), ["es", "fr", "it", "nl"])
        basis = set(uebersetzung.mitgeliefert("es"))
        for code in ("fr", "nl", "it"):
            d = uebersetzung.mitgeliefert(code)
            self.assertEqual(set(d), basis, code)
            for en, t in d.items():
                self.assertEqual(sorted(platz.findall(en)), sorted(platz.findall(t)), (code, en[:40]))
                self.assertEqual(uebersetzung._rand(en, t), t, (code, en[:40]))
        with mock.patch("os.listdir", side_effect=OSError):
            self.assertEqual(uebersetzung.vorhanden(), [])
        uebersetzung._schreiben(uebersetzung._pfad("fr"), {"Save": "KI Sauver"})          # eine KI-Runde ändert Mitgeliefertes nicht
        self.assertEqual(uebersetzung.texte("fr")["Save"], "Enregistrer")

    def test_uebersetzen_bearbeiten_platzhalter(self):
        gesehen = []

        def frage(prompt):
            gesehen.append(prompt)
            if "Terms:\n" in prompt:                           # zuerst die Kernbegriffe
                return {"plan": "planning", "vote": "vote"}, "test"
            texte = json.loads(prompt.split("Texts:\n", 1)[1])
            return {t: ("FR " + t if "%s" not in t else "FR sans placeholder") for t in texte}, "test"
        with mock.patch.object(uebersetzung, "quellen", return_value=["Save", "Hello %s", "Week"]):
            uebersetzung._stand["fr"] = {"laeuft": True}
            uebersetzung._laufen("fr", ["Save", "Hello %s", "Week"], frage)
            t = uebersetzung.texte("fr")
            self.assertEqual(t["Save"], "FR Save")
            self.assertIn("plan = planning", gesehen[1])          # Begriffe gehen in jedes Paket
            self.assertIn("never the formal form", gesehen[1])
            self.assertEqual(uebersetzung._rand(" (change)", "(modifier)"), " (modifier)")
            self.assertNotIn("Hello %s", t)                     # Platzhalter fehlte -> nicht übernommen
            self.assertEqual(uebersetzung.vorhanden(), ["fr"])
            uebersetzung.bearbeiten("fr", {"Week": "Semaine", "Hello %s": "Bonjour %s"})
            self.assertEqual(uebersetzung.texte("fr")["Week"], "Semaine")
            with self.assertRaises(ValueError):
                uebersetzung.bearbeiten("fr", {"Hello %s": "Bonjour"})
            # neue KI-Runde überschreibt die Handarbeit nicht
            uebersetzung._laufen("fr", ["Save", "Week"], lambda p: ({"Save": "Enregistrer", "Week": "Semaine KI"}, "t"))
            self.assertEqual(uebersetzung.texte("fr")["Week"], "Semaine")
            i18n.setzen("fr")
            self.assertEqual(i18n._("Week"), "Semaine")
            i18n.setzen(None)


class HaAdmins(unittest.TestCase):
    """Echter kleiner WebSocket-Server – prüft Handshake, Maskierung, Anmeldung und Auswertung."""

    def setUp(self):
        self.srv = socket.socket(); self.srv.bind(("127.0.0.1", 0)); self.srv.listen(1)
        threading.Thread(target=self._server, daemon=True).start()
        hauser.URL = "http://127.0.0.1:%d/core/websocket" % self.srv.getsockname()[1]
        hauser._cache.update(zeit=0, benutzer=None)

    def _server(self):
        c, _a = self.srv.accept()
        kopf = b""
        while b"\r\n\r\n" not in kopf:
            kopf += c.recv(4096)
        key = [z.split(b": ")[1] for z in kopf.split(b"\r\n") if z.lower().startswith(b"sec-websocket-key")][0]
        acc = base64.b64encode(hashlib.sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
        c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + acc + b"\r\n\r\n")

        def senden(o):
            d = json.dumps(o).encode()
            c.sendall(bytes([0x81, 126]) + struct.pack(">H", len(d)) + d if len(d) >= 126 else bytes([0x81, len(d)]) + d)

        def lesen():
            a, b = c.recv(1)[0], c.recv(1)[0]
            n = b & 0x7F
            if n == 126:
                n = struct.unpack(">H", c.recv(2))[0]
            m = c.recv(4)
            d = b""
            while len(d) < n:
                d += c.recv(n - len(d))
            return json.loads(bytes(x ^ m[i % 4] for i, x in enumerate(d)))
        senden({"type": "auth_required"})
        self.auth = lesen()
        senden({"type": "auth_ok"})
        anfrage = lesen()
        senden({"id": anfrage["id"], "type": "result", "success": True, "result": [
            {"id": "u1", "name": "Alex Example", "group_ids": ["system-admin"], "system_generated": False, "is_active": True},
            {"id": "u2", "name": "Sam Example", "is_admin": False, "system_generated": False, "is_active": True},
            {"id": "s1", "name": "Supervisor", "is_admin": True, "system_generated": True, "is_active": True}]})
        c.close()

    def test_admin_aus_ha(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "geheim"}):
            self.assertTrue(hauser.ist_ha_admin("u1"))
            self.assertFalse(hauser.ist_ha_admin("u2"))
            self.assertFalse(hauser.ist_ha_admin("unbekannt"))
            self.assertEqual(hauser.personen(), ["Alex Example", "Sam Example"])
            self.assertEqual(hauser.admins(), ["Alex Example"])
        self.assertEqual(self.auth, {"type": "auth", "access_token": "geheim"})

    def test_ohne_ha_keine_aussage(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": ""}):
            hauser._cache.update(zeit=0, benutzer=None)
            self.assertIsNone(hauser.ist_ha_admin("u1"))


if __name__ == "__main__":
    unittest.main()
