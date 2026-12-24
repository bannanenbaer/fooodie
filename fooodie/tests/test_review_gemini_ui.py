# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026, UI findings 1.1, 1.2, 1.5, 4.1–4.4) on the card, run in node with stand-ins."""
import os
import time
import unittest

import learning
import providers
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
out.plural = s._searchUnderstand("no cookies no eggs without swiss no tea").without;
const whole = s._searchUnderstand("no eggs without mushrooms no c++ no pies").whole;
out.whole = [["1 egg", "egg"], ["2 eggs, milk", "egg"], ["1 eggplant", "egg"], ["2 big mushrooms", "mushroom"], ["c++", "c++"], ["2 pieces", "pie"]]
  .map(([text, w]) => s._has_without(text, w, whole));
// a comma right after the word; what the AI is told is what was typed, without the other search words
out.wish = ["kein Fleisch, schnell", "no meat, quick", "pasta without fish", "Vegetarisch", "Curry"].map((x) => s._searchUnderstand(x))
  .map((r) => [r.veggie, r.wish.join(", ")]);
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
                                       {"veggie": False, "fish": False, "without": ["chicken", "tomato", "cherry", "cherrie", "gries"]}])
        self.assertEqual(r["plural"], ["cooky", "cookie", "egg", "swiss", "tea"])
        self.assertEqual(r["whole"], [True, True, False, True, True, False])
        self.assertEqual(r["wish"], [[True, "kein fleisch"], [True, "no meat"], [False, "without fish"], [True, "vegetarisch"], [False, ""]])
        self.assertTrue(r["refused"])

    def test_the_server_reads_the_wish(self):
        """What the search box sends (above) becomes a rule for the AI, in German and English."""
        for text in ("kein fleisch", "keinen fleisch", "no meat", "without meat", "vegetarisch", "vegetarian"):
            self.assertTrue(learning.wish(text)["without_meat"], text)
        for text in ("ohne fisch", "no fish", "without fish", "vegetarisch"):
            self.assertTrue(learning.wish(text)["without_fish"], text)
        self.assertEqual(learning.wish("no rice, without noodles, no potatoes")["without_side"], {"reis", "nudeln", "kartoffel"})
        for text in ("casino meat", "no meatballs", "schon wieder vegetarisch", "nicht schon wieder vegetarisch", "keine vegetarischen Gerichte",
                     "not vegetarian again", "nicht vegan", "ohne vegetarisch", "not a vegetarian dish", "don't want vegetarian",
                     "nicht vegetarisch oder vegan", "nicht ohne Fleisch", "not without meat", "nicht schon wieder ohne Fisch",
                     "vegetarisch bitte nicht", "vegetarisch nicht", "vegetarian please not", "Vegetarisch oder vegan mag ich nicht!",
                     "vegetarisch, bitte nicht", "vegetarisch, nein danke", "vegetarisch, nicht", "vegetarisch – lieber nicht", "niemals vegetarisch",
                     "nicht wirklich vegetarisch", "not really vegetarian", "vegetarisch lieber nicht", "vegetarisch heute mal nicht", "zu oft vegetarisch",
                     "vegetarische und vegane Gerichte nicht",
                     "Vegetarisch? Nein danke!", "vegetarisch: nein", "vegetarisch; nicht", "vegetarisch—nein", "vegetarisch (bitte nicht)",
                     "vegetarische Lasagne bitte nicht"):
            self.assertFalse(learning.wish(text)["without_meat"] or learning.wish(text)["without_fish"], text)
        for text in ("nicht vegan, kein Fleisch", "vegetarisch, nicht scharf", "vegetarisch und nicht so scharf", "vegetarisch nicht scharf",
                     "vegetarisch, nicht zu scharf", "vegetarisch, bitte nicht so viel Käse", "vegetarisch ohne vegane Wurst",
                     "warum nicht vegetarisch", "warum nicht mal wieder vegetarisch?", "why not vegetarian", "wieso nicht vegetarisch", "ab und zu vegetarisch",
                     "ab und zu mal vegetarisch",
                     "why not without meat", "vegetarische Lasagne bitte nicht scharf", "Ideen zu vegetarischen Gerichten"):
            self.assertTrue(learning.wish(text)["without_meat"], text)

    def test_a_long_text_takes_no_longer_than_its_length(self):
        """100,000 characters took 11 s (quadratic); now some hundredths – the limit leaves room for a slow machine."""
        start = time.process_time()
        for part in ("vegan/", "vegan und ", "nicht so ", "vegetarisch, bitte ", " "):
            learning.wish("vegan" + part * (100_000 // len(part)))
        self.assertLess(time.process_time() - start, 3)

    def test_learning_reads_the_reason_the_same_way(self):
        has = ["fl:meat", "bl:reis", "kind:Curry"]
        for text in ("nicht vegetarisch", "not vegetarian", "nicht ohne Fleisch", "ohne vegetarisch", "kein vegetarisches", "vegetarisch bitte nicht",
                     "nicht ohne Reis"):
            self.assertEqual(learning._reason_features(text, has), [], text)
        self.assertEqual(learning._reason_features("nicht schon wieder vegetarisch", has), ["kind:Curry"])
        self.assertEqual(learning._reason_features("schmeckt nicht ohne Fleisch, kein Reis", has), ["bl:reis", "recipe"])
        self.assertEqual(learning._reason_features("vegetarisch, nicht scharf", has), ["fl:meat"])

    def test_the_server_reads_the_side(self):
        self.assertEqual(learning.wish("nicht ohne Reis, keine Nudeln")["without_side"], {"nudeln"})

    def test_wiring(self):
        """4.3 lives inside a dialog that needs a whole Home Assistant around it: its wiring is checked."""
        with open(CARD, encoding="utf-8") as f:
            src = f.read()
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

    def test_a_start_from_the_plan_too(self):
        """The recipe is loaded before the cooking mode has a run of its own: gone meanwhile, nothing opens."""
        self.assertEqual(card_test.run(COOK_PLAN), {"gone": False, "there": True})


COOK_PLAN = r"""
const out = {};
for (const gone of [true, false]) {
  let release, opened = false;
  const c = card({ shadowRoot: { activeElement: null }, _rcache: {}, _run: (f) => f(), _cooking_mode() { opened = true; },
    _api: () => new Promise((ok) => { release = ok; }) });
  const started = c._cookFromPlan(1, "2026-12-22");
  if (gone) c._cookEnd();
  release({ id: 1, steps: ["x"] }); await started;
  out[gone ? "gone" : "there"] = opened;
}
console.log(JSON.stringify(out));
"""

PROVIDERS = r"""
class El { constructor(o) { Object.assign(this, { kids: [], on: {}, value: "" }, o); }
  append(...x) { this.kids.push(...x); } replaceChildren(...x) { this.kids = x; } setAttribute() {}
  addEventListener(n, f) { this.on[n] = f; }
  all() { return [this, ...this.kids.flatMap((k) => (k instanceof El ? k.all() : []))]; } }
const kinds = { openai: ["OpenAI", false, true, "gpt", ""], gemini: ["Gemini", false, true, "flash", ""],
  compatible: ["Compatible", true, false, "", "http://x/v1"] };
let sent;
const list = (start, saved = {}) => {
  const c = card({ _el: (tag, cls, text) => new El({ tag, cls, text }), _gselect: () => new El({ tag: "select" }),
    _button: (text, tap) => new El({ tag: "button", text, tap }) });
  const box = c._providersList({ key: "p", kinds }, start, Object.assign((k, v) => { sent = v; }, saved));
  const find = (f) => box.all().filter(f);
  const set = (el, v) => { el.value = v; el.on.change(); };
  return { key: (v, i = 0) => set(find((e) => e.type === "password")[i], v), keyValue: () => find((e) => e.type === "password")[0].value || "",
    keyHint: () => find((e) => e.type === "password")[0].placeholder,
    kind: (v, i = 0) => set(find((e) => e.tag === "select")[i], v), tap: (t, i = 0) => find((e) => e.text === t)[i].tap(),
    modelTo: (v) => set(find((e) => e.tag === "input" && String(e.placeholder).startsWith("Model"))[0], v),
    url: (v) => set(find((e) => e.tag === "input" && String(e.placeholder).startsWith("Address"))[0], v) };
};
const short = () => sent.map((a) => `${a.kind}|${a.url}|${a.key}|${a.is_set}`);
const out = {};
const comp = () => [{ id: "c", kind: "compatible", url: "https://a.example/v1", model: "m", is_set: true }];
const stored = [{ id: "a", kind: "openai", model: "m", is_set: true }, { id: "b", kind: "gemini", model: "", is_set: true }];
// drawn again from what was just sent (a switch with details, a quick change of tab): nobody is lost, the typed key stays
let l = list(stored); l.key("sk-new"); l = list(sent); l.tap("↓"); out.redraw = short(); l = list(sent); l.tap("↓"); out.again = short();
// a slip in the kind: the stored provider stays until the new one is complete; back again: as it was
l = list(stored.slice(0, 1)); l.kind("gemini"); out.slip = short(); l.kind("openai"); out.back = short();
l.kind("gemini"); l.key("g-key"); out.changed = short();
// typed and emptied again: a new provider is not sent, a stored one keeps its key
l = list([]); l.tap("＋ Add provider"); l.kind("openai"); l.key("sk-x"); l.key(""); out.emptiedNew = short();
l = list(stored.slice(0, 1)); l.key("sk-x"); l.key(""); out.emptied = short();
// …also after the provider was changed to another one meanwhile: that one was replaced and does not come back
l = list(comp()); l.kind("openai"); l.key("sk-1"); l = list(sent); l.kind("gemini"); l.key("x"); l.key("y"); l.key(""); out.emptiedLater = short();
l = list(comp()); l.kind("openai"); l.key("sk-1"); l.key(""); out.replaced = short();
l = list(comp()); l.key(""); out.untouched = short();
// another server: not the old key; the same one with another path: kept; a key typed in the field right here goes along
l = list(comp()); l.url("https://a.example/v2"); out.path = [short(), l.keyHint()];
l.url("http://b.example/v1"); out.server = [short(), l.keyHint()];
l = list(comp()); l.key("typed"); l.url("http://b.example/v1"); out.typed = short();
l = list(comp()); l.key("typed"); l = list(sent); l.url("http://b.example/v1"); out.typedBefore = short();
// the save went through: drawn again the field says “stored”, no dots to type on to; emptied while under way: still stored
const saved = { through: {}, sent: {} };
l = list(stored.slice(0, 1), saved); l.key("sk-new"); saved.through.p = saved.sent.p = JSON.parse(JSON.stringify(sent));
l.tap("＋ Add provider"); out.settled = [l.keyValue(), l.keyHint()];
// … but a newer save without it is on its way: the server does not hold this key for long, it stays here
const newer = { through: {}, sent: {} };
l = list(stored.slice(0, 1), newer); l.key("sk-new"); newer.through.p = JSON.parse(JSON.stringify(sent));
newer.sent.p = newer.through.p.map((x) => ({ ...x, key: "" })); l.tap("＋ Add provider"); out.onItsWay = l.keyValue();
const way = { through: {}, sent: {} };
l = list([{ id: "n", kind: "openai", model: "m", is_set: false }], way); l.key("sk-1"); way.sent.p = JSON.parse(JSON.stringify(sent));
l.key(""); l.tap("＋ Add provider"); out.emptiedOnTheWay = l.keyHint();
// the model emptied and the address changed before the key's save went out: it took the key to the first address
const late = { through: {}, sent: {} };
l = list(comp(), late); l.key("typed"); l.modelTo(""); l.url("http://b.example/v1"); late.sent.p = JSON.parse(JSON.stringify(sent));
out.first = short(); l.modelTo("m2"); out.followed = [short(), l.keyValue(), l.keyHint()];
l.key("typed"); out.again2 = short();
// the same before that save went out; back at the first address the key is there again; a third address gets nothing either
const steps = (...todo) => { l = list(comp()); for (const [what, v] of todo) l[what](v); return [short(), l.keyValue()]; };
const A = "https://a.example/v1", B = "http://b.example/v1", C = "http://c.example/v1";
out.pending = steps(["key", "typed"], ["modelTo", ""], ["url", B], ["modelTo", "m2"]);
out.backAgain = steps(["key", "typed"], ["modelTo", ""], ["url", B], ["url", A], ["modelTo", "m2"]);
out.third = steps(["key", "typed"], ["url", B], ["modelTo", ""], ["url", C], ["modelTo", "m2"]);
out.emptiedUrl = steps(["key", "typed"], ["url", ""], ["url", A]);
out.storedUrl = steps(["url", ""], ["url", A]);
out.storedBack = steps(["modelTo", ""], ["url", B], ["url", A], ["modelTo", "m"]);
out.typedLater = steps(["modelTo", ""], ["key", "typed"], ["url", B], ["modelTo", "m2"]);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class ProviderList(unittest.TestCase):
    def test_no_key_is_lost_and_none_goes_elsewhere(self):
        r = card_test.run(PROVIDERS)
        openai, gemini = "openai|||true", "gemini|||true"
        self.assertEqual(r["redraw"], [gemini, "openai||sk-new|true"])
        self.assertEqual(r["again"], ["openai||sk-new|true", gemini])
        self.assertEqual((r["slip"], r["back"], r["changed"]), ([openai], [openai], ["gemini||g-key|true"]))
        self.assertEqual((r["emptiedNew"], r["emptied"]), ([], [openai]))
        self.assertEqual(r["replaced"], ["openai||sk-1|true"])
        self.assertEqual((r["emptiedLater"], r["untouched"]), (["gemini||y|true"], ["compatible|https://a.example/v1||true"]))
        self.assertEqual(r["path"], [["compatible|https://a.example/v2||true"], "•••••• stored – type to replace"])
        self.assertEqual(r["server"], [["compatible|http://b.example/v1||false"], "API key (if needed)"])
        self.assertEqual(r["typed"], ["compatible|http://b.example/v1|typed|true"])
        self.assertEqual(r["typedBefore"], ["compatible|http://b.example/v1||false"])
        self.assertEqual(r["onItsWay"], "sk-new")
        self.assertEqual(r["first"], ["compatible|https://a.example/v1|typed|true"])
        self.assertEqual(r["followed"], [["compatible|http://b.example/v1||false"], "", "API key (if needed)"])
        self.assertEqual(r["again2"], ["compatible|http://b.example/v1|typed|true"])
        a, b, c = ("compatible|%s/v1|" % x for x in ("https://a.example", "http://b.example", "http://c.example"))
        self.assertEqual((r["pending"], r["backAgain"]), ([[b + "|false"], ""], [[a + "typed|true"], "typed"]))
        self.assertEqual((r["third"], r["emptiedUrl"]), ([[c + "|false"], ""], [[a + "typed|true"], "typed"]))
        self.assertEqual((r["storedUrl"], r["storedBack"]), ([[a + "|true"], ""],) * 2)
        self.assertEqual(r["typedLater"], [[b + "typed|true"], "typed"])
        self.assertEqual(r["settled"], ["", "•••••• stored – type to replace"])
        self.assertEqual(r["emptiedOnTheWay"], "•••••• stored – type to replace")


class StoredKey(unittest.TestCase):
    def test_the_stored_key_stays_with_its_server(self):
        old = [{"id": "c", "kind": "compatible", "url": "https://a.example/v1", "model": "m", "key": "sk-old"}]

        def key(url, before=old):
            return providers.merge([{"id": "c", "kind": "compatible", "url": url, "model": "m"}], before)[0]["key"]
        for same in ("https://a.example/v1", "https://A.example:443/v2"):
            self.assertEqual(key(same), "sk-old", same)
        for other in ("https://b.example/v1", "http://a.example/v1", "https://a.example:8443/v1", "https://a.example:abc/v1"):
            self.assertEqual(key(other), "", other)
        gone = {"id": "c", "kind": "compatible", "url": "https://a.example/v1", "model": "m", "is_set": False}
        self.assertEqual(providers.merge([gone], old)[0]["key"], "")                   # shown as “no key”: then there is none
        self.assertEqual(providers.merge([dict(gone, is_set=True)], old)[0]["key"], "sk-old")
        broken = [dict(old[0], url="http://a:abc")]
        self.assertEqual(key("http://a:abc", broken), "sk-old")
