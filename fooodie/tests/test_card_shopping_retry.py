# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js, step 1 of the shopping list: while a list is being written the server answers “please try again” – the window
says so and offers it, it does not stay on “Loading dishes …” (independent review)."""
import unittest

from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go


@unittest.skipUnless(NODE, "node not installed")
class ShoppingRetry(unittest.TestCase):
    def test_the_window_offers_to_try_again(self):
        r = go(r"""
El.prototype.replaceChildren = function (...k) { for (const x of [...this.children]) x.remove(); this.append(...k); };
const window_ = el("div", "dialog"); top.append(window_);
const shown = [], asked = [];
const c = timers({ _window: () => window_, _days: () => 7, _retailerBar: async () => {}, _show: (k, o) => shown.push([k, o]),
  _api: async (p) => { asked.push(p); throw new Error("being written"); } });
await c._f_shopping();
const items = window_.querySelector(".shop-choice");
const again = items.querySelector("button"); again.act();
console.log(JSON.stringify([items.children.map((x) => x.textContent), items.children[0].attrs.role, asked, shown]));
""")
        self.assertEqual(r, [["being written", "Try again"], "alert", ["shopping"], [["shopping", {"back": True}]]])


if __name__ == "__main__":
    unittest.main()
