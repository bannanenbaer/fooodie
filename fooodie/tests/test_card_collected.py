# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Small points collected from the reviews, card side."""
import unittest

from tests.test_card_startup import NODE, run

SAVES = r"""
const waits = [], sent = [];
globalThis.setTimeout = (f) => { waits.push(f); return waits.length; }; globalThis.clearTimeout = () => {};
const make = (direct) => card({ _c: { direct }, _h: { user: { name: "Anna" } }, _api: async (p, d) => { sent.push([direct, d]); return {}; } });
const a = make("http://one"), b = make("http://two");
a._memSave("view", "week"); b._memSave("view", "pantry");
for (const f of waits.splice(0)) await f();
a._memSave("view", "recipes");
for (const f of waits.splice(0)) await f();
console.log(JSON.stringify({ to: sent.map(([d, x]) => [d, x.value, x.no]), pages: new Set(sent.map(([, x]) => x.page)).size, length: sent[0][1].page.length }));
"""

LATER = r"""
const waits = [], out = []; let now = 1000, there = true;
Date.now = () => now; globalThis.setTimeout = (f, ms) => { waits.push(f); return 1; };
const c = card({ isConnected: true }); Object.defineProperty(c, "shadowRoot", { value: { contains: () => there } });
const start = () => c._pollLater({}, () => out.push("ask"), 3000, () => out.push("gone"));
const next = () => waits.shift()();
start(); next();                                             // shown: asked
c.isConnected = false; start(); next(); next();              // moved by Home Assistant: not asked meanwhile …
c.isConnected = true; next();                                // … and goes on
c.isConnected = false; start(); next(); now += 61000; next();    // away for good
there = false; start();                                      // its box closed
console.log(JSON.stringify([out, waits.length]));
"""

WAITS = r"""
const waits = []; globalThis.clearInterval = () => {};
globalThis.setTimeout = (f, ms) => { if (ms !== 60e3) waits.push(f); return 1; };    // (60 s: a deadline)
globalThis.location = { href: "http://x/?fooodie=vote" };
globalThis.history = { state: null, replaceState(s, t, to) { this.to = to; } };
const level = { children: ["news"], contains: () => false, replaceChildren() { this.children = []; } }, shown = [];
const c = card({ _plan: { voters: ["Anna"] }, _c: {}, _h: { user: { name: "Anna" } }, isConnected: true, _status: {},
    shadowRoot: { querySelector: () => level, activeElement: null },
  _api: async () => ({ cards: [{ suggestion_id: 1 }], author: "Ben" }), _show: (k, o) => shown.push(k) });
await c._tapCheck(); const during = shown.length;
c._to(); for (const f of waits.splice(0)) await f();
await new Promise((ok) => setImmediate(ok));
c._to(); const again = waits.length;                         // the cards themselves closed: not opened once more
c._cookStarting = 1; await c._tapCheck(); c._to();         // cooking mode is loading: they wait on …
const loading = waits.length; c._cookStarting = 0; c._tapLater();
console.log(JSON.stringify([during, shown, again, loading, waits.length]));
"""

DAYS = r"""
const node = (tag, cls, text) => ({ tag, cls: cls || "", textContent: text || "", kids: [], style: {}, hidden: false, isConnected: true,
  get children() { return this.kids; }, append(...x) { this.kids.push(...x); },
  replaceChildren(...x) { this.kids = x; },
  setAttribute() {}, addEventListener() {},
  classList: { add() {}, remove() {} } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
globalThis.document = { addEventListener() {} }; globalThis.setTimeout = (f) => f();
const out = [];
const vote = async (days, votes) => {
  const frame = node("div"); const c = card({ _h: { user: { name: "Anna" } }, _el: node, _window: () => frame, _before: (n) => n, _dayName: () => ["", ""],
    _votesNow() {}, shadowRoot: { activeElement: null },
    _imageBox: () => node("div"), _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f }), _message() {},
    _api: async (p, d) => ({ day: { suggestions: [{ id: d.suggestion_id, votes: [{ who: "Anna", value: d.value }] }] } }) });
  c._f_swipe({ cards: days.map((date, i) => ({ date, suggestion_id: i + 1, title: "x", for_it: [] })) });
  const hint = all(frame).some((n) => /only your last/.test(n.textContent));
  for (const v of votes) await all(frame).find((n) => n.tag === "button" && n.textContent === v).press();
  out.push([hint, all(frame).map((n) => n.textContent).find((t) => /rated/.test(t))]);
};
await vote(["mon", "mon", "tue"], ["👍", "👍", "⭐"]);
await vote(["mon", "tue"], ["👍", "👎"]);
console.log(JSON.stringify(out));
"""

NEWS = r"""
const node = (tag, cls, text) => ({ tag, cls, text: text || "", kids: [], append(...x) { this.kids.push(...x); } });
globalThis.document = { createElement: (t) => node(t), createTextNode: (t) => node("#", null, t) };
const text = (n) => n.text + n.kids.map(text).join("");
const out = [];
for (const news of [{ version: "1.0", items: ["a", "b"], groups: [{ title: "", items: ["a"] }, { title: "Plan", items: ["b"] }] }, { version: "1.0",
    items: ["a", "b"] }]) {
  const f = node("div"); const c = card({ _news: news, _window: () => f, _el: node, _button: () => node("button"), _mem() {} });
  await c._f_news(); out.push(f.kids.filter((k) => k.tag !== "div").map((k) => [k.tag, k.tag === "ul" ? k.kids.map(text) : text(k)]));
}
console.log(JSON.stringify(out));
"""

SMALL = r"""
globalThis.out = {};
eval(require("fs").readFileSync(process.argv[2], "utf8") + `
  out.path = ["local_familie_essen", "a0d7b954_fooodie", "my_fooodies"].map((addon) => fooodiePanelPath({ x: { component_name: "app",
    config: { addon }, url_path: "app/" + addon } }));`);
const shown = []; let missing;
const c = card({ _c: { direct: "x" }, _plan: { voters: ["Anna"] }, _status: { configure: true }, _h: { language: "fr", user: { name: "Anna" } },
    _rememberLoad: async () => { shown.push("read"); },
  _api: async () => { throw new Error("starting"); } });
await c._trLoad(); missing = c._trMissing;
await c._welcomeCheck(); await c._newsCheck();
console.log(JSON.stringify([out.path, missing, shown]));
"""


@unittest.skipUnless(NODE, "node not installed")
class Collected(unittest.TestCase):
    def test_two_cards_of_two_fooodies_save_for_themselves(self):
        r = run(SAVES)
        self.assertEqual(r["to"], [["http://one", "week", 1], ["http://two", "pantry", 2], ["http://one", "recipes", 3]])
        self.assertEqual(r["pages"], 1)
        self.assertLessEqual(r["length"], 40)                    # what the server takes

    def test_progress_is_only_asked_for_while_the_card_is_there(self):
        self.assertEqual(run(LATER), [["ask", "ask", "gone", "gone"], 0])

    def test_the_vote_comes_when_the_window_before_it_is_closed(self):
        self.assertEqual(run(WAITS), [0, ["swipe"], 0, 0, 1])

    def test_one_yes_per_day(self):
        self.assertEqual(run(DAYS), [[True, "3 dishes rated, 2 of them 👍."], [False, "2 dishes rated, 1 of them 👍."]])

    def test_news_under_their_headings(self):
        self.assertEqual(run(NEWS), [[["ul", ["a"]], ["h5", "Plan"], ["ul", ["b"]]], [["ul", ["a", "b"]]]])

    def test_old_app_name_and_a_language_that_did_not_come(self):
        """The panel of the app's old name is found; the welcome and the news wait for the texts of their language."""
        path, missing, shown = run(SMALL)
        self.assertEqual(path, ["/app/local_familie_essen", "/app/a0d7b954_fooodie", None])
        self.assertEqual((missing, shown), (True, []))


if __name__ == "__main__":
    unittest.main()
