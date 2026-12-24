# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Points still open from older reviews, card side: buttons on the plan of the last visit, allergies and brands, notes, and a
cooking mode that is replaced."""
import json
import unicodedata
import unittest

import preferences
from tests.test_card_startup import NODE, run

FRESH = r"""
globalThis.setTimeout = (f) => { queueMicrotask(f); return 1; };
const out = {};
for (const [name, after] of Object.entries({ same: ["Dal"], changed: ["Pizza"], away: null })) {
  const sent = [];
  const c = card({ _fromSnap: 5, _h: {}, _c: { direct: "http://app" }, _plan: { days: ["Dal"] }, _pantry: null, _loading: name === "same" });
  c._load = async function () {
    if (after) { this._plan = { days: after }; this._fromSnap = false; } else this._error = "away"; };
  if (c._loading) globalThis.queueMicrotask(() => { c._loading = false; });
  globalThis.fetch = async (url) => { sent.push(url.replace("http://app/api/", ""));
    return { ok: true, status: 200, json: async () => ({}), text: async () => "{}", headers: { get: () => "application/json" } }; };
  const tried = [];
  for (const [path, d] of [["shopping", { only_days: true }], ["shopping/preview", {}]]) {      // these only read
    const p = c._plan; c._fromSnap = 5;
    try { await c._api(path, d); tried.push("read"); } catch (e) { tried.push(e.status); }
    c._plan = p; c._fromSnap = 5; delete c._error;
  }
  for (const path of ["day/2026-12-24", "remember"]) {
    c._fromSnap = path === "remember" ? 5 : c._fromSnap;
    try { await c._api(path, {}); tried.push("sent"); } catch (e) { tried.push(e.status === 409 ? e.message : "other: " + e.message); }
  }
  out[name] = tried;
}
console.log(JSON.stringify(out));
"""

MINE = r"""
const c = card({ _vl: [{ kind: "allergy", value: "Nutella", also: ["Nuss-Nougat-Creme", "hazelnut spread"] }] });
console.log(JSON.stringify([c._myHits("200 g Nuss-Nougat-Creme"), c._myHits("2 tbsp hazelnut spread"), c._myHits("1 Toast"),
  c._stepAllergy("Mit Nuss-Nougat-Creme bestreichen."), c._stepAllergy("Spread the hazelnut spread."), c._stepAllergy("Toast it.")]));
"""

# (typed, ingredient line): preferences.hits and the card say the same
SPELLED = [("Creme - fraiche", "200 g Creme fraiche"), ("Creme fraiche", "200 g Creme - fraiche"), ("Salz & Essig", "Salz Essig Chips"),
           ("Crème fraîche", unicodedata.normalize("NFD", "200 g Crème fraîche")), ("Creme - fraiche", "200 g Sahne")]
SPELL = """
console.log(JSON.stringify(%s.map(([value, line]) => { const c = card({ _vl: [{ kind: "allergy", value }] });
  return [c._myHits(line) === "allergy", c._stepAllergy(line)]; })));
"""

NOTES = r"""
const el = (t, k, text) => ({ text, kids: [], append(...x) { this.kids.push(...x); } });
const out = [];
for (const admin of [false, true]) {
  const c = card({ _c: { direct: admin }, _plan: { voters: ["Anna", "Ben"], admins: ["Anna"] }, _h: { user: { name: "Anna" } }, _el: el,
    _button: (text) => ({ button: text }), _recipeSteps: () => ({ origin: [0, 2] }) });
  const w = c._notes({ comments: [{ id: 1, who: "Ben", text: "a", step: 2, ts: 1 }, { id: 2, who: "Anna", text: "b", step: 1, ts: 1 }] });
  out.push(w.kids.slice(0, 2).map((z) => [(z.kids[0].text.match(/ · for step \d+/) || [""])[0], z.kids.some((x) => x.button === "delete")]));
}
console.log(JSON.stringify(out));
"""

REPLACED = r"""
const out = [], level = { replaceChildren() {}, contains: () => false };
const root = { querySelector: () => level, activeElement: null };
globalThis.clearInterval = () => {};
const make = () => { const c = card({ _cookRun: 3, _cookCleanup() { out.push("clean"); }, _status: {} });
  Object.defineProperty(c, "shadowRoot", { value: root }); return c; };
const a = make(); a._back = { querySelector: () => null }; a._restore();
const b = make(); b._to();
out.push(a._cookRun > 3, b._cookRun > 3);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "node not installed")
class CollectedReviews(unittest.TestCase):
    def test_the_plan_of_the_last_visit_is_not_acted_on(self):
        r = run(FRESH)
        self.assertEqual(r["same"], ["read", "read", "sent", "sent"])
        self.assertEqual(r["changed"], ["read", "read", "The plan has just been updated – please check it and tap again.", "sent"])
        self.assertEqual(r["away"], [409, 409, "The plan is still loading – please try again in a moment.", "sent"])

    def test_a_brand_entered_as_an_allergy_is_marked_under_its_plain_names(self):
        self.assertEqual(run(MINE), ["allergy", "allergy", None, True, True, False])

    def test_a_word_spelled_another_way_is_marked_as_the_server_counts_it(self):
        def server(value, **recipe):
            entries = [("Anna", "allergy", m) for m in preferences._matchers(value)]
            return bool(preferences.hits(recipe, entries)["allergy"])
        want = [[server(v, ingredients=[line]), server(v, steps=[line])] for v, line in SPELLED]
        self.assertEqual(want, [[True, True]] * 4 + [[False, False]])
        self.assertEqual(run(SPELL % json.dumps(SPELLED)), want)

    def test_notes_of_others_and_of_steps_not_shown(self):
        mine, admin = run(NOTES)
        self.assertEqual(mine, [[" · for step 2", False], ["", True]])      # the second one belongs to a tip: no number
        self.assertEqual([x[1] for x in admin], [True, True])

    def test_a_cooking_mode_that_is_replaced_ends(self):
        self.assertEqual(run(REPLACED), ["clean", "clean", True, True])


if __name__ == "__main__":
    unittest.main()
