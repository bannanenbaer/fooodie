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


if __name__ == "__main__":
    unittest.main()
