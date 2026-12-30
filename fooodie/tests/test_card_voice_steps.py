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
let subs = [], gone = 0, rights = false, on_ = true, last = 100, paged = 100, spoken = [];
let fail = null, slow = 0, lost = false;
const asked = [], later = (ms) => new Promise((done) => setTimeout(done, ms));
connection.subscribeEvents = async (f, name) => {
  subs.push([f, name]);
  if (!rights) throw new Error("Unauthorized");
  return () => { gone += 1; };
};
const speak = (action, step, o = {}) => {
  spoken.push([last += 1, { action, step, recipe_id: 7, ...o }, now]); if (action === "end") paged = null;
};
const place = (no) => no && `run-${no}`;                       // as Fooodie names how far a card has heard
let numbers = true;                                          // an older Fooodie names none when the page opens
const fooodie = async (p, b) => {
  if (!p.startsWith("assist/cooking?")) {
    if (lost && p === "assist/cooking") throw new Error("no network");
    const x = await api(p, b);
    if (p !== "assist/cooking") return x;
    const later = spoken.find(([, e, at]) => e.recipe_id === b.recipe_id && at > now - b.ago * 1000);
    paged = later ? later[0] - 1 : last ?? 100;
    return numbers ? { ok: true, last: place(later ? paged : last) } : { ok: true };
  }
  const since = p.split("since=")[1].replace("run-", ""); asked.push(since);
  if (offline) throw new Error("no network");
  if (fail) throw Object.assign(new Error("no"), fail);
  const after = since ? Math.max(paged || 0, Number(since)) : paged === null ? last : paged;
  const events = spoken.filter(([no]) => no > after).map(([, e]) => e);
  const x = { on: on_, last: place(last), events };
  if (slow) await later(slow);
  return x;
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

    def test_said_and_tapped_close_together(self):
        """Whatever came last counts, also while an answer is under way or after one that failed."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100);
speak("step", 1); await tap(c, "Next ›"); await tap(c, "Next ›"); await pass(6e3);
out.tapped = [at(c), posts.at(-1)[1]];
slow = 500; speak("step", 0); await pass(2100); await tap(c, "‹ Back"); slow = 0; await pass(6e3); out.underWay = at(c);
fail = { status: 429, own: true }; await pass(2100); fail = null; await tap(c, "‹ Back"); posts.length = 0;
speak("step", 2); await pass(9e3); out.said = [at(c), posts.length];
""")
        self.assertEqual(r, {"tapped": ["Step 3 of 3", 2], "underWay": "Step 2 of 3", "said": ["Step 3 of 3", 0]})

    def test_goes_on_after_an_answer_that_never_or_wrongly_came(self):
        for how in ("slow = 1e9", "on_ = null; last = null", "fail = { status: 502, own: false }"):
            with self.subTest(how):
                r = go(SAID + how + r""";
const c = await cook(false); await pass(1e3); slow = 0; on_ = true; last = 100; fail = null;
speak("step", 1); await pass(31e3); out.at = at(c);
""")
                self.assertEqual(r["at"], "Step 2 of 3")

    def test_the_connection_is_back(self):
        """What was said meanwhile comes first, then Fooodie hears that the page is open."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100);
document.hidden = true; speak("step", 2); posts.length = 0; for (const f of ready) f(); await settle();
out.back = [at(c), [...posts]]; document.hidden = false; asked.length = 0; await pass(10100); out.asked = asked.length;
on_ = false; await pass(2100); posts.length = 0; for (const f of ready) f(); await settle(); out.off = posts;
""")
        self.assertEqual(r, {"back": ["Step 3 of 3", [["open", 2, "there"]]], "asked": 5,
                             "off": [["open", 2, "there"]]})

    def test_closed_before_home_assistant_refuses(self):
        r = go(SAID + r"""
let refuse_; connection.subscribeEvents = () => new Promise((_, no) => { refuse_ = no; });
lost = true; const c = await cook(true); await tap(c, "✕"); lost = false; await pass(31e3); out.end = posts.at(-1);
posts.length = asked.length = 0; refuse_(new Error("Unauthorized")); await settle(); await pass(60e3);
out.r = [posts, asked];
""")
        self.assertEqual(r, {"end": ["close", 0, "there"], "r": [[], []]})
        r = go(SAID + r"""
const c = await cook(false); await pass(2100); await tap(c, "✕"); asked.length = 0; await pass(9e3); out.asked = asked;
""")
        self.assertEqual(r["asked"], [])

    def test_an_end_said_before_the_first_question_got_through(self):
        r = go(SAID + r"""
fail = { status: 502, own: false }; const c = await cook(false); await pass(1e3);
speak("end", 3); fail = null; await pass(31e3); out.r = [at(c), asked[0]];
""")
        self.assertEqual(r["r"], [None, "100"])
        r = go(SAID + r"""
numbers = false; const c = await cook(false); speak("step", 1); await pass(2100); out.r = [at(c), asked[0]];
""")
        self.assertEqual(r["r"], ["Step 2 of 3", ""])

    def test_a_tap_is_not_undone_by_what_was_said_before(self):
        """Also when another card of this person has opened a recipe since: Fooodie knows this page no more."""
        r = go(SAID + r"""
const c = await cook(false); speak("step", 1); await tap(c, "Next ›"); await tap(c, "Next ›"); paged = 0;
await pass(2100); out.at = at(c);
""")
        self.assertEqual(r["at"], "Step 3 of 3")

    def test_a_page_left_open_asks_less_often(self):
        r = go(SAID + r"""
const c = await cook(false); await pass(3601e3); asked.length = 0; await pass(600e3); out.quiet = asked.length;
speak("step", 1); for (let j = 0; j < 31 && at(c) !== "Step 2 of 3"; j++) await pass(1e3);
speak("step", 2); await pass(2100); out.said = at(c);
await pass(3601e3); await tap(c, "‹ Back"); speak("step", 0); await pass(2100); out.tapped = at(c);
""")
        self.assertEqual((r["said"], r["tapped"]), ("Step 3 of 3", "Step 1 of 3"))        # quick again at once
        self.assertLessEqual(r["quiet"], 21)

    def test_any_tap_on_the_page_keeps_it_awake(self):
        """Not only one that turns the page: the servings, the pictures, a timer, a key."""
        r = go(SAID + r"""
const keys = []; document.addEventListener = (n, f) => { if (n === "keydown") keys.push(f); };
const c = await cook(false), page = c.tree.querySelector(".cook");
const quick = async (touch) => {
  await pass(3601e3); await pass(30e3); touch(); asked.length = 0; await pass(10100); return asked.length;
};
out.tap = await quick(() => page.on.pointerdown()); out.key = await quick(() => keys[0]({ key: "Tab" }));
out.none = await quick(() => {}); out.back = await quick(() => { for (const f of ready) f(); });
""")
        self.assertEqual((r["tap"], r["key"]), (5, 5))
        self.assertLessEqual(r["none"], 1)
        self.assertLessEqual(r["back"], 2)                                  # the connection came back: nobody tapped

    def test_a_late_report_does_not_undo_what_was_said_after_the_tap(self):
        """The answer to the first report was lost: told again, it is as old as the tap."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100);
c._api = (p, b) => (b ? fooodie(p, b).then(() => new Promise(() => {})) : fooodie(p, b));
await tap(c, "Next ›"); await pass(3e3); speak("step", 2); c._api = fooodie; await pass(31e3); out.said = at(c);
speak("step", 1); lost = true; await tap(c, "‹ Back"); await tap(c, "‹ Back"); await pass(3e3); lost = false;
await pass(31e3); out.tapped = at(c);
""")
        self.assertEqual(r, {"said": "Step 3 of 3", "tapped": "Step 1 of 3"})

    def test_said_while_the_page_is_opened_again(self):
        """Between the question what was said meanwhile and the report that the page is open."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100); let once = true;
c._api = async (p, b) => { if (b && once) { once = false; await later(300); speak("step", 1); } return fooodie(p, b); };
for (const f of ready) f(); await pass(3e3); out.at = at(c);
await pass(60e3); let ago = null; c._api = (p, b) => { if (b) ago = b.ago; return fooodie(p, b); };
for (const f of ready) f(); await settle(); out.ago = ago;                    // followed here already: not anew
""")
        self.assertEqual(r["at"], "Step 2 of 3")
        self.assertLess(r["ago"], 3)

    def test_when_a_step_was_tapped_is_said_by_the_clock_of_fooodie(self):
        """However long a report takes; a slow answer says nothing about the clock. One name for a cooking mode."""
        r = go(SAID + r"""
const told = []; let wait = 0;
const c = make("first", { _api: async (p, b) => {
  const x = { ...await fooodie(p, b), now: now / 1000 - 5000 };
  if (b) told.push([b.action, b.at === undefined ? null : Math.round((now / 1000 - 5000 - b.at) * 10) / 10, b.session]);
  if (wait) await later(wait);
  return x;
} });
c._h.user.is_admin = false; dash.append(c); await settle();
wait = 5000; c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle();
await pass(5100);                                                              // the first answers are slow
c.tree.querySelector(".cook").all().find((b) => b.act && b.textContent.startsWith("Next")).act(); await pass(6e3);
wait = 0; await pass(12e3); await tap(c, "Next"); await pass(100);
clockMoved = -600e3; await tap(c, "‹ Back"); await pass(100);                  // the tablet's clock is set back
await tap(c, "✕"); await settle();
out.told = told.map(([action, late]) => [action, late]);
out.names = new Set(told.map((x) => x[2])).size; out.name = typeof told[0][2];
""")
        self.assertEqual(r["told"], [["open", None], ["step", None], ["step", 0], ["step", None], ["close", None]])
        self.assertEqual((r["names"], r["name"]), (1, "string"))

    def test_a_tap_never_seems_earlier_than_it_was(self):
        """The clock is learnt from an answer that took long to come back, but arrived at once."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100); const taps = [];
c._api = async (p, b) => {
  await later(20); const x = { ...await fooodie(p, b), now: now / 1000 - 5000 };
  if (b) taps.push(b.at - (now / 1000 - 5000 - 0.02));                         // against when it was tapped
  await later(380); return x;
};
await tap(c, "Next ›"); await pass(1e3); await tap(c, "Next ›"); await pass(1e3); out.off = taps.at(-1);
""")
        self.assertGreaterEqual(r["off"], 0)
        self.assertLess(r["off"], 0.05)

    def test_an_answer_during_which_the_clock_was_set_says_nothing_about_it(self):
        """1.4 seconds with the clock set back by 1.1 of them look like a quick answer."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100); const taps = []; let sets = 0;
c._api = async (p, b) => {
  const x = { ...await fooodie(p, b), now: now / 1000 - 5000 };
  if (b) taps.push(b.at === undefined ? null : Math.round((b.at - x.now) * 10) / 10);
  await later(1300); clockMoved += sets; sets = 0; await later(100); return x;
};
await tap(c, "Next ›"); await pass(5e3); sets = -1100; await pass(5e3); taps.length = 0;
await tap(c, "‹ Back"); await pass(100); out.taps = taps;
""")
        self.assertEqual(r["taps"], [None])

    def test_a_clock_set_back_does_not_make_an_old_tap_new(self):
        """Tapped without a network, the clock set back by ten minutes, another step said: that one stays."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100);
lost = true; await tap(c, "Next ›"); await pass(3e3); clockMoved = -600e3; speak("step", 2); await pass(3e3);
lost = false; await pass(31e3); out.said = at(c);
clockMoved = 0; await tap(c, "‹ Back"); await pass(3e3); clockMoved = -600e3; let once = true;
c._api = async (p, b) => { if (b && once) { once = false; await later(300); speak("step", 0); } return fooodie(p, b); };
for (const f of ready) f(); await pass(5e3); out.again = at(c);
""")
        self.assertEqual(r, {"said": "Step 3 of 3", "again": "Step 1 of 3"})

    def test_a_clock_set_forward_does_not_make_a_tap_old(self):
        """Reported again after the clock was set by ten minutes: still with the time of the tap, by Fooodie's clock."""
        r = go(SAID + r"""
const c = await cook(false), taps = []; let away = false;
c._api = async (p, b) => {
  if (away) throw new Error("no network");
  if (b) taps.push(Math.round(b.at - (now / 1000 - 5000)));
  return { ...await fooodie(p, b), now: now / 1000 - 5000 };
};
await pass(5e3); away = true; await tap(c, "Next ›"); await pass(3e3); clockMoved = 600e3; await pass(3e3);
away = false; await pass(31e3); out.taps = taps;
""")
        self.assertEqual(len(r["taps"]), 1)
        self.assertTrue(-40 < r["taps"][0] < -5, r)

    def test_one_question_at_a_time(self):
        """Also if the connection comes back several times, during a question, or while questions fail."""
        r = go(SAID + r"""
const c = await cook(false); await pass(2100); slow = 500; await pass(2000);
for (let j = 0; j < 5; j++) { for (const f of ready) f(); await pass(100); }
slow = 0; await pass(5e3); asked.length = 0; await pass(20e3); out.n = asked.length;
fail = { status: 502, own: false }; await pass(2100); posts.length = 0; for (const f of ready) f(); await settle();
out.failing = [...posts]; fail = null; speak("step", 1); await pass(31e3); out.back = [at(c), posts];
""")
        self.assertEqual(r, {"n": 10, "failing": [], "back": ["Step 2 of 3", [["open", 1, "there"]]]})

    def test_a_report_without_an_answer(self):
        """The newest step is told once more, before anything is asked; a report refused for good is not."""
        r = go(SAID + r"""
const c = await cook(false), order = []; let how = null; await pass(2100);
c._api = (p, b) => {
  if (p.startsWith("assist")) order.push(b ? "told" : "asked");
  return b && how ? how() : fooodie(p, b);
};
how = () => new Promise(() => {}); await tap(c, "Next ›"); await pass(3e3); await tap(c, "Next ›"); asked.length = 0;
await pass(9e3); out.asked = asked.length; how = null; posts.length = order.length = 0; await pass(31e3);
out.told = [...posts]; out.first = order[0];
speak("step", 0); await pass(2100); out.at = at(c);
let refused = 0; how = async () => { refused += 1; throw Object.assign(new Error("no"), { status: 400, own: true }); };
await tap(c, "Next ›"); await pass(20e3); out.refused = refused;
let answers = []; how = () => new Promise((ok, no) => answers.push({ ok, no })); asked.length = 0;
await tap(c, "Next ›"); await tap(c, "‹ Back"); answers[0].ok(); await pass(3e3); out.older = asked.length;
""")
        self.assertEqual(r, {"asked": 0, "told": [["step", 2, "there"]], "first": "told", "at": "Step 1 of 3",
                             "refused": 1, "older": 0})


if __name__ == "__main__":
    unittest.main()
