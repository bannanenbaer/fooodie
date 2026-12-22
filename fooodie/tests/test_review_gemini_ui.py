# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026, UI findings 1.1, 1.2, 1.5, 4.1–4.4) on the card, run in node with stand-ins."""
import os
import unittest

from tests import test_card_startup as card_test

CARD = card_test.CARD

UI = r"""
const el = (tag, cls, text) => ({ tag, cls, text, kids: [], append(...x) { this.kids.push(...x); } });
const out = {};
// 1.5: the sidebar address – integration, the app (new and old panel kinds), none
out.panel = [fooodiePanelPath({ fooodie: {} }),
             fooodiePanelPath({ "6f55c9f0_fooodie": { component_name: "app", config: { addon: "6f55c9f0_fooodie" } } }),
             fooodiePanelPath({ local_fooodie: { component_name: "custom", config: { ingress: "local_fooodie" } } }),
             fooodiePanelPath({ energy: { component_name: "energy" } })];
// both installed (moving over): each card to its own, else the other; the app's own address may differ from its key
const both = { fooodie: {}, x: { component_name: "app", url_path: "6f55c9f0_fooodie", config: { addon: "6f55c9f0_fooodie" } } };
out.mode = [fooodiePanelPath(both, true), fooodiePanelPath(both, false), fooodiePanelPath({ fooodie: {} }, false),
            fooodiePanelPath({ x: both.x }, true)];
const said = [];
const c = card({ _h: { panels: {} }, _message: (t, bad) => said.push([t, bad]) });
c._sidebar();
out.noPanel = said;
// 4.2: the status chip has the class the styles know
const chip = card({ _el: el })._statusChip({ status: "fixed" }, {});
out.chip = chip.cls;
// 4.4: English and German search words
const s = card({});
out.search = [s._searchUnderstand("vegetarian without mushrooms"), s._searchUnderstand("kein Fisch ohne Pilze no fish"),
              s._searchUnderstand("no chicken without tomatoes no cherries ohne Gries")]
  .map((r) => ({ veggie: r.veggie, fish: r.withoutFish, without: r.without }));
// 4.1: a 403 in any language shows “no access”
const k = { kids: [], style: {}, offsetHeight: 0, append(...x) { this.kids.push(...x); }, replaceChildren() { this.kids = []; },
  querySelector() { return null; } };
const r = card({ _c: { size: "large" }, _view: "week", _error: "Accès refusé", _refused: true, _plan: null, _el: el,
  shadowRoot: { querySelector: () => k }, _pantryOn: () => false });
r._render();
out.refused = k.kids.length === 1 && k.kids[0].cls === "empty closed" && k.kids[0].kids.some((x) => x.text === "Accès refusé");
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class GeminiUi(unittest.TestCase):
    def test_behaviour(self):
        r = card_test.run(UI)
        self.assertEqual(r["panel"], ["/fooodie", "/6f55c9f0_fooodie", "/local_fooodie", None])
        self.assertEqual([x[1] for x in r["noPanel"]], [True])                 # said instead of a dead address
        self.assertEqual(r["chip"], "status-chip blue")
        self.assertEqual(r["mode"], ["/fooodie", "/6f55c9f0_fooodie", "/fooodie", "/6f55c9f0_fooodie"])
        self.assertEqual(r["search"], [{"veggie": True, "fish": True, "without": ["mushroom"]},
                                       {"veggie": False, "fish": True, "without": ["pilz"]},
                                       # chickpeas are not hidden by “no chicken”; “Gries” is no “gri” (Grill)
                                       {"veggie": False, "fish": False, "without": ["chicken", "tomato", "cherry", "gries"]}])
        self.assertTrue(r["refused"])

    def test_wiring(self):
        """1.1, 1.2, 4.3 live inside dialogs that need a whole Home Assistant around them: their wiring is checked."""
        with open(CARD, encoding="utf-8") as f:
            src = f.read()
        self.assertIn('s2.addEventListener("change", () => { a.key = s2.value.trim(); if (a.key) a.is_set = true; send(); });', src)
        self.assertNotIn("send(); a.key = \"\";", src)                                         # not cleared after a send
        self.assertIn("{ texts: Object.keys(FOOODIE_DE), new: fresh }", src)                            # the server's name
        self.assertNotIn("const FOOODIE_BOOKMARK = T(", src)                                           # not at load time
        self.assertIn("const bookmark = fooodieBookmark();", src)
        self.assertTrue(os.path.exists(CARD))


COOK = r"""
let answer;
const level = { children: [] };
const c = card({ shadowRoot: { activeElement: null, querySelector: () => level }, _to: () => {}, _rcache: {},
  _api: () => new Promise((ok) => { answer = ok; }), _el: () => { throw new Error("opened"); } });
const started = c._cooking_mode({ id: 1, title: "Curry" }, "2026-12-22");
// the card taken out for good while the recipe still loads: its own disconnect, the 3 s timer run at once
const later = globalThis.setTimeout;
globalThis.setTimeout = (fn) => { fn(); return 0; };
window.removeEventListener = () => {};
Object.assign(c, { _fitLater: () => () => {}, _timersUnwatch: () => {}, _timerPage: () => ({ cards: new Set() }), _awakeOff: () => {} });
c.disconnectedCallback();
globalThis.setTimeout = later;
answer({ id: 1, title: "Curry" });
let opened = false;
try { await started; } catch (e) { opened = e.message === "opened"; }
console.log(JSON.stringify({ opened }));
"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class CookingModeAfterTheCardIsGone(unittest.TestCase):
    def test_a_late_answer_opens_nothing(self):
        r = card_test.run("globalThis.document = { documentElement: { style: {} }, body: { style: {} } };\n" + COOK)
        self.assertEqual(r, {"opened": False})
