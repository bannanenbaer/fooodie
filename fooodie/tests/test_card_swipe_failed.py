# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js, swipe vote: a vote that was not stored is never shown as done – the dish comes back with the reason."""
import unittest

from tests.test_card_startup import NODE, run

SWIPE = r"""
const node = (tag, cls, text) => ({ tag, cls: cls || "", textContent: text || "", kids: [], style: {}, hidden: false, isConnected: true, on: {},
  get children() { return this.kids; }, focus() { active = this; },
  append(...x) { this.kids.push(...x); }, replaceChildren(...x) { this.kids = x; }, setAttribute() {}, addEventListener(k, f) { this.on[k] = f; },
  classList: { list: new Set(), add(x) { this.list.add(x); }, remove(x) { this.list.delete(x); } } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
globalThis.document = { addEventListener() {} };
let later = []; globalThis.setTimeout = (f) => later.push(f);
const frame = node("div"), sent = [], said = []; let refuse = true, status = 400, answer = null;
const c = card({ _h: { user: { name: "Anna" } }, _el: node, _window: () => frame,
  _before: (n) => n, _dayName: () => ["Mo", "1.1."], _imageBox: () => node("div"),
  _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f }),
  _api: async (p, d) => { sent.push([d.suggestion_id, d.value]); await 0; if (refuse) throw Object.assign(new Error("Device not confirmed."), { status });
    return answer || { ok: true, day: { suggestions: [{ id: d.suggestion_id, votes: [{ who: "Anna", value: d.value }] }] } }; },
  _message: (t) => said.push(t) });
let active = null; const hint = node("button");
Object.defineProperty(c, "shadowRoot", { value: { querySelector: () => hint,
  get activeElement() { return active; } } });
const vote = (cards) => { c._votes = cards; c._f_swipe({ cards }); }, open = () => c._votes.map((k) => k.suggestion_id);
const dish = (n) => ({ suggestion_id: n, title: "Dish " + n, date: "x", for_it: [] });
vote([dish(1), dish(2), dish(3)]);
const find = (cls) => all(frame).find((n) => n.cls === cls), press = (t) => all(frame).find((n) => n.tag === "button" && n.textContent === t).press();
const state = () => {
  const x = find("w-card"), why = all(frame).find((n) => n.cls.includes("w-failed"));
  return [x ? find("w-title").textContent : "end",
    x && x.classList.list.has("drops"), why.hidden ? "" : why.textContent,
    open(), later.length];
};
const next = () => later.splice(0).forEach((f) => f());
const out = [];
await press("👍"); out.push(state());                                          // refused
refuse = false;
window.__fooodieCook = { card: { _cookCleanup() {} }, loading: [] };
c._swipeButton({ key: "ArrowRight" }); window.__fooodieCook = undefined;    // another card is cooking
const first = press("👍"); c._swipeButton({ key: "ArrowRight" }); await first; out.push(state());    // once
c._swipeButton({ key: "ArrowLeft" }); next(); out.push(state());              // while it flies away: not the next dish
await press("👎"); next(); out.push(state());
refuse = true; await press("⭐"); out.push(state()); press("Later"); out.push(state());
const end = () => all(frame).map((n) => n.textContent).filter((t) => /rated/.test(t))[0];
out.push(all(frame).map((n) => n.textContent).filter((t) => /rated/.test(t)), sent);
// no answer: not claimed as refused; “Later” while a vote is under way moves on, its answer comes late and moves nothing more
status = 504; frame.replaceChildren(); vote([dish(4), dish(5)]);
await press("👎"); out.push(state());
let slow = press("👎"); press("Later"); out.push(state()); await slow; out.push(state(), said.splice(0));
refuse = false; slow = press("👍"); press("Later"); out.push(end()); await slow; out.push(end(), later.length);
// closed meanwhile: the refusal is still said, and the timer of a stored vote touches nothing
refuse = true; status = 400; frame.replaceChildren(); vote([dish(6), dish(7)]);
let loads = 0; c._votesDone = () => loads++;
slow = press("👍"); frame.isConnected = false; await slow; out.push(said.splice(0));
refuse = false; frame.replaceChildren(); vote([dish(6), dish(7)]);
slow = press("👍"); await slow; out.push(loads);     // stored when it was closed
refuse = true; status = 504; frame.replaceChildren(); vote([dish(6), dish(7)]); c._voted = false; loads = 0;
let looks = 0; c._votesCheck = () => looks++;
slow = press("👍"); await slow; const unsure = [loads, c._voted, looks];     // maybe stored: the plan loads
frame.isConnected = true; frame.replaceChildren(); vote([dish(6), dish(7)]); await press("👍");
unsure.push(loads, looks);
refuse = false; await press("👍"); out.push([...unsure, looks]);             // stored: it may have settled its day
frame.isConnected = false; said.splice(0); later.splice(0); status = 400;
refuse = true; frame.replaceChildren();
frame.isConnected = true; refuse = false; frame.replaceChildren(); vote([dish(8), dish(9)]);
await press("👍"); frame.isConnected = false; next(); out.push(state()[0]);
// “Later” while a stored dish flies away: the next dish is not skipped
frame.isConnected = true; frame.replaceChildren(); vote([dish(10), dish(11), dish(12)]);
await press("👍"); press("Later"); next(); out.push(state()[0]);
// answered, but this person's vote is not in it: an empty page of a proxy, someone else's name, another value
const wrong = [];
for (answer of [{}, { ok: true, day: { suggestions: [{ id: 11, votes: [{ who: "Ben", value: "yes" }] }] } },
  { ok: true, day: { suggestions: [{ id: 11, votes: [{ who: "Anna", value: "no" }] }] } }]) { await press("👍"); wrong.push(state().slice(0, 3)); }
out.push(wrong, [hint.textContent, hint.hidden]);
answer = null; await press("👍"); next(); await press("👍"); out.push([open(), hint.hidden]);
// the keyboard: on the same button of the next dish, at the end on the only one left
frame.replaceChildren(); vote([dish(13), dish(14)]); const held = [];
for (let i = 0; i < 2; i++) {
  active = all(frame).find((n) => n.tag === "button" && n.textContent === "⭐");
  await press("⭐"); next(); held.push(active.textContent);
}
out.push(held);
frame.replaceChildren(); vote([dish(15)]); await press("👎"); next(); out.push(end());
console.log(JSON.stringify(out));"""


@unittest.skipUnless(NODE, "Node.js needed")
class VoteNotStored(unittest.TestCase):
    def test_the_dish_comes_back_with_the_reason(self):
        refused, stored, second, third, again, end, text, sent, *more = run(SWIPE)
        reason = "Your vote was not saved. Device not confirmed."
        self.assertEqual(refused, ["Dish 1", False, reason, [1, 2, 3], 0])     # still open
        self.assertEqual(stored, ["Dish 1", True, "", [2, 3], 1])
        self.assertEqual(second, ["Dish 2", False, "", [2, 3], 0])
        self.assertEqual(third, ["Dish 3", False, "", [3], 0])
        self.assertEqual(again, ["Dish 3", False, reason, [3], 0])
        self.assertEqual(end, ["end", None, "", [3], 0])
        self.assertEqual(text, ["2 dishes rated, 1 of them 👍."])              # only what is stored counts
        self.assertEqual(sent[:4], [[1, "yes"], [1, "yes"], [2, "no"], [3, "must"]])
        text = "No answer – maybe your vote did not arrive. Please vote again, that does no harm."
        unclear = text + " (Device not confirmed.)"
        silent, on, late, told, before, after, timers, closed, late_load, unsure, *more = more
        self.assertEqual(unsure, [1, True, 0, 1, 1, 2])
        still, not_skipped, wrong, hint, none, held, one_against = more
        self.assertEqual(silent, ["Dish 4", False, "Dish 4: " + unclear, [4, 5], 0])
        self.assertEqual((on, late), (["Dish 5", False, "", [4, 5], 0],) * 2)                # both stay open
        self.assertEqual(told, ["Dish 4: " + unclear])
        self.assertEqual((before, after, timers), ("0 dishes rated, 0 of them 👍.", "1 dish rated 👍.", 0))
        self.assertEqual((closed, late_load), (["Dish 6: " + reason], 1))
        self.assertEqual((still, not_skipped), ("Dish 8", "Dish 11"))
        self.assertEqual(wrong, [["Dish 11", False, "Dish 11: " + text + " (no response)"]] * 3)     # never “done” for these
        self.assertEqual((hint, none), (["Vote (2)", False], [[], True]))
        self.assertEqual(held, ["⭐", "To the plan"])
        self.assertEqual(one_against, "1 dish rated.")


if __name__ == "__main__":
    unittest.main()
