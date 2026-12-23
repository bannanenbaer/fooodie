# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js, swipe vote: a vote that was not stored is never shown as done – the dish comes back with the reason."""
import unittest

from tests.test_card_startup import NODE, run

SWIPE = r"""
const node = (tag, cls, text) => ({ tag, cls: cls || "", textContent: text || "", kids: [], style: {}, hidden: false, isConnected: true, on: {},
  append(...x) { this.kids.push(...x); }, replaceChildren(...x) { this.kids = x; }, setAttribute() {}, addEventListener(k, f) { this.on[k] = f; },
  classList: { list: new Set(), add(x) { this.list.add(x); }, remove(x) { this.list.delete(x); } } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
globalThis.document = { addEventListener() {} };
let later = []; globalThis.setTimeout = (f) => later.push(f);
const frame = node("div"), sent = []; let refuse = true;
const c = card({ _el: node, _window: () => frame, _before: (n) => n, _dayName: () => ["Mo", "1.1."], _imageBox: () => node("div"),
  _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f }),
  _api: async (p, d) => { sent.push([d.suggestion_id, d.value]); await 0; if (refuse) throw new Error("Device not confirmed."); } });
const dish = (n) => ({ suggestion_id: n, title: "Dish " + n, date: "x", for_it: [] });
c._f_swipe({ cards: [dish(1), dish(2), dish(3)] });
const find = (cls) => all(frame).find((n) => n.cls === cls), press = (t) => all(frame).find((n) => n.tag === "button" && n.textContent === t).press();
const state = () => {
  const x = find("w-card"), hint = all(frame).find((n) => n.cls.includes("w-failed"));
  return [x ? find("w-title").textContent : "end", x && x.classList.list.has("drops"), hint.hidden ? "" : hint.textContent, [...c._swipeSeen], later.length];
};
const next = () => later.splice(0).forEach((f) => f());
const out = [];
await press("👍"); out.push(state());                                          // refused
refuse = false;
const first = press("👍"); c._swipeButton({ key: "ArrowRight" }); press("Later"); await first; out.push(state());    // once, nothing in between
c._swipeButton({ key: "ArrowLeft" }); next(); out.push(state());              // while it flies away: not the next dish
await press("👎"); next(); out.push(state());
refuse = true; await press("⭐"); out.push(state()); press("Later"); out.push(state());
out.push(all(frame).map((n) => n.textContent).filter((t) => /rated/.test(t)), sent);
console.log(JSON.stringify(out));"""


@unittest.skipUnless(NODE, "Node.js needed")
class VoteNotStored(unittest.TestCase):
    def test_the_dish_comes_back_with_the_reason(self):
        refused, stored, second, third, again, end, text, sent = run(SWIPE)
        reason = "Your vote was not saved. Device not confirmed."
        self.assertEqual(refused, ["Dish 1", False, reason, [], 0])            # asked again next time, too: not “seen”
        self.assertEqual(stored, ["Dish 1", True, "", [1], 1])
        self.assertEqual(second, ["Dish 2", False, "", [1], 0])
        self.assertEqual(third, ["Dish 3", False, "", [1, 2], 0])
        self.assertEqual(again, ["Dish 3", False, reason, [1, 2], 0])
        self.assertEqual(end, ["end", None, "", [1, 2, 3], 0])
        self.assertEqual(text, ["2 dishes rated, 1 of them 👍."])              # only what is stored counts
        self.assertEqual(sent, [[1, "yes"], [1, "yes"], [2, "no"], [3, "must"]])


if __name__ == "__main__":
    unittest.main()
