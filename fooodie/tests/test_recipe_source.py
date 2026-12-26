# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where a recipe comes from. One rule: a clean web address (http/https) becomes a link, everything else is kept and shown
as plain text. Typing, editing and accepting refuse nothing and delete nothing; an import keeps only a web address."""
import json
import time
import unittest
from unittest import mock

from i18n import _

import api
import db
import mealie
import plan
import preferences
import recipe_import
import recipe_print
from tests.test_card_startup import NODE, run

P = plan.voters()[0]
RECIPE = {"title": "Dal", "ingredients": ["200 g Linsen", "1 Zwiebel", "2 Tomaten"], "steps": ["Kochen."]}
# none of these is a clean web address: each is kept as text and never becomes a link (dangerous-looking ones included)
NOT_WEB = ("javascript:alert(1)", "JaVaScRiPt:alert(1)", " javascript:alert(1)", "\t\n javascript:alert(1)", "java\nscript:alert(1)",
           "\u200bjavascript:alert(1)", "\ufeffjavascript:alert(1)", "javascript://example.org/%0aalert(1)", "vbscript:x",
           "data:text/html,<script>", "DATA:text/html;base64,eA==", "intent://scan/#Intent;end", "homeassistant://navigate/x",
           "blob:https://x/1", "view-source:https://x", "file:///etc/passwd", "ftp://nas/x", "feed:javascript:alert(1)",
           "tel:+49 123", "mailto:a@b.de", "market://details?id=x", "whatsapp://send?text=x", "chrome://settings",
           "ms-settings:home", "geo:52.5,13.4", "httpſ://x.de",
           "Omas Kochbuch", "Grandma's cookbook", "Kochbuch: Seite 3", "C:/Rezepte/lasagne.pdf", "C://nas/rezepte",
           "\\\\nas\\rezepte", "WhatsApp: Oma Erna", "Tel: 030 1234", "Data: my notes", "Chefkoch https://example.org/a",
           # http/https but no real host, malformed, or with whitespace: a link is made from none of these
           "http://?x", "http://#", "http://:80/", "http://[bad", "https://a b.de/x", "https://a.de/x y", "https://a.de\ntext")
WEB = ("https://example.org/r?a=1", "http://example.org", "HTTPS://Example.org/A")


class Source(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.me = api.Caller(sidebar_who=P, sidebar_id="a", admin=True)

    def test_the_one_rule(self):
        for s in NOT_WEB:
            self.assertIsNone(db.source_web(s), s)
        for s in WEB:
            self.assertEqual(db.source_web(s), s)
        for s in ("http://exa\x00mple.de", "https://a.de/\x01x", "http://a.de/\x7fx", "https://a\x1fb.de"):
            self.assertIsNone(db.source_web(s), repr(s))        # an embedded control char is never part of a web address

    def test_what_is_stored_and_handed_out(self):
        for s in NOT_WEB:
            with self.subTest(s):
                rid = db.save_recipe(dict(RECIPE, source=s))
                self.assertEqual(db.one("SELECT source FROM recipes WHERE id=?", rid)["source"], db.source_stored(s))  # kept, nothing dropped
                r = db.recipe(rid)
                self.assertIsNone(r["source"])                                 # never handed out as a link
                self.assertEqual(r["source_text"], db.source_stored(s))        # the card shows the raw text
                short = api.recipe_short(dict(r))
                self.assertEqual((short["source"], short["source_text"]), (None, db.source_stored(s)))
                listed = [x for x in api.recipes(status="ok") if x["id"] == rid][0]
                self.assertEqual((listed["source"], listed["source_text"]), (None, db.source_stored(s)))
        for s in WEB:
            r = db.recipe(db.save_recipe(dict(RECIPE, source=s)))
            self.assertEqual((r["source"], r["source_text"]), (s, s))
            self.assertEqual(api.recipe_short(dict(r))["source_text"], s)       # a web source carries the text too
        self.assertEqual(api.recipe_short({"id": 1}), {"id": 1})                # nothing to add without a source

    def pasted(self, url, given=None):
        data = {"@type": "Recipe", "name": "Dal", "recipeIngredient": RECIPE["ingredients"], "recipeInstructions": ["Kochen.", "Essen."], "url": url}
        return recipe_import.off_pasted(json.dumps(data), given)["source"]

    def test_an_import_keeps_only_a_web_address(self):
        """Page data are anybody's: only a web address is taken over, everything else stays empty."""
        for s in NOT_WEB + ("//example.org", "https:", "https://", ["https://example.org"]):
            with self.subTest(s):
                self.assertIsNone(self.pasted(s))
        for s in WEB:
            self.assertEqual(self.pasted(s), s)
        self.assertEqual(self.pasted("javascript:alert(1)", "https://example.org/given"), "https://example.org/given")

    def test_typed_in_by_hand_is_kept_as_text(self):
        """Nothing a person types is refused or deleted – it is just never a link unless it is a web address."""
        rid = db.save_recipe(dict(RECIPE, source="https://example.org/"))
        for s in NOT_WEB:
            with self.subTest(s):
                self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"source": s})[0], 200)
                self.assertEqual(db.one("SELECT source FROM recipes WHERE id=?", rid)["source"], db.source_stored(s))
                self.assertIsNone(db.recipe(rid)["source"])                    # shown as text, not a link
        self.assertEqual(api.recipe_new(dict(RECIPE, source="WhatsApp: Oma"))["source"], None)   # kept but not a link
        self.assertEqual(db.rows("SELECT source FROM recipes ORDER BY id DESC LIMIT 1")[0]["source"], "WhatsApp: Oma")

    def test_from_mealie(self):
        """An import keeps the source as given – a web address becomes a link, any other text (per the 0.9.3.7
        changelog) is kept and shown as text, not dropped to “no source”."""
        for s in NOT_WEB + WEB:
            with self.subTest(s):
                db.reconnect(":memory:")
                z = mock.Mock()
                z.items.return_value = ["dal"]
                z.recipe.return_value = {"name": "Dal", "id": None, "source": s, "ingredients": RECIPE["ingredients"], "steps": ["Kochen."]}
                mealie._expiry(z, P)
                rows = db.rows("SELECT id, source FROM recipes")
                self.assertEqual([x["source"] for x in rows], [db.source_stored(s)])        # kept as given
                self.assertEqual(db.recipe(rows[0]["id"])["source"], db.source_web(s))      # a link only for a real web address

    def test_editing_and_accepting_never_lose_a_source(self):
        """An old source of any kind stays through an edit or an accept, with or without the field; the card shows it as text."""
        def stored(rid):
            return db.one("SELECT source FROM recipes WHERE id=?", rid)["source"]

        rid = db.save_recipe(dict(RECIPE, source="https://example.org/"))
        db.run("UPDATE recipes SET source=? WHERE id=?", "file://nas/rezepte/dal.pdf", rid)       # stored by an older version
        self.assertIsNone(db.recipe(rid)["source"])                                               # safe value for every client
        self.assertEqual(db.recipe(rid)["source_text"], "file://nas/rezepte/dal.pdf")             # the card shows it as text
        self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"servings": 2})[0], 200)
        self.assertEqual(stored(rid), "file://nas/rezepte/dal.pdf")                               # edited WITHOUT the field: kept
        self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"title": "Neu", "source": "file://nas/rezepte/dal.pdf"})[0], 200)
        self.assertEqual(stored(rid), "file://nas/rezepte/dal.pdf")                               # edited WITH the field: kept
        self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"source": "WhatsApp: Oma"})[0], 200)
        self.assertEqual(stored(rid), "WhatsApp: Oma")                                            # a new non-web source is kept, not refused
        self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"source": ""})[0], 200)
        self.assertIsNone(stored(rid))                                                            # cleared on purpose: gone

        pid = db.save_recipe(dict(RECIPE, status="preview"))
        db.run("UPDATE recipes SET source=? WHERE id=?", "javascript:alert(1)", pid)             # a bad source stored earlier, in preview
        self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/accept" % pid, {}, {"title": "Dal"})[0], 200)
        self.assertEqual(stored(pid), "javascript:alert(1)")                                      # accept keeps it (not deleted)
        self.assertIsNone(db.recipe(pid)["source"])                                               # but it is never a link

    def test_the_printed_sheet_shows_the_source_as_text(self):
        """Druck and PDF are a display surface: the source is printed as typed (a web address or plain words), never lost."""
        for s in NOT_WEB + WEB:                                        # the footer is escaped text, never a link
            with self.subTest(s):
                rid = db.save_recipe(dict(RECIPE, source=s))
                self.assertEqual(recipe_print.sheet(db.recipe(rid))["source"], db.source_stored(s))

    def test_a_text_source_shows_in_every_view(self):
        """“Omas Kochbuch” is kept and shown as text in the recipe, the short form, the recipes list, the duplicates
        view and in print – never as a link and never as “no source”."""
        text = "Omas Kochbuch"
        rid = db.save_recipe(dict(RECIPE, source=text))
        db.save_recipe(dict(RECIPE, title="Dal 2", source=text))
        r = db.recipe(rid)
        self.assertEqual((r["source"], r["source_text"]), (None, text))                       # recipe detail
        short = api.recipe_short(dict(r))
        self.assertEqual((short["source"], short["source_text"]), (None, text))               # short form
        listed = [x for x in api.recipes(status="ok") if x["id"] == rid][0]
        self.assertEqual((listed["source"], listed["source_text"]), (None, text))             # recipes list
        dupe = preferences.duplicates()[0]
        self.assertEqual(dupe["reason"], _("same source"))                                    # paired on the raw source
        for side in ("a", "b"):
            self.assertEqual((dupe[side]["source"], dupe[side]["source_text"]), (None, text))  # duplicates view
        self.assertEqual(recipe_print.sheet(r)["source"], text)                               # print footer

    def test_new_import_needs_a_web_address(self):
        """Re-import works from a web address; a text source gives a clear message (400), not “does not exist” (404)."""
        web = db.save_recipe(dict(RECIPE, source="https://example.org/dal"))
        with mock.patch.object(api, "import_trigger", return_value="job1") as trig:
            self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/new_import" % web, {}, {}), (200, {"job": "job1"}))
        trig.assert_called_once_with("https://example.org/dal", mock.ANY)
        txt = db.save_recipe(dict(RECIPE, source="Omas Kochbuch"))
        status, body = api.handle(self.me, "POST", "/recipe/%d/new_import" % txt, {}, {})
        self.assertEqual(status, 400)                                                   # a clean message, not 404 “does not exist”
        self.assertEqual(body["error"], _('This recipe has no web address to import from again.'))

    def test_a_very_long_source_is_read_at_once(self):
        start = time.thread_time()
        for s in ("a" * 50000, " " * 50000 + "javascript:", "a+" * 25000):
            db.source_stored(s)
            db.source_web(s)
        self.assertLess(time.thread_time() - start, 1)

    @unittest.skipUnless(NODE, "node not installed")
    def test_the_card_links_only_the_server_s_web_address(self):
        """The card gets (source, source_text) from the server. It makes a link ONLY from source (the value the server
        already validated); it never turns source_text into a link on its own, so values new URL() would “repair”
        (https:/a.de, http:foo.de, https:///x) stay plain text."""
        cases = [[db.source_web(s), db.source_stored(s)] for s in NOT_WEB + WEB]
        cases += [[None, "https:/a.de"], [None, "http:foo.de"], [None, "https:///x"]]   # server said: not a web address
        shown = run(r"""
const c = card({ _el: (tag, cls, text) => ({ tag, text, href: "" }) });
const show = ([source, text]) => { const e = c._sourceShown(source, text); return [e.tag, e.href, e.tag === "a" ? "" : e.text]; };
console.log(JSON.stringify(%s.map(show)));
""" % json.dumps(cases))
        for (source, text), (tag, href, shown_text) in zip(cases, shown, strict=True):
            with self.subTest((source, text)):
                if source:
                    self.assertEqual(tag, "a")
                    self.assertTrue(href.lower().startswith("http"))
                else:
                    self.assertEqual(tag, "div")
                    self.assertTrue(shown_text.endswith(text))


if __name__ == "__main__":
    unittest.main()
