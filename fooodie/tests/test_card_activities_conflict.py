# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Copilot on #203: a save that meets another admin's change while a second save is queued drops the kept draft too –
it is older than the list shown now (drawn again it would bring the old revision back and conflict for nothing)."""
import unittest

from tests import test_card_startup as card_test

CONFLICT = r"""
const el = (tag, cls, text) => ({ tag, cls, text, kids: [], on: {}, classList: { add() {}, remove() {}, toggle() {} },
  append(...x) { this.kids.push(...x); }, replaceChildren(...x) { this.kids = x; }, setAttribute() {},
  addEventListener(ev, fn) { this.on[ev] = fn; } });
let answer;
const buttons = {};
const c = card({ _settOpening: 5, _actDraft: [{ id: 1, name: "Reste" }], _actDraftRev: 1, _el: el, _gselect: () => el("select"),
  _button: (text, fn, cls) => { const b = el("button", cls, text); buttons[text] = fn; return b; }, _message: () => {},
  _run: (fn) => fn(),
  _api: (path, body) => body ? new Promise((ok) => { answer = ok; })
                             : Promise.resolve({ activities: [{ id: 1, name: "Reste" }], revision: 1, frequency: { "0": "never" } }) });
await c._activitiesConfigure(el("div"));
const save = buttons[Object.keys(buttons).find((t) => t.includes("Save") || t.includes("speichern"))];
save();                                         // round 1 under way
save();                                         // round 2 queued behind it
await new Promise((ok) => setTimeout(ok, 0));
answer({ conflict: true, revision: 2, activities: [{ id: 1, name: "Reste" }, { id: 2, name: "Pizza" }] });
await new Promise((ok) => setTimeout(ok, 0));
console.log(JSON.stringify({ draft: c._actDraft }));
"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class ActivitiesConflict(unittest.TestCase):
    def test_a_conflict_with_a_queued_save_drops_the_draft(self):
        self.assertEqual(card_test.run(CONFLICT), {"draft": None})
