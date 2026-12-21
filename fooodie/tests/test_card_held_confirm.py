# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js, step 2 of the shopping list: a preview holding only fresh things held back for later (“fresh shortly
before”) can be confirmed – confirming saves them (CodeRabbit on #194, outside the diff)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class HeldConfirm(unittest.TestCase):
    def test_what_can_be_confirmed(self):
        r = run(r"""
console.log(JSON.stringify([fooodieToConfirm({ items: [], held: [] }), fooodieToConfirm({ items: [] }),
  fooodieToConfirm({ items: ["Milch: 1 l"], held: [] }), fooodieToConfirm({ items: [], held: [{ name: "lachs" }] })]));
""")
        self.assertEqual(r, [False, False, True, True])


if __name__ == "__main__":
    unittest.main()
