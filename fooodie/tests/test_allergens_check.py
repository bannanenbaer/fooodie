# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""tools/allergens_check.py: reading the official allergen lists and comparing them with the snapshot – offline,
with small excerpts of the real pages (EU consolidated text, FDA, Health Canada)."""
import importlib.util
import io
import http.client
import json
import os
import tempfile
import unittest
import urllib.error
import urllib.request
from email.message import Message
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
    """Like the EU's text of the law: annex divs, change markers (▼M2, ►C3 … ◄) and footnote links."""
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


VERSIONS = json.dumps({"head": {"vars": ["celex"]}, "results": {"bindings": [
    {"celex": {"type": "uri", "value": "http://publications.europa.eu/resource/celex/02011R1169-" + day}}
    for day in ("20180101", "20250401", "20140219")]}})
FDA_PAGE = ('<title>Food Allergies | FDA</title><div class="main"><h2>What\'s New</h2>'
            '<p>The major food allergens are milk, eggs, fish, Crustacean '
            'shellfish, tree nuts, peanuts, wheat, soybeans, and sesame. FDA guidance …</p></div>')
CANADA_PAGE = ('<title>Food allergies - Canada.ca</title>'
               '<p>Health Canada and CFIA have developed a series of pamphlets with information for consumers about '
               'each of the priority allergens:</p>\n<ul class="lst-spcd">\n<li><a href="eggs.html">Eggs</a></li>\n'
               '<li><a href="milk.html">Milk</a></li>\n<li><a href="mustard.html">Mustard</a></li>\n'
               '<li>Crustaceans and molluscs</li>\n<li>Wheat and triticale</li>\n</ul><p>Learn more:</p>'
               '<ul><li>Other</li></ul>')
# the page since December 2026: two spaces in the sentence, another order, “(list)” behind the tree nuts
CANADA_NEW = ('<title>Food allergies and intolerances - Canada.ca</title><p>Substances  most often '
              'associated with food allergies are  referred to as priority food allergens.</p>\r\n'
              '<p>Learn more about the priority  allergens:</p>\r\n<ul>\r\n<li>Milk</li><li>Eggs</li><li>Mustard</li>'
              '<li><a href="n.html">Tree nuts</a> (list)</li><li>Wheat and triticale</li>'
              '<li>Crustaceans and molluscs</li></ul><p>Learn more:</p><ul><li>Mustard allergy</li></ul>')
FDA_LIST = ["milk", "eggs", "fish", "crustacean shellfish", "tree nuts", "peanuts", "wheat", "soybeans", "sesame"]
CANADA_LIST = ["eggs", "milk", "mustard", "crustaceans and molluscs", "wheat and triticale"]


def pages(overrides=None):
    """A stand-in for fetch(): the pages above, `overrides` {url: text or exception}."""
    site = {ac.EU_VERSIONS: VERSIONS, ac.FDA: FDA_PAGE, ac.CANADA: CANADA_PAGE}
    for lang in ac.EU_LANGUAGES:
        site[ac.EU_TEXT % ("02011R1169-20250401", ac.EU_LANGUAGES[lang])] = eu_page()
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
        with self.assertRaises(ac.Layout):            # an answer without versions: PAGE LOOKS DIFFERENT, exit 1
            ac.eu_version('{"results": {"bindings": []}}')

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
        self.assertEqual(ac.canada(CANADA_NEW), ["milk", "eggs", "mustard", "tree nuts", "wheat and triticale",
                                                 "crustaceans and molluscs"])
        with self.assertRaises(ac.Layout):
            ac.fda("<p>Food allergies</p>")
        with self.assertRaises(ac.Layout):
            ac.canada("<p>Food allergies – priority allergens</p>")

    def test_canadas_list_in_another_form_is_a_new_layout_never_another_list(self):
        items = CANADA_NEW[CANADA_NEW.index("<ul>"):CANADA_NEW.index("</ul>") + 5]
        nested = items.replace("<li>Milk</li>", "<li>Milk<ul><li>Whey</li></ul></li>")
        for other in ("<p>Milk, eggs</p>", "<ul></ul>", nested, items + "<p>Learn more about new allergens:</p>",
                      items + "<p>Since 2027 also:</p><ul><li>Lupin</li></ul>"):
            with self.subTest(other), self.assertRaises(ac.Layout):
                ac.canada(CANADA_NEW.replace(items, other))
        for more in ("\n<ul><li>Lupin</li></ul>", "<!-- new --><ol><li>Lupin</li></ol>"):
            self.assertEqual(ac.canada(CANADA_NEW.replace(items, items + more)), [*ac.canada(CANADA_NEW), "lupin"])
        for more in ("<li>Lupin</ul>", "<p>Lupin</p></ul>", "Lupin</ul>"):         # not closed, outside an item
            self.assertEqual(ac.canada(CANADA_NEW.replace(items, items[:-5] + more)), [*ac.canada(CANADA_NEW), "lupin"])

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
        with mock.patch("urllib.request.OpenerDirector.open", autospec=True, return_value=answer) as opened:
            self.assertEqual(ac.fetch(ac.EU_VERSIONS), "Früchte")
            versions = opened.call_args[0][1]
            self.assertEqual(ac.fetch(ac.FDA), "Früchte")
        self.assertEqual(versions.get_header("Accept"), "application/sparql-results+json")
        opener, asked = opened.call_args[0]
        self.assertTrue(any(isinstance(handler, ac.OnlyHttps) for handler in opener.handlers))
        self.assertIn("fooodie", asked.get_header("User-agent"))
        self.assertEqual(asked.get_header("Accept"), "application/xhtml+xml, text/html;q=0.9")

    def test_sent_on_only_over_https(self):
        asked = urllib.request.Request("https://publications.europa.eu/resource/celex/x")
        for to in ("http://publications.europa.eu/y", "https://publications.europa.eu/y"):
            sent_on = ac.OnlyHttps().redirect_request(asked, io.BytesIO(), 303, "See Other", Message(), to)
            self.assertEqual(sent_on.full_url, "https://publications.europa.eu/y")
        elsewhere = "ftp://a.example"
        self.assertIsNone(ac.OnlyHttps().redirect_request(asked, io.BytesIO(), 303, "See Other", Message(), elsewhere))

    def test_network_errors_are_unreachable(self):
        for err in (urllib.error.URLError("refused"), TimeoutError("slow"),
                    urllib.error.HTTPError(ac.FDA, 403, "Forbidden", None, None), http.client.IncompleteRead(b"<p>")):
            with mock.patch("urllib.request.OpenerDirector.open", side_effect=err), self.assertRaises(ac.Unreachable):
                ac.fetch(ac.FDA)


class Comparing(unittest.TestCase):
    def test_current_reads_every_source(self):
        state, problems = ac.current(pages())
        self.assertEqual(problems, [])
        self.assertEqual(state, {k: v for k, v in snapshot().items() if k != "checked"})

    def test_unchanged(self):
        self.assertEqual(ac.compare(snapshot(), ac.current(pages())[0]), [])

    @staticmethod
    def answering(answers):
        site = pages()
        return lambda url: answers.pop(0) if url == ac.EU_VERSIONS else site(url)

    def test_a_server_that_knows_only_older_versions_does_not_count(self):
        old = VERSIONS.replace("20250401", "20110101")
        self.assertEqual(ac.eu_version(old), "02011R1169-20180101")
        self.assertGreaterEqual(ac.EU_ASKED, 10)
        # an answer that cannot be read is no alarm
        for others in (old, "robot check", '{"results": {"bindings": []}}'):
            answers = [others] * (ac.EU_ASKED - 1) + [VERSIONS]
            notes = []
            state, problems = ac.current(self.answering(answers), say=notes.append)
            self.assertEqual((state["eu"]["version"], problems), ("02011R1169-20250401", []))
            self.assertEqual([n[:16] for n in notes], [] if others == old else ["Note: 9 of 10 an"])
        state, problems = ac.current(pages({ac.EU_VERSIONS: old}), known="02011R1169-20250401")
        self.assertNotIn("eu", state)
        self.assertEqual([kind for kind, _msg in problems], [ac.Outdated])

    def test_no_answer_can_be_read(self):
        no_list, robot = '{"results": {"bindings": []}}', "robot check"
        for answers, kind in (([no_list] * 9 + [robot], ac.Layout), ([robot] * 9 + [no_list], ac.Layout),
                              ([robot] * 10, ac.Unreachable)):          # the order says nothing
            self.assertEqual([k for k, _msg in ac.current(self.answering(answers))[1]], [kind])

    def test_another_order_is_no_change_but_a_new_name_is(self):
        old = snapshot(canada=[*CANADA_LIST, "tree nuts"])
        self.assertEqual(ac.compare(old, ac.current(pages({ac.CANADA: CANADA_NEW}))[0]), [])
        more = CANADA_NEW.replace("<li>Milk</li>", "<li>Milk</li><li>Lupin</li>")
        self.assertRegex(ac.compare(old, ac.current(pages({ac.CANADA: more}))[0])[0], "canada list changed(?s:.*)lupin")
        self.assertTrue(ac.compare(snapshot(fda=[*FDA_LIST, "milk"]), {"fda": FDA_LIST}))    # one that was there twice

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

    def test_only_older_versions_is_2(self):
        code, out = self.run_main(snapshot(), pages({ac.EU_VERSIONS: VERSIONS.replace("20250401", "20110101")}))
        self.assertEqual(code, 2)
        self.assertIn("SERVICE GIVES AN OUTDATED STATE: EU Publications Office: up to 02011R1169-20180101", out)
        self.assertNotIn("CHANGED", out)

    def test_update_refuses_an_older_state(self):
        before = snapshot()
        code, out = self.run_main(before, pages({ac.EU_VERSIONS: VERSIONS.replace("20250401", "20110101")}), "--update")
        self.assertEqual(code, 2)
        self.assertIn("Not updated – EU Publications Office: up to 02011R1169-20180101", out)
        with open(self.snap, encoding="utf-8") as f:
            self.assertEqual(json.load(f), before)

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
        self.assertIn("PAGE LOOKS DIFFERENT: FDA: the list of major food allergens was not found", out)
        self.assertNotIn("CHANGED", out)
        self.assertNotIn("--update", out)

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
