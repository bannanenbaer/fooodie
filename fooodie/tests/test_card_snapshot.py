# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the plan kept on this device for an offline start (run in node with a stand-in localStorage)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class Snapshot(unittest.TestCase):
    def test_an_older_load_finishing_later_keeps_the_newer_plan(self):
        r = run(r"""
const c = card({ _h: { user: { name: "Anna" } } });
const key = "fooodie_snapshot:Anna:x:days";
c._snapshot(key, "new", 200);                 // the newer load is saved first …
c._snapshot(key, "old", 100);                 // … the older one finishing later does not replace it
const kept = JSON.parse(localStorage.getItem(key)).state;
c._snapshot(key, "newest", 300);              // a newer one still does
const after = JSON.parse(localStorage.getItem(key)).state;
localStorage.setItem(key, "{");               // an unreadable entry is replaced
c._snapshot(key, "fixed", 50);
console.log(JSON.stringify({ kept, after, fixed: JSON.parse(localStorage.getItem(key)).state }));
""")
        self.assertEqual(r, {"kept": "new", "after": "newest", "fixed": "fixed"})

    def test_a_refused_pantry_forgets_the_saved_plans_like_a_refused_plan(self):
        r = run(r"""
const out = [];
for (const status of [403, 500]) {
  for (const k of Object.keys(store)) delete store[k];
  const src = "fooodie_snapshot:Anna:src:";
  localStorage.setItem(src + "days", JSON.stringify({ at: Date.now(), began: 1, state: "[]" }));
  const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
    _plan: {}, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
    _welcomeCheck: async () => {}, _newsCheck() {}, _swipeCheck() {}, classList: { toggle() {} },
    _api: async (p) => { if (p === "stock") throw Object.assign(new Error("no"), { status }); return p === "status" ? {} : { days: [] }; } });
  await c._load();
  out.push({ status, kept: !!localStorage.getItem(src + "days"), refused: !!localStorage.getItem("fooodie_refused:" + src), error: c._error });
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r[0], {"status": 403, "kept": False, "refused": True, "error": "no"})   # no access: gone
        self.assertEqual(r[1], {"status": 500, "kept": True, "refused": False, "error": None})   # pantry away a moment: kept

    def test_a_language_changed_while_loading_saves_nothing(self):
        r = run(r"""
let lang = "en";
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => "fooodie_snapshot:Anna:src:" + lang, _snapSource: () => "fooodie_snapshot:Anna:src:",
  _days: () => 7, _plan: {}, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
  _welcomeCheck: async () => {}, _newsCheck() {}, _swipeCheck() {}, classList: { toggle() {} },
  _api: async (p) => { lang = "de"; return p === "status" ? {} : { days: [] }; } });
await c._load();
console.log(JSON.stringify({ en: localStorage.getItem("fooodie_snapshot:Anna:src:en"), de: localStorage.getItem("fooodie_snapshot:Anna:src:de") }));
""")
        self.assertEqual(r, {"en": None, "de": None})

    def test_a_refusal_after_another_request_failed_still_forgets_the_saved_plans(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
localStorage.setItem(src + "days", JSON.stringify({ at: Date.now(), began: 1, state: "[]" }));
let refuse; const renders = [];
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _plan: {}, _deviceConfirm: async () => {}, _render() { renders.push(this._plan); }, _searchSoon() {}, _loadSoon() {},
  _api: (p) => p === "plan?days=7&who=Anna" ? Promise.reject(new Error("offline"))
    : p === "stock" ? new Promise((ok, no) => { refuse = () => no(Object.assign(new Error("no"), { status: 403 })); }) : Promise.resolve({}) });
c._fromSnap = true;                                // the saved plan is shown
await c._load();                                   // the plan failed first: the load is over …
const before = !!localStorage.getItem(src + "days");
refuse(); await new Promise((ok) => setTimeout(ok, 0));   // … then the pantry is refused
console.log(JSON.stringify({ before, after: !!localStorage.getItem(src + "days"), refused: !!localStorage.getItem("fooodie_refused:" + src),
  shown: renders[renders.length - 1] }));
""")
        self.assertEqual(r, {"before": True, "after": False, "refused": True, "shown": None})   # drawn again without it
