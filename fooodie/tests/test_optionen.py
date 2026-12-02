"""Einstellungen in der App: einmalige Übernahme aus der HA-Konfiguration – nie leer festschreiben, wenn HA nicht antwortet.
Gerät bestätigen: alter Schlüssel bleibt, wenn er gilt, sonst gibt es einen neuen."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import optionen  # noqa: E402


class Uebernahme(unittest.TestCase):
    def setUp(self):
        self.ordner = tempfile.mkdtemp()
        self.pfad = os.path.join(self.ordner, "einstellungen.json")
        self.alt = os.path.join(self.ordner, "options.json")
        self._p = mock.patch.object(optionen, "PFAD", self.pfad)
        self._p.start()
        self.addCleanup(self._p.stop)

    def test_supervisor_antwortet(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch.object(optionen, "_vom_supervisor", return_value={"waehler": ["A"], "gemini_key": "k"}):
            self.assertEqual(optionen.lesen(self.alt)["waehler"], ["A"])
        self.assertEqual(json.load(open(self.pfad, encoding="utf-8"))["gemini_key"], "k")
        if os.name == "posix":
            self.assertEqual(os.stat(self.pfad).st_mode & 0o777, 0o600)

    def test_supervisor_stumm_nichts_festschreiben(self):
        json.dump({}, open(self.alt, "w"))                          # options.json ist mit leerem Schema leer
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch.object(optionen, "_vom_supervisor", return_value=None):
            self.assertEqual(optionen.lesen(self.alt), {})
        self.assertFalse(os.path.exists(self.pfad))                 # nächster Start versucht es nochmal
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch.object(optionen, "_vom_supervisor", return_value={"admins": ["A"]}):
            self.assertEqual(optionen.lesen(self.alt), {"admins": ["A"]})
        self.assertTrue(os.path.exists(self.pfad))

    def test_speichern_ergaenzt(self):
        with mock.patch.dict(os.environ, {"FOOODIE_EINSTELLUNGEN": self.pfad}):
            optionen.speichern({"a": 1})
            optionen.speichern({"b": 2})
        self.assertEqual(json.load(open(self.pfad, encoding="utf-8")), {"a": 1, "b": 2})


class Geraet(unittest.TestCase):
    def test_schluessel_bleibt_oder_wird_erneuert(self):
        os.environ.setdefault("WAEHLER", "Alex Example,Sam Example,Kim Example")
        import essen
        import speicher as db
        db.neu_verbinden(":memory:")
        wer = os.environ["WAEHLER"].split(",")[0]
        h = essen.Handler.__new__(essen.Handler)
        h._ingress_wer, h._sicher_wer = wer, wer
        k1 = h._api("POST", "/geraet", {}, {"wer": wer})["schluessel"]
        self.assertEqual(h._api("POST", "/geraet", {}, {"wer": wer, "alt": k1})["schluessel"], k1)
        db.tu("DELETE FROM api_schluessel WHERE hash=?", hashlib.sha256(k1.encode()).hexdigest())     # vom Admin gelöscht
        k2 = h._api("POST", "/geraet", {}, {"wer": wer, "alt": k1})["schluessel"]
        self.assertNotEqual(k1, k2)


if __name__ == "__main__":
    unittest.main()
