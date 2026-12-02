"""Schrittbilder (1.10.0): Zuordnung aus Rezept-Daten und Seite, Doppelte und Rezeptbild aussortieren."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts

import rezeptimport as ri  # noqa: E402

S = ["Zwiebeln schälen und fein würfeln, dann in Butter glasig dünsten.",
     "Kartoffeln kochen, abgießen und kurz ausdampfen lassen, bis sie trocken sind.",
     "Alles mischen, mit Salz und Pfeffer abschmecken und sofort servieren."]


class Schrittbilder(unittest.TestCase):
    def test_aus_jsonld(self):
        ld = json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": ["1 Zwiebel", "2 Kartoffeln"],
                         "recipeInstructions": [{"@type": "HowToStep", "text": S[0], "image": "https://x.de/1.jpg"},
                                                {"@type": "HowToStep", "text": S[1]},
                                                {"@type": "HowToStep", "text": S[2], "image": {"url": "https://x.de/3.jpg"}}]})
        r = ri.aus_jsonld([ld])
        self.assertEqual(r["schritte"], S)
        self.assertEqual(r["schritt_bild_urls"], ["https://x.de/1.jpg", None, "https://x.de/3.jpg"])

    def test_zuordnung_ueber_text_und_seite(self):
        ld = [(S[2], "https://x.de/3.jpg")]                       # Daten nur für Schritt 3
        dom = ["https://x.de/a.jpg", None, "https://x.de/b.jpg"]  # Seite für 1 (und 3)
        self.assertEqual(ri.schritt_bild_urls(S, ld, dom, None), ["https://x.de/a.jpg", None, "https://x.de/3.jpg"])

    def test_rezeptbild_und_gleiche_bilder_raus(self):
        self.assertEqual(ri.schritt_bild_urls(S, None, ["h.jpg", "s.jpg", None], "h.jpg"), [None, "s.jpg", None])
        self.assertEqual(ri.schritt_bild_urls(S, None, ["g.jpg"] * 3, None), [None, None, None])
        self.assertEqual(ri.schritt_bild_urls(S, None, ["a.jpg", "a.jpg", "b.jpg"], None), ["a.jpg", None, "b.jpg"])


if __name__ == "__main__":
    unittest.main()
