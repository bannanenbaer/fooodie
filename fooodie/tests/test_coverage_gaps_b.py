# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Rare paths of activities, ai, i18n, image_ai, ingredients_ai, the plural rules, net, read, recipe_import, recipe_print,
recipe_search, recipe_translate and settings: broken input, failing helpers, deadlines and full caches.
No AI, network, Home Assistant or helper program is used – everything outside is mocked."""
import contextlib
import importlib.util
import io
import itertools
import json
import os
import pathlib
import runpy
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

import activities
import ai
import db
import dish_picture
import i18n
import ingredients
import ingredients_ai
import ingredients_en
import ingredients_world
import net
import read
import recipe_print
import recipe_search
import recipe_translate
import settings

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_copy(name, alias):
    """Run a module file once more under another name (its import-time fallbacks), without touching sys.modules."""
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def png(size, color=(200, 100, 50)):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


# ---------------------------------------------------------------- import-time fallbacks
class ImportFallbacks(unittest.TestCase):
    def test_i18n_without_readable_german_file(self):
        with mock.patch("json.loads", side_effect=ValueError("broken de.json")):
            copy = load_copy("i18n", "i18n_without_de")
        self.assertEqual(copy._DE, {})
        self.assertTrue(i18n._DE)                    # the real module keeps its German texts

    def test_recipe_import_without_pillow(self):
        with mock.patch.dict(sys.modules, {"PIL": None}):
            copy = load_copy("recipe_import", "recipe_import_without_pil")
        self.assertFalse(hasattr(copy, "_Image"))
        import runtime
        self.assertEqual(copy.IMAGES, runtime.get("FOOODIE_IMAGES", "/data/images"))      # the module still loads

    def test_key_files_without_fcntl(self):
        for name in ("preferences", "keys"):                    # Windows: no fcntl – no file locks are needed there
            with self.subTest(name), mock.patch.dict(sys.modules, {"fcntl": None}):
                copy = load_copy(name, name + "_without_fcntl")
            self.assertIsNone(copy.fcntl)

    def test_key_files_with_fcntl(self):
        fake = types.ModuleType("fcntl")                      # Linux: file locks between processes
        for name in ("preferences", "keys"):
            with self.subTest(name), mock.patch.dict(sys.modules, {"fcntl": fake}):
                copy = load_copy(name, name + "_with_fcntl")
            self.assertIs(copy.fcntl, fake)

    def test_image_ai_command_line_prints_the_description(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["image_ai.py", "Kartoffelpuffer"]), contextlib.redirect_stdout(out):
            runpy.run_path(os.path.join(HERE, "image_ai.py"), run_name="__main__")
        text = json.loads(out.getvalue())
        self.assertIn('"Kartoffelpuffer"', text)
        self.assertIn("made with potato, onion", text)
        self.assertEqual(text, dish_picture.description({"title": "Kartoffelpuffer",
                                                         "ingredients": ["500 g Kartoffeln", "2 EL Öl", "1 Zwiebel, gewürfelt"]}))


# ---------------------------------------------------------------- activities
class ActivitiesInput(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")

    def test_invalid_lists_are_refused(self):
        cases = (("not a list", "Reste", "At most 20 activities."),
                 ("too many", [{"name": "A%d" % i} for i in range(21)], "At most 20 activities."),
                 ("entry not a dict", ["Kino"], "Invalid activity."),
                 ("frequency not a number", [{"name": "Kino", "frequency": "oft"}], "Invalid frequency."))
        for name, entries, message in cases:
            with self.subTest(name), self.assertRaises(ValueError) as e:
                activities.save(entries)
            self.assertEqual(str(e.exception), i18n._(message))
        self.assertNotIn("Kino", [a["name"] for a in activities.items()])


# ---------------------------------------------------------------- ai: busy file
class BusyFile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_busy_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.busy = os.path.join(self.tmp, ".ollama_busy")
        p = mock.patch.object(ai, "BUSY", self.busy)
        p.start()
        self.addCleanup(p.stop)

    def test_busy_file_removed_when_the_write_fails(self):
        real_open = open

        def half(path, mode="r", *a, **k):
            f = real_open(path, mode, *a, **k)
            if path == self.busy and mode == "x":
                f.write = mock.Mock(side_effect=OSError("disk full"))
            return f
        with mock.patch("builtins.open", side_effect=half):
            with ai.BusyLock() as lk:
                self.assertTrue(lk.own)                          # created, so ours – even though nothing was written
        self.assertFalse(os.path.exists(self.busy))              # no empty marker left for the next request

    def test_busy_file_made_by_another_program_meanwhile(self):
        real_open = open
        tries = []

        def faster(path, mode="r", *a, **k):
            if path == self.busy and mode == "x" and not tries:
                tries.append(path)
                raise FileExistsError(path)              # the other program won the race – and is done again
            return real_open(path, mode, *a, **k)
        with mock.patch("builtins.open", side_effect=faster):
            with ai.BusyLock() as lk:
                self.assertTrue(lk.own)                  # waited again, then took the marker itself
                self.assertEqual(pathlib.Path(self.busy).read_text(), "fooodie")
        self.assertEqual(len(tries), 1)

    def test_busy_file_race_lost_when_the_time_is_up(self):
        clock = itertools.chain([0], itertools.repeat(601))   # start, then past the 10 minutes
        with mock.patch("builtins.open", side_effect=FileExistsError()), mock.patch("time.time", side_effect=lambda: next(clock)):
            with ai.BusyLock() as lk:
                self.assertFalse(lk.own)                 # no endless waiting: on without a marker of its own

    def test_busy_file_not_writable(self):
        with mock.patch("builtins.open", side_effect=PermissionError("read-only")):
            with ai.BusyLock() as lk:
                self.assertFalse(lk.own)
        self.assertFalse(os.path.exists(self.busy))
        self.assertTrue(ai._lock.acquire(blocking=False))       # released again
        ai._lock.release()

    def test_busy_file_already_gone_on_exit(self):
        with ai.BusyLock() as lk:
            self.assertTrue(lk.own)
            os.remove(self.busy)                                  # someone else cleaned up meanwhile
        self.assertTrue(ai._lock.acquire(blocking=False))
        ai._lock.release()

    def test_ollama_without_images(self):
        seen = []

        class Answer(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def urlopen(req, timeout=None):
            seen.append(req)
            return Answer(json.dumps({"response": '{"dishes": ["Dal"]}'}).encode())
        with mock.patch.dict(os.environ, {"OLLAMA_URL": "http://ollama.example:11434"}), mock.patch("urllib.request.OpenerDirector.open", side_effect=urlopen):
            self.assertEqual(ai.ollama_json("frage"), {"dishes": ["Dal"]})
        self.assertNotIn("images", json.loads(seen[0].data))


# ---------------------------------------------------------------- ingredients: plural rules
class Plurals(unittest.TestCase):
    def test_english(self):
        for name, word, plural in (
                ("empty", "", ""),
                ("already plural", "eggs", "eggs"),
                ("consonant + y", "cherry", "cherries"),
                ("vowel + y", "turkey", "turkeys"),
                ("x", "box", "boxes"),
                ("ch", "peach", "peaches"),
                ("sh", "dish", "dishes"),
                ("tomato", "tomato", "tomatoes"),
                ("capital Potato", "Potato", "Potatoes"),
                ("trailing space", "stock cube ", "stock cubes"),
                ("only y", "y", "ys"),            # nothing before the y counts as a vowel: an ordinary s
        ):
            with self.subTest(name):
                self.assertEqual(ingredients_en.plural(word), plural)

    def test_world_empty_word_and_unknown_language(self):
        for name, code, word, plural in (("empty", "es", "", ""), ("only spaces", "fr", "  ", ""),
                                         ("no rules for German", "de", "Apfel", "Apfel"), ("Dutch", "nl", "ui", "ui's")):
            with self.subTest(name):
                self.assertEqual(ingredients_world.plural(code, word), plural)


# ---------------------------------------------------------------- ingredients_ai
class ForeignLinesMore(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        ingredients_ai._cache.clear()
        self.addCleanup(ingredients_ai._cache.clear)
        self.addCleanup(i18n.apply, None)

    def test_word_shared_with_the_list_language_is_not_foreign(self):
        i18n.apply("fr")
        [x] = ingredients.split("2 tomates")              # “tomate” is German and French: the entry knows the French plural
        self.assertIn("fr", ingredients.entry(x["name"])["spr"])
        self.assertFalse(ingredients_ai._foreign(x))
        with mock.patch("ai.question_json") as k:
            self.assertEqual(ingredients_ai.prepare(["2 tomates"]), 0)
        k.assert_not_called()

    def test_answer_of_another_shape_stores_nothing(self):
        i18n.apply("en")
        with mock.patch("ai.question_json", return_value=(["2 onions"], "test")), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ingredients_ai.prepare(["2 oignons"]), 0)
        self.assertIsNone(db.one("SELECT 1 FROM ingredient_line_cache"))
        self.assertIn("0 of 1", out.getvalue())

    def test_full_caches_are_trimmed(self):
        i18n.apply("en")
        db.con().executemany("INSERT INTO ingredient_line_cache (raw, language, new, ts) VALUES (?,?,?,?)",
                             [("old %d" % i, "en", "old %d" % i, 1.0 + i) for i in range(20001)])
        ingredients_ai._cache.update({("line %d" % i, "xx"): "x" for i in range(25001)})
        with mock.patch("ai.question_json", return_value=({"1": "2 onions"}, "test")), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ingredients_ai.prepare(["2 oignons"]), 1)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM ingredient_line_cache")["n"], 20000)
        self.assertIsNone(db.one("SELECT 1 FROM ingredient_line_cache WHERE raw IN ('old 0', 'old 1')"))     # the oldest went
        self.assertEqual(db.one("SELECT new FROM ingredient_line_cache WHERE raw='2 oignons'")["new"], "2 onions")
        self.assertEqual(ingredients_ai._cache, {})
        [x] = ingredients_ai.split("2 oignons")              # read again from the database
        self.assertEqual(x["name"], ingredients.split("2 onions")[0]["name"])


# ---------------------------------------------------------------- net
class NetDeadline(unittest.TestCase):
    def test_cut_breaks_off_the_socket(self):
        for name, shutdown in (("open socket", None), ("already closed", OSError("not connected"))):
            with self.subTest(name):
                sock = mock.Mock()
                sock.shutdown.side_effect = shutdown
                net._cut(types.SimpleNamespace(cut_sock=sock))          # an error while cutting is swallowed
                sock.shutdown.assert_called_once_with(net.socket.SHUT_RDWR)
        net._cut(types.SimpleNamespace(cut_sock=None))           # not connected yet: nothing to do

    def test_deadline_reached_after_the_last_read(self):
        clock = [0.0]

        class Response:
            status = 200

            def getheaders(self):
                return []

            def read1(self, n):
                clock[0] = 10_000.0                       # the last (empty) read came far too late
                return b""

        class Conn:
            closed = False

            def __init__(self, host, ip, end=None, port=None, timeout=None):
                pass

            def request(self, method, path, body=None, headers=None):
                pass

            def getresponse(self):
                return Response()

            def close(self):
                Conn.closed = True
        with mock.patch.object(net, "resolve", return_value=["93.184.216.34"]), mock.patch.object(net, "_FixedHTTPS", Conn), \
                mock.patch.object(net, "time", types.SimpleNamespace(monotonic=lambda: clock[0])), \
                self.assertRaises(TimeoutError) as e:
            net.request("https://a.example/r", timeout=5)
        self.assertEqual(str(e.exception), "request took too long")
        self.assertTrue(Conn.closed)


# ---------------------------------------------------------------- read
class ReadHelpers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_read_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_helper_is_killed_when_reading_fails(self):
        class Out:
            def read(self, n):
                raise OSError("pipe broken")

        class Process:
            stdout = Out()
            killed = 0

            def __init__(self, *a, **k):
                pass

            def poll(self):
                return None if not Process.killed else -9

            def kill(self):
                Process.killed += 1

            def wait(self):
                return -9
        with mock.patch("shutil.which", return_value=None), mock.patch("subprocess.Popen", Process), \
                self.assertRaises(OSError):
            read._run(["pdftotext", "x.pdf", "-"], timeout=60)
        self.assertEqual(Process.killed, 1)

    def test_pdfimages_keeps_the_first_of_equal_photos(self):
        from PIL import Image

        def run(command, timeout=180, max_output=0):
            if "-list" in command:
                return (b"page num type width height\n-----\n"
                        b"1 0 image 600 400 rgb\n1 1 image 600 400 rgb\n1 2 image 100 100 rgb\n")
            folder = os.path.dirname(command[-1])
            for name, size in (("b-000.png", (600, 400)), ("b-001.png", (600, 400)), ("b-002.png", (100, 100))):
                Image.new("RGB", size, "red").save(os.path.join(folder, name))
            return b""
        with mock.patch.object(read, "_run", side_effect=run):
            best = read._pdf_image("x.pdf", self.tmp, Image)
        self.assertIn(os.path.basename(best), ("b-000.png", "b-001.png"))
        with Image.open(best) as im:
            self.assertEqual(im.size, (600, 400))

    def test_pure_pdf_images_largest_per_page_and_overall(self):
        from PIL import Image
        big, small = png((800, 600)), png((600, 400))

        class Page(dict):                              # a page states its pictures' sizes (/Resources /XObject)
            def __init__(self, images, sizes):
                super().__init__({"/Resources": {"/XObject": {"/" + k: {"/Width": w, "/Height": h} for k, (w, h) in sizes.items()}}})
                self.images = images
        pages = [Page({"a": types.SimpleNamespace(data=big), "b": types.SimpleNamespace(data=big)}, {"a": (800, 600), "b": (800, 600)}),
                 Page({"c": types.SimpleNamespace(data=small)}, {"c": (600, 400)})]
        pypdf = types.ModuleType("pypdf")
        pypdf.PdfReader = lambda path: types.SimpleNamespace(pages=pages)
        with mock.patch.dict(sys.modules, {"pypdf": pypdf}):
            res = read._pdf_images_pure("x.pdf", self.tmp, Image)
            best = read._pdf_images_pure("x.pdf", self.tmp, Image, best_only=True)
        self.assertEqual([os.path.basename(p) for p in res], ["p00_00.png", "p01_00.png"])
        self.assertEqual(os.path.basename(best), "p00_00.png")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "p00_01.png")))     # the second one is no larger: not decoded


# ---------------------------------------------------------------- recipe_print
class PrintPicture(unittest.TestCase):
    def test_scale_keeps_a_number_too_long_to_scale(self):
        line = "9" * 400 + " g Mehl"
        self.assertEqual(recipe_print.scale(line, 2), line)

    def test_picture_moves_to_the_next_page_when_it_does_not_fit(self):
        real = recipe_print._column
        calls = []

        def full_first_page(p, pos, *a):
            calls.append(pos)
            if len(calls) == 1:                         # title and meta fill the first page nearly to the end
                real(p, pos, *a)
                return 0, p.bottom - p.px(20)
            return real(p, pos, *a)
        s = {"title": "Dal", "meta": "4 Portionen", "ingredients": [("200 g Linsen", "")], "steps": [],
             "source": "", "image": png((400, 300), (255, 0, 0)),
             "marked": {"ingredients": [], "steps": [], "info": []}, "allergy_notes": []}
        with mock.patch.object(recipe_print, "_column", side_effect=full_first_page):
            out = recipe_print.pages(s, 40)
        p = recipe_print._Pages(40)
        self.assertGreaterEqual(len(out), 2)
        self.assertEqual(out[1].getpixel((p.left + 3, p.top + p.px(4) + 3)), (255, 0, 0))
        self.assertNotEqual(out[0].getpixel((p.left + 3, p.bottom - p.px(10))), (255, 0, 0))


# ---------------------------------------------------------------- recipe_search
class SearchMore(unittest.TestCase):
    def test_duckduckgo_without_gemini_skips_duplicates_and_odd_links(self):
        page = ('<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fa.example%2Fdal&amp;rut=1">x</a>'
                '<a class="result__a" href="https://a.example/dal">same</a>'
                '<a class="result__a" href="/relative/link">odd</a>'
                '<a class="result__a" href="https://b.example/dal">y</a>')
        with mock.patch("ai.gemini_key", return_value=""), mock.patch("ai.google_left") as google, \
                mock.patch.object(recipe_search, "_fetch", return_value=("", page)) as fetch:
            self.assertEqual(recipe_search.do_search("Dal"), ["https://a.example/dal", "https://b.example/dal"])
        google.assert_not_called()
        self.assertIn("duckduckgo", fetch.call_args[0][0])

    def test_failed_start_frees_the_days_again(self):
        with mock.patch.dict(recipe_search.running, clear=True), mock.patch.object(recipe_search, "_started", []), \
                mock.patch.object(recipe_search, "_jobs", [0]), mock.patch("runtime.integration", return_value=False), \
                mock.patch("runtime.spawn", side_effect=RuntimeError("no thread")):
            with self.assertRaises(RuntimeError):
                recipe_search.launch("Alex Example", None, 7, [{"date": "2026-12-10"}])
            self.assertEqual(recipe_search.running, {})
            self.assertEqual(recipe_search._jobs, [0])


# ---------------------------------------------------------------- recipe_translate
class TranslateChecks(unittest.TestCase):
    R = {"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["20 Minuten kochen."]}

    def test_verify_shape_and_title(self):
        for name, answer, defects in (("not an object", ["Dal"], ["form"]),
                                      ("empty title", {"title": " ", "ingredients": ["200 g lentils"], "steps": ["Cook 20 minutes."]},
                                       ["title"]),
                                      ("title missing", {"ingredients": ["200 g lentils"], "steps": ["Cook 20 minutes."]}, ["title"])):
            with self.subTest(name):
                self.assertEqual(recipe_translate.verify(self.R, answer), defects)

    def test_nothing_to_translate(self):
        question = mock.Mock()
        with self.assertRaises(recipe_translate.Error) as e:
            recipe_translate.translate({"title": "Leer", "ingredients": [], "steps": []}, "en", question)
        self.assertEqual(str(e.exception), i18n._("The recipe has no ingredients or steps to translate."))
        question.assert_not_called()


# ---------------------------------------------------------------- settings
class SettingsMore(unittest.TestCase):
    def test_secret_field_never_leaves_the_app(self):
        entry = ("image_server_key", "secret", "", "AI", "Key of the image server", None, None)
        for name, stored, is_set in (("stored", "geheim-123", True), ("not stored", "", False)):
            with self.subTest(name), mock.patch.object(settings, "LIST", [entry]), \
                    mock.patch.dict(settings.current, {"image_server_key": stored}):
                f = settings.form()
                self.assertEqual(f["values"], {"image_server_key": ""})
                self.assertEqual(f["fields"][0]["is_set"], is_set)
                self.assertNotIn("geheim", json.dumps(f))

    def test_valid_choice_is_kept(self):
        for key, v in (("decision", "all"), ("weekday_cost", "cheap"), ("language", "fr")):
            with self.subTest(key):
                self.assertEqual(settings._check(key, v), v)
        with self.assertRaises(ValueError):
            settings._check("decision", "nobody")


if __name__ == "__main__":
    unittest.main()


class BareHeading(unittest.TestCase):
    def test_a_bare_hash_line_is_no_heading(self):
        for name, lines in (("hash", ["#", "1 Zwiebel"]), ("hashes", ["## ", "1 Zwiebel"]), ("colon", ["#:", "1 Zwiebel"])):
            with self.subTest(name):
                self.assertEqual(ingredients.groups_normal(lines), ["1 Zwiebel"])
