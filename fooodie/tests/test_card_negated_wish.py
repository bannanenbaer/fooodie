# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Two points of the review of #217 on the card, run in node: a negated wish is not turned round, and what is typed for an
AI provider that is not complete yet is still there when the settings are drawn anew."""
import json
import unittest

from tests import test_card_startup as card_test
from tests import test_review_gemini_ui as gemini

NOT_SAVED = "•••••• typed, not saved yet"
FILL = NOT_SAVED + " – fill in the rest"
NEUTRAL = ("nicht vegetarisch", "Nicht schon wieder vegetarisch!", "not vegetarian again", "kein vegetarisches Gericht",
           "keine vegetarischen Gerichte", "no vegetarian food", "ohne vegetarisch", "without vegetarian", "nichts Vegetarisches",
           "not a vegetarian dish", "don't want vegetarian", "nicht vegetarisch oder vegan", "non-vegetarian", "zu vegetarisch",
           "nicht ohne Fleisch", "not without meat", "not without any meat", "nicht schon wieder kein Fleisch",
           "vegetarisch bitte nicht", "vegetarisch nicht", "vegetarian please not", "vegetarisch oder vegan mag ich nicht!",
           "vegetarisch, bitte nicht", "vegetarisch, nein danke", "vegetarisch, nicht", "vegetarisch – lieber nicht", "niemals vegetarisch",
           "nicht wirklich vegetarisch", "not really vegetarian", "vegetarisch lieber nicht", "vegetarisch heute mal nicht", "zu oft vegetarisch",
           "Vegetarisch? Nein danke!", "vegetarisch: nein", "vegetarisch; nicht", "vegetarisch—nein", "vegetarisch (bitte nicht)",
           "vegetarische Gerichte bitte nicht", "vegetarische und vegane Gerichte nicht")
WANTED = ("warum nicht vegetarisch", "warum nicht mal wieder vegetarisch?", "why not vegetarian", "wieso nicht vegetarisch", "ab und zu vegetarisch",
          "ab und zu mal vegetarisch", "vegetarisch?")
#        text -> [veggie, without fish, without, search words, wish]
WISH = {
    "vegetarisch": [True, True, [], [], "vegetarisch"],
    "kein Fleisch": [True, False, [], [], "kein fleisch"],
    "ohne Fleisch, vegan": [True, True, [], [], "ohne fleisch, vegan"],
    "nicht vegetarisch sondern vegan": [True, True, [], ["sondern"], "vegan"],
    "nicht vegetarisch, Curry": [False, False, [], ["curry"], ""],
    "nicht vegetarisch Curry": [False, False, [], ["curry"], ""],
    "kein vegetarisch Curry": [False, False, [], ["curry"], ""],
    "kein vegetarisches ohne Pilze": [False, False, ["pilz"], [], "ohne pilze"],
    "nicht vegetarisch, kein Fisch": [False, True, [], [], "kein fisch"],
    # not that lasagne: any other one – never an empty search that shows every recipe
    "keine vegetarische Lasagne": [False, False, [], ["lasagne"], ""],
    "vegetarische Lasagne bitte nicht": [False, False, [], ["lasagne"], ""],
    "vegetarische Lasagne bitte nicht scharf": [True, True, [], ["lasagne", "scharf"], "vegetarische"],
    # no wish the server knows, but fish is not meant either
    "Vegetarier": [False, True, [], ["vegetarier"], ""],
    "vegetarisch/vegan": [False, True, [], ["vegetarisch/vegan"], ""],
    "vegan-freundlich": [False, True, [], ["vegan-freundlich"], ""],
    "vegetarian-style chili": [False, True, [], ["vegetarian-style", "chili"], ""],
    "why not without meat": [True, False, [], [], "without meat"],
    "no vegetarian curry": [False, False, [], ["curry"], ""],
    "vegetarisch ohne vegane Wurst": [True, True, ["wurst"], [], "vegetarisch, ohne wurst"],
    "without vegan cheese": [False, False, ["cheese"], [], "without cheese"],
    "ohne vegane Butter": [False, False, ["butter"], [], "ohne butter"],
    "vegetarisch, nicht zu scharf": [True, True, [], ["scharf"], "vegetarisch"],
    "vegetarisch, bitte nicht so viel Käse": [True, True, [], ["so", "viel", "käse"], "vegetarisch"],
    "vegetarisch, nicht scharf": [True, True, [], ["scharf"], "vegetarisch"],
    "vegetarisch und nicht so scharf": [True, True, [], ["so", "scharf"], "vegetarisch"],
    "ohne Pilze": [False, False, ["pilz"], [], "ohne pilze"],
    "kein Fisch": [False, True, [], [], "kein fisch"],
    "nicht ohne Pilze": [False, False, [], ["pilze"], ""],
    "nicht ohne Fisch, vegetarisch": [True, True, [], ["fisch"], "vegetarisch"],
    "Ideen zu vegetarischen Gerichten": [True, True, [], ["ideen", "gerichten"], "vegetarischen"],
}

# a long text takes no longer than its length (quadratic: many seconds)
LONG = """
const c = card({}), t0 = Date.now();
for (const x of ["vegan/", "vegan und ", "nicht so ", "vegetarisch, bitte ", " "]) c._negatedOut(" vegan" + x.repeat(400000 / x.length));
console.log(JSON.stringify(Date.now() - t0 < 3000));
"""

SEARCH = """
const c = card({});
console.log(JSON.stringify(%s.map((x) => { const r = c._searchUnderstand(x);
  return [r.veggie, r.withoutFish, r.without, r.terms, r.wish.join(", ")]; })));
"""

# the same field of one opened dialog drawn again: fd stays, start is what was sent last
DRAFTS = gemini.PROVIDERS.split("const short =")[0].replace("const list = (start, saved = {}) => {", "const list = (start, fd) => {").replace(
    "{ key: \"p\", kinds }, start", "Object.assign(fd, { key: \"p\", kinds }), start").replace(
    "{ sent = v; }, saved)", "{ sent = v; }, { sent: gone })").replace("let sent;", "let sent; const gone = {};") + r"""
const now = () => sent.map((a) => `${a.id === "c" ? "c " : ""}${a.kind}|${a.url}|${a.model}|${a.key}|${a.is_set}`);
const out = {};
const comp = () => [{ id: "c", kind: "compatible", url: "https://a.example/v1", model: "m", is_set: true }];
const keyed = [{ id: "a", kind: "openai", model: "m", is_set: true }];
// a new one: key first, drawn again, address, drawn again, model – complete: all of it is sent
let fd = {}, l = list(keyed, fd);
l.tap("＋ Add provider"); l.kind("compatible", 1); l.key("sk-1", 1); out.half = now();
l = list(sent, fd); l.url("https://n.example/v1"); out.address = now();
l = list(sent, fd); l.model("big", 1); out.complete = [now(), (fd.unfinished || []).length];
l = list(sent, fd); l.tap("↓"); out.afterwards = now();
// before a stored one: its place stays
fd = {}; l = list(keyed, fd); l.tap("＋ Add provider"); l.kind("compatible", 1); l.key("sk-1", 1); l.tap("↑", 1);
l = list(sent, fd); out.place = l.kinds();
// removed, emptied or another kind: gone for good
l.tap("✕"); l = list(sent, fd); out.removed = l.kinds();
fd = {}; l = list([], fd); l.tap("＋ Add provider"); l.kind("compatible"); l.key("sk-1"); l.key("");
l = list(sent, fd); l.url("https://n.example/v1"); l.model("m"); out.emptied = now();
fd = {}; l = list([], fd); l.tap("＋ Add provider"); l.kind("compatible"); l.key("sk-1"); l = list(sent, fd); l.kind("gemini"); out.kind = now();
// typed for one address, that one emptied, drawn again, another address: the key does not go there
fd = {}; l = list([], fd); l.tap("＋ Add provider"); l.kind("compatible"); l.url("https://a.example/v1"); l.key("sk-1"); l.url("");
l = list(sent, fd); l.url("https://b.example/v1"); l.model("m"); out.other = now();
fd = {}; l = list([], fd); l.tap("＋ Add provider"); l.kind("compatible"); l.key("sk-1"); l.url("https://a.example/v1"); l.url("");
l = list(sent, fd); l.url("https://a.example/v2"); l.model("m"); out.same = now();
// a stored one being changed: its stored state stays sent, the typed one shown; “stored” counts for its own address only
fd = {}; l = list(comp(), fd); l.model(""); out.changing = now();
l = list(sent, fd); out.hint = l.keyHint(); l.model("n"); out.changed = now();
fd = {}; l = list(comp(), fd); l.model(""); l.url("https://b.example/v1"); l = list(sent, fd); out.otherHint = l.keyHint();
// another opening of the dialog has a field of its own: nothing typed before is there
fd = {}; l = list([], fd); l.tap("＋ Add provider"); l.kind("openai"); l = list(sent, {}); out.reopened = l.kinds();
// a field not left yet: every letter is remembered, none is sent; drawn anew it is there and counts once the field is left
const wait = () => new Promise((ok) => setTimeout(ok, 5));
fd = {}; sent = null; l = list(keyed, fd); l.type("key", "sk-ha"); let old = l.field("key"); l = list(keyed, fd);
if (old.on.blur) old.on.blur();                     // the old drawing goes: that does not count as left
await wait(); out.typing = [l.field("key").value, sent];
l.leave("key"); await wait(); out.left = sent && now();
// drawn twice; the old drawing's field loses the focus because it goes
fd = {}; sent = null; l = list(keyed, fd); l.type("key", "sk-ha"); l = list(keyed, fd); l.gone("key"); await wait(); out.gone = sent;
// the model is changed next: the key counts as well; another address: it does not go there; the same server: it does
for (const [name, act] of Object.entries({ model: (x) => x.model("n"),
  otherUrl: (x) => x.url("https://b.example/v1"), sameUrl: (x) => x.url("https://a.example/v2") })) {
  fd = {}; l = list(comp(), fd); l.type("key", "sk-2"); l = list(comp(), fd); act(l); out[name] = [now(), l.field("key").value];
}
// stored for another address meanwhile, another kind: gone
fd = {}; l = list(comp(), fd); l.type("key", "sk-2");
l = list([{ ...comp()[0], url: "https://b.example/v1" }], fd); out.elsewhere = l.field("key").value;
fd = {}; l = list(keyed, fd); l.type("key", "sk-2"); l.kind("gemini"); out.otherKind = l.field("key").value;
// address and model half typed
fd = {}; l = list(comp(), fd); l.type("url", "https://a.ex"); l.type("model", "ne");
l = list(comp(), fd); out.fields = [l.field("url").value, l.field("model").value];
// what the hint says: typed but not stored is not “stored”
fd = {}; l = list([], fd); l.tap("＋ Add provider"); l.kind("compatible"); l.key("sk-1"); l = list(sent, fd); out.fill = l.keyHint();
// a save is refused: the stored values come back, the typed key stays with its service and address, marked as not saved
const lose = (stored) => { c0._providersLost([fd, { key: "x", field_type: "bool" }], { p: sent }); l = list(stored, fd); };
const c0 = card({ _providersLost: card({})._providersLost || (() => {}) });
fd = { field_type: "providers" }; l = list(keyed, fd); l.key("sk-new"); lose(keyed); out.refused = [l.keyHint()];
l = list(keyed, fd); out.refused.push(l.keyHint(), !!fd.refused);         // drawn again (another tab and back): still there
sent = null; l.model("m2"); out.again = sent && now();                         // the next change sends it again
l = list(sent || [], fd); l.model("m3"); out.saved = (fd.unfinished || []).length;
// saved, then another one refused: the saved key went along again and is stored
fd = { field_type: "providers" }; l = list(comp().concat(keyed), fd); l.key("sk-A", 0); const before = { p: sent }; l.key("sk-B", 1);
c0._providersLost([fd], { p: sent }, before); l = list(comp().concat(keyed), fd); out.partly = [0, 1].map((i) => l.keyHint(i));
// drawn anew in the middle of a key, as Chrome does it: “change” and “blur” come while the field is taken away, still connected
const page = new El({ replaceChildren(...x) {
  for (const e of this.all()) if (e.dirty) { e.dirty = false; if (e.on.change) e.on.change(); if (e.on.blur) e.on.blur(); }
  this.all().forEach((e) => { e.isConnected = false; }); this.kids = x; } });
const show = (start) => { page.replaceChildren(); const x = list(start(), fd);
  page.append(x.box); x.box.all().forEach((e) => { e.isConnected = true; }); return x; };
const more = (x, text) => { const e = x.field("key"); x.type("key", e.value + text); e.dirty = true; };
const leaves = (x) => { const e = x.field("key"); e.dirty = false; e.on.change(); };
out.halves = [];
for (const start of [keyed, [{ id: "h", kind: "compatible", url: "", model: "", is_set: false }]]) {
  fd = {}; page.kids = []; sent = start; l = show(() => sent); more(l, "made-up-"); l = show(() => sent);
  out.halves.push([l.field("key").value, l.field("key").title]); more(l, "test-2"); leaves(l);
  l.url("https://n.example/v1"); l.model("m"); out.halves.push(now());
}
// emptied after it was drawn again: as before it was typed; another address: the key shown again does not go there
fd = {}; page.kids = []; sent = keyed; l = show(() => sent); more(l, "made-up"); l = show(() => sent); l.key(""); out.emptiedAgain = now();
fd = {}; page.kids = []; sent = comp(); l = show(() => sent); more(l, "made-up"); l = show(() => sent);
const shownAgain = l.field("key").value; l.url("https://b.example/v1"); out.moved = [shownAgain, now(), l.field("key").value];
// a save is refused while its key is being typed on: the longer one stays and is sent, not the refused one
fd = { field_type: "providers" }; page.kids = []; sent = keyed; l = show(() => sent); l.key("K1"); const refusedSave = sent;
more(l, "K2"); c0._providersLost([fd], { p: refusedSave }); l = show(() => sent);
out.longer = [l.field("key").value]; l.model("m2"); out.longer.push(now());
// saved: the stored values come without the key, the field is empty
fd = {}; page.kids = []; sent = keyed; l = show(() => sent); l.key("sk-1"); l = show(() => keyed); out.stored = [l.field("key").value, l.field("key").title];
// saved and not drawn again, then another address: the stored key does not go there, a newer one not saved yet does
out.savedThen = ["https://a.example/v2", "https://b.example/v1"].map((u) => { l = list(comp(), {}); l.key("K1"); gone.p = sent; l.url(u);
  return [now(), l.field("key").value, l.keyHint()]; });
l = list(comp(), {}); l.key("K1"); gone.p = sent; l.key("K2"); l.url("https://b.example/v1"); out.newerThen = now(); delete gone.p;
// ten at most, as the server
const many = (n) => Array.from({ length: n }, (_, i) => ({ id: "m" + i, kind: "openai", model: "m", is_set: true }));
out.full = [9, 10].map((n) => { const x = list(many(n), {}); x.tap("＋ Add provider"); return x.kinds().length; });
// a new one that was refused, before a stored one; its key does not follow to another address
fd = { field_type: "providers" }; l = list(comp(), fd); l.tap("＋ Add provider"); l.kind("compatible", 1); l.key("sk-9", 1); l.model("m", 1);
l.tap("↑", 1); l.url("https://n.example/v1"); lose(comp()); out.refusedNew = l.kinds().length;
l.url("https://z.example/v1"); out.refusedUrl = now();
// not typed: what is stored is shown; changed again meanwhile and not complete: that one stays
fd = { field_type: "providers" }; l = list(comp(), fd); l.model("other"); lose(comp()); out.noKey = l.field("model").value;
fd = { field_type: "providers" }; l = list(comp(), fd); l.key("sk-5"); const first = sent; l.model(""); sent = first; lose(comp());
out.newer = [l.field("model").value, l.keyHint()];
console.log(JSON.stringify(out));
"""
DRAFTS = DRAFTS.replace('  return { key: (v, i = 0)', '''  const field = (n) => find((e) => e.tag === "input" && (n === "key" ? e.type === "password"
    : e.type !== "password" && String(e.placeholder).startsWith("Address") === (n === "url")))[0];
  const fire = (n, what) => { const e = field(n); if (e.on[what]) e.on[what](); };
  return { field, box, leave: (n) => { field(n).isConnected = true; fire(n, "blur"); }, gone: (n) => { field(n).isConnected = false; fire(n, "blur"); },
    type: (n, v) => { field(n).value = v; fire(n, "input"); }, kinds: () => find((e) => e.tag === "select").map((e) => e.value),
    model: (v, i = 0) => set(find((e) => e.tag === "input" && e.type !== "password" && !String(e.placeholder).startsWith("Address"))[i], v),
    key: (v, i = 0)''').replace(  # a missing field (without the fix) is no crash: the comparison says it
    "const set = (el, v) => { el.value", "const set = (el, v) => { if (!el) return; el.value").replace(
    'keyHint: () =>', 'keyHint: (i = 0) =>').replace(
    '"password")[0].placeholder', '"password")[i]?.placeholder').replace("=== t)[i].tap()", "=== t).slice(i, i + 1).forEach((b) => b.disabled || b.tap())")


@unittest.skipUnless(card_test.NODE, "node not installed")
class NegatedWish(unittest.TestCase):
    def test_a_long_text_takes_no_longer_than_its_length(self):
        self.assertTrue(card_test.run(LONG))

    def test_a_negated_wish_is_not_turned_round(self):
        texts = [*NEUTRAL, *WISH, *WANTED]
        got = dict(zip(texts, card_test.run(SEARCH % json.dumps(texts)), strict=True))
        for text in NEUTRAL:
            self.assertEqual(got[text][:3] + got[text][4:], [False, False, [], ""], text)
            self.assertEqual(got[text][3], [], text)
        for text in WANTED:
            self.assertEqual(got[text][:4], [True, True, [], []], text)
        for text, want in WISH.items():
            self.assertEqual(got[text], want, text)


# a stand-in for the elements of a page
ELEMENT = r"""
class El { constructor(o) { Object.assign(this, { kids: [], on: {}, value: "", dataset: {}, style: {}, isConnected: true,
    classList: { add() {}, toggle() {}, remove() {}, contains() { return false; } } }, o); }
  append(...x) { this.kids.push(...x); } replaceChildren(...x) { this.kids = x; } before() {} setAttribute() {} contains() { return false; }
  get children() { return this.kids; } closest() { return null; } querySelector() { return null; }
  querySelectorAll() { return []; } addEventListener(n, f) { this.on[n] = f; }
  all() { return [this, ...this.kids.flatMap((k) => (k instanceof El ? k.all() : []))]; } }
"""

# the real dialog, its save queue and its provider list: only the elements and the server are stand-ins
DIALOG = ELEMENT + r"""
const out = [], comp = { id: "c", kind: "compatible", url: "https://a.example/v1", model: "m", is_set: true };
const fd = { key: "ai_providers", category: "AI", field_type: "providers", text: "Providers",
  kinds: { compatible: ["Compatible", true, false, "", "http://x/v1"] } };
for (const answered of [true, false]) {
  const posts = [], f = new El({});
  let answer = () => {};
  const c = card({ _status: {}, _c: {}, _window: () => f, _message: () => {}, _load: () => {}, shadowRoot: new El({}),
    _el: (tag, cls, text) => new El({ tag, cls, text }), _gselect: () => new El({ tag: "select" }),
    _button: (text, tap) => new El({ tag: "button", text, tap }),
    _run: async (go) => { try { return await go(); } catch (e) { return null; } },
    _api: async (path, body) => {
      if (!body) return { values: { ai_providers: [comp] }, fields: [fd], categories: [["AI", "AI"]] };
      posts.push(body.values.ai_providers.map((a) => `${a.url}|${a.key}`));
      if (!answered && posts.length === 1) await new Promise((ok) => { answer = ok; });
      return { saved: true, values: {} }; } });
  await c._f_settings({ category: "AI" });
  const field = (x) => f.all().find((e) => e.tag === "input"
    && (x === "key" ? e.type === "password" : String(e.placeholder).startsWith("Address")));
  const put = (x, v) => { field(x).value = v; field(x).on.change(); };
  const until = async (n) => { for (let i = 0; i < 300 && posts.length < n; i++) await new Promise((ok) => setTimeout(ok, 10)); };
  put("key", "K1"); await until(1); await new Promise((ok) => setTimeout(ok, 20));
  put("url", "https://b.example/v1"); answer(); await until(2);
  out.push([posts, field("key").value]);
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class UnfinishedProvider(unittest.TestCase):
    def test_a_saved_key_follows_to_no_other_address_in_the_real_dialog(self):
        """Neither once the save was answered nor while it is on its way (CodeRabbit on #220)."""
        self.assertEqual(card_test.run(DIALOG), [[[["https://a.example/v1|K1"], ["https://b.example/v1|"]], ""]] * 2)

    def test_what_is_typed_survives_a_redraw_and_goes_nowhere_else(self):
        r = card_test.run(DRAFTS)
        openai = "openai||m||true"
        self.assertEqual((r["half"], r["address"]), ([openai], [openai]))                    # never sent half
        full = "compatible|https://n.example/v1|big|sk-1|true"
        self.assertEqual(r["complete"], [[openai, full], 0])
        self.assertEqual(r["afterwards"], [full, openai])
        self.assertEqual((r["place"], r["removed"]), (["compatible", "openai"], ["openai"]))
        self.assertEqual(r["emptied"], ["compatible|https://n.example/v1|m||false"])
        self.assertEqual(r["kind"], [])
        self.assertEqual(r["other"], ["compatible|https://b.example/v1|m||false"])
        self.assertEqual(r["same"], ["compatible|https://a.example/v2|m|sk-1|true"])
        self.assertEqual(r["changing"], ["c compatible|https://a.example/v1|m||true"])
        self.assertEqual(r["hint"], "•••••• stored – type to replace")
        self.assertEqual(r["fill"], FILL)
        self.assertEqual(r["halves"], [["made-up-", ""], ["openai||m|made-up-test-2|true"],
                                       ["made-up-", FILL], ["compatible|https://n.example/v1|m|made-up-test-2|true"]])
        self.assertEqual(r["emptiedAgain"], ["openai||m||true"])
        self.assertEqual(r["moved"], ["made-up", ["c compatible|https://b.example/v1|m||false"], ""])
        self.assertEqual(r["longer"], ["K1K2", ["openai||m2|K1K2|true"]])
        self.assertEqual(r["stored"], ["", ""])
        self.assertEqual(r["savedThen"], [[["c compatible|https://a.example/v2|m|K1|true"], "K1", "•••••• stored – type to replace"],
                                          [["c compatible|https://b.example/v1|m||false"], "", "API key (if needed)"]])
        self.assertEqual(r["newerThen"], ["c compatible|https://b.example/v1|m|K2|true"])
        self.assertEqual((r["partly"], r["full"]), (["•••••• stored – type to replace", NOT_SAVED], [10, 10]))
        self.assertEqual(r["refused"], [NOT_SAVED, NOT_SAVED, False])
        self.assertEqual((r["again"], r["saved"]), (["openai||m2|sk-new|true"], 0))
        self.assertEqual((r["refusedNew"], r["refusedUrl"]), (2, ["compatible|https://z.example/v1|m||false", "c compatible|https://a.example/v1|m||true"]))
        self.assertEqual((r["noKey"], r["newer"]), ("m", ["", FILL]))
        self.assertEqual(r["changed"], ["c compatible|https://a.example/v1|n||true"])
        self.assertEqual(r["otherHint"], "API key (if needed)")
        self.assertEqual(r["reopened"], [])
        self.assertEqual((r["typing"], r["left"], r["gone"]), (["sk-ha", None], ["openai||m|sk-ha|true"], None))
        self.assertEqual(r["model"], [["c compatible|https://a.example/v1|n|sk-2|true"], "sk-2"])
        self.assertEqual(r["otherUrl"], [["c compatible|https://b.example/v1|m||false"], ""])
        self.assertEqual(r["sameUrl"], [["c compatible|https://a.example/v2|m|sk-2|true"], "sk-2"])
        self.assertEqual((r["elsewhere"], r["otherKind"], r["fields"]), ("", "", ["https://a.ex", "ne"]))
