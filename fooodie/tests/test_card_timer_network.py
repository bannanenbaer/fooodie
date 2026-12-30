# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: kitchen timers while requests are slow or lost – a stop is kept, a start waits, an older list changes
nothing. Run in node with a small stand-in page."""
import unittest

from tests.test_card_cook_reconnect import PAGE
from tests.test_card_startup import NODE, run
from tests.test_card_timer_sheet import DOM

SERVER = PAGE + r"""
// a small server with timers: each request can be held back, or its answer lost
const server = { timers: [], next: 3, sent: [], hold: [], lose: new Set(), down: false };
const dish = { id: 7, title: "Dal", ingredients: [], steps: ["1 Minute rühren.", "Kochen."] };
const shown = () => ({ timers: server.timers.map((t) => ({ ...t, rest: (t.end - now) / 1000 })) });
const answer = async (p, body) => {
  if (p.startsWith("recipe/")) return dish;
  if (!p.startsWith("timers")) return {};
  const what = !body ? "list" : p === "timers" ? "start" : "stop";
  if (body) server.sent.push([what, Math.round((now - 1e12) / 1000)]);
  const held = server.hold.find((h) => h.what === what && !h.taken);
  if (held) { held.taken = true; await held.wait; }
  if (what === "start" && server.refuse) throw Object.assign(new Error("Too many timers"), { status: 400, own: true });
  if (server.down) throw new Error("no network");
  let r = null;
  if (what === "start") {
    let t = server.timers.find((x) => x.recipe_id === body.recipe_id && x.step === body.step), existing = !!t;
    if (!t) server.timers.push(t = { id: server.next++, recipe_id: body.recipe_id, step: body.step, label: body.label,
      who: "Kiosk", start: body.mark,
                                     seconds: body.seconds, end: now + body.seconds * 1000 });
    r = { timer: { ...t, rest: (t.end - now) / 1000, existing }, ...shown() };
  } else if (what === "stop") {
    const id = Number(p.split("/")[1]); server.timers = server.timers.filter((t) => t.id !== id);
    r = { ...shown(), stopped: [id] };
  } else r = shown();
  if (held && held.late) await held.late;
  if (server.empty) { server.empty = false; server.timers = []; return null; }
  if (server.lose.delete(what)) throw new Error("no answer");
  return r;
};
const holdBack = (what, late) => { let go; const until = new Promise((ok) => { go = ok; });
  server.hold.push(late ? { what, late: until } : { what, wait: until }); return go; };
const cook = async (o = {}) => { const c = make("first", { _api: answer, ...o }); dash.append(c); await settle();
  await c._cooking_mode({ id: 7 }, "", null); await settle(); return c; };
const chips = (c) => c.tree.querySelectorAll(".c-chip").map((x) => x.textContent);
const step = async (c) => { c.tree.querySelector(".c-timer").act(); await settle(); };
const stopChip = async (c, n = 0) => { const chip = () => c.tree.querySelectorAll(".c-chip")[n];
  chip().act(); now += 1000; chip().act(); await settle(); };
const ids = () => server.timers.map((t) => t.id);
"""


def go(script):
    return run(SERVER + script + "\nconsole.log(JSON.stringify(out));")


@unittest.skipUnless(NODE, "node not installed")
class SlowOrLost(unittest.TestCase):
    def test_a_stop_is_kept_when_the_answer_to_the_start_is_lost(self):
        r = go(r"""
const c = await cook(); const answered = holdBack("start", true); server.lose.add("start");
await step(c); out.there = ids(); await stopChip(c); out.hidden = chips(c);
answered(); await settle(); await settle(); out.end = [ids(), chips(c)];
await pass(20e3); out.later = chips(c);
""")
        self.assertEqual(r, {"there": [3], "hidden": [], "end": [[], []], "later": []})

    def test_also_when_the_network_is_away_for_a_moment(self):
        r = go(r"""
const c = await cook(); const answered = holdBack("start", true); server.lose.add("start");
await step(c); await stopChip(c); server.down = true; answered(); await settle(); out.away = ids();
await pass(7e3); server.down = false; await pass(7e3); out.end = [ids(), chips(c)];
""")
        self.assertEqual(r, {"away": [3], "end": [[], []]})

    def test_an_answer_without_a_list_is_asked_again(self):
        """A proxy's page instead of the list: neither the stop nor a new start of the step is lost."""
        r = go(r"""
let pages = 0; const told = [], proxied = async (p, b) => (p === "timers" && pages && pages-- ? null : answer(p, b));
const c = await cook({ _api: proxied, _message(m) { told.push(m); } });
const answered = holdBack("start", true); server.lose.add("start");
await step(c); await stopChip(c); pages = 2; answered(); await settle(); await step(c); out.waits = chips(c);
await pass(12e3); out.end = [ids(), chips(c).length, told];
""")
        self.assertEqual(r, {"waits": ["⏱ 1 · …"], "end": [[4], 1, ["no answer"]]})   # told once: of the lost start

    def test_started_anew_after_a_lost_answer_it_begins_at_the_full_time(self):
        r = go(r"""
const c = await cook(); const answered = holdBack("start", true); server.lose.add("start");
await step(c); await pass(3e3); await stopChip(c); const looks = holdBack("list");
answered(); await settle(); await step(c); out.waits = chips(c);
looks(); await settle(); await settle(); await pass(1e3); out.end = [ids(), chips(c)];
""")
        self.assertEqual(r["waits"], ["⏱ 1 · …"])
        self.assertEqual(r["end"], [[4], ["⏱ 1 · 0:59"]])

    def test_a_slow_start_is_shown_once_and_stays_when_its_answer_is_lost(self):
        r = go(r"""
const c = await cook(); const answered = holdBack("start", true); server.lose.add("start");
await step(c); await pass(6e3); out.slow = chips(c);                         // the list knows it already
answered(); await settle(); await settle(); out.lost = [ids(), chips(c)];
""")
        self.assertEqual(r, {"slow": ["⏱ 1 · 0:54"], "lost": [[3], ["⏱ 1 · 0:54"]]})

    def test_a_tap_on_the_step_button_of_a_running_timer_changes_nothing(self):
        r = go(r"""
const c = await cook(); const button = () => c.tree.querySelector(".c-timer");
const hint = () => c.tree.querySelector(".c-timer-hint").hidden === true;
out.before = [button().textContent, hint()];
await step(c); await pass(20e3); await step(c);
out.running = [server.sent.map((x) => x[0]), ids(), chips(c), button().textContent, hint()];
await pass(41e3); out.rings = [button().textContent, hint()];
await step(c); out.answered = [button().textContent, hint(), server.sent.map((x) => x[0])];
""")
        self.assertEqual(r, {"before": ["⏱ Timer 1 min", True],
                             "running": [["start"], [3], ["⏱ 1 · 0:40"], "⏱ 0:40", False],
                             "rings": ["⏰ Time's up!", True],
                             "answered": ["⏱ Timer 1 min", True, ["start", "stop"]]})

    def test_a_restart_counts_only_once_it_is_sent(self):
        r = go(r"""
const c = await cook(); await step(c); const stops = holdBack("stop");
await stopChip(c); await step(c); await pass(90e3);
out.waits = [chips(c), server.sent.map((x) => x[0]), c.tree.querySelector(".c-timer-hint").hidden];
stops(); await settle(); await settle(); out.sent = server.sent.map((x) => x[0]); await pass(10e3);
out.counts = [chips(c), ids()];
""")
        self.assertEqual(r["waits"], [["⏱ 1 · …"], ["start", "stop"], True])     # does not count, does not ring
        self.assertEqual(r["sent"], ["start", "stop", "start"])
        self.assertEqual(r["counts"], [["⏱ 1 · 0:50"], [4]])

    def test_a_stop_that_failed_comes_back_in_cooking_mode_without_a_connection(self):
        """Another card of the page keeps the bar: the cooking mode that stopped the timer shows it again itself."""
        r = go(r"""
const other = make("other", { _api: answer }); dash.append(other); await settle();
const c = await cook(); await step(c); server.down = true;
await stopChip(c); out.hidden = chips(c); await pass(15e3); out.tries = chips(c);
await pass(10e3); out.back = chips(c); await pass(40e3); out.rings = chips(c);
""")
        self.assertEqual((r["hidden"], r["tries"]), ([], []))
        self.assertRegex(r["back"][0], r"^⏱ 1 · 0:3\d$")
        self.assertEqual(r["rings"], ["⏰ 1 · 0:00"])

    def test_what_another_device_or_a_new_session_started_is_not_stopped(self):
        """The clean-up after a lost start stops only what that start began."""
        r = go(r"""
const c = await cook(); let answered = holdBack("start"); server.down = true;       // never reaches the server
await step(c); await stopChip(c); answered(); await settle();
server.timers.push({ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 60, end: now + 40e3 });
server.down = false; await pass(12e3); out.other = [ids(), server.sent.map((x) => x[0])];
server.timers = []; await pass(6e3); answered = holdBack("start"); server.lose.add("start");
await step(c); await stopChip(c); await tap(c, "✕"); await c._cooking_mode({ id: 7 }, "", null); await settle();
await step(c); const mine = ids(); server.lose.add("start"); answered(); await settle(); await pass(12e3);
out.anew = [mine.length, ids().length, chips(c).length];
""")
        self.assertEqual(r["other"], [[50], ["start"]])
        self.assertEqual(r["anew"], [1, 1, 1])

    def test_a_lost_or_refused_start_does_not_stop_a_later_one_of_the_same_person(self):
        """On the tablet, minutes later – or before it, seen in a list that comes late."""
        r = go(r"""
const c = await cook(); const dal = (id, end) => ({ id, recipe_id: 7, step: 0, label: "Dal", who: "Kiosk",
  seconds: 60, end });
out.kept = [];
for (const how of ["lost", "refused", "older"]) {
  const answered = holdBack("start");
  if (how === "older") server.timers = [];
  server.down = how !== "refused"; server.refuse = how === "refused";
  await step(c); await stopChip(c); answered(); await settle(); server.refuse = false;
  if (how === "older") {
    server.timers = [dal(70, now + 40e3)]; server.down = false; const late = holdBack("list", true);
    await pass(30e3); late(); await pass(1e3);
  } else { await pass(600e3); server.down = false; server.timers = [dal(60, now + 60e3)]; await pass(12e3); }
  out.kept.push([ids(), chips(c).length]); server.timers = []; await pass(6e3);
}
""")
        self.assertEqual(r["kept"], [[[60], 1], [[60], 1], [[70], 1]])

    def test_also_when_it_began_at_the_same_moment_or_the_list_is_slow(self):
        """The mark of the start decides, not who or when: the same person on the tablet, or a list that took long."""
        r = go(r"""
const c = await cook(); let answered = holdBack("start"); server.down = true;       // never reaches the server
await step(c); await stopChip(c); answered(); await settle(); server.down = false;
server.timers = [{ id: 60, recipe_id: 7, step: 0, label: "Dal", who: "Kiosk", seconds: 60, end: now + 59e3 }];
await pass(12e3); out.tablet = [ids(), chips(c).length]; server.timers = []; await pass(6e3);
answered = holdBack("start", true); server.lose.add("start"); await step(c); await stopChip(c);
const slow = [holdBack("list"), holdBack("list")]; answered(); await settle(); await pass(9e3); out.runs = ids().length;
slow.forEach((go) => go()); await settle(); await pass(1e3); out.slow = [ids(), chips(c)];
""")
        self.assertEqual(r, {"tablet": [[60], 1], "runs": 1, "slow": [[], []]})

    def test_a_stop_without_an_answer_of_fooodie_is_sent_again(self):
        r = go(r"""
let pages = 1; const proxied = async (p, b) => (p.endsWith("/stop") && pages-- > 0 ? null : answer(p, b));
const c = await cook({ _api: proxied }); await step(c); await stopChip(c); out.first = [ids(), chips(c)];
await pass(6e3); out.end = [ids(), chips(c)];
""")
        self.assertEqual(r, {"first": [[3], []], "end": [[], []]})

    def test_started_twice_with_both_answers_lost_it_is_stopped_all_the_same(self):
        """The server hands the timer of the first start to the second: known by either mark."""
        r = go(r"""
const c = await cook(); const first = holdBack("start", true), second = holdBack("start", true);
await step(c); await stopChip(c); await step(c); await stopChip(c); out.runs = ids();
server.lose.add("start"); first(); await settle(); server.lose.add("start"); second(); await settle();
await pass(30e3); out.end = [ids(), chips(c)];
""")
        self.assertEqual(r, {"runs": [3], "end": [[], []]})

    def test_the_timer_started_on_the_tablet_before_is_not_stopped(self):
        r = go(r"""
const c = await cook(); const sent = holdBack("start"); await step(c); await stopChip(c);
server.timers = [{ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Kiosk", seconds: 60, end: now + 60e3 }];
sent(); await settle(); await pass(6e3); out.end = [ids(), chips(c).length];
""")
        self.assertEqual(r["end"], [[50], 1])

    def test_also_when_a_list_names_it_while_the_start_is_on_its_way(self):
        r = go(r"""
const c = await cook(); const sent = holdBack("start"); await step(c);
server.timers = [{ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Kiosk", seconds: 60, end: now + 50e3 }];
await pass(6e3); out.waits = chips(c).length; await stopChip(c); sent(); await settle(); await pass(6e3);
out.end = [ids(), chips(c).length, server.sent.map((x) => x[0])];
""")
        self.assertEqual(r, {"waits": 1, "end": [[50], 1, ["start"]]})

    def test_a_list_that_comes_late_does_not_make_an_answered_timer_ring_again(self):
        r = go(r"""
let rung = 0; Object.defineProperty(globalThis, "navigator", { configurable: true, value: {
  vibrate(pattern) { if (pattern) rung++; } } });     // cooking mode rings and vibrates at once
const c = await cook();
await step(c); await pass(48e3); const late = [holdBack("list", true), holdBack("list", true)]; await pass(14e3);
server.down = true; const alarms = () => c.tree.querySelector(".cook").className.includes("alarming");
out.rings = alarms(); c.tree.querySelector(".c-chip").act(); await settle(); const heard = rung;
await pass(25e3); out.back = [alarms(), rung - heard]; late.forEach((go) => go()); await settle(); await pass(9e3);
out.late = [chips(c).length, alarms(), heard > 0, rung - heard];
""")
        self.assertEqual(r, {"rings": True, "back": [False, 0], "late": [1, False, True, 0]})

    def test_one_that_cannot_be_called_off_is_shown_again_without_a_connection(self):
        """Known only from a list, or from the answer to a start that was made anew: in cooking mode and in the bar."""
        r = go(r"""
for (const how of ["cooking", "bar", "anew"]) {
  server.down = false; server.timers = [];
  const c = await cook(); const answered = holdBack("start", true);
  await step(c); await stopChip(c); const id = ids()[0];
  if (how === "anew") {
    const second = holdBack("start"); await step(c); answered(); await settle(); server.down = true; second();
  } else {
    const real = c._api; c._api = (p, b) => { if (p.endsWith("/stop")) server.down = true; return real(p, b); };
    server.lose.add("start"); answered();
  }
  await settle(); await settle(); if (how === "bar") await tap(c, "✕");
  const hidden = how === "bar" ? 0 : chips(c).length; await pass(26e3);
  const seen = how === "bar" ? c._tw.list.map((t) => t.id === id) : chips(c).map((x) => x.startsWith("⏱ 1 · 0:"));
  out[how] = [hidden, seen]; if (how !== "bar") await tap(c, "✕"); c.remove(); window.__fooodieTimerPages = {};
}
""")
        self.assertEqual(r, {"cooking": [0, [True]], "bar": [0, [True]], "anew": [0, [True]]})

    def test_it_comes_back_on_another_card_when_this_one_is_taken_out(self):
        r = go(r"""
const other = make("second", { _api: answer }); dash.append(other); await settle();
const c = await cook(); await step(c); server.down = true; await stopChip(c); await tap(c, "✕");
c.remove(); other._timersWatch(); await settle(); await pass(26e3);
out.other = ((other._tw || {}).list || []).map((t) => t.id);
""")
        self.assertEqual(r["other"], [3])

    def test_a_closed_cooking_mode_does_not_keep_it_to_itself(self):
        """The answer to a stopped start comes after closing, while an older timer of the step was shown there."""
        r = go(r"""
const c = await cook(); const sent = holdBack("start"); await step(c); await stopChip(c);
server.timers = [{ id: 1, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 60, end: now + 90e3 }];
await pass(6e3); out.shown = chips(c).length; server.timers = []; server.next = 4; await tap(c, "✕");
const real = c._api; c._api = (p, b) => { if (p.endsWith("/stop")) server.down = true; return real(p, b); };
sent(); await settle(); await pass(26e3); out.bar = c._tw.list.map((t) => t.id);
""")
        self.assertEqual(r, {"shown": 1, "bar": [4]})

    def test_of_two_for_one_step_the_newer_comes_back(self):
        r = go(r"""
const c = await cook(); await step(c); server.lose.add("stop"); await stopChip(c);     // stopped, the answer lost
server.timers.push({ id: 4, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 60, end: now + 60e3 });
await pass(4e3); server.down = true;
out.shown = chips(c).length; if (out.shown) await stopChip(c); await pass(30e3);
out.back = [chips(c).length, ids()]; const chip = c.tree.querySelector(".c-chip");
server.down = false; chip.act(); now += 1000; chip.act(); await settle(); out.end = ids();
""")
        self.assertEqual(r, {"shown": 1, "back": [1, [4]], "end": []})

    def test_a_restart_called_off_stops_the_timer_it_began_itself(self):
        """A list gave it the timer of the start before it; its own begins later. Told by its answer, or by a list."""
        r = go(r"""
for (const how of ["answer", "list"]) {
  server.timers = []; server.next = 3; const c = await cook();
  const first = holdBack("start", true); await step(c); await stopChip(c);
  const second = holdBack("start"); await step(c); await stopChip(c); await pass(6e3); const between = ids();
  if (how === "list") server.lose.add("start"); second(); await settle(); await pass(12e3);
  out[how] = [between, server.next, ids(), chips(c)]; first(); await settle(); await tap(c, "✕"); c.remove();
  window.__fooodieTimerPages = {};
}
""")
        self.assertEqual(r, {"answer": [[], 5, [], []], "list": [[], 5, [], []]})

    def test_a_timer_shown_again_is_not_taken_away_by_an_older_list(self):
        r = go(r"""
const c = await cook(); await step(c); const gone = c._api;
c._api = (p, b) => (p.endsWith("/stop") ? Promise.reject(new Error("lost")) : gone(p, b));
await stopChip(c); await pass(12e3); const kept = server.timers; server.timers = [];
const older = [holdBack("list", true), holdBack("list", true)]; await pass(6e3); server.timers = kept;
await pass(4e3); out.back = chips(c).length; older.forEach((go) => go()); await settle(); out.stays = chips(c).length;
""")
        self.assertEqual(r, {"back": 1, "stays": 1})

    def test_a_start_also_waits_for_a_stop_that_begins_while_it_waits(self):
        r = go(r"""
let fail = 1; const flaky = async (p, b) => { if (p.endsWith("/stop") && fail-- > 0) throw new Error("lost");
  return answer(p, b); };
const c = await cook({ _api: flaky }); const first = holdBack("start"); await step(c); await stopChip(c);
let older; c._timerPage().stopping.set(99, { p: new Promise((ok) => { older = ok; }), key: "7|0" });
await step(c); first(); await settle(); c._timerPage().stopping.delete(99); older(); await settle();
await pass(12e3); out.end = [ids(), chips(c).length];
""")
        self.assertEqual(r["end"], [[4], 1])

    def test_a_failed_start_does_not_stop_the_timer_of_a_newer_one(self):
        r = go(r"""
const c = await cook(); const first = holdBack("start", true), second = holdBack("start");
await step(c); await stopChip(c); await step(c); first(); await settle(); await stopChip(c);
await step(c); await settle(); server.refuse = true; second(); await settle(); await pass(12e3);
out.end = [ids(), chips(c).length];
""")
        self.assertEqual(r["end"], [[3], 1])

    def test_a_timer_kept_back_for_a_start_is_shown_once_when_that_start_ends(self):
        """Another device's timer whose stop failed; the start of its step is called off, then refused or answered."""
        r = go(r"""
for (const how of ["refused", "answered"]) {
  server.refuse = false;
  server.timers = [{ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 600, end: now + 600e3 }];
  const c = await cook(); await settle(); const real = c._api;
  c._api = (p, b) => (p.endsWith("/stop") ? Promise.reject(new Error("lost")) : real(p, b));
  await stopChip(c); const sent = holdBack("start"); await step(c); await pass(26e3); await stopChip(c);
  if (how === "refused") { await pass(6e3); server.refuse = true; }
  sent(); await settle(); out[how] = [chips(c).length, ids()];
  await tap(c, "✕"); c.remove(); window.__fooodieTimerPages = {};
}
""")
        self.assertEqual(r, {"refused": [1, [50]], "answered": [1, [50]]})

    def test_a_failed_restart_does_not_stop_somebody_elses_timer(self):
        r = go(r"""
const c = await cook(); const first = holdBack("start"), second = holdBack("start");
await step(c); await stopChip(c); await step(c);
server.timers = [{ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 60, end: now + 60e3 }];
first(); await settle(); server.refuse = true; second(); await settle(); await pass(6e3);
out.end = [ids(), chips(c).length, server.sent.map((x) => x[0])];
""")
        self.assertEqual(r["end"], [[50], 1, ["start", "start"]])

    def test_a_timer_the_bar_hands_on_is_not_taken_for_a_called_off_one(self):
        r = go(r"""
const c = await cook(); const answered = holdBack("start"); server.down = true;
await step(c); await stopChip(c); answered(); await pass(30e3); server.down = false;
server.timers = [{ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 60, end: now + 40e3 }];
await pass(6e3);
holdBack("list"); holdBack("list"); await tap(c, "✕"); await c._cooking_mode({ id: 7 }, "", null); await settle();
out.kept = [ids(), chips(c).length];
""")
        self.assertEqual(r["kept"], [[50], 1])

    def test_somebody_elses_timer_in_the_answer_to_a_stopped_start_runs_on(self):
        r = go(r"""
const c = await cook(); const sent = holdBack("start"); await step(c); await stopChip(c);
server.timers = [{ id: 50, recipe_id: 7, step: 0, label: "Dal", who: "Anna", seconds: 60, end: now + 60e3 }];
sent(); await settle(); await pass(6e3); out.end = [ids(), chips(c).length];
""")
        self.assertEqual(r["end"], [[50], 1])

    def test_an_empty_answer_leaves_no_timer(self):
        r = go(r"""
const told = []; const c = await cook({ _message(m) { told.push(m); } }); server.empty = true;
await step(c); await settle(); out.end = [chips(c), told.length];
""")
        self.assertEqual(r["end"], [[], 1])

    def test_a_first_start_answered_after_the_second_failed_is_stopped(self):
        r = go(r"""
const c = await cook(); const first = holdBack("start"); await step(c); await stopChip(c);
server.refuse = true; await step(c); await settle(); server.refuse = false; first(); await settle(); await pass(6e3);
out.end = [ids(), chips(c)];
""")
        self.assertEqual(r["end"], [[], []])

    def test_a_failed_stop_reaches_the_cooking_mode_opened_since(self):
        r = go(r"""
const c = await cook(); await step(c); server.down = true; await stopChip(c); await tap(c, "✕");
c._api = async (p, b) => (p.startsWith("recipe/") ? dish : answer(p, b));
await c._cooking_mode({ id: 7 }, "", null); await settle(); out.before = chips(c); await pass(25e3);
out.after = chips(c);
await stopChip(c); out.stops = chips(c);
""")
        self.assertEqual(r["before"], [])
        self.assertRegex(r["after"][0], r"^⏱ 1 · 0:3\d$")
        self.assertEqual(r["stops"], [])

    def test_a_quiet_one_rings_at_its_end_after_a_clock_that_was_ahead(self):
        """Answered too early in the bar, the stop lost: the server says that it still runs."""
        r = go(r"""
let rung = 0; const c = await cook({ _timerSound: () => ({ unlock() {}, silence() {}, ring() { rung++;
}, close() {} }) });
await step(c); server.timers[0].end = now + 600e3; await pass(6e3); await tap(c, "✕"); await pass(6e3);
now += 700e3; server.timers[0].end += 700e3; server.down = true; await pass(1e3); out.early = rung > 0;
c._timerStop(3, "7|0"); await pass(30e3); server.down = false; await pass(6e3);
rung = 0; await pass(500e3); out.runs = rung; await pass(100e3); out.end = rung > 0;
""")
        self.assertEqual(r, {"early": True, "runs": 0, "end": True})

    def test_stop_reopen_and_restart_all_offline_the_old_timer_is_shown(self):
        r = go(r"""
const c = await cook(); await step(c); server.down = true; await stopChip(c); await tap(c, "✕");
await c._cooking_mode({ id: 7 }, "", null); await settle();
await step(c); await pass(25e3); out.back = chips(c);
""")
        self.assertRegex(r["back"][0], r"^⏱ 1 · 0:3\d$")

    def test_somebody_elses_timer_ends_a_called_off_start(self):
        """Minutes later the same person starts the step on the tablet: that one runs on."""
        r = go(r"""
const c = await cook(); const sent = holdBack("start"); await step(c); await stopChip(c);
const dal = (id, who) => ({ id, recipe_id: 7, step: 0, label: "Dal", who, seconds: 60, end: now + 60e3 });
server.timers = [dal(50, "Anna")]; sent(); await settle(); await pass(600e3);
server.timers = [dal(60, "Kiosk")]; await pass(6e3); out.end = ids();
""")
        self.assertEqual(r["end"], [60])

    def test_a_restart_stopped_by_its_number_brings_nothing_back(self):
        r = go(r"""
const c = await cook(); await step(c); let fail = true;
c._api = (p, b) => (fail && p.endsWith("/stop") ? Promise.reject(new Error("lost")) : answer(p, b));
await stopChip(c); const again = holdBack("start", true); await step(c); await pass(21e3); fail = false;
await pass(6e3); await stopChip(c); server.lose.add("start"); again(); await settle(); await settle();
out.end = [ids(), chips(c)];
""")
        self.assertEqual(r["end"], [[], []])

    def test_called_off_while_it_waits_it_is_never_sent(self):
        r = go(r"""
const c = await cook(); await step(c); const stops = holdBack("stop");
await stopChip(c); await step(c); await stopChip(c); stops(); await settle(); await settle();
out.sent = server.sent.map((x) => x[0]); out.end = [ids(), chips(c)];
""")
        self.assertEqual(r, {"sent": ["start", "stop"], "end": [[], []]})

    def test_stopped_before_its_answer_a_list_does_not_show_it_again(self):
        r = go(r"""
const c = await cook(); const answered = holdBack("start", true);
await step(c); await stopChip(c); await pass(6e3); out.list = [ids(), chips(c)];
answered(); await settle(); await settle(); out.end = [ids(), chips(c), server.sent.map((x) => x[0])];
""")
        self.assertEqual(r, {"list": [[], []], "end": [[], [], ["start", "stop"]]})

    def test_a_restart_that_a_list_has_shown_is_kept_when_its_answer_is_lost(self):
        r = go(r"""
const c = await cook(); const first = holdBack("start", true); await step(c); await stopChip(c);
const second = holdBack("start", true); await step(c); first(); await settle(); await pass(6e3);
server.lose.add("start"); second(); await settle(); await pass(6e3); out.end = [ids(), chips(c).length];
""")
        self.assertEqual(r, {"end": [[3], 1]})

    def test_offline_the_old_timer_comes_back_when_stop_and_restart_fail(self):
        r = go(r"""
const c = await cook(); await step(c); server.down = true; await stopChip(c); await step(c);
await pass(25e3); out.back = chips(c); await tap(c, "✕"); await pass(1e3); out.bar = c._tw.list.map((t) => t.id);
""")
        self.assertRegex(r["back"][0], r"^⏱ 1 · 0:3\d$")
        self.assertEqual((len(r["back"]), r["bar"]), (1, [3]))

    def test_closed_before_the_stop_fails_the_bar_shows_it(self):
        r = go(r"""
const c = await cook(); await step(c); server.down = true; await stopChip(c); await tap(c, "✕");
await pass(25e3); out.bar = c._tw.list.map((t) => t.id);
""")
        self.assertEqual(r["bar"], [3])

    def test_one_that_rang_and_was_answered_comes_back_without_a_sound(self):
        r = go(r"""
let rung = 0; const c = await cook({ _timerSound: () => ({ unlock() {}, silence() {}, ring() { rung++;
}, close() {} }) });
await step(c); await pass(62e3); server.down = true;
const alarms = () => c.tree.querySelector(".cook").className.includes("alarming");
out.rings = alarms(); c.tree.querySelector(".c-chip").act(); await settle(); await pass(30e3);
out.back = [chips(c), alarms()]; const before = rung; await tap(c, "✕"); await pass(20e3);
out.outside = [c._tw.list.length, rung - before];
""")
        self.assertEqual(r, {"rings": True, "back": [["⏰ 1 · 0:00"], False], "outside": [1, 0]})

    def test_an_answer_outlives_a_start_that_takes_minutes(self):
        r = go(r"""
const c = await cook(); c._timerAnswered(3);
now += 170e3; out.slow = c._timersFresh([{ id: 3 }, { id: 4 }]).map((t) => t.id);       // a request may take 3 minutes
now += 90e3; out.over = c._timersFresh([{ id: 3 }]).map((t) => t.id);
""")
        self.assertEqual(r, {"slow": [4], "over": [3]})

    def test_an_older_list_does_not_remove_a_timer_just_started(self):
        r = go(r"""
let sheet = null; const c = await cook({ _f_timers(o) { sheet = o; } });
c.tree.querySelector(".cook-timer").act(); const lists = holdBack("list", true);
await pass(5e3); const asked = now - 1000;                                   // a list is on its way: it knows no timer
const tea = { id: 9, recipe_id: null, step: null, label: "Tee", seconds: 60, rest: 60 };
server.timers.push({ ...tea, end: now + 60e3 });
now += 500; sheet.started([], asked, { added: tea }); out.started = chips(c);
lists(); await settle(); out.after = chips(c); await pass(5e3); out.next = chips(c).length;
""")
        self.assertEqual(r["started"], ["⏱ Tee · 0:59"])
        self.assertEqual((r["after"], r["next"]), (["⏱ Tee · 0:59"], 1))


@unittest.skipUnless(NODE, "node not installed")
class SheetAndSettings(unittest.TestCase):
    def test_a_timer_handed_to_the_bar_during_a_stop_stays(self):
        r = run(DOM + r"""
let release; const { k } = cooking();
const c = timers({ _api: (p, body) => (body ? new Promise((ok) => { release = ok; })
  : Promise.resolve({ timers: [{ id: 3, label: "Nudeln", rest: 0 }], people: [] })), _timersFresh: (l) => l,
    _timerClock: (s) => String(s) });
await c._f_timers({ within: k });
c._tw = { at: Date.now(), list: [{ id: 3 }, { id: 4 }], seeds: [{ id: 4, at: 1 }] };
const stop = k.querySelector(".list").querySelector("button").act();
c._tw.list.push({ id: 5 }); c._tw.seeds.push({ id: 5, at: Date.now() + 5 });
release({ timers: [], stopped: [3] }); await stop; clearInterval(c._timerDialogTick);
console.log(JSON.stringify(c._tw.list.map((t) => t.id)));
""")
        self.assertEqual(r, [5])                        # 4 was known before the stop: the server has ended it

    def test_the_try_button_drawn_anew_shows_that_it_is_busy(self):
        r = run(DOM + r"""
El.prototype.removeAttribute = function (k) { delete this.attrs[k]; };
let release; const f = Object.assign(el("div", "f-content"), { closest: () => null, before(x) { this.nav = x; } });
top.append(f);
const c = timers({ _window: () => f, _status: {}, _settCat: "reminders", _remembered: (n, d) => d, _mem() {},
  _settField: () => el("div"),
  _api: async (p, d) => (d ? new Promise((ok) => { release = ok; })
    : { categories: [["Reminders", "Reminders"]], values: { timer_announce: true, days: 7 },
      fields: [{ key: "timer_announce", category: "Reminders" }] }) });
await c._f_settings({ category: "Reminders" });
const button = () => f.querySelector(".try-go"), busy = () => [button().dataset.busy || null,
  button().attrs["aria-busy"] || null];
const seen = [busy()], first = button(), tried = first.act(); await new Promise((ok) => setImmediate(ok));
f.nav.querySelectorAll("button").find((b) => b.textContent.includes("Reminders")).act();     // drawn anew meanwhile
seen.push([button() !== first, ...busy()]);
release({ announced: ["Kitchen"] }); await tried; seen.push(busy());
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [[None, None], [True, "1", "true"], [None, None]])


if __name__ == "__main__":
    unittest.main()
