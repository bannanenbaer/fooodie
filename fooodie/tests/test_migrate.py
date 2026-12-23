# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Moving data of Fooodie 0.7.0 (German table, column, setting and file names) to the English names – without loss."""
import json
import os
import shutil
import sqlite3
import tempfile
import unittest

import db
import migrate
import options

# Database schema of 0.7.0, exactly as it was created then (including the columns added later by its upgrade function).
OLD_SCHEMA = """
CREATE TABLE rezepte (
  id INTEGER PRIMARY KEY, titel TEXT NOT NULL, quelle TEXT, bild INTEGER DEFAULT 0, portionen INTEGER,
  minuten INTEGER, zutaten TEXT DEFAULT '[]', schritte TEXT DEFAULT '[]', status TEXT DEFAULT 'ok',
  herkunft TEXT, hinweis TEXT, erstellt REAL, mealie_slug TEXT, schritt_bilder TEXT, art TEXT, aufwand TEXT, kosten TEXT,
  einstufung TEXT, gruppen_geprueft INTEGER
);
CREATE TABLE bewertungen (rezept_id INTEGER, wer TEXT, datum TEXT, sterne INTEGER, zeit REAL, PRIMARY KEY (rezept_id, wer, datum));
CREATE TABLE vorlieben (id INTEGER PRIMARY KEY, wer TEXT, art TEXT, wert TEXT, zeit REAL);
CREATE TABLE erinnert (art TEXT, datum TEXT, PRIMARY KEY (art, datum));
CREATE TABLE gaenge (id INTEGER PRIMARY KEY, datum TEXT NOT NULL, art TEXT NOT NULL, rezept_id INTEGER, text TEXT, wer TEXT, zeit REAL);
CREATE TABLE aktivitaeten (id INTEGER PRIMARY KEY, name TEXT NOT NULL, emoji TEXT, rezept_id INTEGER,
                           haeufigkeit REAL DEFAULT 0, wochentage TEXT, reihenfolge INTEGER);
CREATE TABLE zutat_zeile (roh TEXT, sprache TEXT, neu TEXT, zeit REAL, PRIMARY KEY (roh, sprache));
CREATE TABLE gemerkt (wer TEXT, name TEXT, wert TEXT, PRIMARY KEY (wer, name));
CREATE TABLE api_schluessel (id INTEGER PRIMARY KEY, name TEXT, hash TEXT UNIQUE, wer TEXT, recht TEXT, erstellt REAL, zuletzt REAL);
CREATE TABLE abstimmungen (id INTEGER PRIMARY KEY, von TEXT, start TEXT, ende TEXT, zeit REAL, nur TEXT);
CREATE TABLE plaene (id INTEGER PRIMARY KEY, art TEXT, von TEXT, start TEXT, ende TEXT, zeit REAL);
CREATE TABLE vorschlaege (id INTEGER PRIMARY KEY, datum TEXT NOT NULL, rezept_id INTEGER NOT NULL, von TEXT, zeit REAL,
                          quelle TEXT, plan_id INTEGER, notiz TEXT, fest TEXT);
CREATE TABLE stimmen (vorschlag_id INTEGER, wer TEXT, wert TEXT, zeit REAL, PRIMARY KEY (vorschlag_id, wer));
CREATE TABLE freigaben (plan_id INTEGER, wer TEXT, zeit REAL, PRIMARY KEY (plan_id, wer));
CREATE TABLE vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);
CREATE TABLE abteilung_gemerkt (name TEXT PRIMARY KEY, abteilung TEXT);
CREATE TABLE uebernommen (datum TEXT, rezept_id INTEGER, zeit REAL, PRIMARY KEY (datum, rezept_id));
CREATE TABLE kommentare (id INTEGER PRIMARY KEY, rezept_id INTEGER NOT NULL, wer TEXT, text TEXT NOT NULL, schritt INTEGER, zeit REAL);
CREATE TABLE lern_log (id INTEGER PRIMARY KEY, zeit REAL, datum TEXT, rezept_id INTEGER, art TEXT, wer TEXT, grund TEXT);
CREATE TABLE filter (id INTEGER PRIMARY KEY, name TEXT NOT NULL, beschreibung TEXT, regel TEXT, gruppe TEXT,
                     reihenfolge INTEGER, vorausgewaehlt INTEGER DEFAULT 0, geaendert REAL, regel_alt TEXT);
CREATE TABLE rezept_tags (rezept_id INTEGER, filter_id INTEGER, passt INTEGER, quelle TEXT, zeit REAL, PRIMARY KEY (rezept_id, filter_id));
CREATE TABLE produkte (ean TEXT PRIMARY KEY, name TEXT, marke TEXT, zutat TEXT, menge REAL, einheit TEXT, haltbar_tage INTEGER,
                       zeit REAL);
CREATE TABLE bestand (id INTEGER PRIMARY KEY, zutat TEXT NOT NULL, ean TEXT, name TEXT, menge REAL, einheit TEXT, ablauf TEXT,
                      zeit REAL, wer TEXT);
CREATE TABLE mindest (zutat TEXT PRIMARY KEY, menge REAL, einheit TEXT);
CREATE TABLE gekocht (datum TEXT PRIMARY KEY, rezept_id INTEGER, zeit REAL);
CREATE TABLE importe (id INTEGER PRIMARY KEY, url TEXT, wer TEXT, status TEXT, rezept_id INTEGER, fehler TEXT, zeit REAL,
                      auto INTEGER DEFAULT 0, text TEXT);
"""

OLD_ROWS = [
    ("INSERT INTO rezepte (id, titel, quelle, bild, portionen, minuten, zutaten, schritte, status, herkunft, hinweis, erstellt,"
     " schritt_bilder, art, aufwand, kosten, einstufung, gruppen_geprueft) VALUES"
     " (1, 'Spinatlasagne', 'https://example.org/lasagne', 2, 4, 50, '[\"500 g Spinat\", \"## Für die Soße\", \"200 g Sahne\"]',"
     " '[\"Spinat waschen.\", \"Schichten.\"]', 'vorschau', 'import', 'Bitte prüfen', 1.5, '[]', 'haupt', 'mittel', 'guenstig', 'ki', 1)"),
    ("INSERT INTO rezepte (id, titel, status, herkunft, art) VALUES (2, 'Reste', 'aktivitaet', 'aktivitaet', 'aktivitaet')"),
    ("INSERT INTO bewertungen VALUES (1, 'Anna', '2026-11-01', 5, 2.0)"),
    ("INSERT INTO vorlieben VALUES (1, 'Anna', 'mag_nicht', 'gAAAAverschluesselt', 3.0)"),
    ("INSERT INTO erinnert VALUES ('auftauen', '2026-11-02')"),
    ("INSERT INTO gaenge VALUES (1, '2026-11-03', 'nachtisch', 1, NULL, 'Anna', 4.0)"),
    ("INSERT INTO aktivitaeten VALUES (1, 'Reste', '🍲', 2, 1, 'Mo,Di,Fr', 0)"),
    ("INSERT INTO zutat_zeile VALUES ('2 cebollas', 'de', '2 Zwiebeln', 5.0)"),
    ("INSERT INTO gemerkt VALUES ('Anna', 'ansicht', '\"woche\"')"),
    ("INSERT INTO gemerkt VALUES ('_system', 'einrichtung', 'true')"),
    ("INSERT INTO api_schluessel VALUES (1, 'Kurzbefehl', 'abc', 'Anna', 'voll', 6.0, 7.0)"),
    ("INSERT INTO abstimmungen VALUES (1, 'Anna', '2026-11-03', '2026-11-09', 8.0, 'Ben')"),
    ("INSERT INTO plaene VALUES (1, 'ki', 'Anna', '2026-11-03', '2026-11-09', 9.0)"),
    ("INSERT INTO vorschlaege VALUES (1, '2026-11-03', 1, 'KI', 10.0, 'ki', 1, 'Notiz', 'Anna')"),
    ("INSERT INTO stimmen VALUES (1, 'Anna', 'unbedingt', 11.0)"),
    ("INSERT INTO stimmen VALUES (1, 'Ben', 'nein', 11.5)"),
    ("INSERT INTO freigaben VALUES (1, 'Ben', 12.0)"),
    ("INSERT INTO vorrat VALUES ('milch', 1, 1)"),
    ("INSERT INTO abteilung_gemerkt VALUES ('tofu', 'Kühlregal')"),
    ("INSERT INTO uebernommen VALUES ('2026-11-03', 1, 13.0)"),
    ("INSERT INTO kommentare VALUES (1, 1, 'Anna', 'Weniger Salz', 0, 14.0)"),
    ("INSERT INTO lern_log VALUES (1, 15.0, '2026-11-03', 1, 'abgelehnt_hand', 'Anna', 'zu teuer')"),
    ("INSERT INTO filter VALUES (1, 'Schnell', 'unter 30 Minuten', '{\"max_minuten\": 30}', 'Zeit', 0, 1, 16.0, NULL)"),
    ("INSERT INTO filter VALUES (2, '🕰 Lange nicht', NULL, 'lange', '', 1, 0, 16.5, NULL)"),
    ("INSERT INTO rezept_tags VALUES (1, 1, 1, 'hand', 17.0)"),
    ("INSERT INTO produkte VALUES ('4001', 'H-Milch 3,5 %', 'Weihenstephan', 'milch', 1000, 'ml', 90, 20.0)"),
    ("INSERT INTO bestand VALUES (1, 'milch', '4001', 'H-Milch 3,5 %', 1000, 'ml', '2026-12-24', 21.0, 'Anna')"),
    ("INSERT INTO mindest VALUES ('milch', 1000, 'ml')"),
    ("INSERT INTO gekocht VALUES ('2026-11-03', 1, 22.0)"),
    ("INSERT INTO importe VALUES (1, NULL, 'Anna', 'fertig', 1, NULL, 18.0, 0, '@@DATEIEN@@[\"/data/uploads/1/00.jpg\"]')"),
    ("INSERT INTO importe VALUES (2, 'https://example.org/x', 'Anna', 'fehler', NULL, 'kaputt', 19.0, 1, NULL)"),
]

OLD_SETTINGS = {
    "waehler": ["Anna", "Ben"], "nur_lesen": ["Oma"], "admins": ["Anna"], "tage": 5, "veggie_tag": "Mi",
    "werktags_aufwand": "einfach", "werktags_kosten": "egal", "entscheidung": "mehrheit", "kein_einkauf_tage": ["So", "Sa"],
    "einkaufsliste": "todo.einkauf", "heimnetz_schreiben": "nur_mit_schluessel", "nas_modus": "wenn_voll",
    "sprachassistent": "an", "ki_bilder": "eigener", "bild_server_art": "fooocus", "language": "de",
    "ki_anbieter": [{"id": "a1", "art": "kompatibel", "url": "http://llm.local/v1", "modell": "qwen", "schluessel": "geheim"}],
}


def _put(path, data):
    with open(path, "wb") as f:
        f.write(data)


def _get(path):
    with open(path, "rb") as f:
        return f.read()


class Migration(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.old_path = db.PATH
        self.addCleanup(db.reconnect, ":memory:")

    def _old_database(self, path):
        c = sqlite3.connect(path)
        c.executescript(OLD_SCHEMA)
        for sql in OLD_ROWS:
            c.execute(sql)
        c.commit()
        counts = {t: c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0] for t in migrate.TABLES}
        c.close()
        return counts

    def test_database_without_loss(self):
        path = os.path.join(self.dir, "fooodie.db")
        counts = self._old_database(path)
        db.reconnect(path)
        db.con()
        self.assertTrue(os.path.exists(path + migrate.BACKUP_SUFFIX))       # copy of the old database
        for old, (new, _c) in migrate.TABLES.items():                       # every row is still there
            with self.subTest(new):
                own = new == "remembered"         # one row more there: the last course id (db._upgrade)
                self.assertEqual(db.one('SELECT COUNT(*) n FROM "%s"' % new)["n"], counts[old] + own, new)
        self.assertEqual(db.one("SELECT value FROM remembered WHERE name='course_last_id'")["value"], "1")
        r = db.recipe(1)
        # imported from photos (import 1): origin “pasted” since the scan of 2026-12-19 (F23)
        self.assertEqual((r["title"], r["source"], r["image"], r["servings"], r["minutes"], r["status"], r["origin"], r["hint"]),
                         ("Spinatlasagne", "https://example.org/lasagne", 2, 4, 50, "preview", "pasted", "Bitte prüfen"))
        self.assertEqual(r["ingredients"], ["500 g Spinat", "## Für die Soße", "200 g Sahne"])
        self.assertEqual(r["steps"], ["Spinat waschen.", "Schichten."])
        self.assertEqual((r["kind"], r["effort"], r["cost"], r["classification"], r["groups_checked"]),
                         ("main", "medium", "cheap", "ai", 1))
        self.assertEqual(db.one("SELECT picture_order o, picture_removed p FROM recipes WHERE id=1"), {"o": None, "p": None})
        self.assertEqual(db.recipe(2)["status"], "activity")
        self.assertEqual(db.one("SELECT * FROM suggestions"),
                         {"id": 1, "date": "2026-11-03", "recipe_id": 1, "author": "AI", "ts": 10.0, "source": "ai", "plan_id": 1,
                          "note": "Notiz", "fixed": "Anna"})
        self.assertEqual(sorted((v["who"], v["value"]) for v in db.rows("SELECT * FROM votes")), [("Anna", "must"), ("Ben", "no")])
        self.assertEqual(db.one("SELECT * FROM polls")["only"], "Ben")
        self.assertEqual(db.one("SELECT end_date FROM plans")["end_date"], "2026-11-09")
        self.assertEqual(db.one("SELECT * FROM pantry"), {"name": "milch", "staple": 1, "used_up": 1})
        self.assertEqual(db.one("SELECT kind, value FROM preferences"), {"kind": "dislike", "value": "gAAAAverschluesselt"})
        self.assertEqual(db.one("SELECT kind FROM courses")["kind"], "dessert")
        self.assertEqual(db.one("SELECT kind FROM reminded")["kind"], "thaw")
        self.assertEqual(db.one("SELECT weekdays FROM activities")["weekdays"], "Mon,Tue,Fri")
        self.assertEqual(db.one("SELECT value FROM remembered WHERE name='view'")["value"], '"week"')
        self.assertTrue(db.one("SELECT 1 FROM remembered WHERE who='_system' AND name='setup'"))
        self.assertEqual(db.one("SELECT permission, last_used FROM api_keys"), {"permission": "full", "last_used": 7.0})
        self.assertEqual(db.one("SELECT kind, reason FROM learn_log"), {"kind": "rejected_manual", "reason": "zu teuer"})
        self.assertEqual(db.one("SELECT description, rule, group_name, position, preselected FROM filter"),
                         {"description": "unter 30 Minuten", "rule": '{"max_minuten": 30}', "group_name": "Zeit", "position": 0,
                          "preselected": 1})
        self.assertEqual(db.one("SELECT rule FROM filter WHERE id=2")["rule"], "long")
        self.assertEqual(db.one("SELECT fits, source FROM recipe_tags"), {"fits": 1, "source": "manual"})
        self.assertEqual(db.one("SELECT section FROM section_memory")["section"], "Kühlregal")
        self.assertEqual(db.one("SELECT ingredient, amount, unit, expiry, who FROM stock"),
                         {"ingredient": "milch", "amount": 1000, "unit": "ml", "expiry": "2026-12-24", "who": "Anna"})
        self.assertEqual(db.one("SELECT brand, shelf_life_days FROM products"), {"brand": "Weihenstephan", "shelf_life_days": 90})
        self.assertEqual(db.one("SELECT ingredient, amount FROM min_stock"), {"ingredient": "milch", "amount": 1000})
        self.assertEqual(db.one("SELECT date, recipe_id FROM cooked"), {"date": "2026-11-03", "recipe_id": 1})
        import pantry
        pantry.setup()
        self.assertEqual(pantry.sums()["milch"]["amount"], 1000)     # the pantry works on the migrated tables
        pantry.overview()
        imports = db.rows("SELECT status, text, error FROM imports ORDER BY id")
        self.assertEqual(imports[0], {"status": "done", "text": '@@FILES@@["/data/uploads/1/00.jpg"]', "error": None})
        self.assertEqual(imports[1]["status"], "error")
        # the app keeps working on the migrated database
        self.assertEqual([x["name"] for x in db.rows("SELECT name FROM sqlite_master WHERE type='table' AND name='rezepte'")], [])

    def test_database_only_once(self):
        path = os.path.join(self.dir, "fooodie.db")
        self._old_database(path)
        db.reconnect(path)
        db.con()
        db.run("UPDATE recipes SET title='Geändert' WHERE id=1")
        self.assertFalse(migrate.database(db.con(), path))                 # nothing left to do
        self.assertEqual(db.recipe(1)["title"], "Geändert")
        c = sqlite3.connect(path + migrate.BACKUP_SUFFIX)                   # the copy still has the old state
        self.assertEqual(c.execute("SELECT titel FROM rezepte WHERE id=1").fetchone()[0], "Spinatlasagne")
        c.close()

    def test_settings(self):
        new = migrate.settings_dict(OLD_SETTINGS)
        self.assertEqual(new["voters"], ["Anna", "Ben"])
        self.assertEqual(new["read_only"], ["Oma"])
        self.assertEqual((new["days"], new["veggie_day"], new["weekday_effort"], new["weekday_cost"], new["decision"]),
                         (5, "Wed", "simple", "any", "majority"))
        self.assertEqual(new["no_shopping_days"], ["Sun", "Sat"])
        self.assertEqual((new["shopping_list"], new["home_network_write"], new["nas_mode"], new["voice_assistant"]),
                         ("todo.einkauf", "only_with_key", "if_full", "on"))
        self.assertEqual((new["ai_images"], new["image_server_kind"], new["language"]), ("custom", "fooocus", "de"))
        self.assertEqual(new["ai_providers"], [{"id": "a1", "kind": "compatible", "url": "http://llm.local/v1", "model": "qwen",
                                                "key": "geheim"}])
        self.assertEqual(len(new), len(OLD_SETTINGS))
        self.assertEqual(migrate.settings_dict(new), new)                   # current names stay as they are

    def test_settings_from_old_options_file(self):
        """First start without a settings file of our own: options.json of HA (old names) is taken over."""
        old = os.path.join(self.dir, "options.json")
        _put(old, json.dumps({"waehler": ["Anna"], "entscheidung": "alle"}).encode())
        path, options.PATH = options.PATH, os.path.join(self.dir, "settings.json")
        try:
            self.assertEqual(options.read(old), {"voters": ["Anna"], "decision": "all"})
        finally:
            options.PATH = path

    def test_files(self):
        data = os.path.join(self.dir, "data")
        os.makedirs(os.path.join(data, "bilder"))
        os.makedirs(os.path.join(data, "sprachen"))
        _put(os.path.join(data, "essen.db"), b"db")
        _put(os.path.join(data, "essen.db-wal"), b"wal")
        _put(os.path.join(data, "einstellungen.json"), json.dumps(OLD_SETTINGS).encode())
        _put(os.path.join(data, "vorlieben.key"), b"key")
        _put(os.path.join(data, "bilder", "1.jpg"), b"big")
        _put(os.path.join(data, "bilder", "1_klein.jpg"), b"small")
        _put(os.path.join(data, "bilder", "1_s0.jpg"), b"step")
        _put(os.path.join(data, "sprachen", "fr.json"), json.dumps({"Settings": "Réglages"}).encode())
        _put(os.path.join(data, "sprachen", "fr.begriffe.json"), json.dumps({"tomato": "tomate"}).encode())
        _put(os.path.join(data, "sprachen", "fr_assist.json"), json.dumps(
            {"saetze": {"essen": ["qu'est-ce qu'on mange {tag}"], "dafuer": ["je vote pour {gericht}"]},
             "tage": ["aujourd'hui", "demain", "après-demain", "hier", "prochain", ["lundi"]], "zeit": 1.0}).encode())
        for _ in range(2):                                                  # the second run changes nothing
            migrate.files(data)
        def j(*p):
            return os.path.join(data, *p)

        self.assertEqual(_get(j("fooodie.db")), b"db")
        self.assertEqual(_get(j("fooodie.db-wal")), b"wal")
        self.assertEqual(json.loads(_get(j("settings.json"))), migrate.settings_dict(OLD_SETTINGS))
        self.assertTrue(os.path.exists(j("einstellungen.json")))           # kept, nothing is deleted
        self.assertEqual(_get(j("preferences.key")), b"key")
        self.assertEqual(sorted(os.listdir(j("images"))), ["1.jpg", "1_s0.jpg", "1_small.jpg"])
        self.assertEqual(sorted(os.listdir(j("languages"))), ["fr.glossary.json", "fr.json", "fr_assist.json"])
        a = json.loads(_get(j("languages", "fr_assist.json")))
        self.assertEqual(a["sentences"], {"meal": ["qu'est-ce qu'on mange {day}"], "vote_for": ["je vote pour {dish}"]})
        self.assertEqual(a["days"][0], "aujourd'hui")

    def test_nas(self):
        nas = os.path.join(self.dir, "nas")
        os.makedirs(os.path.join(nas, "bilder"))
        os.makedirs(os.path.join(nas, "sicherung"))
        _put(os.path.join(nas, "bilder", "3_klein.jpg"), b"x")
        _put(os.path.join(nas, "sicherung", "essen-2026-11-30.db"), b"x")
        migrate.nas(nas)
        self.assertEqual(os.listdir(os.path.join(nas, "images")), ["3_small.jpg"])
        self.assertEqual(os.listdir(os.path.join(nas, "backup")), ["fooodie-2026-11-30.db"])

    def test_new_installation_untouched(self):
        path = os.path.join(self.dir, "fooodie.db")
        db.reconnect(path)
        db.con()
        self.assertFalse(os.path.exists(path + migrate.BACKUP_SUFFIX))
        migrate.files(os.path.join(self.dir, "missing"))                    # no /data: nothing happens


class LegacyRequests(unittest.TestCase):
    """Scripts and automations written for 0.7.0 keep working."""

    def test_paths(self):
        self.assertEqual(migrate.legacy_path("/api/einkauf/barcode"), "/api/shopping/barcode")
        self.assertEqual(migrate.legacy_path("/einkauf/fuellen"), "/shopping/fill")
        self.assertEqual(migrate.legacy_path("/api/import/sammel/"), "/api/import/batch")
        self.assertEqual(migrate.legacy_path("/api/bild64/140"), "/api/image64/140")       # pictures on old dashboards
        self.assertEqual(migrate.legacy_path("/bild64/140_s2"), "/image64/140_s2")
        self.assertEqual(migrate.legacy_path("/api/ballot"), "/api/vote")                   # votes of an old dashboard card
        self.assertEqual(migrate.legacy_path("/api/plan"), "/api/plan")

    def test_fields(self):
        self.assertEqual(migrate.legacy_fields({"code": "4001", "quelle": "Kiosk", "wer": "Anna"}),
                         {"code": "4001", "source": "Kiosk", "who": "Anna"})
        self.assertEqual(migrate.legacy_fields({"wer": "Old", "who": "New"}), {"wer": "Old", "who": "New"})

    def test_voice_automation_sends_old_and_new_names(self):
        import assist
        a = assist.automation(["en"])["actions"][0]["data"]
        self.assertEqual((a["path"], a["pfad"]), ("assist", "assist"))
        self.assertIs(a["data"], a["daten"])
        self.assertEqual(a["data"]["dish"], "{{ trigger.slots.dish | default('') }}")


if __name__ == "__main__":
    unittest.main()
