# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: “Translate everything again” really starts over (it sent a field the server does not know and translated only
what was missing), and a translation that failed says why (independent review, 22.12.2026)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class TranslateAgain(unittest.TestCase):
    def test_starts_over_and_shows_the_error(self):
        r = run(r"""
const el = (tag, cls, text) => ({ textContent: text || "", kids: [], style: {}, append(...k) { this.kids.push(...k); } });
const sent = [], buttons = [];
globalThis.confirm = () => true;
const card = Object.assign(Object.create(Card.prototype), {
  _el: el, _button: (text, fn) => { const b = Object.assign(el("button", "", text), { fn }); buttons.push(b); return b; },
    _run: (f) => f(), _trLoad: async () => {},
  _api: async (path, data) => {
    if (data) { sent.push([path, data.new, "fresh" in data]); return {}; }
    return path === "languages" ? { ha: "pl", present: ["pl", "fr"], bundled: ["fr"] } : { done: 1, total: 2, error: "disk full" };
  } });
Object.defineProperty(card, "shadowRoot", { value: { contains: () => false } });
const f = el();
await card._languageConfigure(f);
await new Promise((r) => setTimeout(r, 0));
const all = (e) => [e.textContent, ...(e.kids || []).flatMap(all)];
const shown = all(f).some((t) => String(t).includes("disk full"));
for (const b of buttons) if (/again|missing/.test(b.textContent)) await b.fn();
console.log(JSON.stringify([sent, shown]));
""")
        self.assertEqual(r, [[["language/pl/translate", False, False], ["language/pl/translate", True, False],
                              ["language/fr/translate", False, False]], True])

    def test_one_failed_question_does_not_end_the_progress(self):
        r = run(r"""
const el = (tag, cls, text) => ({ textContent: text || "", kids: [], style: {}, append(...k) { this.kids.push(...k); } });
globalThis.confirm = () => true;
let on = true, fail = 0; const waits = [], out = {};
const make = (answers) => { const buttons = []; const c = Object.assign(Object.create(Card.prototype), { _el: el, buttons,
    _button: (text, fn) => { const b = Object.assign(el("button", "", text), { fn, disabled: false }); buttons.push(b); return b; },
    _run: (f) => f(), _trLoad: async () => {}, _load: () => {},
    _api: async (path, data) => { if (!data && fail > 0) { fail -= 1; throw new Error("503"); } return answers(path, data); } });
  Object.defineProperty(c, "shadowRoot", { value: { contains: () => on } }); return c; };
const real = globalThis.setTimeout; const tick = () => new Promise((ok) => real(ok, 0));
globalThis.setTimeout = (fn) => { waits.push(fn); return 0; };
const next = async () => { const fn = waits.shift(); if (fn) await fn(); await tick(); return waits.length; };
const lang = make((path, data) => (data ? {} : path === "languages" ? { ha: "pl", present: ["pl"] } : { done: 2, total: 2, running: false }));
await lang._languageConfigure(el()); await tick();
const go = lang.buttons.find((b) => /missing/.test(b.textContent));
fail = 1; await go.fn(); await tick(); out.asked = [go.disabled, waits.length]; await next(); out.after = [go.disabled, waits.length];
on = false; fail = 1; await go.fn(); await tick(); out.gone = [go.disabled, waits.length];
on = true; let state = { running: true, text: "x" };
const mealie = make(() => state); mealie._mealieBox(el()); await tick(); const copy = mealie.buttons[0];
fail = 1; await next(); out.mealie = [copy.disabled, waits.length];
state = { done: true, text: "y" }; await next(); out.mealieAfter = [copy.disabled, waits.length];
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, {"asked": [True, 1], "after": [False, 0], "gone": [False, 0], "mealie": [True, 1], "mealieAfter": [False, 0]})


if __name__ == "__main__":
    unittest.main()
