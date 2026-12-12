# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-12, printing: no picture comment reaches a printer (F8), a hanging printer search does not
block every print (F27), and only two recipe sheets are rendered at a time (F36)."""
import io
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from PIL import Image

import api
import plan
import recipe_import


class PictureComments(unittest.TestCase):
    def test_a_stored_picture_keeps_no_comment_of_the_page(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        b = io.BytesIO()
        Image.new("RGB", (800, 600), "red").save(b, "JPEG", comment=b"\x1b%-12345X@PJL SET PASSWORD=1")
        with mock.patch.object(recipe_import, "write_folder", return_value=d), \
                mock.patch.object(recipe_import, "nas_images", return_value=None), \
                mock.patch.object(recipe_import, "IMAGES", d):
            recipe_import.image_save(7, b.getvalue())
        for name in ("7.jpg", "7_small.jpg"):
            with open(d + "/" + name, "rb") as f:
                data = f.read()
            self.assertNotIn(b"12345X", data, name)
            self.assertNotIn(b"PJL", data, name)


class PrinterSearch(unittest.TestCase):
    def test_a_hanging_search_does_not_hold_every_print(self):
        found = [{"address": "192.168.1.20"}]
        api._FIND_LOCK.acquire()                          # a search that hangs
        self.addCleanup(api._FIND_LOCK.release)
        with mock.patch.dict(api._FOUND, {"ts": 0.0, "printers": found}), mock.patch.object(api, "FIND_WAIT", 0.05), \
                mock.patch("printer.find") as find:
            self.assertEqual(api._find_printers(), found)  # the last result instead of waiting for ever
        find.assert_not_called()


class RenderLimit(unittest.TestCase):
    def test_a_third_sheet_at_once_is_turned_away(self):
        started, go = threading.Barrier(3, timeout=10), threading.Event()

        def slow():
            started.wait()
            go.wait(5)
            return b"%PDF"
        threads = [threading.Thread(target=api._rendered, args=(slow,)) for _ in range(2)]
        try:
            for t in threads:
                t.start()
            started.wait()                                 # both renders are running (a failing render breaks the wait)
            with self.assertRaises(plan.Unavailable):
                api._rendered(lambda: b"%PDF")
        finally:
            go.set()
            started.abort()
            for t in threads:
                t.join(10)
        self.assertEqual(api._rendered(lambda: b"ok"), b"ok")             # free again afterwards


if __name__ == "__main__":
    unittest.main()
