# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-18 (CLAUDE-SECURITY-20261218-155104): import pictures, the home network, the NAS."""
import io
import os
import ntpath
import posixpath
import tempfile
import unittest
from unittest import mock

from PIL import Image

import net
import read
import recipe_import
import server


def picture(fmt, size, mode="RGB"):
    out = io.BytesIO()
    Image.new(mode, size, "white").save(out, fmt)
    return out.getvalue()


class Pictures(unittest.TestCase):
    """F6: pictures of a foreign recipe page are decoded in full only up to 20 MP (not JPEG) and made small first."""

    def test_large_png_is_refused_large_jpeg_is_read_scaled(self):
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 1000):
            with self.assertRaisesRegex(ValueError, "too large"):
                recipe_import.image_open(picture("PNG", (40, 30)))
            # JPEG: read scaled down by draft – counted as it is decoded (scan 2026-12-19 F16)
            self.assertEqual(recipe_import.image_open(picture("JPEG", (80, 60)), 10).format, "JPEG")
            with self.assertRaisesRegex(ValueError, "too large"):
                recipe_import.image_open(picture("JPEG", (80, 60)), 40)          # draft halves it: still 1200 pixels

    def test_small_first_then_turned(self):
        im = Image.new("RGB", (400, 100), "white")
        exif = im.getexif()
        exif[0x0112] = 6                                    # turned by 90 degrees
        out = io.BytesIO()
        im.save(out, "JPEG", exif=exif)
        small = recipe_import.image_small(out.getvalue(), 200)
        self.assertEqual((small.size, small.mode), ((50, 200), "RGB"))
        self.assertEqual(recipe_import.image_small(picture("PNG", (300, 300), "RGBA"), 100).size, (100, 100))
        # a step picture is judged by its size as sent: a wide one (3200 x 200) stays, a tiny one goes
        self.assertEqual(recipe_import.image_small(picture("PNG", (3200, 200)), 1600, min_side=120).size, (1600, 100))
        self.assertIsNone(recipe_import.image_small(picture("PNG", (300, 100)), 1600, min_side=120))


class HomeNetwork(unittest.TestCase):
    """F11: an IPv6 address of the home's prefix looks public – pages are fetched over IPv4 only."""

    def setUp(self):
        net._cache.clear()

    def tearDown(self):
        net._cache.clear()

    def test_ipv4_only(self):
        both = [(0, 0, 0, "", ("2a00:1450:4001::1", 0)), (0, 0, 0, "", ("93.184.216.34", 0))]
        with mock.patch("socket.getaddrinfo", return_value=both), mock.patch.object(net, "_own_addresses", return_value={"10.0.0.2"}):
            self.assertEqual(net.resolve("example.org"), ["93.184.216.34"])
        only6 = [(0, 0, 0, "", ("2a00:1450:4001::1", 0))]
        with mock.patch("socket.getaddrinfo", return_value=only6), mock.patch.object(net, "_own_addresses", return_value={"10.0.0.2"}):
            self.assertRaises(net.Internal, net.resolve, "v6only.example")
            self.assertTrue(net.internal("http://[2a00:1450:4001::1]/rezept"))


class NasFolder(unittest.TestCase):
    """F18: the picture folder on the NAS is opened once, without following a link at its name."""

    def test_target_folder(self):
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": "/media/nas"}), \
                mock.patch.object(recipe_import, "IMAGES", "/data/images"), \
                mock.patch("os.path.join", posixpath.join), mock.patch("os.path.dirname", posixpath.dirname), \
                mock.patch("os.path.basename", posixpath.basename), \
                mock.patch.object(recipe_import, "open_nas", return_value=7) as nas, \
                mock.patch.object(recipe_import, "open_folder", return_value=8) as opened:
            self.assertEqual(recipe_import.target_folder("/media/nas/images"), 7)
            self.assertEqual(nas.call_args[0], ("images", "/media/nas"))
            self.assertEqual(recipe_import.target_folder("/data/images"), 8)
            self.assertEqual(opened.call_args[0], ("/data", "images"))             # as configured, no link at its name
            with mock.patch.object(recipe_import, "IMAGES", "/data/images/"):       # a slash at the end: still its name
                recipe_import.target_folder("/data/images/")
                self.assertEqual(opened.call_args[0], ("/data", "images"))
            with mock.patch.object(recipe_import, "IMAGES", "/media/nas/images"):   # the same folder: the NAS way
                self.assertEqual(recipe_import.target_folder("/media/nas/images"), 7)
            # CodeRabbit on #175: the admin changed the NAS setting while a picture was being saved – the write stays in
            # the NAS folder it was chosen in, opened without following a link (not as a plain folder, not in the new one)
            os.environ["FOOODIE_NAS"] = "/media/other"
            self.assertEqual(recipe_import.target_folder("/media/nas/images"), 7)
            self.assertEqual(nas.call_args[0], ("images", "/media/nas"))
            os.environ["FOOODIE_NAS"] = ""
            self.assertEqual(recipe_import.target_folder("/media/nas /images"), 7)               # a name ending in a space
            self.assertEqual(nas.call_args[0], ("images", "/media/nas "))
            self.assertEqual(recipe_import.target_folder("/data/x/../images"), 7)   # not the local folder by its text
            os.environ["FOOODIE_NAS"] = " /media/nas "                             # spaces around: the same folder
            self.assertEqual(recipe_import.trust_nas(), recipe_import.trust_nas(nas="/media/nas"))
            os.environ["FOOODIE_NAS"] = "/media/nas/"                              # a slash at the end: the same key
            self.assertEqual(recipe_import.trust_nas(), recipe_import.trust_nas(nas="/media/nas"))
        # CodeRabbit on #175: a “..” after a link is resolved as written, not cut away first
        with mock.patch("os.path.realpath", side_effect=lambda p: "resolved:" + p):
            self.assertEqual(recipe_import.trust_nas(nas="/cfg/link/../recipes"), "resolved:/cfg/link/../recipes")
            self.assertEqual(recipe_import.trust_nas(nas="/"), "resolved:/")
            with mock.patch("os.path.splitdrive", ntpath.splitdrive), mock.patch("os.sep", "\\"):
                self.assertEqual(recipe_import.trust_nas(nas="C:\\"), "resolved:C:\\")        # a drive's root stays one
            self.assertEqual(opened.call_count, 2)                                  # only the two local folders

    def test_save_and_move_write_into_the_opened_folder(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(recipe_import, "write_folder", return_value=d), \
                mock.patch.object(recipe_import, "target_folder", return_value=11), \
                mock.patch.object(recipe_import, "write_safely") as write, mock.patch("os.close") as close:
            recipe_import._store("1.jpg", recipe_import._jpeg(Image.new("RGB", (10, 10))))
            self.assertEqual(write.call_args[1]["folder"], 11)
            close.assert_called_with(11)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(recipe_import, "write_folder", return_value=d), \
                mock.patch.object(recipe_import, "target_folder", return_value=None), \
                mock.patch.object(recipe_import, "write_safely") as write, mock.patch("os.close") as close:
            recipe_import._store("2.jpg", recipe_import._jpeg(Image.new("RGB", (10, 10))))  # no folder handle
            self.assertIsNone(write.call_args[1]["folder"])
            close.assert_not_called()
        with tempfile.TemporaryDirectory() as d:
            vm, nas = os.path.join(d, "vm"), os.path.join(d, "nas")
            os.makedirs(vm)
            os.makedirs(os.path.join(nas, "images"))
            with open(os.path.join(vm, "1.jpg"), "wb") as f:
                f.write(b"x")
            stop = RuntimeError("stop")
            with mock.patch.object(recipe_import, "IMAGES", vm), mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), \
                    mock.patch.object(recipe_import, "nas_needed", return_value=True), \
                    mock.patch.object(recipe_import, "write_folder", return_value=os.path.join(nas, "images")), \
                    mock.patch.object(recipe_import, "target_folder", side_effect=[None, 12]), \
                    mock.patch.object(recipe_import, "write_safely") as write, mock.patch("os.close") as close, \
                    mock.patch.object(recipe_import, "left_overs_away"), \
                    mock.patch.object(server, "_backup"), mock.patch("time.sleep", side_effect=stop):
                with self.assertRaises(RuntimeError):
                    server.nas_care()
            self.assertEqual(write.call_args[1]["folder"], 12)
            close.assert_called_with(12)
            self.assertFalse(os.path.exists(os.path.join(vm, "1.jpg")))


if __name__ == "__main__":
    unittest.main()
