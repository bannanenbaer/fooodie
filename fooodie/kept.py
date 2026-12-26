# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Results remembered for texts, bounded by the characters held and not by their number: 4,096 ordinary steps are nothing,
4,096 crafted ones of 20,000 characters fill the memory (scan 2026-12-23 F17)."""
import collections
import threading

ENTRY = 200                    # what an entry costs besides its text


class Kept:
    def __init__(self, limit):
        self._limit, self._held = limit, 0
        self._items: collections.OrderedDict = collections.OrderedDict()
        self._lock = threading.Lock()

    def get(self, key, size, make):
        """The result for key, made with make() if it is not there; size: the characters it stands for, or how to count them."""
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key][1]
        value = make()
        size = (size(value) if callable(size) else size) + ENTRY
        with self._lock:
            if size <= self._limit and key not in self._items:
                self._items[key] = (size, value)
                self._held += size
                while self._held > self._limit:            # the longest unused go first
                    self._held -= self._items.popitem(last=False)[1][0]
        return value
