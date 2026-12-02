"""Voice assistant (HA Assist): answers in the language of the conversation, cooking by voice, speaker = household,
votes only for a person HA itself recorded, sentences valid for HA, automation built for all languages."""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("WAEHLER", "Alex Example,Sam Example,Kim Example")

import assist as A  # noqa: E402
import assist_saetze as S  # noqa: E402
import i18n  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402

P = os.environ["WAEHLER"].split(",")[0]


def tag_in(n):
    return (plan.heute() + dt.timedelta(days=n)).isoformat()


class Grund(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.lasagne = db.rezept_speichern({"titel": "Spinach lasagne", "portionen": 4,
                                            "zutaten": ["500 g minced beef", "2 tbsp olive oil", "## For the sauce", "200 ml cream"],
                                            "schritte": ["Brown the mince.", "Simmer the sauce for 10 minutes.", "Bake for 30 min."]})
        self.curry = db.rezept_speichern({"titel": "Vegetable curry", "zutaten": ["1 courgette"], "schritte": ["Cook."]})
        plan.vorschlagen(tag_in(0), self.lasagne, P)
        A._kochen.clear()
        lauf = mock.patch("hauser.lauf", return_value={"user_id": None})        # echter Lauf eines Lautsprechers
        self.lauf = lauf.start()
        self.addCleanup(lauf.stop)

    def tearDown(self):
        i18n.setzen(None)

    def frag(self, **d):
        return A.antworten(d, lambda datum: {"eintraege": 7})["antwort"]


class Tage(Grund):
    def test_alle_sprachen(self):
        h = dt.date(2026, 12, 2)                                       # Wednesday
        for text, code, soll in [("tomorrow", "en", 1), ("day after tomorrow", "en", 2), ("übermorgen", "de", 2), ("morgen", "de", 1),
                                 ("mañana", "es", 1), ("pasado mañana", "es", 2), ("après-demain", "fr", 2), ("demain", "fr", 1),
                                 ("overmorgen", "nl", 2), ("dopodomani", "it", 2), ("el viernes", "es", 2), ("vendredi", "fr", 2),
                                 ("vrijdag", "nl", 2), ("venerdì", "it", 2), ("next wednesday", "en", 7), ("mittwoch", "de", 0), ("on friday", None, 2)]:
            self.assertEqual(A.datum_aus(text, code, h), h + dt.timedelta(days=soll), text)
        self.assertIsNone(A.datum_aus("lasagne", "en", h))


class Antworten(Grund):
    def test_englisch(self):
        self.assertEqual(self.frag(absicht="essen", tag="today", sprache="en"), "Today there is Spinach lasagne.")
        self.assertIn("Nothing is planned for tomorrow", self.frag(absicht="essen", tag="tomorrow", sprache="en"))
        a = self.frag(absicht="zutaten", gericht="lasagne", sprache="en")
        self.assertIn("500 grams minced beef", a)
        self.assertIn("2 tablespoons olive oil", a)
        self.assertNotIn("##", a)

    def test_antwort_in_gespraechssprache(self):
        self.assertEqual(self.frag(absicht="essen", tag="heute", sprache="de"), "Heute gibt es Spinach lasagne.")
        self.assertEqual(self.frag(absicht="essen", tag="hoy", sprache="es"), "Hoy hay Spinach lasagne.")
        self.assertIn("Aujourd’hui, il y a", self.frag(absicht="essen", tag="aujourd'hui", sprache="fr"))
        self.assertIn("Vandaag eten we", self.frag(absicht="essen", tag="vandaag", sprache="nl"))
        self.assertIn("Oggi c’è", self.frag(absicht="essen", tag="oggi", sprache="it"))

    def test_kochen(self):
        self.assertIn("Step 1 of 3", self.frag(absicht="kochen", gericht="spinach lasagne", geraet="k", sprache="en"))
        a = self.frag(absicht="weiter", geraet="k", sprache="en")
        self.assertIn("Step 2 of 3", a)
        self.assertIn("10 minutes", a)
        self.assertIn("Schritt 2 von 3", self.frag(absicht="nochmal", geraet="k", sprache="de"))
        self.assertIn("Nothing is being cooked", self.frag(absicht="weiter", geraet="other", sprache="en"))

    def test_haushalt_plant_stimmt_aber_nicht(self):
        a = self.frag(absicht="planen", gericht="vegetable curry", tag="tomorrow", sprache="en")
        self.assertIn("Vegetable curry is planned for tomorrow", a)
        v = db.eins("SELECT * FROM vorschlaege WHERE datum=?", tag_in(1))
        self.assertEqual((v["von"], v["quelle"]), (A.HAUSHALT, "sprache"))
        self.assertFalse(db.alle("SELECT * FROM stimmen WHERE vorschlag_id=?", v["id"]))

    def test_stimme_nur_mit_ha_ablauf(self):
        self.assertIn("Home Assistant app", self.frag(absicht="dagegen", gericht="lasagne", sprache="en", user_id="u1"))
        self.lauf.return_value = {"user_id": "u1"}
        with mock.patch("hauser.benutzer", return_value=[{"id": "u1", "name": P}]):
            a = self.frag(absicht="dagegen", gericht="lasagne today", sprache="en", lauf="ctx")
        self.lauf.assert_called_with(A.AUTOMATION, "ctx")
        self.assertIn("You're against it", a)
        self.assertEqual(db.eins("SELECT wert FROM stimmen WHERE wer=?", P)["wert"], "nein")

    def test_ohne_echten_lauf_nichts(self):
        self.lauf.return_value = None                     # rest_command von Hand aufgerufen
        self.assertIn("only answers its voice assistant", self.frag(absicht="essen", tag="today", sprache="en"))
        self.assertIn("only answers its voice assistant", self.frag(absicht="planen", gericht="curry", tag="tomorrow", sprache="en"))
        self.assertFalse(db.eins("SELECT 1 FROM vorschlaege WHERE datum=?", tag_in(1)))

    def test_rechte_der_person(self):
        self.lauf.return_value = {"user_id": "g1"}
        with mock.patch("hauser.benutzer", return_value=[{"id": "g1", "name": "Guest"}]), \
                mock.patch.dict(os.environ, {"NUR_LESEN": "Guest", "NUR_EINGETRAGENE": "true"}):
            self.assertIn("Today there is", self.frag(absicht="essen", tag="today", sprache="en"))       # lesen darf fragen
            self.assertIn("only look things up", self.frag(absicht="planen", gericht="curry", tag="tomorrow", sprache="en"))
        with mock.patch("hauser.benutzer", return_value=[{"id": "g1", "name": "Stranger"}]), \
                mock.patch.dict(os.environ, {"NUR_EINGETRAGENE": "true"}):
            self.assertIn("only answers", self.frag(absicht="essen", tag="today", sprache="en"))         # kein Zugriff

    def test_einkauf_und_unbekannt(self):
        self.assertIn("7 items", self.frag(absicht="einkauf", tag="today", sprache="en"))
        self.assertIn("can't do that", self.frag(absicht="hack", sprache="en"))

    def test_tauschen_als_haushalt(self):
        with mock.patch("ki.frage_json", side_effect=RuntimeError("off")):
            a = self.frag(absicht="tauschen", tag="today", sprache="en")
        self.assertTrue(a.startswith("New suggestion") or "anything else" in a, a)


class Saetze(unittest.TestCase):
    def test_mitgelieferte_saetze_gueltig(self):
        for c, d in S.SAETZE.items():
            self.assertEqual(set(d), set(S.ABSICHTEN), c)
            for k, liste in d.items():
                platz = set().union(*[set(S._PLATZ.findall(v)) for v in S.SAETZE["en"][k]])
                for x in liste:
                    self.assertEqual(S.pruefe_satz(x), [], (c, x))
                    self.assertLessEqual(set(S._PLATZ.findall(x)), platz, (c, x))
            self.assertTrue(S.pruefe_tage(S.TAGE[c]), c)

    def test_pruefung_findet_fehler(self):
        self.assertIn("klammern", S.pruefe_satz("what is [for (dinner"))
        self.assertIn("platzhalter", S.pruefe_satz("cook {dish}"))
        self.assertIn("nebeneinander", S.pruefe_satz("we eat {gericht} {tag}"))

    def test_automation_alle_sprachen(self):
        a = A.automation(["en", "de", "es"])
        essen = next(t for t in a["triggers"] if t["id"] == "essen")
        self.assertIn("what's for (dinner|lunch|food) [today]", essen["command"])
        self.assertTrue(any("qué" in x for x in essen["command"]))
        self.assertIn("{{ context.id }}", str(a["actions"]))
        self.assertIn("rest_command.fooodie_post", str(a["actions"]))

    def test_ki_sprache(self):
        import tempfile
        import uebersetzung
        antwort = {"saetze": {k: ["co {gericht}" if "{gericht}" in v[0] else "po {tag}" if "{tag}" in v[0] else "slovo"]
                              for k, v in S.SAETZE["en"].items()},
                   "tage": ["dnes", "zítra", "pozítří", "včera", "příští", ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]]}
        antwort["saetze"]["essen"].append("kaputt [satz")
        with mock.patch.object(uebersetzung, "ORDNER", tempfile.mkdtemp()):
            gut = A._ki_erzeugen("cs", frage=lambda p: antwort)
            self.assertNotIn("kaputt [satz", gut["essen"])
            self.assertEqual(A.datum_aus("zítra", "cs", dt.date(2026, 12, 2)), dt.date(2026, 12, 3))
            self.assertTrue(A.saetze("cs"))
        with self.assertRaises(A.Fehler):
            A._ki_erzeugen("cs", frage=lambda p: {"saetze": {}, "tage": ["x"]})


class Token(unittest.TestCase):
    def test_nur_jwt_und_gebremst(self):
        import hauser
        hauser._token_fehler.clear()
        with mock.patch.object(hauser, "_wer_aus_token", return_value=None) as w:
            self.assertIsNone(hauser.wer_aus_token("kein token"))
            w.assert_not_called()                          # gar nicht erst bei HA probiert
            for _ in range(7):
                hauser.wer_aus_token("aaa.bbb.ccc")
            self.assertEqual(w.call_count, 5)             # danach 10 Minuten Pause
        hauser._token_fehler.clear()
        with mock.patch.object(hauser, "_wer_aus_token", return_value="Alex"):
            self.assertEqual(hauser.wer_aus_token("aaa.bbb.ccc"), "Alex")


class Endpunkt(unittest.TestCase):
    def test_nur_von_ha(self):
        import essen
        db.neu_verbinden(":memory:")
        h = essen.Handler.__new__(essen.Handler)
        h._ingress_wer, h._sicher_wer = None, None
        h.client_address = ("192.168.1.50", 1234)
        with self.assertRaises(plan.Fehler):
            h._api("POST", "/assist", {}, {"absicht": "woche"})
        h.client_address = (essen.HA_KERN, 1234)
        with mock.patch("hauser.lauf", return_value={"user_id": None}):
            self.assertIn("antwort", h._api("POST", "/assist", {}, {"absicht": "woche", "sprache": "en"}))
        i18n.setzen(None)


if __name__ == "__main__":
    unittest.main()
