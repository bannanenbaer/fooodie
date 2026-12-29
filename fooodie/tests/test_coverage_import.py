# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recipe import and barcode scanner: the rarer paths – broken picture folders and files, odd recipe data, pages
without recipe data or pictures, the separate browser process without language, PDFs without photo – and scanner
cases (offline, ingredient outside the catalogue, naming a new code). Nothing is fetched from the internet."""
import io
import json
import os
import pathlib
import shutil
import struct
import sys
import tempfile
import types
import unittest
import zlib
from unittest import mock

import db
import pantry
import read
import recipe_import
import scanner

RECIPE = {"@type": "Recipe", "name": "Linsen-Dal", "recipeYield": "4",
          "recipeIngredient": ["200 g rote Linsen", "1 Zwiebel", "400 ml Kokosmilch"],
          "recipeInstructions": [{"@type": "HowToStep", "text": "Die Zwiebel fein würfeln."},
                                 {"@type": "HowToStep", "text": "Linsen zugeben und köcheln lassen."}]}


def jpeg(width=400, height=300):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (width, height), (200, 150, 30)).save(b, "JPEG")
    return b.getvalue()


def png_header(width, height):
    """Only the start of a PNG (signature, IHDR, empty IDAT): enough for PIL to read the size without unpacking anything."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", b"")


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_cov_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for p in (mock.patch.object(recipe_import, "IMAGES", os.path.join(self.tmp, "images")),
                  mock.patch.dict(os.environ, {"FOOODIE_NAS": ""}),
                  mock.patch.object(recipe_import, "report")):
            p.start()
            self.addCleanup(p.stop)


class Files(Tmp):
    def test_nas_images_folder_that_is_a_link_is_not_used(self):
        nas = os.path.join(self.tmp, "nas")
        os.makedirs(nas)
        images = os.path.join(nas, "images")
        real_islink = os.path.islink
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}):
            self.assertEqual(recipe_import.nas_images(), images)
            with mock.patch("os.path.islink", side_effect=lambda p: p == images or real_islink(p)):
                self.assertIsNone(recipe_import.nas_images())

    def test_write_safely_old_temporary_file_cannot_be_removed(self):
        target = os.path.join(self.tmp, "a.jpg")
        real_lexists = os.path.lexists
        with mock.patch.object(recipe_import, "DIR_FD", False), \
                mock.patch("os.path.lexists", side_effect=lambda p: p.endswith(".tmp") or real_lexists(p)), \
                mock.patch("os.remove", side_effect=OSError("busy")) as remove:
            recipe_import.write_safely(target, b"data")
        remove.assert_called_once()
        with open(target, "rb") as f:
            self.assertEqual(f.read(), b"data")

    def test_write_safely_cleans_up_when_renaming_fails(self):
        target = os.path.join(self.tmp, "b.jpg")
        p = mock.patch.object(recipe_import, "DIR_FD", False)       # the path way (Windows); dir_fd: test_folder_writes
        p.start()
        self.addCleanup(p.stop)
        with mock.patch("os.replace", side_effect=OSError("disk")):
            self.assertRaises(OSError, recipe_import.write_safely, target, b"data")
        self.assertEqual(os.listdir(self.tmp), [])           # the temporary file is gone, no target
        real_remove = os.remove
        with mock.patch("os.replace", side_effect=OSError("disk")), \
                mock.patch("os.remove", side_effect=OSError("gone")):
            self.assertRaisesRegex(OSError, "disk", recipe_import.write_safely, target, b"data")
        for name in os.listdir(self.tmp):                    # left behind by the failing remove – the error is the first one
            self.assertTrue(name.endswith(".tmp"))
            real_remove(os.path.join(self.tmp, name))

    def test_free_mb_with_statvfs(self):
        st = types.SimpleNamespace(f_bavail=3000, f_frsize=1024 * 1024 // 2)
        with mock.patch("os.statvfs", create=True, return_value=st):
            self.assertEqual(recipe_import.free_mb(self.tmp), 1500)

    def test_free_mb_when_it_cannot_be_measured(self):
        for name, patch in (("Windows: no statvfs", mock.patch("os.statvfs", create=True, side_effect=AttributeError())),
                            ("folder missing", mock.patch("os.statvfs", create=True, side_effect=FileNotFoundError()))):
            with self.subTest(name), patch:
                self.assertEqual(recipe_import.free_mb(self.tmp), 10 ** 9)       # unknown: never blocks a download

    def test_save_keeps_going_if_old_version_cannot_be_removed(self):
        from PIL import Image
        nas = os.path.join(self.tmp, "nas")
        os.makedirs(nas)
        os.makedirs(recipe_import.IMAGES)
        old = os.path.join(recipe_import.IMAGES, "5.jpg")
        pathlib.Path(old).write_bytes(b"old")
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas, "FOOODIE_NAS_MODE": "always"}), \
                mock.patch("os.remove", side_effect=OSError("locked")):
            recipe_import._store("5.jpg", recipe_import._jpeg(Image.new("RGB", (10, 10))))
        self.assertTrue(os.path.exists(os.path.join(nas, "images", "5.jpg")))
        self.assertTrue(os.path.exists(old))

    def test_image_open_refuses_huge_picture_even_without_pil_limit(self):
        from PIL import Image
        with mock.patch.object(Image, "MAX_IMAGE_PIXELS", None):
            self.assertRaisesRegex(ValueError, "too large", recipe_import.image_open, png_header(10000, 7000))
        self.assertEqual(recipe_import.image_open(jpeg(40, 30)).size, (40, 30))


class Data(unittest.TestCase):
    def test_text_of_odd_values(self):
        self.assertEqual(recipe_import.plain_text(None), "")
        self.assertEqual(recipe_import.plain_text(4), "4")
        self.assertEqual(recipe_import.plain_text(2.5), "2.5")
        self.assertEqual(recipe_import.plain_text({"name": "<b>Salz</b>"}), "Salz")
        self.assertEqual(recipe_import.plain_text({"text": "Pfeffer", "name": "x"}), "Pfeffer")

    def test_search_recipe_without_recipe(self):
        self.assertIsNone(recipe_import.search_recipe([{"@type": "WebPage"}, "text", 3]))
        self.assertIsNone(recipe_import.search_recipe("Recipe"))
        graph = {"@graph": [{"@type": "Person"}], "mainEntity": {"@type": ["Thing", "Recipe"], "name": "Dal"}}
        self.assertEqual(recipe_import.search_recipe(graph)["name"], "Dal")

    def test_image_url_of_a_number(self):
        self.assertIsNone(recipe_import._image_url(12))
        self.assertIsNone(recipe_import._image_url([]))

    def test_jsonld_first_block_without_recipe(self):
        blocks = [json.dumps({"@type": "WebSite", "name": "Kochseite"}),
                  json.dumps(dict(RECIPE, recipeIngredient="200 g Linsen\n1 Zwiebel, 2 Möhren"))]
        r = recipe_import.off_jsonld(blocks)
        self.assertEqual(r["title"], "Linsen-Dal")
        self.assertEqual(r["ingredients"], ["200 g Linsen", "1 Zwiebel", "2 Möhren"])
        self.assertIsNone(recipe_import.off_jsonld(blocks[:1]))

    def test_jsonld_ingredients_of_an_odd_type(self):
        r = recipe_import.off_jsonld([json.dumps(dict(RECIPE, recipeIngredient={"a": 1}))])
        self.assertEqual(r["ingredients"], [])
        self.assertEqual(len(r["steps"]), 2)

    def test_steps_clean_stops_at_shop_text_and_story(self):
        steps = ["Schritt 1: Teig kneten.", "Link", "Link", "   ", "Schritt 2: Backen.", "Newsletter abonnieren", "Nie erreicht."]
        self.assertEqual(recipe_import.steps_clean(steps), ["Teig kneten.", "Backen."])
        story = "Dieses Gericht stammt ursprünglich aus Italien und ist" + " wirklich sehr gut" * 10
        self.assertEqual(recipe_import.steps_clean(["Kneten.", "Backen.", story, "Servieren."]), ["Kneten.", "Backen."])
        self.assertEqual(recipe_import.steps_clean(["Kneten.", story, "Servieren."]), ["Kneten.", story, "Servieren."])

    def test_unclosed_blocks(self):
        self.assertEqual(recipe_import.tag_blocks("<script>a</script><script>offen", "script"), [("<script>", "a")])
        self.assertEqual(recipe_import._without_blocks("Text<style>a{}</style> mehr<script>offen"), "Text  mehr ")


class StepPictures(unittest.TestCase):
    def test_too_small_answer_tries_the_next_address(self):
        answers = [(b"x" * 10, "image/jpeg", ""), (b"y" * 2000, "image/jpeg", "")]
        with mock.patch("net.fetch", side_effect=answers) as f:
            res = recipe_import._step_images_load(None, ["https://a.example/bild-225x150.jpg"], "r")
        self.assertEqual(res, [b"y" * 2000])
        self.assertEqual([c[0][0] for c in f.call_args_list], ["https://a.example/bild.jpg", "https://a.example/bild-225x150.jpg"])


class PlaywrightError(Exception):
    """Stands in for playwright.sync_api.Error (Playwright is not installed in the CI)."""


class FakePage:
    def __init__(self, blocks=(), og=(), page=None, step_js_fails=False):
        self.blocks, self.og, self.page, self.step_js_fails = list(blocks), list(og), page, step_js_fails
        self.url = "https://www.example.org/dal"
        self.step_js_called = False

    def goto(self, url, **kw):
        return types.SimpleNamespace(status=200)

    def wait_for_load_state(self, *a, **kw):
        pass

    def title(self):
        return "Dal"

    def eval_on_selector_all(self, selector, _js):
        return [self.url, self.blocks] if "ld+json" in selector else self.og

    def evaluate(self, js, arg=None):
        if js == recipe_import.PAGE_TEXT_JS:
            return "Rezept " * 50
        if js.startswith("window.scrollTo"):
            return None
        if arg is not None:
            self.step_js_called = True
            if self.step_js_fails:
                raise PlaywrightError("page closed")
            return json.dumps([None] * len(arg))
        return json.dumps(self.page or {})

    def wait_for_timeout(self, _ms):
        pass


def fake_playwright(page):
    browser = types.SimpleNamespace(new_context=lambda **kw: browser, route=lambda *a: None,
                                    route_web_socket=lambda *a: None, add_init_script=lambda s: None,
                                    new_page=lambda: page, close=lambda: None)
    pw = types.SimpleNamespace(chromium=types.SimpleNamespace(launch=lambda **kw: browser))

    class Ctx:
        def __enter__(self):
            return pw

        def __exit__(self, *a):
            return False
    module = types.ModuleType("playwright.sync_api")
    module.sync_playwright = Ctx
    module.Error = PlaywrightError
    package = types.ModuleType("playwright")
    package.sync_api = module
    return mock.patch.dict(sys.modules, {"playwright": package, "playwright.sync_api": module})


class DirectBrowser(Tmp):
    def load(self, page, fetch):
        with fake_playwright(page), mock.patch("net.internal", return_value=False), \
                mock.patch("os.name", "nt"), mock.patch("net.fetch", side_effect=fetch) as f:
            return recipe_import.page_load_direct("https://www.example.org/dal"), f

    def test_page_without_recipe_steps_and_pictures(self):
        r, f = self.load(FakePage(), AssertionError("no fetch expected"))
        self.assertIsNone(r["recipe"])
        self.assertEqual((r["step_images"], r["steps_base"], r["image"]), ([], [], None))
        f.assert_not_called()

    def test_step_picture_script_fails_and_picture_unreachable(self):
        page = FakePage(blocks=[json.dumps(dict(RECIPE, image="https://img.example/dal.jpg"))], step_js_fails=True)
        r, f = self.load(page, TimeoutError("timed out"))
        self.assertTrue(page.step_js_called)
        self.assertEqual(r["steps_base"], ["Die Zwiebel fein würfeln.", "Linsen zugeben und köcheln lassen."])
        self.assertEqual(r["step_images"], [])
        self.assertIsNone(r["image"])
        self.assertEqual([c[0][0] for c in f.call_args_list], ["https://img.example/dal.jpg"])


class PlainPage(Tmp):
    def load(self, html_page, **kw):
        fetched = []

        def fetch(u, *a, **k):
            fetched.append(u)
            return (html_page.encode(), "text/html", "https://www.example.org/dal")
        with mock.patch("net.internal", return_value=False), mock.patch("net.fetch", side_effect=fetch):
            return recipe_import.page_load_plain("https://www.example.org/dal", **kw), fetched

    def test_page_without_recipe_data_and_picture(self):
        r, fetched = self.load("<html><title>Dal</title><body><p>Nur Text</p></body></html>")
        self.assertIsNone(r["recipe"])
        self.assertEqual((r["title"], r["image"], r["step_images"], r["steps_base"]), ("Dal", None, [], []))
        self.assertEqual(fetched, ["https://www.example.org/dal"])

    def test_recipe_without_any_picture(self):
        page = '<html><title>Dal</title><script type="application/ld+json">%s</script></html>' % json.dumps(RECIPE)
        r, fetched = self.load(page)
        self.assertEqual(r["recipe"]["title"], "Linsen-Dal")
        self.assertEqual(len(r["steps_base"]), 2)
        self.assertEqual((r["step_images"], r["image"]), ([], None))
        self.assertEqual(len(fetched), 1)
        r, _f = self.load(page, still=True)
        self.assertEqual(r, {"step_images": [], "steps_base": r["steps_base"]})


class PageLoad(Tmp):
    def test_without_separate_process_loads_directly(self):
        with mock.patch("runtime.integration", return_value=False), \
                mock.patch.object(recipe_import, "separated", return_value=False), \
                mock.patch.object(recipe_import, "page_load_direct", return_value={"ok": 1}) as direct:
            self.assertEqual(recipe_import.page_load("u", ["s"], True, False), {"ok": 1})
        direct.assert_called_once_with("u", ["s"], True, False)

    def test_separate_process_without_language_and_pictures(self):
        p = mock.Mock()
        p.stdin = io.StringIO()
        p.stdin.close = lambda: None
        p.stdout = io.StringIO(json.dumps({"ok": {"recipe": None, "step_images": []}}))
        p.stderr = io.StringIO()
        with mock.patch("subprocess.Popen", return_value=p), mock.patch("runtime.integration", return_value=False), \
                mock.patch.object(recipe_import, "separated", return_value=True), \
                mock.patch("i18n.language", side_effect=RuntimeError("no language")):
            r = recipe_import.page_load("https://www.example.org/dal")
        self.assertEqual(r, {"recipe": None, "step_images": []})
        self.assertIsNone(json.loads(p.stdin.getvalue())["language"])


class Readers(Tmp):
    def test_page_data_too_thin_goes_to_the_ai(self):
        s = {"recipe": None, "page": {"title": "Rösti", "ingredients": ["500 g Kartoffeln", "1 Ei"], "steps": ["Braten."]},
             "title": "T", "text": "Rösti mit Kartoffeln " * 20, "image": None}
        k = {"title": "Rösti", "ingredients": ["500 g Kartoffeln", "1 Ei", "Salz"], "steps": ["Reiben.", "Braten."],
             "servings": 2, "ai": "ollama"}
        with mock.patch.object(recipe_import, "page_load", return_value=s), \
                mock.patch.object(recipe_import, "off_text_with_ai", return_value=k) as ai:
            r = recipe_import.import_recipe("https://www.example.org/r")
        ai.assert_called_once()
        self.assertIn("ollama", r["hint"])
        self.assertEqual(r["steps"], ["Reiben.", "Braten."])
        self.assertIsNone(r["step_images"])

    def write(self, name, data):
        p = os.path.join(self.tmp, name)
        with open(p, "wb") as f:
            f.write(data)
        return p

    def test_two_pdfs_take_the_first_photo_and_a_page_without_photo(self):
        good = {"title": "Dal", "ingredients": ["200 g Linsen", "1 Zwiebel"], "steps": ["Kochen."], "servings": 2, "ai": "o"}
        a, b = self.write("a.pdf", b"%PDF-1.4"), self.write("b.pdf", b"%PDF-1.4")
        page = self.write("seite.png", b"page bytes")
        photo = self.write("foto.png", b"photo bytes")
        ocr = "Dal mit Linsen und Zwiebel " * 10
        with mock.patch("read.pdf_text", return_value=(ocr, [page])), \
                mock.patch("read.pdf_image", return_value=photo) as pdf_image, \
                mock.patch.object(recipe_import, "off_text_with_ai", return_value=good), \
                mock.patch("os.remove", side_effect=OSError("in use")), mock.patch("shutil.rmtree"):
            r = recipe_import.off_files([a, b])
        pdf_image.assert_called_once_with(a)
        self.assertEqual(r["image"], b"photo bytes")
        self.assertTrue(os.path.exists(photo))                  # could not be removed – no error for the user
        with mock.patch("read.pdf_text", return_value=(ocr, [page])), mock.patch("read.pdf_image", return_value=None), \
                mock.patch.object(recipe_import, "off_text_with_ai", return_value=good), mock.patch("shutil.rmtree"):
            r = recipe_import.off_files([a], "https://www.example.org/buch")
        self.assertEqual((r["image"], r["source"]), (b"page bytes", "https://www.example.org/buch"))
        with mock.patch("read.pdf_text", return_value=(ocr, [])), mock.patch("read.pdf_image", return_value=None), \
                mock.patch.object(recipe_import, "off_text_with_ai", return_value=good):
            r = recipe_import.off_files([a])                  # text only, no picture of the page at all
        self.assertIsNone(r["image"])
        self.assertEqual(r["title"], "Dal")
        self.assertNotIn("Foto im PDF", r["hint"])                  # this PDF has none
        totals = []
        with mock.patch("read.pdf_text", side_effect=lambda p: totals.append(read._total.get()) or (ocr, [])), \
                mock.patch("read.pdf_image", side_effect=lambda p: totals.append(read._total.get())), \
                mock.patch("read.pdf_photo_left", return_value=True), \
                mock.patch.object(recipe_import, "off_text_with_ai", return_value=good):
            r = recipe_import.off_files([a])
        self.assertEqual(totals[0].left, 45_000_000)
        self.assertIs(totals[0], totals[1])                         # text and photo count together
        self.assertIn("Das Foto im PDF konnte nicht übernommen werden – du kannst selbst eins "
                      "hinzufügen.", r["hint"])


class Scanner(unittest.TestCase):
    EAN = "4000000000031"

    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        pantry.setup()
        scanner._last_used.clear()
        self.addCleanup(scanner._last_used.clear)

    def test_old_scans_are_forgotten(self):
        self.assertFalse(scanner.duplicate("A", 1000.0))
        self.assertFalse(scanner.duplicate("B", 1400.0))
        self.assertEqual(set(scanner._last_used), {"B"})

    def test_offline_lookup_is_remembered_as_unknown(self):
        a = scanner.detect(self.EAN, mock.Mock(side_effect=OSError("offline")))
        self.assertFalse(a["known"])
        self.assertIn(self.EAN, a["text"])
        self.assertEqual([u["ean"] for u in scanner.unknown()], [self.EAN])

    def test_ingredient_outside_the_catalogue(self):
        look_up = mock.Mock(return_value={"ean": self.EAN, "name": "", "brand": "", "ingredient": "zzqxkraut",
                                          "amount": 1, "unit": "stk", "shelf_life_days": None})
        a = scanner.detect(self.EAN, look_up)
        self.assertEqual((a["text"], a["known"]), ("Zzqxkraut", True))

    def test_set_name_checks_and_creates(self):
        self.assertRaises(ValueError, scanner.set_name, self.EAN, " x ")
        self.assertEqual(scanner.set_name(self.EAN, "Spülmaschinentabs"), "Spülmaschinentabs")
        self.assertEqual(db.one("SELECT name FROM products WHERE ean=?", self.EAN)["name"], "Spülmaschinentabs")
        self.assertTrue(scanner.detect(self.EAN, mock.Mock(side_effect=AssertionError("no lookup")))["known"])


if __name__ == "__main__":
    unittest.main()
