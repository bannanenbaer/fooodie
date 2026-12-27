# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Nothing of an import is left out without a word – the line left out may be the one with the allergen –, and what went
wrong is said in words of the household, not of a library or a helper program."""
import http.client
import io
import json
import os
import pathlib
import runpy
import shutil
import subprocess  # nosec B404 – only its error class
import sys
import tempfile
import types
import unittest
from unittest import mock

import api
import db
import net
import plan
import read
import recipe_import
import recipe_text
from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go
from tests import test_recipe_import_browser as browser
from tests.test_recipe_import_browser import FakePage, fake_playwright
from tests.test_security_scan8_import import PdfPage, Stream, picture

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = "Alex Example"
ANSWER = {"recipe_found": True, "title": "Dal", "ingredients": ["1 Zwiebel", "2 Eier", "Salz"], "steps": ["Kochen."]}
WARNING = "Vorsicht: enthält 50 g Erdnüsse."
SCANNER = "Scanned with CamScanner"
CLEAR = "- 200 g Linsen\n- 1 Zwiebel\n- 2 Eier\nZubereitung\n1. Kochen.\n2. Essen."
HALF = "- 200 g Linsen\nZubereitung\n1. Kochen."
patch = mock.patch.object


class LongText(unittest.TestCase):
    def ask(self, text):
        """-> (what the AI got, the hint)"""
        with patch(recipe_import, "report"), patch(recipe_import, "_usable"), \
                patch(recipe_import, "_", lambda t: t), \
                patch(recipe_import.ai, "question_json", return_value=(ANSWER, "x")) as asked:
            hint = recipe_import._off_source(None, text, None, own=True)[1]
        return asked.call_args[0][0][len(recipe_import.AI_PROMPT):], hint

    def test_a_text_that_fits_is_given_whole(self):
        for intro in (1000, 3000, 6000):
            text = WARNING + " " + "wort " * (intro // 5) + "\nZutaten\n200 g Linsen\nZubereitung\nKochen."
            got, hint = self.ask(text)
            self.assertEqual(got, text)
            self.assertNotIn("only read a part", hint)

    def test_what_is_left_out_is_said_wherever_it_stood(self):
        most = recipe_import.AI_READS
        for before, after, first in ((3000, most, 1500), (most, 100, None), (0, 2 * most, 0)):
            text = "x" * before + "\nZutaten\n200 g Linsen\n" + "y" * after
            got, hint = self.ask(text)
            self.assertEqual(len(got), most)                      # as much as it may read
            self.assertIn("Linsen", got)
            self.assertIn("only read a part", hint)
            if first is not None:
                self.assertEqual(got.index("Zutaten"), first or 1)


class Draft(unittest.TestCase):
    def test_what_stands_above_the_ingredients_is_kept(self):
        for rest in (CLEAR, HALF):
            d = recipe_text.draft("Rezept: Linsensuppe\nFür 4 Personen\n%s\n\nZutaten\n%s" % (WARNING, rest))
            self.assertEqual((d["title"], d["servings"], d["steps"][:2]), ("Linsensuppe", 4, [WARNING, "Kochen."]))

    def test_the_menu_of_a_copied_page_stays_behind_the_steps(self):
        menu = ["Menu %d" % i for i in range(140)]
        steps = recipe_text.draft("\n".join(menu) + "\nZutaten\n" + CLEAR)["steps"]
        self.assertEqual(steps[:3], ["Kochen.", "Essen.", "Menu 0"])
        self.assertIn("Menu 139", steps[-1])

    def test_groups_and_several_ingredients_in_one_line(self):
        d = recipe_text.draft("Dal\nZutaten\n- Brühe: 1 Huhn, 2 l Wasser\n- 1 Zwiebel\nZubereitung\nKochen.")
        self.assertEqual(d["ingredients"], ["## Brühe", "1 Huhn", "2 l Wasser", "1 Zwiebel"])

    def test_only_a_line_of_servings_is_none_of_the_steps(self):
        for line, steps in (("4 Portionen", ["Kochen."]), ("Serves 4", ["Kochen."]), ("für 2-3 Personen:", ["Kochen."]),
                            ("4 Portionen mit Nuss", ["4 Portionen mit Nuss", "Kochen."]),
                            ("Für 4", ["Dal", "Für 4", "Kochen."]), ("20", ["20", "Kochen."]),
                            ("4 Portionen\n6 Portionen", ["6 Portionen", "Kochen."])):
            self.assertEqual(recipe_text.draft("Dal\n%s\nZutaten\n%s" % (line, HALF))["steps"], steps)


    def test_a_line_with_a_colon_is_not_lost(self):
        text = ("Kuchen\nZutaten\n- 200 g Mehl\n- 2 Eier\n- 100 g Zucker\n%s\n"
                "Zubereitung\n1. Alles verrühren.\n2. Backen.")
        for line in ("- Erdnüsse:", "- Knusperzeug:", "- Belag:\n- Erdnüsse:", "- Für die Soße:"):
            self.assertIsNone(recipe_text.read(text % line))                   # what is it? the AI reads it
            listed = recipe_text.draft(text % line)["ingredients"]
            self.assertEqual(listed[3:], line.replace("- ", "").split("\n"))

    def test_servings_in_the_heading_of_the_list(self):
        for head, servings in (("Zutaten für 4:", 4), ("Zutaten (für 6-8)", 6), ("Ingredients for 4", 4),
                               ("Zutaten für 2 Personen", 2), ("Zutaten", None)):
            self.assertEqual(recipe_text.draft("Dal\n%s\n%s" % (head, HALF))["servings"], servings)


class Folder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_lost_")
        self.addCleanup(shutil.rmtree, self.tmp, True)


class ScannedPages(Folder):
    TEXT = "200 g Linsen kochen " * 10

    def poppler(self, pages, listed, words="wort " * 40):
        """-> (text, how many page pictures)"""
        def run(command, **_kw):
            if command[0] == "pdftotext":
                return "".join(p + "\f" for p in pages).encode()
            if command[0] == "pdfimages":
                return ("head\n---\n" + "".join("%d 0 %s %s %s\n" % x for x in listed)).encode()
            for n in range(len(pages)):
                pathlib.Path("%s-%d.png" % (command[-1], n)).write_bytes(picture(kind="PNG"))
            return b""
        with patch(read, "ocr_available", return_value=True), patch(read, "_run", side_effect=run), \
                patch(read, "ocr_image", return_value=words), patch(tempfile, "tempdir", self.tmp):
            text, images = read.pdf_text("x.pdf")
        return text, len(images)

    def pure(self, *pages):
        made = [PdfPage(pictures, []) for _text, pictures in pages]
        reader = types.SimpleNamespace(PdfReader=lambda _path: types.SimpleNamespace(pages=made))
        with patch(read, "ocr_available", return_value=False), mock.patch.dict(sys.modules, {"pypdf": reader}), \
                patch(read, "_page_text", side_effect=[text for text, _pictures in pages]), \
                patch(tempfile, "tempdir", self.tmp):
            text, images = read.pdf_text("x.pdf")
        return text, len(images)

    def test_a_scan_with_the_line_of_its_app_among_pages_with_text(self):
        for size, whole in ((("800", "600"), False), (("200", "200"), True), (("?", "?"), False)):
            text, images = self.poppler([self.TEXT, SCANNER], [(2, "image", *size)])
            self.assertEqual((text.whole, images), (whole, 0), size)
        text, _images = self.poppler([self.TEXT, SCANNER], [(2, "image", "300", "300"), (2, "smask", "300", "300")])
        self.assertTrue(text.whole)                                # a logo with its transparency
        strips = [(2, "image", "800", "60")] * 10
        self.assertFalse(self.poppler([self.TEXT, SCANNER], strips)[0].whole)

    def test_columns_far_apart_are_little_text(self):
        wide = "Rezept" + " " * 200 + "Seite 1"
        self.assertFalse(self.poppler([self.TEXT, wide], [(2, "image", "800", "600")])[0].whole)

    def test_a_page_begins_on_a_line_of_its_own(self):
        text, _images = self.poppler([self.TEXT, self.TEXT], [])
        self.assertNotIn("\f", text)

    def test_photos_on_every_page_beside_a_short_recipe(self):
        """In Home Assistant: the text is tried before the pictures."""
        photo = {"/A": Stream((800, 600), picture((800, 600)))}
        pages = [("200 g Linsen, 1 Zwiebel, 2 Eier, Salz und Pfeffer %d" % i, photo) for i in range(3)]
        text, images = self.pure(*pages)
        self.assertEqual((text.count("Linsen"), images), (3, 1))

    def test_a_refused_text_leaves_no_folder(self):
        photo = {"/A": Stream((800, 600), picture((800, 600)))}
        pages = [("200 g Linsen kochen und mit Salz würzen" + "\n" * 40_000, photo)] * 6
        self.assertRaisesRegex(RuntimeError, "200000", self.pure, *pages)
        self.assertEqual(os.listdir(self.tmp), [])

    def test_a_photo_nobody_read_is_named_beside_a_pdf(self):
        photo = os.path.join(self.tmp, "a.jpg")
        pathlib.Path(photo).write_bytes(picture())
        said = []
        for paths in (["x.pdf"], ["x.pdf", photo]):
            with patch(read, "is_pdf", side_effect=lambda p: p == "x.pdf"), patch(recipe_import, "report"), \
                    patch(read, "pdf_text", return_value=(read.PdfText.of("Dal", False), [photo])), \
                    patch(read, "pdf_image", return_value=None), patch(read, "ocr_available", return_value=False), \
                    patch(recipe_import, "_off_source", return_value=({"ingredients": []}, "")), \
                    patch(recipe_import, "_", lambda t: t):
                hint = recipe_import._off_files(paths, None, [])["hint"]
            said.append(("Not all pages" in hint, "Not all pictures" in hint))
        self.assertEqual(said, [(True, False), (True, True)])

    def test_scanned_pages_that_all_have_a_header(self):
        header = "Kochbuch der Familie, Kapitel Suppen, Seite 1"
        text, images = self.poppler([header] * 6, [(n, "image", "1700", "2400") for n in range(1, 7)])
        self.assertEqual((text.count("wort"), images), (240, 6))                   # read from the pictures
        text, images = self.poppler([header] * 6, [])
        self.assertEqual((text.count("Kochbuch"), images, text.whole), (6, 0, True))

    def test_the_same_in_home_assistant(self):
        scan, logo = {"/A": Stream((800, 600), picture((800, 600)))}, {"/A": Stream((200, 200), picture((200, 200)))}
        other = {"/B": Stream((800, 600), picture((800, 600)))}
        big = {"/A": Stream((9000, 9000))}                         # no picture of it is taken
        header = "Kochbuch der Familie, Kapitel Suppen, Seite 1"
        for name, pages, expected in (
                ("the line of a scanner app", [(self.TEXT, {}), (SCANNER, scan)], (False, 0)),
                ("a logo", [(self.TEXT, {}), ("Guten Appetit", logo)], (True, 0)),
                ("a scan with page numbers", [("Seite 1 von 2", scan), ("- 2 -", other)], (True, 2)),
                ("a scan by an app", [(SCANNER, scan)], (True, 1)),
                ("a scan by a Spanish app", [("Escaneado con CamScanner", scan)], (True, 1)),
                ("a few words and no picture", [("100 g Nüsse", {})], (True, 0)),
                ("a scan with a word", [("Erdnuss 2", scan)], (False, 1)),
                ("headers", [(header, scan)] * 3, (False, 1)),
                ("headers, and pictures that are too large", [(header, big)] * 3, (False, 0))):
            with self.subTest(name):
                text, images = self.pure(*pages)
                self.assertEqual((text.whole, images), expected)
                self.assertEqual(bool(text), not images or name == "headers")       # enough text goes along

    def test_a_form_without_a_picture_and_one_inside_the_page(self):
        for content, shown in ((b"q /Fm Do Q", False), (b"BI /W 1 ID x EI", True)):
            page = PdfPage({}, [])
            page.get_contents = lambda content=content: types.SimpleNamespace(get_data=lambda: content)
            self.assertIs(read._has_picture(page), shown)

    def test_a_scan_nobody_can_read_here(self):
        for text, said in ((read.PdfText.of("", False), "as photos"), (read.PdfText(""), "No recipe found in the PDF")):
            with patch(read, "is_pdf", return_value=True), patch(read, "pdf_image", return_value=None), \
                    patch(read, "pdf_text", return_value=(text, [])), patch(recipe_import, "report"), \
                    patch(read, "ocr_available", return_value=False), \
                    patch(recipe_import, "_", lambda t: t), \
                    self.assertRaisesRegex(RuntimeError, said):
                recipe_import._off_files(["x.pdf"], None, [])


class PlainWords(Folder):
    def test_a_pdf_that_cannot_be_read(self):
        class PyPdfError(Exception):
            pass
        errors = types.SimpleNamespace(PyPdfError=PyPdfError)
        with mock.patch("builtins.print") as said:
            with patch(read, "ocr_available", return_value=True), \
                    patch(read, "_run", side_effect=read.ToolFailed("pdftotext: Incorrect password")), \
                    self.assertRaisesRegex(RuntimeError, "Passwort|password"):
                read.pdf_text("x.pdf")
            with patch(read, "ocr_available", return_value=False), \
                    mock.patch.dict(sys.modules, {"pypdf.errors": errors}), \
                    patch(read, "_pdf_text_pure", side_effect=PyPdfError("Stream has ended unexpectedly")), \
                    self.assertRaisesRegex(RuntimeError, "Passwort|password"):
                read.pdf_text("x.pdf")
        self.assertIn("Incorrect password", said.call_args_list[0][0][0])          # the reason is in the log
        with patch(read, "ocr_available", return_value=False), \
                mock.patch.dict(sys.modules, {"pypdf.errors": None}), \
                patch(read, "_pdf_text_pure", side_effect=KeyError("x")):
            self.assertRaises(KeyError, read.pdf_text, "x.pdf")

    def test_a_helper_program_that_takes_too_long_or_fails(self):
        with mock.patch("shutil.which", return_value=None):
            with self.assertRaises(subprocess.TimeoutExpired) as late:
                read._run([sys.executable, "-c", "import time; time.sleep(30)", "/data/uploads/secret"], timeout=0.2)
            self.assertRaises(read.ToolFailed, read._run, [sys.executable, "-c", "raise SystemExit(3)"])
        self.assertNotIn("secret", str(late.exception))
        self.assertRegex(str(late.exception), "zu lange|too long")

    def test_a_photo_that_text_recognition_fails_on(self):
        photo = os.path.join(self.tmp, "a.jpg")
        pathlib.Path(photo).write_bytes(picture())
        with patch(recipe_import, "report"), patch(read, "ocr_available", return_value=True), \
                patch(read, "ocr_image", side_effect=read.ToolFailed("tesseract: core dumped")), \
                self.assertRaisesRegex(RuntimeError, "JPEG"):
            recipe_import.off_files([photo])

    def test_a_page_that_does_not_come(self):
        with mock.patch("net.internal", return_value=False), patch(recipe_import, "report"), \
                mock.patch("builtins.print") as said:
            for error in (TimeoutError("request took too long"), http.client.IncompleteRead(b""),
                          ValueError("odd answer")):
                with mock.patch("net.fetch", side_effect=error), self.assertRaisesRegex(RuntimeError, "später|later"):
                    recipe_import.page_load_plain("https://x.example/l")
            with mock.patch("net.fetch", side_effect=net.TooLarge("response too large")), \
                    self.assertRaisesRegex(RuntimeError, "zu groß|too large"):
                recipe_import.page_load_plain("https://x.example/l")
            with mock.patch("net.fetch", side_effect=net.Internal("http://192.168.1.2")), \
                    self.assertRaisesRegex(RuntimeError, "eigenen Netz|local network"):
                recipe_import.page_load_plain("https://x.example/l")
        self.assertIn("too long", said.call_args_list[0][0][0])

    def test_the_log_gets_what_the_separate_browser_said(self):
        with mock.patch("builtins.print") as said, self.assertRaisesRegex(RuntimeError, "später"):
            browser.SeparateProcess().separated(json.dumps({"error": "bitte später"}), ["net::ERR_FAILED\n"])
        self.assertIn("ERR_FAILED", said.call_args[0][0])

    def test_what_the_browser_says_goes_to_the_log(self):
        out, err = io.StringIO(), io.StringIO()
        with fake_playwright(FakePage())[0]:
            from playwright.sync_api import Error
            gone = Error("Page.goto: net::ERR_NAME_NOT_RESOLVED")
            with patch(recipe_import, "page_load_direct", side_effect=gone), \
                    mock.patch("sys.stdin", io.StringIO(json.dumps({"url": "u"}))), mock.patch("signal.signal"), \
                    mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
                runpy.run_path(os.path.join(HERE, "browser_run.py"))
        self.assertNotIn("Page.goto", out.getvalue())
        self.assertRegex(json.loads(out.getvalue())["error"], "später|later")
        self.assertIn("ERR_NAME_NOT_RESOLVED", err.getvalue())


class Chosen(unittest.TestCase):
    def test_a_text_and_photos_together_are_refused(self):
        db.reconnect(":memory:")
        with mock.patch.dict(os.environ, {"FOOODIE_VOTERS": A}), patch(api, "import_queue"), \
                patch(api, "files_save") as saved:
            self.assertRaisesRegex(plan.Error, "nicht beides|not both", api.import_trigger, None, A,
                                   text="Dal", files=[{"data": "eA=="}])
        saved.assert_not_called()
        self.assertEqual(db.rows("SELECT id FROM imports"), [])

    @unittest.skipUnless(NODE, "node not installed")
    def test_more_files_than_are_read_are_not_cut(self):
        r = go(r"""
El.prototype.replaceChildren = function (...k) { for (const x of [...this.children]) x.remove(); this.append(...k); };
const window_ = el("div", "dialog"); top.append(window_);
const said = [], sent = [], read = [];
const c = timers({ _c: { direct: true }, _window: () => window_, _message: (t) => said.push(t),
  _fileRead: async (d) => { read.push(d); return d; },
  _meter: () => ({ el: el("div") }), _state: () => {}, _run: async (f) => f(), _importGone: () => true,
  _api: async (p, d) => { sent.push(d.files); return {}; } });
const heard = {}, made = c._el;
c._el = function (...a) {
  const e = made.apply(this, a);
  if (a[0] === "input") e.addEventListener = (n, f) => { heard.input = e; heard[n] = f; };
  return e;
};
await c._f_import();
heard.input.value = "photo.jpg"; heard.input.click = () => said.push(heard.input.value);
await window_.all().find((x) => /Photo/.test(x.textContent) && x.act && !x.children.length).act();
const again = said.pop();
heard.input.files = [1, 2, 3, 4, 5, 6, 7, 8]; await heard.change();
heard.input.files = [1, 2, 3, 4, 5, 6, 7, 8, 9]; await heard.change();
const none = read.length;
heard.input.files = [1, 2]; await heard.change();
// a slow choice that ends after a later one, read or refused, does not come back
const info = () => window_.all().map((x) => x.textContent)
  .filter((t) => /^Preparing|selected – tap/.test(t) && t.length < 60);
const slow = async (files, end) => {
  let go_on; const before = c._fileRead;
  const waits = new Promise((ok, no) => { go_on = () => (end ? no(new Error(end)) : ok(1)); });
  c._fileRead = () => waits; heard.input.files = [1, 2, 3]; const first = heard.change(); c._fileRead = before;
  const during = info(); heard.input.files = files; await heard.change();
  go_on(); await first; return [during, info()];
};
const late = [await slow([1]), await slow([1], "broken"), await slow([1, 2, 3, 4, 5, 6, 7, 8, 9])];
console.log(JSON.stringify([said, none, read.length, late, again]));
""")
        waits, one = ["Preparing …"], ["1 file selected – tap “Import”"]
        self.assertEqual(r, [["At most 8 photos/PDFs at once."] * 2, 8, 12,
                             [[waits, one], [waits, one], [waits, []]], ""])


if __name__ == "__main__":
    unittest.main()
