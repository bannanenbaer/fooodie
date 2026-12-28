# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""tools/allergens_check.py: reading the official allergen lists and comparing them with the snapshot – offline,
with small excerpts of the real pages (EUR-Lex consolidated text, FDA, Health Canada)."""
import importlib.util
import io
import http.client
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
spec = importlib.util.spec_from_file_location("allergens_check", os.path.join(ROOT, "tools", "allergens_check.py"))
ac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac)

ENTRIES = ["Cereals containing gluten, namely: wheat (such as spelt and khorasan wheat), rye, barley, oats or their "
           "hybridised strains, and products thereof, except: (a) wheat based glucose syrups including dextrose ;",
           "Crustaceans and products thereof;", "Eggs and products thereof;", "Fish and products thereof;",
           "Peanuts and products thereof;", "Soybeans and products thereof;",
           "Milk and products thereof (including lactose);", "Nuts, namely: almonds, hazelnuts;",
           "Celery and products thereof;", "Mustard and products thereof;", "Sesame seeds and products thereof;",
           "Sulphur dioxide and sulphites at concentrations of more than 10 mg/kg or 10 mg/litre;",
           "Lupin and products thereof;", "Molluscs and products thereof."]


def eu_page(entries=ENTRIES, extra=""):
    """Like the EUR-Lex HTML: annex divs, change markers (▼M2, ►C3 … ◄) and footnote links."""
    body = []
    for n, e in enumerate(entries, 1):
        e = e.replace("dextrose ;", 'dextrose (<a href="#E0017"><span class="superscript">15</span></a>);')
        body.append('<p class="modref"><a title="32014R0078">▼M2</a></p>\n<div style="margin-left: 30pt">'
                    '<p class="norm">%d.<span style="word-spacing: 21pt"> </span>%s</p></div>' % (n, e))
    return ('<html><title>Regulation (EU) No 1169/2011</title><script>var x = "1. 2. 3.";</script>'
            '<div id="anx_I"><p>ANNEX I 1. nothing</p></div>\n'
            '<div id="anx_II"><p class="title-annex-1">ANNEX II</p><p class="title-gr-seq-level-1"><span>SUBSTANCES OR '
            'PRODUCTS CAUSING ALLERGIES OR INTOLERANCES</span></p>\n%s%s\n</div>\n'
            '<div id="anx_III"><p class="title-annex-1">ANNEX III</p><p>1. Foods packaged in certain gases</p></div>'
            '</html>' % ("\n".join(body), extra))


VERSIONS = ('<h1>Regulation (EU) No 1169/2011</h1><a href="./../../../../legal-content/EN/AUTO/?uri=CELEX:02011R1169-20180101">01/01/2018</a>'
            '<a href="./../../../../legal-content/EN/AUTO/?uri=CELEX:02011R1169-20250401">01/04/2025</a>'
            '<option value="02011R1169-20140219">19/02/2014</option>')
FDA_PAGE = ('<title>Food Allergies | FDA</title><div class="main"><h2>What\'s New</h2>'
            '<p>The major food allergens are milk, eggs, fish, Crustacean '
            'shellfish, tree nuts, peanuts, wheat, soybeans, and sesame. FDA guidance …</p></div>')
CANADA_PAGE = ('<title>Food allergies - Canada.ca</title>'
               '<p>Health Canada and CFIA have developed a series of pamphlets with information for consumers about '
               'each of the priority allergens:</p>\n<ul class="lst-spcd">\n<li><a href="eggs.html">Eggs</a></li>\n'
               '<li><a href="milk.html">Milk</a></li>\n<li><a href="mustard.html">Mustard</a></li>\n'
               '<li>Crustaceans and molluscs</li>\n<li>Wheat and triticale</li>\n</ul><ul><li>Other</li></ul>')
FDA_LIST = ["milk", "eggs", "fish", "crustacean shellfish", "tree nuts", "peanuts", "wheat", "soybeans", "sesame"]
CANADA_LIST = ["eggs", "milk", "mustard", "crustaceans and molluscs", "wheat and triticale"]


def pages(overrides=None):
    """A stand-in for fetch(): the pages above, `overrides` {url: text or exception}."""
    site = {ac.EU_VERSIONS: VERSIONS, ac.FDA: FDA_PAGE, ac.CANADA: CANADA_PAGE}
    for lang in ac.EU_LANGUAGES:
        site[ac.EU_TEXT % (lang.upper(), "02011R1169-20250401")] = eu_page()
    site.update(overrides or {})

    def get(url):
        page = site[url]
        if isinstance(page, Exception):
            raise page
        return page
    return get


def snapshot(**changes):
    snap = {"checked": "2026-12-10", "eu": {"version": "02011R1169-20250401",
                                            "annex_ii": {lang: list(ENTRIES) for lang in ac.EU_LANGUAGES}},
            "fda": list(FDA_LIST), "canada": list(CANADA_LIST)}
    snap.update(changes)
    return snap


class Parsing(unittest.TestCase):
    def test_eu_version_is_the_newest(self):
        self.assertEqual(ac.eu_version(VERSIONS), "02011R1169-20250401")
        with self.assertRaises(ac.Unreachable):       # not the regulation's page (robot check): NOT REACHABLE, exit 2
            ac.eu_version("<p>Please verify you are human</p>")
        with self.assertRaises(ac.Layout):            # the regulation's page without version links: CHANGED, exit 1
            ac.eu_version("<h1>Regulation (EU) No 1169/2011</h1><p>no versions</p>")

    def test_annex_ii_entries_without_markers_and_footnotes(self):
        self.assertEqual(ac.annex_ii(eu_page(), "en"), ENTRIES)

    def test_annex_ii_layout_changes_are_reported(self):
        with self.assertRaisesRegex(ac.Layout, "Annex II not found"):
            ac.annex_ii("<h1>1169/2011</h1><div id='x'>nothing</div>", "de")
        with self.assertRaisesRegex(ac.Layout, "entry 14 not found"):
            ac.annex_ii(eu_page(ENTRIES[:13]), "de")
        with self.assertRaisesRegex(ac.Layout, "more than 14"):
            ac.annex_ii(eu_page(extra='<p class="norm">15. Kiwi and products thereof.</p>'), "de")

    def test_text_drops_scripts_tags_markers_and_footnotes(self):
        self.assertEqual(ac.text("<script>x()</script><p>►C3 Pesce ◄ e ( 15 ) <b>vis</b> &amp; (3)</p>"),
                         "Pesce e vis &")

    def test_fda_and_canada_lists(self):
        self.assertEqual(ac.fda(FDA_PAGE), FDA_LIST)
        self.assertEqual(ac.canada(CANADA_PAGE), CANADA_LIST)
        with self.assertRaises(ac.Layout):
            ac.fda("<p>Food allergies</p>")
        with self.assertRaises(ac.Layout):
            ac.canada("<p>Food allergies – priority allergens</p>")

    def test_a_robot_page_is_not_reachable_never_a_change(self):
        """HTTP 200 with a robot check or error page instead of the source: exit 2, not a list change."""
        # the marker as shown, not as written
        ac.expect("<title>Food&nbsp;<b>Allergies</b></title>", "food allerg", "FDA")
        robot = "<p>Please verify you are human</p>"
        for read in (ac.eu_version, ac.fda, ac.canada, lambda p: ac.annex_ii(p, "de")):
            with self.assertRaises(ac.Unreachable):
                read(robot)


class Fetching(unittest.TestCase):
    def test_fetch_reads_the_page(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = "Früchte".encode()
        with mock.patch("urllib.request.urlopen", return_value=answer) as urlopen:
            self.assertEqual(ac.fetch(ac.FDA), "Früchte")
        self.assertIn("fooodie", urlopen.call_args[0][0].get_header("User-agent"))

    def test_network_errors_are_unreachable(self):
        for err in (urllib.error.URLError("refused"), TimeoutError("slow"),
                    urllib.error.HTTPError(ac.FDA, 403, "Forbidden", None, None), http.client.IncompleteRead(b"<p>")):
            with mock.patch("urllib.request.urlopen", side_effect=err), self.assertRaises(ac.Unreachable):
                ac.fetch(ac.FDA)


class Comparing(unittest.TestCase):
    def test_current_reads_every_source(self):
        state, problems = ac.current(pages())
        self.assertEqual(problems, [])
        self.assertEqual(state, {k: v for k, v in snapshot().items() if k != "checked"})

    def test_unchanged(self):
        self.assertEqual(ac.compare(snapshot(), ac.current(pages())[0]), [])

    def test_changes_are_named(self):
        old = snapshot(eu={"version": "02011R1169-20180101",
                           "annex_ii": {**{lang: list(ENTRIES) for lang in ac.EU_LANGUAGES},
                                        "de": ENTRIES[:2] + ["Eggs."] + ENTRIES[3:], "nl": ENTRIES[:13]}},
                       fda=FDA_LIST[:-1])
        del old["canada"]
        changes = "\n".join(ac.compare(old, ac.current(pages())[0]))
        self.assertIn("new consolidated version 02011R1169-20250401 (snapshot: 02011R1169-20180101)", changes)
        self.assertIn("de Annex II no. 3 changed:\n  was: Eggs.\n  now: Eggs and products thereof;", changes)
        self.assertIn("nl: Annex II has 14 entries (snapshot: 13)", changes)
        self.assertIn("fda list changed", changes)
        self.assertIn("canada: not in the snapshot yet", changes)


class Main(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.snap = os.path.join(self.dir, "allergens_sources.json")

    def run_main(self, snap, get, *argv):
        with open(self.snap, "w", encoding="utf-8") as f:
            json.dump(snap, f)
        out = io.StringIO()
        code = ac.main(list(argv), get=get, snapshot=self.snap, out=lambda s: print(s, file=out))
        return code, out.getvalue()

    def test_unchanged_is_0(self):
        code, out = self.run_main(snapshot(), pages())
        self.assertEqual(code, 0)
        self.assertIn("Unchanged: EU Annex II 02011R1169-20250401", out)

    def test_changed_is_1_and_says_what(self):
        code, out = self.run_main(snapshot(fda=["milk"]), pages())
        self.assertEqual(code, 1)
        self.assertIn("CHANGED: fda list changed", out)
        self.assertIn("--update", out)

    def test_a_new_layout_is_1(self):
        code, out = self.run_main(snapshot(), pages({ac.FDA: "<title>Food Allergies</title><p>moved</p>"}))
        self.assertEqual(code, 1)
        self.assertIn("CHANGED: FDA: the list of major food allergens was not found", out)

    def test_not_reachable_is_2_never_unchanged(self):
        code, out = self.run_main(snapshot(), pages({ac.CANADA: ac.Unreachable("canada.ca: timed out")}))
        self.assertEqual(code, 2)
        self.assertIn("NOT REACHABLE: canada.ca: timed out", out)
        self.assertNotIn("Unchanged", out)

    def test_a_change_wins_over_an_unreachable_page(self):
        code, out = self.run_main(snapshot(fda=["milk"]), pages({ac.CANADA: ac.Unreachable("down")}))
        self.assertEqual(code, 1)
        self.assertIn("NOT REACHABLE: down", out)

    def test_update_writes_the_snapshot(self):
        code, out = self.run_main({}, pages(), "--update")
        self.assertEqual(code, 0)
        with open(self.snap, encoding="utf-8") as f:
            snap = json.load(f)
        self.assertEqual(snap["eu"]["annex_ii"]["it"], ENTRIES)
        self.assertEqual(snap["fda"], FDA_LIST)
        self.assertIn("checked", snap)

    def test_update_needs_every_page(self):
        code, out = self.run_main({"keep": 1}, pages({ac.FDA: ac.Unreachable("fda down")}), "--update")
        self.assertEqual(code, 2)
        self.assertIn("Not updated – fda down", out)
        with open(self.snap, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"keep": 1})

    def test_the_stored_snapshot_is_complete(self):
        with open(ac.SNAPSHOT, encoding="utf-8") as f:
            snap = json.load(f)
        self.assertRegex(snap["eu"]["version"], r"^02011R1169-\d{8}$")      # any consolidated version (--update)
        self.assertEqual({len(v) for v in snap["eu"]["annex_ii"].values()}, {14})
        self.assertEqual(len(snap["fda"]), 9)
        self.assertEqual(len(snap["canada"]), 11)


if __name__ == "__main__":
    unittest.main()
