# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Spoken steps reach the open cooking page of everybody, not only of Home Assistant administrators.

Home Assistant refuses anybody else the subscription to an app's own event, so their card asks Fooodie itself.
"""
import unittest

from tests.test_card_cook_reconnect import go
from tests.test_card_startup import NODE

# the event for administrators, and Fooodie with what was said since a number
SAID = r"""
let subs = [], gone = 0, rights = false, on_ = true, last = 100, spoken = [], fail = null; const asked = [];
connection.subscribeEvents = async (f, name) => {
  subs.push([f, name]);
  if (!rights) throw new Error("Unauthorized");
  return () => { gone += 1; };
};
const speak = (action, step, o = {}) => { spoken.push([last += 1, { action, step, recipe_id: 7, ...o }]); };
const fooodie = async (p, b) => {
  if (!p.startsWith("assist/cooking?")) return api(p, b);
  const since = p.split("since=")[1]; asked.push(since);
  if (offline) throw new Error("no network");
  if (fail) throw Object.assign(new Error("no"), fail);
  return { on: on_, last, events: since ? spoken.filter(([no]) => no > Number(since)).map(([, e]) => e) : [] };
};
const cook = async (admin) => {
  const c = make("first", { _api: fooodie }); c._h.user.is_admin = admin; dash.append(c); await settle();
  await c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle(); return c;
};
const at = (c) => (see(c) || [null])[0];
"""


@unittest.skipUnless(NODE, "node not installed")
class VoiceSteps(unittest.TestCase):
    def test_without_admin_rights(self):
        r = go(SAID + r"""
speak("step", 2); const c = await cook(false); out.before = at(c); out.subs = subs.length;
speak("step", 1); await pass(2100); out.next = at(c);
speak("step", 0, { recipe_id: 8 }); speak("step", 0, { who: "Alex" }); await pass(2100); out.others = at(c);
speak("step", 2, { who: "Kiosk" }); await pass(2100); out.own = at(c);
speak("end", 3); await pass(2100); out.end = at(c); asked.length = 0; await pass(60e3); out.quiet = asked.length;
""")
        self.assertEqual(r, {"before": "Step 1 of 3", "subs": 0, "next": "Step 2 of 3", "others": "Step 2 of 3",
                             "own": "Step 3 of 3", "end": None, "quiet": 0})

    def test_an_administrator_and_a_refusal(self):
        r = go(SAID + r"""
rights = true; const c = await cook(true); await pass(10e3); out.admin = [subs.length, asked.length];
subs[0][0]({ data: { action: "step", step: 1, recipe_id: 7 } }); out.event = at(c);
await tap(c, "✕"); out.off = gone;
rights = false; subs = [];                                                          // rights taken away since
await c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle();
speak("step", 2); await pass(2100); out.refused = [subs.length, at(c)];
""")
        self.assertEqual(r, {"admin": [1, 0], "event": "Step 2 of 3", "off": 1, "refused": [1, "Step 3 of 3"]})

    def test_nothing_to_wait_for(self):
        """No voice assistant, an older Fooodie, no access: asked once. Too many requests or a proxy: again later."""
        for how, more in (("on_ = false", False), ("fail = { status: 404, own: true }", False),
                          ("fail = { status: 400, own: true }", False),
                          ("fail = { status: 429, own: true }", True), ("fail = { status: 404, own: false }", True),
                          ("fail = { status: 502, own: false }", True)):
            with self.subTest(how):
                r = go(SAID + how + r""";
await cook(false); await pass(600e3); out.n = asked.length;
""")
                self.assertEqual(r["n"] > 1, more)
                self.assertLess(r["n"], 30)

    def test_after_a_time_without_a_connection(self):
        """What was said meanwhile counts – unless somebody paged here since: then this page is right, and Fooodie
        hears so."""
        r = go(SAID + r"""
const c = await cook(false); await pass(4100);
offline = true; await pass(20e3); speak("step", 2); offline = false; await pass(31e3); out.said = at(c);
offline = true; await pass(20e3); speak("step", 2); await tap(c, "‹ Back"); await tap(c, "‹ Back");
posts.length = 0; offline = false;
await pass(31e3); out.paged = [at(c), posts.at(-1)];
speak("step", 1); await pass(2100); out.on = at(c);
document.hidden = true; asked.length = 0; speak("step", 2); await pass(20e3); out.hidden = [asked.length, at(c)];
document.hidden = false; await pass(2100); out.seen = at(c);
""")
        self.assertEqual(r, {"said": "Step 3 of 3", "paged": ["Step 1 of 3", ["step", 0, "there"]], "on": "Step 2 of 3",
                             "hidden": [0, "Step 2 of 3"], "seen": "Step 3 of 3"})


if __name__ == "__main__":
    unittest.main()
