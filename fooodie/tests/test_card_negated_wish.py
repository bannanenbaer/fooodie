# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Two points of the review of #217 on the card, run in node: a negated wish is not turned round, and what is typed for an
AI provider that is not complete yet is still there when the settings are drawn anew."""
import json
import unittest

from tests import test_card_startup as card_test
from tests import test_review_gemini_ui as gemini

NEUTRAL = ("nicht vegetarisch", "Nicht schon wieder vegetarisch!", "not vegetarian again", "kein vegetarisches Gericht",
           "kein vegetarisches Curry", "no vegetarian curry", "ohne vegetarisch", "without vegetarian", "nichts Vegetarisches",
           "not a vegetarian dish", "don't want vegetarian", "nicht vegetarisch oder vegan", "non-vegetarian", "zu vegetarisch",
           "nicht ohne Fleisch", "not without meat", "not without any meat", "nicht schon wieder kein Fleisch",
           "vegetarisch bitte nicht", "vegetarisch nicht", "vegetarian please not", "vegetarisch oder vegan mag ich nicht!")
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
    "vegetarisch, nicht scharf": [True, True, [], ["scharf"], "vegetarisch"],
    "vegetarisch und nicht so scharf": [True, True, [], ["so", "scharf"], "vegetarisch"],
    "ohne Pilze": [False, False, ["pilz"], [], "ohne pilze"],
    "kein Fisch": [False, True, [], [], "kein fisch"],
    "nicht ohne Pilze": [False, False, [], ["pilze"], ""],
    "nicht ohne Fisch, vegetarisch": [True, True, [], ["fisch"], "vegetarisch"],
    "Ideen zu vegetarischen Gerichten": [True, True, [], ["ideen", "gerichten"], "vegetarischen"],
}

SEARCH = """
const c = card({});
console.log(JSON.stringify(%s.map((x) => { const r = c._searchUnderstand(x);
  return [r.veggie, r.withoutFish, r.without, r.terms, r.wish.join(", ")]; })));
"""

# the same field of one opened dialog drawn again: fd stays, start is what was sent last
DRAFTS = gemini.PROVIDERS.split("const short =")[0].replace("const list = (start) => {", "const list = (start, fd) => {").replace(
    "{ key: \"p\", kinds }, start", "Object.assign(fd, { key: \"p\", kinds }), start") + r"""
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
console.log(JSON.stringify(out));
"""
DRAFTS = DRAFTS.replace('  return { key: (v, i = 0)', '''  const field = (n) => find((e) => e.tag === "input" && (n === "key" ? e.type === "password"
    : e.type !== "password" && String(e.placeholder).startsWith("Address") === (n === "url")))[0];
  const fire = (n, what) => { const e = field(n); if (e.on[what]) e.on[what](); };
  return { field, leave: (n) => { field(n).isConnected = true; fire(n, "blur"); }, gone: (n) => { field(n).isConnected = false; fire(n, "blur"); },
    type: (n, v) => { field(n).value = v; fire(n, "input"); }, kinds: () => find((e) => e.tag === "select").map((e) => e.value),
    model: (v, i = 0) => set(find((e) => e.tag === "input" && e.type !== "password" && !String(e.placeholder).startsWith("Address"))[i], v),
    key: (v, i = 0)''').replace(  # a missing field (without the fix) is no crash: the comparison says it
    "const set = (el, v) => { el.value", "const set = (el, v) => { if (!el) return; el.value").replace(
    '"password")[0].placeholder', '"password")[0]?.placeholder').replace("=== t)[i].tap()", "=== t).slice(i, i + 1).forEach((b) => b.disabled || b.tap())")


@unittest.skipUnless(card_test.NODE, "node not installed")
class NegatedWish(unittest.TestCase):
    def test_a_negated_wish_is_not_turned_round(self):
        texts = [*NEUTRAL, *WISH]
        got = dict(zip(texts, card_test.run(SEARCH % json.dumps(texts)), strict=True))
        for text in NEUTRAL:
            self.assertEqual(got[text][:3] + got[text][4:], [False, False, [], ""], text)
            self.assertFalse([w for w in got[text][3] if w not in ("dish",)], text)
        for text, want in WISH.items():
            self.assertEqual(got[text], want, text)


@unittest.skipUnless(card_test.NODE, "node not installed")
class UnfinishedProvider(unittest.TestCase):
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
        self.assertEqual(r["changed"], ["c compatible|https://a.example/v1|n||true"])
        self.assertEqual(r["otherHint"], "API key (if needed)")
        self.assertEqual(r["reopened"], [])
        self.assertEqual((r["typing"], r["left"], r["gone"]), (["sk-ha", None], ["openai||m|sk-ha|true"], None))
        self.assertEqual(r["model"], [["c compatible|https://a.example/v1|n|sk-2|true"], "sk-2"])
        self.assertEqual(r["otherUrl"], [["c compatible|https://b.example/v1|m||false"], ""])
        self.assertEqual(r["sameUrl"], [["c compatible|https://a.example/v2|m|sk-2|true"], "sk-2"])
        self.assertEqual((r["elsewhere"], r["otherKind"], r["fields"]), ("", "", ["https://a.ex", "ne"]))
