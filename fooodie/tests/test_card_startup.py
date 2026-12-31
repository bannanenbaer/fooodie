# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js at startup: the allergy welcome and the remembered key header of a rest_command (run in node with stand-ins)."""
import json
import os
import shutil
import subprocess  # nosec B404 – runs node on our own card.js
import tempfile
import unittest

import recipe_print

CARD = os.path.join(os.path.dirname(__file__), "..", "card.js")
NODE = shutil.which("node")

HEAD = r"""
globalThis.window = globalThis; globalThis.HTMLElement = class {}; globalThis.customElements = { get() { return true; }, define() {} };
const store = {};
globalThis.localStorage = { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); },
  removeItem: (k) => { delete store[k]; }, key: (i) => Object.keys(store)[i], get length() { return Object.keys(store).length; } };
eval(require("fs").readFileSync(process.argv[2], "utf8") + "\n;globalThis.Card = AppleFooodieCard;");
const card = (o) => Object.assign(Object.create(Card.prototype), o);
"""


def run(script):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(HEAD + "(async () => {\n" + script + "\n})().catch((e) => { console.error(e); process.exit(1); });")
    try:
        out = subprocess.run([NODE, f.name, CARD], capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
    finally:
        os.remove(f.name)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


WELCOME = r"""
const result = [];
for (const [owned, opens] of %s) {
  let open = false; const did = [];
  const c = card({ _c: { direct: "http://app" }, _plan: { voters: ["Anna"] }, _h: { user: { name: "Anna" } },
    _rememberLoad: async () => { window.__fooodieRemembered = {}; }, _levelOpen: () => open,
    _myPreferences: async () => { if (opens) open = true; return owned; },
    _mem: (n, v) => did.push(["mem", n, v]), _show: (k) => did.push(["show", k]) });
  await c._welcomeCheck();
  result.push({ did, again: !c._welcomeShown });
}
console.log(JSON.stringify(result));
"""


@unittest.skipUnless(NODE, "node not installed")
class Welcome(unittest.TestCase):
    def test_only_allergies_skip_the_welcome(self):
        cases = [[[{"kind": "dislike", "value": "olives"}], False], [[{"kind": "allergy", "value": "nuts"}], False], [[], False]]
        r = run(WELCOME % json.dumps(cases))
        self.assertEqual(r[0]["did"], [["show", "welcome"]])          # a "don't like" entry is no answer to the allergy question
        self.assertEqual(r[1]["did"], [["mem", "welcome", True]])
        self.assertEqual(r[2]["did"], [["show", "welcome"]])

    def test_a_dialog_opened_meanwhile_is_not_replaced(self):
        r = run(WELCOME % json.dumps([[[], True]]))
        self.assertEqual(r[0]["did"], [])
        self.assertTrue(r[0]["again"])                                   # a later load may still show it


COOKING = r"""
let release;
const level = { children: [], append(x) { this.children.push(x); } };
const c = card({ shadowRoot: { querySelector: () => level }, _to() {}, _rcache: {},
  _api: () => new Promise((ok) => { release = ok; }), _el: () => { throw new Error("stop after loading"); } });
const before = c._levelOpen();
const started = c._cooking_mode({ id: 7 }).catch(() => {});
const loading = c._levelOpen();
release({ id: 7 }); await started;
console.log(JSON.stringify({ before, loading, after: c._levelOpen() }));
"""


COOK_FROM_PLAN = r"""
const result = [];
for (const steps of [[], ["Kochen"]]) {
  let release, opened = null;
  const c = card({ shadowRoot: { querySelector: () => ({ children: [] }) }, _rcache: {}, _message() {},
    _run: (f) => f(), _api: () => new Promise((ok) => { release = ok; }), _cooking_mode(r) { opened = r.id; } });
  const started = c._cookFromPlan(7, "2026-12-10");
  const loading = c._levelOpen();
  release({ id: 7, steps }); await started;
  result.push({ loading, after: c._levelOpen(), opened });
}
// two starts at once: the second fails (no steps) while the first still loads – still open until both are done
const releases = [];
const two = card({ shadowRoot: { querySelector: () => ({ children: [] }) }, _rcache: {}, _message() {}, _run: (f) => f(),
  _api: () => new Promise((ok) => { releases.push(ok); }), _cooking_mode() {} });
const a = two._cookFromPlan(1), b = two._cookFromPlan(2);
releases[1]({ id: 2, steps: [] }); await b;
const whileFirst = two._levelOpen();
releases[0]({ id: 1, steps: ["x"] }); await a;
result.push({ whileFirst, bothDone: two._levelOpen() });
let failed = card({ shadowRoot: { querySelector: () => ({ children: [] }) }, _rcache: {}, _run: async () => { throw new Error("x"); } });
await failed._cookFromPlan(7).catch(() => {});
result.push({ afterError: failed._levelOpen() });
console.log(JSON.stringify(result));
"""


@unittest.skipUnless(NODE, "node not installed")
class CookingStart(unittest.TestCase):
    def test_the_phone_button_counts_as_opening_while_the_recipe_loads(self):
        """Plan on the phone: no welcome dialog while the recipe for the cooking mode is still loading."""
        self.assertEqual(run(COOK_FROM_PLAN), [{"loading": True, "after": False, "opened": None},
                                               {"loading": True, "after": False, "opened": 7},
                                               {"whileFirst": True, "bothDone": False}, {"afterError": False}])

    def test_welcome_waits_while_the_cooking_mode_loads(self):
        """No welcome or news dialog in between: the cooking mode counts as open while its recipe loads."""
        self.assertEqual(run(COOKING), {"before": False, "loading": True, "after": False})


API = r"""
const calls = [];
const answers = %s;
const c = card({ _c: {}, _h: { user: { name: "Anna" }, config: { components: [] },
  callWS: async (m) => { calls.push(m.service_data); return { response: answers.shift() }; } } });
localStorage.setItem("fooodie_person:Anna", "fp_k");
if (%s) localStorage.setItem("fooodie_key_header:fooodie_get", "1");
let out, error = null;
try { out = await c._api("status"); } catch (e) { error = e.message; }
console.log(JSON.stringify({ out, error, paths: calls.map((s) => s.path), header: localStorage.getItem("fooodie_key_header:fooodie_get") }));
"""


@unittest.skipUnless(NODE, "node not installed")
class KeyHeader(unittest.TestCase):
    def test_refused_header_falls_back_to_the_key_in_the_address(self):
        answers = [{"status": 200, "content": {"error": "no key", "failed": 401, "key_header": False}},
                   {"status": 200, "content": {"ok": 1}}]
        r = run(API % (json.dumps(answers), "true"))
        self.assertIsNone(r["error"])
        self.assertEqual(r["out"], {"ok": 1})
        self.assertNotIn("key=", r["paths"][0])
        self.assertIn("key=fp_k", r["paths"][1])
        self.assertIsNone(r["header"])                                   # forgotten: the next status answer decides again

    def test_plain_http_refusal_also_resets(self):
        answers = [{"status": 403, "content": {"error": "no", "key_header": False}},
                   {"status": 200, "content": {"ok": 1, "key_header": True}}]
        r = run(API % (json.dumps(answers), "true"))
        self.assertEqual(r["out"], {"ok": 1, "key_header": True})
        self.assertEqual(r["header"], "1")                               # the header does arrive after all: remembered again

    def test_a_deleted_key_on_the_fallback_still_confirms_the_device_once(self):
        """Old YAML again and the key deleted meanwhile: the fallback answer key_gone leads to one confirmation."""
        answers = [{"status": 200, "content": {"error": "no key", "failed": 401, "key_header": False}},
                   {"status": 200, "content": {"error": "gone", "failed": 401, "key_header": False, "key_gone": True}},
                   {"status": 200, "content": {"ok": 1}}]
        script = (API % (json.dumps(answers), "true")).replace(
            'let out, error = null;',
            'let confirms = 0; c._deviceConfirm = async () => { confirms++; localStorage.setItem("fooodie_person:Anna", "fp_new"); };'
            ' let out, error = null;').replace("paths: calls", "confirms, paths: calls")
        r = run(script)
        self.assertEqual((r["out"], r["error"], r["confirms"]), ({"ok": 1}, None, 1))
        self.assertEqual(len(r["paths"]), 3)                             # header, fallback, once more after confirming

    def test_device_keys_of_earlier_versions_are_removed_without_a_request(self):
        """Device keys are retired: the card asks for none and drops the ones it stored, its own included."""
        r = run(r"""
localStorage.setItem("fooodie_person:Anna", "fp_mine"); localStorage.setItem("fooodie_person:Ben", "fp_other");
localStorage.setItem("fooodie_device", "d1"); localStorage.setItem("fooodie_key_header:fooodie_get", "1");
let calls = 0;
const c = card({ _h: { user: { name: "Anna" } }, _c: {}, _api: async () => { calls++; }, _ingressBase: async () => { calls++; } });
await c._deviceConfirm(); await c._deviceConfirm();
const nobody = card({ _h: { user: {} }, _c: {} });
localStorage.setItem("fooodie_person:Ben", "fp_other");
await nobody._deviceConfirm();                                    // no HA user known yet: nothing to do
console.log(JSON.stringify({ calls, left: Object.keys(store).sort(), key: c._personKey() || null }));
""")
        self.assertEqual(r["calls"], 0)
        self.assertEqual(r["left"], ["fooodie_key_header:fooodie_get", "fooodie_person:Ben"])
        self.assertIsNone(r["key"])

    def test_unreadable_entries_can_be_removed(self):
        """A lost key: the sidebar lists such entries without text, each with Remove – the way out the log names."""
        r = run(r"""
const removed = [];
globalThis.T = (t) => t;
const el = (tag, cls, text) => ({ tag, cls, text, kids: [], append(...k) { this.kids.push(...k); } });
const c = card({ _el: el, _button: (label, act) => ({ label, act }),
  _run: async (f) => f(), _api: async (p, d) => { removed.push([p, d.id, d.unreadable]); return { owned: [], unreadable: [] }; } });
c._prefs({ owned: [{ id: 1, kind: "allergy", value: "Nüsse" }], unreadable: [{ id: 7, kind: "allergy" }, { id: 8, kind: "dislike" }] });
let again = null;
const lines = c._unreadableLines("allergy", (owned) => { again = owned; });
await lines[0].kids[1].act();
console.log(JSON.stringify({ n: lines.length, text: lines[0].kids[0].text, removed, again, left: c._vu, vl: c._vl }));
""")
        self.assertEqual(r["n"], 1)                                      # only this list's
        self.assertIn("not readable", r["text"])
        self.assertEqual(r["removed"], [["preferences/away", 7, True]])      # only while still unreadable
        self.assertEqual((r["again"], r["left"], r["vl"]), ([], [], []))  # drawn again from the answer

    def test_a_refused_key_that_arrived_stays_in_the_header(self):
        """No access for this person (key did arrive): no second try, the key never goes into the address."""
        for answer in ({"status": 200, "content": {"error": "no access", "failed": 403, "key_header": True}},
                       {"status": 403, "content": {"error": "no access"}}):
            r = run(API % (json.dumps([answer]), "true"))
            self.assertEqual(r["error"], "no access")
            self.assertEqual(len(r["paths"]), 1)
            self.assertNotIn("key=", r["paths"][0])
            self.assertEqual(r["header"], "1")

    def test_without_header_a_refusal_is_reported_once(self):
        r = run(API % (json.dumps([{"status": 200, "content": {"error": "denied", "failed": 403}}]), "false"))
        self.assertEqual(r["error"], "denied")
        self.assertEqual(len(r["paths"]), 1)

    def test_other_errors_keep_the_header(self):
        r = run(API % (json.dumps([{"status": 200, "content": {"error": "boom", "failed": 500}}]), "true"))
        self.assertEqual(r["error"], "boom")
        self.assertEqual(r["header"], "1")


if __name__ == "__main__":
    unittest.main()


class Speed(unittest.TestCase):
    """Startup: only the translation this person sees is fetched; the pantry's stock only when the pantry is on."""

    def setUp(self):
        if not NODE:
            self.skipTest("node not installed")

    def test_only_the_needed_translation_is_fetched(self):
        r = run(r"""
const out = {};
for (const [name, ha, own, langs] of [["fr", "fr", null, []], ["de", "de", null, []], ["own", "fr", "pt", ["pt"]],
                                     ["unknown", "xx", null, []], ["en", "en", null, []]]) {
  delete window.__fooodieTr; delete window.__fooodieRemembered; localStorage.removeItem("fooodie_language");
  if (own) localStorage.setItem("fooodie_language", JSON.stringify(own));
  const asked = [];
  const c = card({ _h: { locale: { language: ha } }, _status: { languages: langs }, _render() {}, _load() {},
    _api: async (p) => { asked.push(p); return { texts: { Hi: "Salut" } }; } });
  await c._trLoad();
  const again = asked.length; await c._trLoad(); const fresh = asked.length; await c._trLoad(true);
  out[name] = { asked, again, fresh, all: window.__fooodieLanguages };
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r["fr"]["asked"][:1], ["language/fr"])             # one file, not all of them
        self.assertEqual((r["fr"]["again"], r["fr"]["fresh"]), (1, 1))      # kept …
        self.assertEqual(r["fr"]["asked"], ["language/fr", "language/fr"])   # … and fetched again when asked to
        self.assertEqual(r["de"]["asked"], [])                               # built in
        self.assertEqual(r["en"]["asked"], [])
        self.assertEqual(r["unknown"]["asked"], [])                          # not offered: English
        self.assertEqual(r["own"]["asked"][:1], ["language/pt"])             # the AI-translated one this person picked
        self.assertIn("pt", r["own"]["all"])                                 # offered in the language list

    def test_the_stock_is_not_asked_with_the_pantry_off(self):
        r = run(r"""
const out = {};
for (const pantry of [false, true]) {
  const asked = [];
  const c = card({ _h: {}, _c: {}, _status: { pantry: false }, _days: () => 7, _render() {}, _deviceConfirm: async () => {},
    _trLoad: async () => {}, _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {},
    _api: async (p) => { asked.push(p.split("?")[0]); return p === "status" ? { pantry } : {}; } });
  await c._load();
  out[pantry] = { asked, stock: c._pantry };
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r["false"], {"asked": ["plan", "status"], "stock": None})
        self.assertEqual(r["true"]["asked"], ["plan", "status", "stock"])  # switched on meanwhile: asked after the status
        self.assertEqual(r["true"]["stock"], {})

    def test_switching_fetches_the_new_language_first(self):
        r = run(r"""
const out = [];
for (const [code, fails] of [["it", false], ["it", false], ["nl", true], ["de", false]]) {
  const asked = []; let shown = null;
  const c = card({ _mem() {}, _load: async () => {}, _render() { shown = shown || T("Hi"); },
    _api: async (p) => { asked.push(p); if (fails) throw new Error("offline"); return { texts: { Hi: "Ciao" } }; } });
  await c._languageSwitch(code);
  out.push({ asked, shown });
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r[0], {"asked": ["language/it"], "shown": "Ciao"})   # drawn already in the new language
        self.assertEqual(r[1]["asked"], [])                                   # already there
        self.assertEqual(r[2], {"asked": ["language/nl"], "shown": "Hi"})     # not reachable: English for now
        self.assertEqual(r[3]["asked"], [])                                   # built in

    def test_a_later_pick_wins_over_an_earlier_slower_one(self):
        r = run(r"""
let release; const slow = new Promise((ok) => { release = ok; });
const loads = [];
const c = card({ _mem() {}, _render() {}, _load: async () => { loads.push(T("Hi")); },
  _api: async (p) => { if (p === "language/it") await slow; return { texts: { Hi: p } }; } });
const first = c._languageSwitch("it");
await c._languageSwitch("fr");
release(); await first;
console.log(JSON.stringify({ now: T("Hi"), loads }));
""")
        self.assertEqual(r, {"now": "language/fr", "loads": ["language/fr"]})   # French texts shown, Italian ignored

    def test_a_pick_on_another_card_wins_too(self):
        r = run(r"""
let release; const slow = new Promise((ok) => { release = ok; });
const stubs = () => ({ _mem() {}, _render() {}, _load: async () => {},
  _api: async (p) => { if (p === "language/it") await slow; return { texts: { Hi: p } }; } });
const a = card(stubs()), b = card(stubs());
const first = a._languageSwitch("it");
const second = await b._languageSwitch("fr");
release();
console.log(JSON.stringify({ first: await first, second, now: T("Hi") }));
""")
        self.assertEqual(r, {"first": False, "second": True, "now": "language/fr"})   # card A's late Italian is dropped

    def test_picking_the_shown_language_again_cancels_a_pending_switch(self):
        r = run(r"""
let release; const slow = new Promise((ok) => { release = ok; });
const mem = [];
const c = card({ _mem: (n, v) => mem.push(v), _render() {}, _load: async () => {},
  _api: async () => { await slow; return { texts: { Hi: "Ciao" } }; } });
const before = T("Hi");
const first = c._languageSwitch("it");
const back = await c._languageSwitch(before === "Hi" ? "en" : "de");
release();
console.log(JSON.stringify({ first: await first, back, mem, now: T("Hi") === before }));
""")
        self.assertEqual(r["mem"][0], "it")
        self.assertEqual((r["first"], r["back"], r["now"]), (False, True, True))    # stays in the shown language

    def test_help_is_drawn_again_only_after_the_last_pick_in_another_language(self):
        r = run(r"""
const out = [];
const shownNow = T("Hi") === "Hi" ? "en" : "de";
for (const [pick, connected, last] of [[shownNow, true, true], ["fr", false, true], ["it", true, false], ["es", true, true]]) {
  let change = null; const shown = [];
  const sel = { title: "", value: "", isConnected: connected, setAttribute() {}, append() {},
    addEventListener: (ev, fn) => { change = fn; } };
  const c = card({ _gselect: () => sel, _el: () => ({ dataset: {} }), _show: (k) => shown.push(k),
    _mem() {}, _render() {}, _load: async () => { if (!last) window.__fooodieLangTicket++; },
    _api: async (p) => ({ texts: { Hi: p } }) });
  c._languageButton();
  sel.value = pick; change(); await new Promise((ok) => setTimeout(ok, 0));
  out.push(shown.length);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [0, 0, 0, 1])     # same language / picker gone / a later pick came / switched: Help again

    def test_going_back_to_an_applied_language_redraws_help_drawn_in_another_one(self):
        r = run(r"""
let release; const slow = new Promise((ok) => { release = ok; });
const other = T("Hi") === "Hi" ? "de" : "en";
let change = null; const shown = [];
const sel = { title: "", value: "", isConnected: true, setAttribute() {}, append() {}, addEventListener: (ev, fn) => { change = fn; } };
const c = card({ _gselect: () => sel, _el: () => ({ dataset: {} }), _show: (k) => shown.push(k),
  _mem() {}, _render() {}, _load: () => slow, _api: async (p) => { await slow; return { texts: {} }; } });
c._languageButton();                                    // Help drawn in the shown language
sel.value = other; change(); await new Promise((ok) => setTimeout(ok, 0));       // applied, still loading
sel.value = "fr"; change(); await new Promise((ok) => setTimeout(ok, 0));        // fetching
sel.value = other; change(); await new Promise((ok) => setTimeout(ok, 0));       // back again
release(); await new Promise((ok) => setTimeout(ok, 0));
console.log(JSON.stringify(shown));
""")
        self.assertEqual(r, ["admin"])                  # drawn again once, in the final language

    def test_a_remembered_language_that_arrives_later_is_loaded(self):
        r = run(r"""
const out = [];
for (const lang of ["fr", "en", null]) {
  delete window.__fooodieTr; window.__fooodieRemembered = {};
  let loads = 0;
  const c = card({ _h: {}, _render() {}, _load() {}, _levelOpen: () => false, _trLoad: async () => { loads++; } });
  c._rememberApply();                                   // shown in English so far
  window.__fooodieRemembered = lang ? { language: lang } : {};
  c._rememberApply();                                   // the remembered choice arrives
  out.push(loads);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [1, 0, 0])                                   # only a translated one needs its texts first


IMAGES = r"""
let observer = null;
const observers = [];
globalThis.IntersectionObserver = class { constructor(fn, o) { this.fn = fn; this.o = o; this.seen = new Set(); observer = this; observers.push(this); }
  observe(el) { this.seen.add(el); } unobserve(el) { this.seen.delete(el); } disconnect() { this.seen.clear(); this.off = true; }
  show(el, on = true) { this.fn([{ target: el, isIntersecting: on }]); } };
const asked = [];
globalThis.location = { protocol: "https:" };
const c = card({ _c: {}, _images: {}, _api: async (p) => { asked.push(p); return { image: "data:" + p }; } });
const img = () => ({ src: "", isConnected: true, remove() { this.gone = true; } });
const tick = () => new Promise((ok) => setImmediate(ok));
const timers = []; globalThis.setTimeout = (fn, ms) => { timers.push([fn, ms]); return timers.length; };
"""


@unittest.skipUnless(NODE, "node not installed")
class Images(unittest.TestCase):
    def test_a_picture_is_fetched_only_when_it_comes_near_the_screen(self):
        r = run(IMAGES + r"""
const a = img(), b = img();
c._image(1, a, false, 1); c._image(2, b, false, 1);
await tick();
const before = asked.slice();
observer.show(a, false); await tick();                  // still far away
const far = asked.slice();
observer.show(a); await tick();
observer.show(a); await tick();                         // a second report changes nothing
const again = img(); c._image(1, again, false, 1); observer.show(again); await tick();   // known already: no new fetch
console.log(JSON.stringify({ before, far, asked, a: a.src, b: b.src, again: again.src, watching: observer.seen.size,
  margin: observer.o.rootMargin }));
""")
        self.assertEqual((r["before"], r["far"]), ([], []))
        self.assertEqual(r["asked"], ["image64/1"])
        self.assertEqual((r["a"], r["b"], r["again"]), ("data:image64/1", "", "data:image64/1"))
        self.assertEqual((r["watching"], r["margin"]), (1, "400px"))     # only b is still waited for

    def test_pictures_of_a_view_drawn_again_are_let_go(self):
        r = run(IMAGES + r"""
const sweep = () => timers.shift()[0]();
const built = [];
for (let n = 0; n < 200; n++) { const x = img(); x.isConnected = false; c._image(n, x, false, 1); built.push(x); }  // a list being built
const old = img(); c._image(500, old, false, 1);
const first = timers.length;                              // one sweep planned, none ran while building
for (const x of built) x.isConnected = true;              // the list is on the page now
old.isConnected = false;                                  // this view was drawn again
sweep(); const afterOne = observer.seen.has(old);
sweep(); const afterTwo = observer.seen.has(old);
for (const x of built) observer.show(x);
await new Promise((ok) => setImmediate(ok)); sweep();
console.log(JSON.stringify({ first, afterOne, afterTwo, loaded: built.filter((x) => x.src).length, fn: "__fooodieSeen" in old,
  ms: timers.length ? timers[0][1] : null, rest: observer.seen.size }));
""")
        self.assertEqual((r["first"], r["afterOne"], r["afterTwo"], r["fn"]), (1, True, False, True))    # gone at the second sweep, fn kept
        self.assertEqual(r["loaded"], 200)                                     # every picture of the built list still loads
        self.assertEqual((r["ms"], r["rest"]), (None, 0))                      # nothing left to watch: no further sweep

    def test_a_late_report_of_a_box_the_picture_left_loads_nothing(self):
        r = run(IMAGES + r"""
globalThis.getComputedStyle = (x) => x.style;
const box = () => ({ style: { overflowY: "auto", overflowX: "visible" }, parentElement: null, scrollHeight: 900, clientHeight: 300,
  scrollWidth: 300, clientWidth: 300 });
const one = box(), two = box();
const pic = Object.assign(img(), { parentElement: one });
c._image(1, pic, false, 1);
const oneIo = observers.find((o) => o.o.root === one), page = observers[0];
page.show(one);                                                                // the first box is near the screen
pic.__fooodieBox = two;                                                        // moved meanwhile (the sweep gave it its new box)
oneIo.show(pic); await tick();                                                 // a report queued before the move
console.log(JSON.stringify({ asked, src: pic.src }));
""")
        self.assertEqual(r, {"asked": [], "src": ""})

    def test_a_picture_in_a_scrolling_box_comes_when_it_and_its_box_are_near(self):
        r = run(IMAGES + r"""
const frames = []; globalThis.requestAnimationFrame = (fn) => { frames.push(fn); return frames.length; };
globalThis.getComputedStyle = (x) => x.style;
const box = (overflow, parentElement = null, scrolls = true, x = "visible") => ({ style: { overflowY: overflow, overflowX: x },
  parentElement, scrollHeight: scrolls ? 900 : 300, clientHeight: 300, scrollWidth: 300, clientWidth: 300 });
const page = box("visible");
const shadow = { host: box("visible", page) };                                 // the card's shadow root
const grown = box("auto", null, false);                                        // a card grown to its content: no scrolling
grown.parentNode = shadow;
const list = box("auto", grown);
const row = Object.assign(box("hidden", page, false, "auto"), { scrollWidth: 900 });   // a row that scrolls sideways
const at = (parent) => Object.assign(img(), { parentElement: parent });
const overlay = Object.assign(box("hidden", list, false), { style: { overflowY: "hidden", overflowX: "hidden", position: "fixed" } });
const swipe = at(overlay);                                                     // a fixed overlay inside the scrolling list
const a = at(list), b = at(list), top = at(grown), later = at(list), dropped = at(list), never = at(list), side = at(row);
c._image(1, a, false, 1); c._image(2, b, false, 1); c._image(3, top, false, 1); c._image(7, side, false, 1); c._image(8, swipe, false, 1);
const pageIo = observers[0], listIo = observers.find((o) => o.o.root === list), rowIo = observers.find((o) => o.o.root === row);
const start = { boxes: observers.filter((o) => o.o.root === list).length, margin: listIo.o.rootMargin, sameBox: listIo.seen.has(b),
  topOnPage: pageIo.seen.has(top) && pageIo.seen.has(swipe), boxesOnPage: pageIo.seen.has(list) && pageIo.seen.has(row), side: rowIo.seen.has(side) };
listIo.show(a); await tick(); const boxFar = asked.length;                     // near in its list, the list far below
pageIo.show(list); await tick(); const boxNear = asked.slice();                // the list comes near: a comes
pageIo.show(list, false); listIo.show(b); await tick(); const bFar = asked.length;
pageIo.show(list); await tick(); const bNear = asked.length;
pageIo.show(row); rowIo.show(side); await tick();                              // the last picture of the row: its observer goes
const rowGone = rowIo.off === true && !pageIo.seen.has(row) && !window.__fooodieSeen.boxes.has(row);
for (const x of [later, dropped, never]) x.isConnected = false;               // a list still being built
c._image(4, later, false, 1); c._image(5, dropped, false, 1); c._image(6, never, false, 1);
const waitedOnPage = [later, dropped, never].every((x) => pageIo.seen.has(x));
const planned = frames.length;
later.isConnected = true;                                                      // attached now
top.parentElement = list;                                                      // moved into the list's box
timers.shift()[0](); timers.shift()[0]();                                       // two sweeps: dropped is let go, top gets its box
frames.shift()();
const now = observers.filter((o) => o.o.root === list).at(-1);                 // the list's first observer went with b
const moved = listIo.off && now.seen.has(later) && !pageIo.seen.has(later) && now.seen.has(top) && !pageIo.seen.has(top);
for (let n = 0; n < 40 && frames.length; n++) frames.shift()();                 // nothing left waiting: no further frame
console.log(JSON.stringify({ ...start, boxFar, boxNear, bFar, bNear, rowGone, waitedOnPage, planned, moved,
  droppedGone: !pageIo.seen.has(dropped), frames: frames.length, waiting: window.__fooodieSeen.waiting.size, a: a.src }));
""")
        self.assertEqual((r["boxes"], r["margin"], r["sameBox"], r["topOnPage"], r["boxesOnPage"], r["side"]),
                         (1, "400px", True, True, True, True))
        self.assertEqual((r["boxFar"], r["boxNear"], r["a"]), (0, ["image64/1"], "data:image64/1"))
        self.assertEqual((r["bFar"], r["bNear"], r["rowGone"]), (1, 2, True))   # b waits for its list to be near again
        self.assertEqual((r["waitedOnPage"], r["planned"], r["moved"], r["droppedGone"]), (True, 1, True, True))
        self.assertEqual((r["frames"], r["waiting"]), (0, 0))                      # no frame keeps running

    def test_a_picture_whose_list_never_comes_stops_being_looked_for_after_30_frames(self):
        r = run(IMAGES + r"""
const frames = []; globalThis.requestAnimationFrame = (fn) => { frames.push(fn); return frames.length; };
globalThis.getComputedStyle = (x) => x.style;
const never = Object.assign(img(), { isConnected: false });                    // its list is never attached
c._image(9, never, false, 1);
let ran = 0;
for (let n = 0; n < 40 && frames.length; n++) { frames.shift()(); ran++; }
console.log(JSON.stringify({ ran, left: frames.length, waiting: window.__fooodieSeen.waiting.size,
  watched: observers[0].seen.has(never) }));
""")
        self.assertEqual((r["ran"], r["left"], r["waiting"]), (30, 0, 0))       # without the cap frames would keep coming
        self.assertTrue(r["watched"])                                             # it still waits with the page's observer

    def test_pictures_of_a_card_that_comes_back_are_waited_for_again(self):
        r = run(IMAGES + r"""
const sweep = () => timers.shift()[0]();
const away = img(), done = img(), other = img();
c._image(1, away, false, 1); c._image(2, done, false, 1); c._image(3, other, false, 1);
observer.show(done); await tick();                                             // done is loaded already
away.isConnected = false; sweep(); sweep();                                     // the card was in another view for a minute
const letGo = !observer.seen.has(away);
globalThis.setInterval = () => 1; globalThis.addEventListener = () => {};
c.shadowRoot = { querySelectorAll: () => [away, done, other] };
away.isConnected = true; c.connectedCallback();                                // back on the page
const again = observer.seen.has(away);
observer.show(away); await tick();
console.log(JSON.stringify({ letGo, again, src: away.src, asked, watched: [...window.__fooodieSeen.watched].length }));
""")
        self.assertEqual((r["letGo"], r["again"], r["src"]), (True, True, "data:image64/1"))
        self.assertEqual((r["asked"], r["watched"]), (["image64/2", "image64/1"], 1))   # done not again; other still waited for

    def test_without_an_observer_pictures_come_at_once(self):
        r = run(r"""
const asked = [];
globalThis.location = { protocol: "https:" };
const c = card({ _c: {}, _images: {}, _api: async (p) => { asked.push(p); return { image: "x" }; } });
const el = { src: "" };
c._image(5, el, true, 2); await new Promise((ok) => setTimeout(ok, 0));
console.log(JSON.stringify({ asked, src: el.src }));
""")
        self.assertEqual(r, {"asked": ["image64/5"], "src": "x"})


INGRESS = r"""
const cfg = %s;
const calls = [];
globalThis.document = { cookie: "" }; globalThis.location = { protocol: "http:" };
const h = { panels: cfg.custom ? { a: { component_name: "custom", config: { ingress: "6f55c9f0_fooodie" } } }
  : { a: { component_name: "app", config: { addon: "6f55c9f0_fooodie" } } }, callWS: async (m) => {
  calls.push(m.type === "supervisor/api" ? m.endpoint : m.type);
  if (m.type.startsWith("supervisor/ingress/") && cfg.older) throw new Error("Unknown command.");
  if (m.type === "supervisor/api" && cfg.denied) throw new Error("Unauthorized");
  if (m.type === "supervisor/ingress/info" || (m.endpoint || "").endsWith("/info")) return { ingress_url: "/api/hassio_ingress/abc/" };
  if (m.type === "supervisor/ingress/session" || m.endpoint === "/ingress/session") return { session: "s" + calls.length };
  return null;                                               // validate_session: valid
} };
const c = card({ _h: h, _c: {} });
const first = await c._ingressBase();
window.__fooodieIngress.checked = 0;                         // four minutes later: checked again
const again = await c._ingressBase();
console.log(JSON.stringify({ first, again, calls, session: window.__fooodieIngress.session }));
"""


@unittest.skipUnless(NODE, "node not installed")
class IngressBeforeHA202611(unittest.TestCase):
    def test_current_home_assistant_uses_the_ingress_commands(self):
        r = run(INGRESS % json.dumps({}))
        self.assertEqual(r["first"], "/api/hassio_ingress/abc/")
        self.assertEqual(r["calls"], ["supervisor/ingress/info", "supervisor/ingress/session", "supervisor/ingress/validate_session"])

    def test_older_home_assistant_falls_back_to_supervisor_api(self):
        r = run(INGRESS % json.dumps({"older": True, "custom": True}))
        self.assertEqual((r["first"], r["again"]), ("/api/hassio_ingress/abc/", "/api/hassio_ingress/abc/"))
        self.assertEqual(r["calls"], ["supervisor/ingress/info", "/addons/6f55c9f0_fooodie/info", "supervisor/ingress/session",
                                      "/ingress/session", "supervisor/ingress/validate_session", "/ingress/validate_session"])

    def test_both_ways_refused_the_card_uses_the_rest_commands(self):
        r = run(INGRESS % json.dumps({"older": True, "denied": True}))
        self.assertEqual((r["first"], r["again"]), (None, None))


GATEWAY = r"""
const result = [];
const plainTimeout = globalThis.setTimeout;
for (const [statuses, post] of %s) {
  const seen = []; const pauses = []; let renewals = 0;
  globalThis.setTimeout = (fn, ms) => { if (ms === 2000) { pauses.push(ms); fn(); return 0; } return plainTimeout(fn, ms); };
  globalThis.fetch = async (url, o) => {
    const status = statuses[seen.length]; seen.push(o && o.method ? "POST" : "GET");
    return { ok: status === 200, status, json: async () => (status === 200 ? { fine: true } : { error: "e" + status }) };
  };
  const c = card({ _h: {}, _c: {}, _ingressBase: async (renew) => { if (renew) renewals++; return "/api/hassio_ingress/abc/"; } });
  let answer;
  try { answer = await c._api("plan", post ? { x: 1 } : undefined); } catch (e) { answer = e.message; }
  globalThis.setTimeout = plainTimeout;
  result.push({ answer, seen, pauses: pauses.length, renewals });
}
console.log(JSON.stringify(result));
"""


@unittest.skipUnless(NODE, "node not installed")
class IngressGateway(unittest.TestCase):
    def test_a_read_is_asked_once_more_when_the_proxy_does_not_reach_the_app(self):
        r = run(GATEWAY % json.dumps([[[502, 200], False], [[503, 504], False], [[502], True], [[500], False], [[401, 200], True]]))
        self.assertEqual(r[0], {"answer": {"fine": True}, "seen": ["GET", "GET"], "pauses": 1, "renewals": 1})
        self.assertEqual(r[1], {"answer": "e504", "seen": ["GET", "GET"], "pauses": 1, "renewals": 1})     # only once
        self.assertEqual(r[2], {"answer": "e502", "seen": ["POST"], "pauses": 0, "renewals": 0})          # a write: never again
        self.assertEqual(r[3], {"answer": "e500", "seen": ["GET"], "pauses": 0, "renewals": 0})           # Fooodie's own error
        self.assertEqual(r[4], {"answer": {"fine": True}, "seen": ["POST", "POST"], "pauses": 0, "renewals": 1})  # 401 as before


SCALE_TEXT = r"""
const c = card({});
console.log(JSON.stringify(%s.map(([text, f, ing]) => c._scaleText(text, f, ing))));
"""
ING = ["500 g Mehl", "3 Eier", "2 EL Öl", "1,5 l Wasser", "2 Zehen Knoblauch"]
EN = ["flour", "water", "oil", "salt", "mushrooms", "bread", "milk", "Milch", "tomatoes"]
SCALED = [   # step text, factor, ingredient list -> as shown: only amounts of a listed ingredient change
    ("200 g Mehl und 2 EL Öl verrühren, 20 Minuten bei 180 °C backen.", 2, ING,
     "400 g Mehl und 4 EL Öl verrühren, 20 Minuten bei 180 °C backen."),
    ("3 Eier, 3 cm Stücke, Stufe 2, 1,5 l Wasser, 2-3 Zehen Knoblauch", 2, ING,
     "6 Eier, 3 cm Stücke, Stufe 2, 3 l Wasser, 4–6 Zehen Knoblauch"),
    ("200 g Mehl", 1, ING, "200 g Mehl"),
    ("200 g Mehl", 0.5, ING, "100 g Mehl"),
    ("0.1 g Mehl", 0.5, ING, "0,05 g Mehl"),
    ("0.1 g Mehl", 0.025, ING, "0,003 g Mehl"),
    ("200 g Mehl, 2 EL Zucker", 2, [], "200 g Mehl, 2 EL Zucker"),                   # nothing listed: nothing changes
    ("200 g Mehl", 2, None, "200 g Mehl"),
    ("1 Ei, 3 cm Ingwer, 2 eggs", 2, ["1 Ei", "1 cm Ingwer", "2 eggs"], "2 Ei, 3 cm Ingwer, 4 eggs"),
    ("Beat 1 egg, 1 Ei, mit 2 Eiern", 2, ["2 eggs", "3 Eier"], "Beat 2 egg, 2 Ei, mit 4 Eiern"),
    ("20 Minuten köcheln", 2, ["200 g Reis (Kochzeit 10 Minuten)"], "20 Minuten köcheln"),
    ("Cocer 20 minutos", 2, ["200 g arroz (cocción 10 minutos)"], "Cocer 20 minutos"),
    ("Roer 30 seconden de melk, 2 giorni di riposo", 2, ["200 ml melk", "riposo"], "Roer 30 seconden de melk, 2 giorni di riposo"),
    ("In 4 große Stücke, 3 Kartoffeln", 2, ["2 große Kartoffeln"], "In 4 große Stücke, 6 Kartoffeln"),
    ("Gas mark 4 and 2 Minuten anbraten, 1 egg", 2, ["salt and pepper", "2 Minutensteaks", "1 egg"],
     "Gas mark 4 and 2 Minuten anbraten, 2 egg"),
    ("1 to 2 cups flour; 500 g 2:1 Gelierzucker; 1⁄2 cup flour", 2, EN + ["500 g Gelierzucker 2:1"],
     "2–4 cups flour; 500 g 2:1 Gelierzucker; 1⁄2 cup flour"),   # a ratio between: left as is
    ("Add 1 tablespoon oil, 2 teaspoons salt", 2, EN, "Add 2 tablespoon oil, 4 teaspoons salt"),
    ("Add 1 cup sugar, 1 cup flour", 2, ["2 cups flour"], "Add 1 cup sugar, 2 cup flour"),
    ("2 EL Öl " + "x" * 6000 + " 2 EL Öl", 2, ING, "4 EL Öl " + "x" * 6000 + " 2 EL Öl"),     # long: the end is kept as it is
    ("0.125 l Milch, 1.000 g Mehl, 1.125 l Wasser", 2, ING + EN, "¼ l Milch, 1.000 g Mehl, 1.125 l Wasser"),   # 1.000: which?
    ("Add 1,000 g flour, 1,5 l water", 2, EN, "Add 1,000 g flour, 3 l water"),           # 1,000: a thousand or one?
    ("0,125 l Milch, beat 3 large eggs", 2, EN + ["3 large eggs"], "¼ l Milch, beat 6 large eggs"),
    ("Add 1 onion. Ingwer in 4 große Stücke, dann 4 Stücke", 2, ["2 onions", "1 Stück Ingwer"],
     "Add 2 onion. Ingwer in 4 große Stücke, dann 4 Stücke"),
    ("Teig in 12 Scheiben schneiden, 2 Scheiben Brot zugeben", 2, ["4 Scheiben Brot"],
     "Teig in 12 Scheiben schneiden, 4 Scheiben Brot zugeben"),
    ("In 2 Formen auf 2 Blechen, zu 12 Kugeln formen, 1 Würfel Hefe", 2,
     ["Butter für die Form", "Fett (für das Blech)", "1 Kugel Mozzarella", "1 Würfel Hefe"],
     "In 2 Formen auf 2 Blechen, zu 12 Kugeln formen, 2 Würfel Hefe"),
    ("Shape into 50 g balls, je 30 g flour, add 50 g flour", 2, EN, "Shape into 50 g balls, je 30 g flour, add 100 g flour"),
    ("Add 200 g sliced mushrooms, 200 g cubes of tofu", 2, EN + ["tofu"], "Add 400 g sliced mushrooms, 400 g cubes of tofu"),
    ("Add 100g/3.5oz flour, 1/2 cup water", 2, EN, "Add 200g/7oz flour, 1 cup water"),
    ("Add 100 g / 3.5 oz flour", 2, EN, "Add 200 g / 7 oz flour"),
    ("Shape 50g/2oz balls, add 1 L water", 2, ["1 L water"], "Shape 50g/2oz balls, add 2 L water"),
    ("Heat 200 g flour in a 2 l saucepan with water, place 2 eggs in pan", 2, EN + ["2 eggs"],
     "Heat 400 g flour in a 2 l saucepan with water, place 4 eggs in pan"),
    ("200 g Marzipan, add 2 cans of 400 g tomatoes, 1 Dose à 400 g Tomaten", 2, EN + ["200 g Marzipan", "Tomaten"],
     "400 g Marzipan, add 4 cans of 400 g tomatoes, 2 Dose à 400 g Tomaten"),
    ("Balls of 50 g each flour. 40 g pro Stück Mehl. Add 2 cups each of flour", 2, EN + ING,
     "Balls of 50 g each flour. 40 g pro Stück Mehl. Add 4 cups each of flour"),
    ("Toast 2 slices of bread, cut into 2 slices", 2, ["2 slices of bread"], "Toast 4 slices of bread, cut into 2 slices"),
    ("Aus Schritt 1 Hähnchen, 200 g Hähnchenbrust", 2, ["500 g Hähnchenbrust"], "Aus Schritt 1 Hähnchen, 400 g Hähnchenbrust"),
    ("Mehl Type 405 Mehl, type 00 flour, 200 grams flour", 2, ["500 g Mehl", "500 g flour"],
     "Mehl Type 405 Mehl, type 00 flour, 400 grams flour"),
    ("Teig in 12 Würfel schneiden, 1 Würfel Hefe", 2, ["1 Würfel Hefe", "500 g Mehl"], "Teig in 12 Würfel schneiden, 2 Würfel Hefe"),
]
OTHER = ["butter", "pasta", "salt to taste", "water", "pork", "Fleisch", "2 eggs", "3 Eier", "Öl zum Frittieren",
         "butter, at room temperature", "2 x 400 g tomatoes", "Hackfleisch", "100 g Mandeln", "1 red onion", "200 ml cream",
         "2 tbsp olive oil", "50 g brown sugar", "chicken breast", "500 g all-purpose flour", "2 cloves garlic", "3 Tomaten",
         "200 g Frischkäse", "Rindfleisch", "1 can of chopped tomatoes", "flour", "Salz", "Mehl", "200 g Parmesan gerieben",
         "200 g Weizenmehl Type 405", "2 Hühnereier Größe M", "500 g azúcar", "200 ml Milch", "2 huevos", "2 oeufs", "2 uova",
         "2 eieren", "4 EL Olivenöl", "100 g d’huile", "flour", "water", "harina", "aceite", "## Cake tins", "100 g Scheibenkäse",
         "2 tbsp oil", "200 g chocolate", "chicken", "Schokolade", "chocolat", "cioccolato", "chocolade"]
SCALED += [(t, 2, OTHER, want) for t, want in [            # an amount of a listed ingredient right after the number only
    ("Bake at 180 degrees until the butter browns.", None), ("Cook pasta 8 to 10 mins in salted water.", None),
    ("Mit 2 Gabeln das Fleisch zerpflücken.", None), ("Use 2 forks to shred the pork", None),
    ("1 egg per person, 1 egg at a time, top each with 1 egg", None), ("Die Pommes in 2 Portionen frittieren.", None),
    ("Add 2 ladles to the pan, let rest 2 h at room temperature", None), ("Add the 2 remaining eggs", None),
    ("Form 8 Frikadellen aus dem Hackfleisch", None), ("2 x 400 g tomatoes", "4 x 400 g tomatoes"),
    ("Add 2 cloves of garlic", "Add 4 cloves of garlic"),
    ("Add 1 500 g pasta, 1 Tomate würfeln", "Add 1 500 g pasta, 2 Tomate würfeln"),
    ("200 g Frischkäse, add 2 tbsp. olive oil", "400 g Frischkäse, add 4 tbsp. olive oil"),
    ("Use 50 g butter for each serving, 1.250 kg Rindfleisch", None),         # per serving; 1.250: ambiguous in a text
    ("Use 2 g salt per 100 g flour. Add a 400 g can of chopped tomatoes.", None),
    ("2 g Salz pro 100 g Mehl, 1 g salt for every 100 g flour, 2 g salt for each 100 g flour", None),
    ("Pro Person 1 Ei, per serving 2 eggs", None),
    ("1 Ei je Person, 30 s Milch aufschäumen", None),
    ("Use 10 g salt per litre of water, 10 g Salz je Liter", None), ("Add 10 g salt", "Add 20 g salt"),
    ("Añadir 1 huevo por persona, 1 oeuf par personne, 1 uovo a persona, 1 ei per persoon", None), ("Añadir 1 huevo", "Añadir 2 huevo"),
    ("Add 2 Tbsp olive oil", "Add 4 Tbsp olive oil"),
    ("2 EL Öl erhitzen, 1 EL Olivenöl, 100 g Mehl", "4 EL Öl erhitzen, 2 EL Olivenöl, 200 g Mehl"),
    ("Add 2 Tbsp. olive oil, 2 or 4 eggs, ajouter 100 g d’huile", "Add 4 Tbsp. olive oil, 4 or 8 eggs, ajouter 200 g d’huile"),
    ("Aggiungere 1 uovo, voeg 1 ei toe, add 100 g or 200 g flour", "Aggiungere 2 uovo, voeg 2 ei toe, add 100 g or 200 g flour"),
    ("Add 100 g–200 g flour, ⅔ del azúcar", None), ("Add 100–200 g flour", "Add 200–400 g flour"),
    ("100 g Parmesan einrühren, 200 g Weizenmehl, 2 Hühnereier", "200 g Parmesan einrühren, 400 g Weizenmehl, 4 Hühnereier"),
    ("Add 2 × 400 g tomatoes, 100 g of the butter, ½ the butter", "Add 4 × 400 g tomatoes, 200 g of the butter, ½ the butter"),
    ("Add 2 cans containing 400 g tomatoes", "Add 4 cans containing 400 g tomatoes"),
    ("Use a 2 : 1 flour to water ratio", None),
    ("Add 1000 g / 2.205 lb flour", None),
    ("Bring 2 pots of water to a boil", None),
    ("Add 4 or 2 eggs", "Add 8 or 4 eggs"),
    ("Roll into 20 g chocolate balls, melt 200 g chocolate", "Roll into 20 g chocolate balls, melt 400 g chocolate"),
    ("Melt 200 g chocolate pieces", "Melt 400 g chocolate pieces"),
    ("Roll the dough into 20 g chocolate balls", None),
    ("Roll the chocolate and dough into 20 g chocolate balls", None),
    ("Roll the chocolate and flour into 20 g chocolate balls", None),
    ("Roll the dough and stir into 200 g chocolate pieces", "Roll the dough and stir into 400 g chocolate pieces"),
    ("Roll the chocolate and nuts into 20 g chocolate balls", None),
    ("Roll chocolate, dough and nuts into 20 g chocolate balls", None),
    ("Form a dough and add the sugar to 100 g butter cubes", "Form a dough and add the sugar to 200 g butter cubes"),
    ("Roll out the dough and add the butter to 200 g chocolate slices",
     "Roll out the dough and add the butter to 400 g chocolate slices"),
    ("Roll the flour and stir them into 200 g chocolate chunks",
     "Roll the flour and stir them into 400 g chocolate chunks"),
    ("Divide the dough and fold the flour into 200 g chocolate pieces",
     "Divide the dough and fold the flour into 400 g chocolate pieces"),
    ("Add the rolled oats and sugar to 100 g butter cubes", "Add the rolled oats and sugar to 200 g butter cubes"),
    ("Stir rolled oats and flour into 200 g chocolate chunks",
     "Stir rolled oats and flour into 400 g chocolate chunks"),
    ("Form balls and dip in 200 g chocolate pieces", "Form balls and dip in 400 g chocolate pieces"),
    ("Divide the dough and beat into 100 g butter pieces", "Divide the dough and beat into 200 g butter pieces"),
    ("Shape the mixture and coat in 100 g chocolate pieces", "Shape the mixture and coat in 200 g chocolate pieces"),
    ("Add 2 balls of 100 g chocolate", "Add 2 balls of 200 g chocolate"),
    ("Añadir 2 bolas de 100 g de chocolate", "Añadir 2 bolas de 200 g de chocolate"),
    ("Aggiungere 2 palline di 100 g di cioccolato", "Aggiungere 2 palline di 200 g di cioccolato"),
    ("Ajouter 2 boules de 100 g de chocolat", "Ajouter 2 boules de 200 g de chocolat"),
    ("Façonner en boulettes d’environ 20 g de chocolat", None),
    ("Formare palline da circa 20 g di cioccolato", None),
    ("Form balls of about 20 g chocolate", None),
    ("Die Form fetten und Schokolade zu 200 g Schokolade Stücken geben",
     "Die Form fetten und Schokolade zu 400 g Schokolade Stücken geben"),
    ("Rolle die Schokolade und den Teig zu 20 g Schokolade Kugeln", None),
    ("Rollen Sie die Schokolade und den Teig zu 20 g Schokolade Kugeln", None),
    ("Formen Sie Kugeln von 20 g Schokolade", None),
    ("Kugeln von 20 g Schokolade formen", None),
    ("Maak balletjes van 20 g chocolade", None),
    ("Haz bolas de 20 g de chocolate", None),
    ("Fai palline da circa 20 g di cioccolato", None),
    ("Die Schokolade und den Teig zu 20 g Schokolade Kugeln rollen", None),
    ("Façonner le chocolat et la pâte en boules de 20 g de chocolat", None),
    ("Forma el chocolate y la masa en bolas de 20 g de chocolate", None),
    ("Formare il cioccolato e l'impasto in palline da 20 g di cioccolato", None),
    ("Rol de chocolade en het deeg tot 20 g chocolade balletjes", None),
    ("Shape the base and put in 200 g chocolate pieces", "Shape the base and put in 400 g chocolate pieces"),
    ("Roll the dough and melt 200 g chocolate pieces", "Roll the dough and melt 400 g chocolate pieces"),
    ("Add 1 lb 8 oz chicken, use 2 parts flour to 1 part water", None),
    ("100 g Scheibenkäse, use a 2 to 1 flour to water ratio, use 2 g. Oil the pan.",
     "200 g Scheibenkäse, use a 2 to 1 flour to water ratio, use 2 g. Oil the pan."),
    ("Use 2 cake tins, beat 2‑3 eggs, 1.250 tablespoons olive oil", "Use 2 cake tins, beat 4–6 eggs, 1.250 tablespoons olive oil"),
    ("Añadir 200 gramos de harina, 2 cucharadas de aceite", "Añadir 400 gramos de harina, 4 cucharadas de aceite"),
    ("2 oder 3 Eier, 2 or 3 eggs", "4 oder 6 Eier, 4 or 6 eggs"), ("100 g gehackte Mandeln", "200 g gehackte Mandeln"),
    ("Heat oil to 180 degrees before adding pasta. Add ½ of the butter.", None),
    ("Allow 100 g pasta per person. Warm 2 saucepans.", None),
    ("Roast 2 red peppers.", None), ("Slice 2 red onions.", "Slice 4 red onions."),
    ("Add ½ the butter, ½ cup butter, 200 g all-purpose flour", "Add ½ the butter, 1 cup butter, 400 g all-purpose flour"),
    ("Add 30 percent cream, 2 tbsp olive oil, 50 g brown sugar, 200 g chicken breast",
     "Add 30 percent cream, 4 tbsp olive oil, 100 g brown sugar, 400 g chicken breast"),
]]
SCALED = [(t, f, z, t if want is None else want) for t, f, z, want in SCALED]


@unittest.skipUnless(NODE, "node not installed")
class CookingText(unittest.TestCase):
    def test_amounts_in_a_step_follow_the_servings_times_and_sizes_do_not(self):
        got = run(SCALE_TEXT % json.dumps([[t, f, z] for t, f, z, _ in SCALED], ensure_ascii=False))
        self.assertEqual(got, [want for *_, want in SCALED])

    def test_the_recipe_sheet_shows_the_same_amounts_as_the_card(self):
        numbers = ["0,0001", "0,01", "0,1", "0.125", "¼", "0,5", "⅔", "1 1/2", "3/4", "1/0", "1½", "2-3",
                   "1 1/16", "1 11 / 16", "1 15/16", "1 5/12", "1 14/15", "12 16/20", "2 8/10",
                   "2 or 4", "2 to 4", "2,5", "7", "45", "125", "1.000", "1.250", "ca. 200"]
        lines = [[number + unit, factor] for number in numbers
                 for unit in (" g Mehl", " kg Mehl", " cups flour", " Eier")
                 for factor in (0.25, 1 / 3, 0.5, 1, 1.5, 5 / 3, 2, 4)]
        got = run("""
const c = card({});
console.log(JSON.stringify(%s.map(([line, f]) => c._scale(line, f))));
""" % json.dumps(lines, ensure_ascii=False))
        self.assertEqual(got, [recipe_print.scale(line, f) for line, f in lines])

    def test_a_size_after_the_count_is_not_scaled(self):
        lines = ["1 14/15 oz can beans", "12 16/20 prawns", "2 1/16 kg flour", "1 15/16 oz can beans",
                 "1 15/16 cups flour", "1 15/16 oz flour", "1 15/16-oz steak"]
        steps = ["Add 1 14/15 oz can beans.", "Fry 12  16/20 prawns.", "Mix 2 1/16 kg flour."]
        got = run("""
const c = card({}), [lines, steps] = %s;
console.log(JSON.stringify([...lines.map((z) => c._scale(z, 2)), ...steps.map((t) => c._scaleText(t, 2, lines))]));
""" % json.dumps([lines, steps]))
        self.assertEqual(got, ["2 14/15 oz can beans", "24 16/20 prawns", "4,1 kg flour", "2 15/16 oz can beans",
                               "3,9 cups flour", "3,9 oz flour", "2 15/16-oz steak",
                               # in a step the size and its count stay as they are
                               "Add 1 14/15 oz can beans.", "Fry 12  16/20 prawns.", "Mix 4,1 kg flour."])


NEWS = r"""
const made = [];
globalThis.document = { createElement: (t) => ({ tag: t, children: [], append(...x) { this.children.push(...x); }, set className(v) {} }),
  createTextNode: (t) => t };
const c = card({ _api: async () => ({ version: "0.9.2.11", title: "kleine Korrekturen", items: [] }), _mem: () => {},
  _window: () => ({ append: (...x) => made.push(...x) }), _el: (t, k, text) => ({ t, k, text, append() {} }), _button: () => ({}) });
await c._f_news();
console.log(JSON.stringify(made.filter((x) => x.t === "h4").map((x) => x.text)));
"""


@unittest.skipUnless(NODE, "node not installed")
class News(unittest.TestCase):
    def test_the_heading_of_the_news_starts_with_a_capital_letter(self):
        self.assertEqual(run(NEWS), ["Kleine Korrekturen"])



RECIPE_STEPS = r"""
const c = card({});
console.log(JSON.stringify([
  c._recipeSteps({ view_steps: ["a", "b"], view_origin: [0, 0], view_components: [[], [{ name: "Teig", step: 0 }]] }).components,
  c._recipeSteps({ view_steps: ["a", "b"], view_origin: [0, 0], view_components: [[]] }).components,     // length differs
  c._recipeSteps({ view_steps: ["a"], view_origin: [0] }).components,                                    // older Fooodie
  c._recipeSteps({ steps: ["x", "y"] }).components,
]));
"""


@unittest.skipUnless(NODE, "node not installed")
class CookingComponents(unittest.TestCase):
    def test_components_come_with_the_steps_and_never_break_them(self):
        self.assertEqual(run(RECIPE_STEPS), [[[], [{"name": "Teig", "step": 0}]], [[], []], [[]], [[], []]])


RETAILER_UI = r"""
globalThis.confirm = () => true;
const made = [];
const el = (t, k, text) => ({ t, k, text, kids: [], append(...x) { this.kids.push(...x); made.push(...x); }, replaceChildren() { this.kids = []; } });
const calls = [];
const result = { retailer: "Picnic", left_out: 1, more: 2, items: [
  { text: "3 Eier", what: "Eier", amount: 3, check: false, state: "found" }, { text: "500 g Mehl", what: "Mehl", amount: 1, check: true, state: "found" },
  { text: "Zeug", what: "Zeug", amount: 1, check: true, state: "not_found" }, { text: "Salz", what: "Salz", amount: 1, check: false, state: "unclear" },
  { text: "1 l Milch", what: "Milch", amount: 1, check: true, state: "not_sent" }] };
const answers = { retailers: { offered: true, retailers: [{ id: "picnic", name: "Picnic", state: "ok", sent: ["Butter", "Butter"] },
  { id: "todo", name: "List", state: "not_set", sent: [] }] }, "retailers/send": result };
const c = card({ _api: async (p, d) => { calls.push([p, d]); return answers[p]; }, _el: el, _run: async (fn) => fn(),
  _button: (text, fn, k) => ({ t: "button", text, fn, k }), _window: (title) => { const w = el("window", null, title); made.push(w); return w; }, _to() {} });
Object.defineProperty(c, "_may", { value: true });
const box = el("div");
await c._retailerBar(box);
const bar = box.kids.map((x) => x.text), look = box.kids[0].k;
await box.kids[0].fn();
const texts = made.filter((x) => x.t !== "button").map((x) => x.text).filter(Boolean);
const buttons = made.filter((x) => x.t === "button").map((x) => x.text);
const chips = made.filter((x) => x.k === "chip warn").length;
await made.filter((x) => x.t === "button").find((x) => x.text === "Send all again").fn();
const again = calls.filter((x) => x[0] === "retailers/send").map((x) => x[1].again);
const level = { firstChild: "shopping" };
const msgs = [];
const moved = card({ _api: async (p) => { level.firstChild = "recipe editor"; return answers[p]; }, _run: async (fn) => fn(), _message: (m) => msgs.push(m),
  _window: () => { throw new Error("must not replace the newer dialog"); } });
Object.defineProperty(moved, "shadowRoot", { value: { querySelector: () => level } });
await moved._retailerSend({ id: "picnic" }, false);
const viewer = card({ _api: async () => { throw new Error("no"); } });
Object.defineProperty(viewer, "_may", { value: false });
const none = el("div"); await viewer._retailerBar(none);
console.log(JSON.stringify({ bar, look, sent: calls.find((x) => x[0] === "retailers/send")[1], texts, buttons, chips, again, msgs, none: none.kids.length }));
"""


@unittest.skipUnless(NODE, "node not installed")
class RetailerCard(unittest.TestCase):
    def test_only_ready_retailers_get_a_button_and_the_result_says_what_to_check(self):
        r = run(RETAILER_UI)
        self.assertEqual(r["bar"], ["🛒 Into the cart at: Picnic", "2 of the list already sent to Picnic"])   # a list not set: no button
        self.assertIn("wide", r["look"].split())             # a long name wraps on a phone, instead of widening the dialog
        self.assertEqual(r["sent"], {"retailer": "picnic", "again": False})      # the card names the retailer only
        self.assertIn("2 put into the cart · 1 not found · 1 unclear – please check · 1 not sent this time", r["texts"])
        self.assertIn("3 more items – press again to send them.", r["texts"])   # 2 past the 100 + 1 past the time
        self.assertEqual(r["buttons"][-3:], ["Send the rest", "Send all again", "Got it"])
        self.assertEqual(r["chips"], 1)                       # only “500 g Mehl”: not for what was not found or not sent
        self.assertEqual(r["again"], [False, True])           # “send all again” asks first, then starts over
        self.assertEqual(r["msgs"], ["2 items sent to Picnic – please check before ordering. "
                                     "1 unclear – please check. 3 more items – press again to send them."])
        self.assertEqual(r["none"], 0)                                           # only people who may plan


FEEDBACK_UI = r"""
const msgs = [], windows = [];
const c = card({ _api: async (p) => ({ retailer: "Picnic", items: [], more: 0, left_out: 0 }), _run: async (fn) => fn(),
  _message: (m, e, ms) => msgs.push([m, ms || null]), _window: (t) => { windows.push(t); throw new Error("no window for nothing new"); } });
await c._retailerSend({ id: "picnic" }, false);
const saved = [];
const s = card({ _api: async () => ({ saved: true, values: {} }), _run: async (fn) => fn(), _message: (m) => saved.push(m) });
const status = { textContent: "" };
const mem = s._settSaver({}, status);
mem("days", 5, true); await mem.now();
const afterTap = saved.length;
mem("printer_ip", "192.168.1.5"); await mem.now();                       // typing: the line below only, no message
const quiet = async (fn) => { try { return await fn(); } catch (e) { return null; } };
const failing = card({ _api: async () => { throw new Error("no"); }, _run: quiet, _message: () => {} });
const st2 = { textContent: "" };
const mem2 = failing._settSaver({}, st2);
mem2("days", 3, true); await mem2.now();
const printing = [];
const toast = (m, e, ms) => { const t = { m, stays: ms === Infinity, gone: false, remove() { this.gone = true; } }; printing.push(t); return t; };
for (const answer of [async () => ({ ok: true }), async () => { throw new Error("printer gone"); }]) {
  const p = card({ _api: answer, _message: toast });
  p._run = Card.prototype._run; await p._serverPrint("print", {});
}
let again = 0, asked = 0;
const off = card({ _h: {}, _c: {}, _api: async () => { asked++; throw new Error("offline"); }, _deviceConfirm: async () => {}, _render() {},
  _searchSoon() { again++; } });
await off._load();
let pressed = null, plans = 0, finish;
const btn = (t, fn) => ({ fn, dataset: {}, append() {}, setAttribute() {}, removeAttribute() {}, addEventListener() {} });
const bar = card({ _button: btn, _icon() {}, _el() {} });
const wk = bar._wk("spark", "AI plan", async () => { pressed = "ran"; });
const running = wk.fn();
await running;
const slow = () => { plans++; return new Promise((ok) => { finish = ok; }); };
bar._wk("spark", "AI plan", slow).fn();                                  // an AI plan that takes a while
const redrawn = bar._wk("spark", "AI plan", slow);                       // the toolbar is drawn again meanwhile
const whileRunning = [redrawn.dataset.busy, redrawn.fn()];               // busy, and a tap starts no second plan
finish(); await new Promise((ok) => setTimeout(ok, 0));
const afterwards = [redrawn.dataset.busy || null, plans];
console.log(JSON.stringify({ msgs, windows, saved: afterTap, typed: saved.length - afterTap, status: status.textContent, failed: st2.textContent,
  printing: printing.map((t) => [t.m, t.stays, t.gone]), again, asked, error: off._error,
  toolbar: [typeof (running && running.then), pressed], redrawn: [whileRunning, afterwards] }));
"""


BATCH_REVIEW = r"""
const shown = [], toasts = [];
let closed = 0;
const el = () => ({ append() {}, replaceChildren() {}, prepend() {}, querySelector() { return null; }, scrollIntoView() {},
  isConnected: true, className: "", textContent: "" });
const jobs = { 1: { status: "done", recipe: { id: 11, title: "A" } }, 2: { status: "error", url: "u", error: "gone" },
  3: { status: "done", recipe: { id: 13, title: "C" } } };
const fresh = (p) => ({ id: +p.split("/")[1], title: { 11: "A", 13: "C" }[+p.split("/")[1]], status: "preview" });   // looked at again
const b = card({ _api: async (p) => (p === "import/batch" ? { jobs: [1, 2, 3], already_there: [], error: [] }
  : p.startsWith("recipe/") ? fresh(p) : jobs[+p.split("/")[1]]),
  _run: async (fn) => fn(), _meter: () => ({ el: el() }), _el: el, _state() {}, _load() {}, _message: (m) => toasts.push(m),
  _importTo() { closed++; }, _preview: (t, r, then, count) => shown.push([r.title, count, then]) });
const go = { disabled: false };
await b._batchImport(["https://a", "https://b", "https://c"], el(), go);
await new Promise((ok) => setTimeout(ok, 2700));                       // one round of asking for the progress
const first = shown.map((x) => [x[0], x[1]]);
const during = go.disabled;                                              // no new import while reviewing
await shown[0][2]();                                                     // “Accept” or “Discard” on the first
const second = shown.map((x) => [x[0], x[1]]);
await shown[1][2]();
const result = { first, second, closed, count: shown.length, during, after: go.disabled };
const kept = [];
const b2 = card({ _api: async (p) => (p === "import/batch" ? { jobs: [3], already_there: ["A"], error: [] } : p.startsWith("recipe/") ? fresh(p) : jobs[3]),
  _run: async (fn) => fn(), _meter: () => ({ el: el() }), _el: el, _state() {}, _load() {}, _message() {}, _importTo() {},
  _preview: (t, r, then, count) => kept.push([r.title, count, then]) });
await b2._batchImport(["https://a", "https://c"], el(), { disabled: false }, { id: 11, title: "A" });   // “A” was open for review
await new Promise((ok) => setTimeout(ok, 2700));
await kept[0][2]();
const alone = [];
const b3 = card({ _api: async (p) => (p.startsWith("recipe/") ? fresh(p) : { jobs: [], already_there: ["A"], error: [] }),
  _run: async (fn) => fn(), _meter: () => ({ el: el() }),
  _el: el, _state() {}, _load() {}, _message() {}, _importTo() {}, _preview: (t, r, then, count) => alone.push([r.title, count]) });
await b3._batchImport(["https://a"], el(), { disabled: false }, { id: 11, title: "A" });             // nothing new: “A” is still reviewed
const skipped = [];
const gone = Object.assign(new Error("Recipe does not exist."), { status: 400 });
const b4 = card({ _api: async (p) => (p === "import/batch" ? { jobs: [1, 3], already_there: [], error: [] } : p === "recipe/11" ? Promise.reject(gone)
  : p.startsWith("recipe/") ? { ...fresh(p), status: p === "recipe/13" ? "preview" : "ok" } : jobs[+p.split("/")[1]]),
  _run: async (fn) => fn(), _meter: () => ({ el: el() }), _el: el, _state() {}, _load() {}, _message() {}, _importTo() {},
  _preview: (t, r, then, count) => skipped.push([r.title, count]) });
await b4._batchImport(["https://a", "https://c"], el(), { disabled: false });                    // “A” was discarded on another device
await new Promise((ok) => setTimeout(ok, 2700));
let release = null;
const asked = [];
const L = card({ _h: {}, _c: {}, _deviceConfirm: async () => {}, _days: () => 5, _render() {}, _searchSoon() {}, _trLoad: async () => {},
  _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {},
  shadowRoot: { querySelector() { return null; } },
  _api: (p) => { asked.push(p); return asked.length === 1 ? new Promise((ok) => { release = () => ok({ days: [] }); }) : Promise.resolve({ days: [] }); } });
const firstLoad = L._load();                                               // a load whose plan takes a while …
await L._load(); await L._load();                                        // … refreshes asked for meanwhile
const remembered = L._loadAgain === true;
release(); await firstLoad; await new Promise((ok) => setTimeout(ok, 20));
const again = asked.filter((p) => p.startsWith("plan")).length - 1;      // one more load afterwards, not two
console.log(JSON.stringify({ ...result, kept: kept.map((x) => [x[0], x[1]]), alone, skipped, reload: [remembered, again] }));
"""


@unittest.skipUnless(NODE, "node not installed")
class BatchReview(unittest.TestCase):
    def test_several_links_are_reviewed_one_after_the_other(self):
        r = run(BATCH_REVIEW)
        self.assertEqual(r["first"], [["A", "Recipe 1 of 2"]])               # only the first, not all at once
        self.assertEqual(r["second"], [["A", "Recipe 1 of 2"], ["C", "Recipe 2 of 2"]])   # the next after a decision
        self.assertEqual((r["count"], r["closed"]), (2, 0))                  # a link failed: the window stays open
        self.assertEqual((r["during"], r["after"]), (True, False))           # “Import” is off until the last one is reviewed
        self.assertEqual(r["kept"], [["A", "Recipe 1 of 2"], ["C", "Recipe 2 of 2"]])   # the preview still open goes first
        self.assertEqual(r["alone"], [["A", "Recipe 1 of 1"]])               # no new link read: the open one stays reviewable
        self.assertEqual(r["reload"], [True, 1])                             # a refresh asked during a load is not lost
        self.assertEqual(r["skipped"], [["C", "Recipe 2 of 2"]])             # gone elsewhere: skipped, the queue goes on

@unittest.skipUnless(NODE, "node not installed")
class Feedback(unittest.TestCase):
    def test_nothing_new_is_a_message_and_a_save_is_confirmed_where_it_is_seen(self):
        r = run(FEEDBACK_UI)
        self.assertEqual((len(r["msgs"]), r["windows"]), (1, []))              # nothing new: a short message, no window
        self.assertEqual((r["saved"], r["typed"]), (1, 0))                     # a tap shows a message, typing does not …
        self.assertTrue(r["status"])                                           # … the line below the fields shows both
        self.assertEqual(r["failed"], "")                                      # a failed save leaves no “Saving …”
        # “Printing …” has no clock of its own: it stays until the answer, then goes – printed or failed
        self.assertEqual(r["printing"], [["Printing …", True, True], ["✓ Printed", False, False],
                                         ["Printing …", True, True], ["printer gone", False, False]])
        self.assertEqual((r["again"], r["error"]), (1, "offline"))             # the server did not answer: the AI search is asked again soon
        self.assertGreater(r["asked"], 0)
        self.assertEqual(r["toolbar"], ["function", "ran"])                    # a toolbar button hands its running action on: it shows the spinner
        self.assertEqual(r["redrawn"], [["1", None], [None, 1]])               # drawn again while it runs: busy, no second plan; free afterwards
