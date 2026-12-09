# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""README screenshots (tools/screenshots.py): the right pictures in the right sizes, referenced in the README, covered by REUSE."""
import importlib.util
import io
import os
import pathlib
import re
import tempfile
import unittest
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
spec = importlib.util.spec_from_file_location("screenshots", os.path.join(ROOT, "tools", "screenshots.py"))
shots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shots)
FOLDER = os.path.join(ROOT, "images", "screenshots")
try:
    from PIL import Image
except ImportError:          # Pillow missing: these tests are skipped
    Image = None


class Screenshots(unittest.TestCase):
    def files(self):
        return ["%s-%s.png" % (n, v) for n in shots.SHOTS for v in shots.VIEWS] + ["demo.gif"]

    def test_sizes_as_asked(self):
        self.assertEqual(shots.VIEWS["desktop"]["viewport"], {"width": 1280, "height": 800})
        self.assertEqual(shots.VIEWS["phone"]["viewport"], {"width": 390, "height": 844})
        self.assertEqual(shots.SHOTS, ("plan", "vote", "cooking", "shopping"))

    @unittest.skipUnless(Image, "Pillow not installed")
    def test_pictures_present(self):
        for name in self.files():
            with self.subTest(name):
                with Image.open(os.path.join(FOLDER, name)) as img:
                    if name.endswith("-desktop.png"):
                        self.assertEqual(img.size, (1280, 800), name)
                    elif name.endswith("-phone.png"):
                        self.assertEqual(img.size, (780, 1688), name)       # 390×844 at twice the pixel density
                    else:
                        self.assertEqual(img.width, 800)
                        self.assertGreater(getattr(img, "n_frames", 1), 4)
        self.assertEqual(sorted(os.listdir(FOLDER)), sorted(self.files()))

    def test_readme_shows_them_and_links_the_demo(self):
        readme = pathlib.Path(os.path.join(ROOT, "README.md")).read_text(encoding="utf-8")
        self.assertIn("[▶ Try the live demo](https://bannanenbaer.github.io/fooodie/)", readme[:1500])
        features = readme[readme.index("## Features"):]
        for name in self.files():
            with self.subTest(name):
                self.assertIn("images/screenshots/" + name, features)

    def test_reuse_covers_them(self):
        toml = pathlib.Path(os.path.join(ROOT, "REUSE.toml")).read_text(encoding="utf-8")
        self.assertTrue(re.search(r'path = \["images/screenshots/\*\*"\]', toml))

    def test_local_server_only(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
                f.write("demo")
            srv, url = shots.serve(d)
            try:
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open(url + "index.html", timeout=10) as r:      # local test server only
                    self.assertEqual(r.read(), b"demo")
            finally:
                srv.shutdown()
                srv.server_close()

    @unittest.skipUnless(Image, "Pillow not installed")
    def test_png_keeps_pixels(self):
        img = Image.new("RGB", (8, 4), "#123456")
        buf = io.BytesIO()
        img.save(buf, "PNG")
        with Image.open(io.BytesIO(shots.png(buf.getvalue()))) as out:
            self.assertEqual(out.tobytes(), img.tobytes())


if __name__ == "__main__":
    unittest.main()
