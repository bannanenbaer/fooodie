# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The places where the Home Assistant integration plugs into the shared core: runtime (settings, background work),
the in-process bridge to Home Assistant, the voice assistant without an automation, import without the browser and
PDFs without the poppler tools, and the job steps the integration runs from its timers."""
import contextlib
import io
import json
import os
import sys
import tempfile
import time
import types
import unittest
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

import api
import assist
import db
import ha
import ha_users
import i18n
import read
import recipe_import
import runtime
import settings

NAMES = os.environ["FOOODIE_VOTERS"]

A = NAMES.split(",")[0]


def png(width=400, height=300):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (width, height), (90, 160, 60)).save(b, "PNG")
    return b.getvalue()


class Integration:
    """Context: the core runs as in the integration (settings in a dict, background work collected, not started)."""

    def __init__(self, **extra):
        self.store = {"FOOODIE_VARIANT": "integration", "FOOODIE_VOTERS": NAMES, **extra}
        self.jobs = []

    def __enter__(self):
        runtime.use(self.store, lambda f, *a: self.jobs.append((f, a)))
        return self

    def __exit__(self, *a):
        runtime.use(os.environ, None)


class Bridge:
    def __init__(self):
        self.calls, self.voice_set = [], []

    def call(self, path, data=None, timeout=30):
        self.calls.append((path, data))
        return {"version": "2026.12.0"} if path == "/config" else None

    def versions(self):
        return {"version": "0.8.2", "ha_version": "2026.12.0 <script>"}

    def users(self):
        return [{"id": "u1", "name": A, "is_admin": True}, {"id": "u2", "name": "Gast", "is_admin": False}]

    def voice(self, triggers):
        self.voice_set.append(triggers)


class Runtime(unittest.TestCase):
    def test_default_is_the_environment_and_threads(self):
        self.assertFalse(runtime.integration())
        os.environ["FOOODIE_TEST_X"] = "1"
        try:
            self.assertEqual(runtime.get("FOOODIE_TEST_X"), "1")
            self.assertEqual(runtime.get("FOOODIE_TEST_MISSING", "d"), "d")
        finally:
            del os.environ["FOOODIE_TEST_X"]
        done = []
        runtime.spawn(done.append, 1).join(5)
        self.assertEqual(done, [1])

    def test_integration_store_and_pool(self):
        with Integration() as i:
            self.assertTrue(runtime.integration())
            runtime.put("FOOODIE_DAYS", 5)
            self.assertEqual(i.store["FOOODIE_DAYS"], "5")
            self.assertNotIn("FOOODIE_DAYS_X", os.environ)
            runtime.spawn(print, "x")
            self.assertEqual(i.jobs, [(print, ("x",))])
        self.assertFalse(runtime.integration())

    def test_settings_written_into_the_store_not_the_environment(self):
        with Integration() as i, mock.patch("options.save", return_value=True):
            settings.apply({"days": 9})
            self.assertEqual(i.store["FOOODIE_DAYS"], "9")
            fields = [f["key"] for f in settings.form()["fields"]]
            self.assertNotIn("nas_folder", fields)
            with self.assertRaises(ValueError):
                settings.apply({"home_network_write": "all"})
        settings.current.pop("days", None)
        self.assertIn("nas_folder", [f["key"] for f in settings.form()["fields"]])

    def test_export_hands_the_stored_settings_to_a_new_store(self):
        old = dict(settings.current)
        try:
            with Integration() as i, mock.patch("options.read", return_value={"voters": ["X Y"], "pantry": True, "print_script": ""}):
                settings.export()
                self.assertEqual(i.store["FOOODIE_VOTERS"], "X Y")
                self.assertEqual(i.store["FOOODIE_PANTRY"], "true")
                self.assertNotIn("FOOODIE_PRINT_SCRIPT", i.store)
        finally:
            settings.current.clear()
            settings.current.update(old)


class HaBridge(unittest.TestCase):
    def tearDown(self):
        ha.bridge = None
        ha_users._cache.update(ts=0.0, user=None)

    def test_calls_go_through_the_bridge(self):
        b = ha.bridge = Bridge()
        self.assertTrue(ha.available())
        ha.call_service("notify", "mobile_app_x", {"message": "hi"})
        self.assertEqual(b.calls[-1], ("/services/notify/mobile_app_x", {"message": "hi"}))
        ha.fire_event("fooodie_cooking_step", {"action": "step", "recipe_id": 1, "step": 2})
        self.assertEqual(b.calls[-1], ("/events/fooodie_cooking_step", {"action": "step", "recipe_id": 1, "step": 2}))
        self.assertEqual(ha.versions(), {"version": "0.8.2", "ha_version": ""})       # nothing odd leaves the app
        self.assertEqual(ha_users.admins(), [A])
        self.assertTrue(ha_users.is_ha_admin("u1"))
        self.assertFalse(ha_users.is_ha_admin("u2"))

    def test_a_service_with_a_deadline(self):
        """The integration withdraws it then; the app stops waiting for the answer."""
        volume = ("media_player", "volume_set", {"volume_level": 0.2})
        with mock.patch.object(ha, "bridge", mock.Mock()) as b:
            ha.call_service(*volume, until=3)
        b.service_until.assert_called_once_with(*volume, 3)
        with mock.patch.object(ha, "call") as call:
            ha.call_service(*volume, until=time.monotonic() + 3)
            with self.assertRaises(TimeoutError):                         # held up on the way here: not begun any more
                ha.call_service(*volume, until=time.monotonic() - 1)
        call.assert_called_once()
        path, data, left = call.call_args.args
        self.assertEqual((path, data), ("/services/media_player/volume_set", {"volume_level": 0.2}))
        self.assertTrue(2 < left <= 3, left)

    def test_without_bridge_or_token_not_available(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": ""}):
            self.assertFalse(ha.available())

    def test_a_stopped_bridge_is_asked_nothing_and_remembered_nowhere(self):
        """The integration is unloaded, a job still runs: nothing it stores may last into the integration loaded next."""
        b = ha.bridge = Bridge()
        b.stopped = True
        self.assertFalse(ha.available())
        self.assertIsNone(ha_users.user())                     # not known – not “nobody is an admin”
        self.assertIsNone(ha_users.is_ha_admin("u1"))
        for module in (i18n, api):
            with self.subTest(module.__name__), mock.patch.dict(module._ha_language_cache, {"ts": 0, "value": None}):
                self.assertIsNone(module._ha_language())
                b.stopped = False
                with mock.patch.object(ha, "call", return_value={"language": "de"}):
                    self.assertIsNone(module._ha_language())      # remembered for five minutes …
                    module.ha_language_forget()
                    self.assertEqual(module._ha_language(), "de")   # … asked again once loaded again
                b.stopped = True


class FirstConnection(unittest.TestCase):
    def test_two_threads_open_one_connection(self):
        """A preparation of the integration unloaded just now and the one of the next load: the second waits."""
        with tempfile.TemporaryDirectory() as folder:
            db.reconnect(os.path.join(folder, "f.db"))
            try:
                real, opened = db.migrate.database, []

                def slow(c, path):
                    opened.append(c)
                    time.sleep(0.2)
                    return real(c, path)
                with mock.patch.object(db.migrate, "database", slow), ThreadPoolExecutor(2) as pool:
                    first, second = pool.map(lambda _n: db.con(), range(2))
                self.assertIs(first, second)
                self.assertEqual(len(opened), 1)
            finally:
                db.reconnect(":memory:")


class Voice(unittest.TestCase):
    def tearDown(self):
        ha.bridge = None

    def test_setup_registers_sentence_triggers(self):
        b = ha.bridge = Bridge()
        r = assist.setup(True, ai=False)
        self.assertIn("meal", b.voice_set[-1])
        self.assertIn("en", r["languages"])
        self.assertFalse(any(p.startswith("/config/automation") for p, _d in b.calls))
        assist.setup(False)
        self.assertIsNone(b.voice_set[-1])

    def test_answer_with_known_speaker(self):
        self.addCleanup(i18n.apply, None)          # the answers are given in English
        db.reconnect(":memory:")
        with mock.patch("assist.who_speaks", side_effect=AssertionError("not asked")):
            r = assist.answer({"intent": "week", "language": "en"}, None, speaker=("household", None))
        self.assertIn("answer", r)
        r = assist.answer({"intent": "swap", "language": "en", "day": "today"}, None, speaker=("read", "Gast"))
        self.assertIn("only look", r["answer"])


class Jobs(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        while not api.import_queue.empty():
            api.import_queue.get_nowait()

    def test_import_next(self):
        self.assertFalse(api.import_next())
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto, text) VALUES (?,?,?,?,?,?)",
                     None, A, "waiting", 1.0, 0, "Pasta\n200 g Nudeln\nKochen.")
        api.import_queue.put(999)          # a job that no longer exists is skipped
        r = {"title": "Pasta", "ingredients": ["200 g Nudeln", "Salz"], "steps": ["Kochen."], "image": None}
        with mock.patch("recipe_import.off_pasted", return_value=r), mock.patch("classify.trigger"), mock.patch("filters.trigger"):
            self.assertTrue(api.import_next())
        self.assertEqual(db.one("SELECT status FROM imports WHERE id=?", jid)["status"], "done")
        self.assertFalse(api.import_run(jid))

    def test_step_images_once_steps(self):
        self.assertEqual(api.step_images_once(wait=False), 3600)
        locked = db.run("INSERT INTO recipes (title, status, source, steps) VALUES (?,?,?,?)", "R", "ok", "https://rewe.de/r", '["a"]')
        self.assertIsNone(api.step_images_once(wait=False))
        self.assertEqual(db.one("SELECT step_images FROM recipes WHERE id=?", locked)["step_images"], "[]")
        rid = db.run("INSERT INTO recipes (title, status, source, steps) VALUES (?,?,?,?)", "S", "ok", "https://x.example/s", '["a"]')
        db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,?,?,?)", "https://y", A, "waiting", 1.0, 0)
        self.assertEqual(api.step_images_once(wait=False), 15)          # imports first
        db.run("DELETE FROM imports")
        with mock.patch("recipe_import.step_images_by_page", return_value=[None]):
            self.assertEqual(api.step_images_once(wait=False), 5)
        self.assertEqual(db.one("SELECT step_images FROM recipes WHERE id=?", rid)["step_images"], "[]")


class Callers(unittest.TestCase):
    def test_admin_from_home_assistant(self):
        db.reconnect(":memory:")
        self.assertTrue(api.may_configure(api.Caller(A, "u1", admin=True)))
        self.assertFalse(api.may_configure(api.Caller(A, "u1", admin=False)))
        self.assertFalse(api.may_configure(api.Caller()))
        with Integration():
            code, r = api.handle(api.Caller(A, "u1", admin=True), "GET", "/api/status", {}, {})
        self.assertEqual(code, 200)
        self.assertEqual(r["variant"], "integration")
        self.assertTrue(r["configure"])
        self.assertEqual(api.handle(api.Caller(A, "u1"), "GET", "/card.js", {}, {})[1][0], "file")


PAGE = """<html><head><title>Lasagne &amp; mehr</title><meta property="og:image" content="/img/l.jpg">
<script type="application/ld+json">{"@type": "Recipe", "name": "Lasagne", "recipeIngredient": ["500 g Hack", "12 Platten", "1 Dose Tomaten"],
"recipeInstructions": [{"@type": "HowToStep", "text": "Sauce kochen.", "image": "https://x.example/s1.jpg"},
{"@type": "HowToStep", "text": "Schichten und backen."}]}</script><style>p {}</style></head>
<body><p>Lasagne</p><script>var x = 1;</script><br>Text</body></html>"""


class PlainImport(unittest.TestCase):
    def fetch(self, url, header=None, timeout=20, max_bytes=0, until=None):
        if url.endswith(".jpg"):
            return png(), "image/jpeg", url
        return PAGE.encode("latin-1", "replace"), "text/html; charset=latin-1", url

    def test_recipe_data_picture_and_step_pictures(self):
        with Integration(), mock.patch("net.internal", return_value=False), mock.patch("net.fetch", side_effect=self.fetch):
            r = recipe_import.import_recipe("https://x.example/lasagne")
        self.assertEqual(r["title"], "Lasagne")
        self.assertTrue(r["image"])
        self.assertTrue(r["step_images"][0])
        self.assertIsNone(r["step_images"][1])
        with Integration(), mock.patch("net.internal", return_value=False), mock.patch("net.fetch", side_effect=self.fetch):
            s = recipe_import.page_load("https://x.example/lasagne", steps=["Sauce kochen.", "x"], still=True)
            self.assertEqual(s["steps_base"], ["Sauce kochen.", "x"])
            self.assertEqual(recipe_import.page_load("https://x.example/l", only_page=True), {"page": {}})
            self.assertEqual(recipe_import.groups_by_page("https://x.example/l", ["a"]), ["a"])

    def test_text_title_and_charset(self):
        bad = (PAGE.encode(), "text/html; charset=nonsense-9", "https://x.example/l")
        with Integration(), mock.patch("net.internal", return_value=False), mock.patch("net.fetch", side_effect=[bad, OSError(), OSError()]):
            s = recipe_import.page_load_plain("https://x.example/l")
        self.assertEqual(s["title"], "Lasagne & mehr")
        self.assertNotIn("var x", s["text"])
        self.assertIsNone(s["image"])

    def test_errors(self):
        with Integration():
            with mock.patch("net.internal", return_value=True), self.assertRaises(RuntimeError):
                recipe_import.page_load_plain("http://192.168.1.2/")
            with mock.patch("net.internal", return_value=False):
                for code, kind in ((403, recipe_import.Locked), (404, RuntimeError)):
                    with self.subTest(code):
                        e = urllib.error.HTTPError("u", code, "x", None, None)
                        with mock.patch("net.fetch", side_effect=e), self.assertRaises(kind):
                            recipe_import.page_load_plain("https://x.example/l")
                page = (b"<title>Just a moment</title>", "text/html", "https://x.example/l")
                with mock.patch("net.fetch", return_value=page), self.assertRaises(recipe_import.Locked):
                    recipe_import.page_load_plain("https://x.example/l")


class FakePage:
    def __init__(self, text, images=()):
        self._text, self._images = text, images

    def extract_text(self, visitor_operand_before=None):
        return self._text

    @property
    def images(self):
        if self._images is None:
            raise ValueError("broken")
        return FakeImages(self._images)

    def __getitem__(self, key):                       # /Resources: each picture's stated size, like a real PDF
        return {"/XObject": {"/Im%d" % i: stated(b) for i, b in enumerate(self._images or [])}}


def stated(data):
    """The /Width and /Height a PDF states for a picture (bytes that are no picture: some size all the same)."""
    from PIL import Image
    try:
        with Image.open(io.BytesIO(data)) as im:
            return {"/Width": im.width, "/Height": im.height}
    except OSError:
        return {"/Width": 10, "/Height": 10}


class FakeImages:
    """Like pypdf's lazy image list: keys() are the names, an image is only decoded when it is fetched."""
    def __init__(self, data):
        self._data, self.fetched = list(data), []

    def keys(self):
        return ["/Im%d" % i for i in range(len(self._data))]

    def __getitem__(self, key):
        self.fetched.append(key)
        return types.SimpleNamespace(data=self._data[int(key[3:])])

    def __iter__(self):
        raise AssertionError("must not decode all images")


def fake_pypdf(pages):
    return types.SimpleNamespace(PdfReader=lambda path: types.SimpleNamespace(pages=pages))


class PdfWithoutTools(unittest.TestCase):
    def test_text_pdf(self):
        pages = [FakePage("Zutaten: 200 g Mehl, 2 Eier, 100 ml Milch. " * 5)]
        with Integration(), mock.patch.dict(sys.modules, {"pypdf": fake_pypdf(pages)}), mock.patch("read._run") as run:
            self.assertFalse(read.ocr_available())
            text, images = read.pdf_text("x.pdf")
        run.assert_not_called()
        self.assertIn("Mehl", text)
        self.assertEqual(images, [])

    def test_scanned_pdf_gives_page_images(self):
        pages = [FakePage("", [png(), png(50, 50), b"not an image", png(1200, 300)]), FakePage("", None), FakePage("", [png(800, 600)])]
        with Integration(), mock.patch.dict(sys.modules, {"pypdf": fake_pypdf(pages)}):
            text, images = read.pdf_text("x.pdf")
            try:
                self.assertEqual(text, "")
                self.assertEqual(len(images), 2)
                best = read.pdf_image("x.pdf")
                self.assertTrue(best and os.path.exists(best))
                os.remove(best)
            finally:
                import shutil
                shutil.rmtree(os.path.dirname(images[0]), ignore_errors=True)
        with Integration(), mock.patch.dict(sys.modules, {"pypdf": fake_pypdf([FakePage("")])}):
            self.assertIsNone(read.pdf_image("x.pdf"))

    def test_pictures_inside_forms_are_looked_at_and_a_form_in_itself_ends(self):
        picture = {"/Subtype": "/Image", "/BitsPerComponent": 8, "/Width": 800, "/Height": 600}
        form = {"/Subtype": "/Form", "/Resources": {"/XObject": {"/P": picture, "/Q": picture}}}
        jpx = {k: v for k, v in picture.items() if k != "/BitsPerComponent"}
        itself = {"/Subtype": "/Form"}
        itself["/Resources"] = {"/XObject": {"/F": itself}}
        for held, photo in (({"/Broken": {}, "/F": form}, True), ({"/P": {**picture, "/BitsPerComponent": 1}}, False),
                            ({"/F": itself}, False), ({"/P": jpx}, True), ({"/P": {**jpx, "/ImageMask": True}}, False),
                            (7, False)):
            page = {"/Resources": {"/XObject": held}}
            fake = {"pypdf": fake_pypdf([{}, page])}
            with self.subTest(type(held)), Integration(), mock.patch.dict(sys.modules, fake):
                self.assertIs(read.pdf_photo_left("r.pdf"), photo)

    def test_a_photo_written_into_the_content_is_noticed(self):
        """(Without pypdf; test_pdf_images looks with the real one.)"""
        class Content(dict):
            def __init__(self, settings, stream=b"q BI ID EI Q"):
                super().__init__({"/Subtype": "/Form"})
                several = settings if isinstance(settings, list) else [settings]
                self.operations = [([], b"q"), *(({"settings": x}, b"INLINE IMAGE") for x in several)]
                self.stream = stream

            def get_data(self):
                return self.stream

        def once():                                # a form shown twice is looked at once
            asked.append(1)
            return b""
        asked: list[int] = []

        class Page(dict):
            def __init__(self, content, held=()):
                super().__init__({"/Resources": {"/XObject": dict(held)}})
                self.get_contents = lambda: content
        generic = types.ModuleType("pypdf.generic")
        generic.ContentStream = lambda form, _pdf: form
        photo, logo = Content({"/W": 800, "/H": 600}), Content({"/W": 80, "/H": 60})
        for page, most, noticed in ((Page(photo), 5000, True), (Page(logo), 5000, False), (Page(photo), 5, False),
                                    (Page(None, {"/A": photo}), 5000, True), (Page(Content({"/W": 800})), 5000, False),
                                    (Page(logo, {"/A": logo, "/B": logo, "/C": photo}), 5000, True)):
            fake = {"pypdf": fake_pypdf([page]), "pypdf.generic": generic}
            with self.subTest(most=most), Integration(), mock.patch.dict(sys.modules, fake), \
                    mock.patch.object(read, "INLINE_CONTENT", most):
                self.assertIs(read.pdf_photo_left("r.pdf"), noticed)
        both = Content([{"/W": [], "/H": 600}, {"/W": 800, "/H": 600}])           # an unusable one before the photo
        for looks, noticed in ((5000, True), (1, False)):                         # and both count as looked at
            fake = {"pypdf": fake_pypdf([Page(both)]), "pypdf.generic": generic}
            with self.subTest(looks=looks), Integration(), mock.patch.dict(sys.modules, fake), \
                    mock.patch.object(read, "PHOTO_LOOKS", looks):
                self.assertIs(read.pdf_photo_left("r.pdf"), noticed)
        strips = Content([{"/W": 9, "/H": 1}] * 9)
        page = Page(None, {"/P": {"/Subtype": "/Image", "/Width": 800, "/Height": 600}})
        fake = {"pypdf": fake_pypdf([Page(strips), page]), "pypdf.generic": generic}
        with Integration(), mock.patch.dict(sys.modules, fake), mock.patch.object(read, "PHOTO_LOOKS", 5):
            self.assertIs(read.pdf_photo_left("r.pdf"), True)                      # tiny strips do not hide a photo
        torn = Content({"/W": 800, "/H": 600})
        torn.get_data = mock.Mock(side_effect=ValueError("torn"))  # a content that cannot be read at all
        fake = {"pypdf": fake_pypdf([Page(torn), page]), "pypdf.generic": generic}
        with Integration(), mock.patch.dict(sys.modules, fake):
            self.assertIs(read.pdf_photo_left("r.pdf"), True)                      # the next page is still looked at
        logo.get_data = once
        fake = {"pypdf": fake_pypdf([Page(None, {"/A": logo, "/B": logo})]), "pypdf.generic": generic}
        with Integration(), mock.patch.dict(sys.modules, fake):
            self.assertIs(read.pdf_photo_left("r.pdf"), False)
        self.assertEqual(len(asked), 1)

    def test_the_parts_of_a_pdf_count_together(self):
        def decode(stream):
            clock[0] += stream.get("takes", 0)
            if "with" in stream:                                       # its parameters are packed themselves
                filters.decode_stream_data(stream["with"])
            if isinstance(stream["data"], bytes):
                return stream["data"]
            raise stream["data"]
        clock = [0.0]
        library, filters, errors = (types.ModuleType(n) for n in ("pypdf", "pypdf.filters", "pypdf.errors"))
        errors.LimitReachedError = type("LimitReachedError", (Exception,), {})
        filters.decode_stream_data, library.filters = decode, filters
        library.apply_configuration, library.get_configuration = mock.MagicMock(), mock.Mock()
        few = {"data": b"x" * 60, "/Filter": "/FlateDecode"}
        chain = {"data": b"", "/Filter": ["/FlateDecode", "/FlateDecode"]}
        reference = {"data": b"", "/Filter": mock.Mock(get_object=lambda: chain["/Filter"])}
        single = {"data": b"x" * 60, "/Filter": ["/FlateDecode"]}       # no chain
        unknown, broken = {"data": NotImplementedError()}, {"data": ValueError()}

        @read._pypdf_limited
        def left_after(*parts, picture=()):
            read._total.get().free = picture
            for part in parts:
                with contextlib.suppress(ValueError, NotImplementedError):
                    filters.decode_stream_data(part)
            return read._total.get().left
        with mock.patch.dict(sys.modules, {"pypdf": library, "pypdf.filters": filters, "pypdf.errors": errors}), \
                mock.patch.object(read, "PDF_UNPACKED", 400):
            self.assertEqual([left_after(*p) for p in ((few, single), (unknown,), (broken, few))], [280, 400, 240])
            # the filters before the unknown one may have unpacked all that was left
            for part in (unknown, broken):
                self.assertEqual(left_after(few, {**part, "/Filter": ["/FlateDecode", "/Unknown"]}), 0)
            self.assertEqual(left_after({**broken, "/Filter": ["/ASCII85Decode", "/FlateDecode"]}), 300)   # not grown
            self.assertRaises(errors.LimitReachedError, left_after, {"data": b"x" * 250, "with": {"data": b"x" * 250}})
            # what looking up the filter or its parameters unpacks counts before the part itself
            packed = {"data": b"x" * 250}
            held = {**packed, "/Filter": mock.Mock(get_object=lambda: filters.decode_stream_data(packed) and "/Fl")}
            self.assertRaises(errors.LimitReachedError, left_after, held)
            self.assertEqual(library.apply_configuration.call_args.kwargs["zlib_maximum_output_length"], 150)
            self.assertRaises(errors.LimitReachedError, left_after, {"data": b"x" * 401})    # a filter without limit
            self.assertEqual(library.apply_configuration.call_args.kwargs,
                             {"stream_decoding_work_maximum_length": 800,
                              **{f + "_maximum_output_length": 400 for f in read._FILTERS}})
            self.assertLess(left_after(chain), 0)                  # much work for nothing counts, too
            self.assertLess(left_after(reference), 0)
            self.assertEqual(left_after(few, dict(few), picture=[few]), 340)       # only the picture itself is free
            self.assertRaises(errors.LimitReachedError, left_after, chain, few)
            with mock.patch.object(read, "PICTURE_SECONDS", 0):
                self.assertRaises(errors.LimitReachedError, left_after, few, picture=[few])
            self.assertEqual(filters.decode_stream_data(few), few["data"])      # somebody else's PDF: no total
            # text and photo have more together, but each step no more than its own share
            half = {"data": b"x" * 200}
            with read.one_total(1.5):
                self.assertEqual([left_after(half, half), left_after(half)], [200, 0])
            for large in ({"data": b"x" * 201}, {"data": b"x" * 201, "with": {"data": b""}}):
                with read.one_total(1.5):
                    self.assertRaises(errors.LimitReachedError, left_after, half, large)
                self.assertEqual(library.apply_configuration.call_args.kwargs["zlib_maximum_output_length"], 200)
            with read.one_total(1.5) as total, total.one_step():           # one within another has no share of its own
                self.assertEqual(left_after(half), 400)
                self.assertRaises(errors.LimitReachedError, left_after, {"data": b"x" * 201})
            # time within each other is charged once, a picture's to the time of the pictures
            nested = {"data": b"x", "takes": 1, "with": {"data": b"x", "takes": 8}}
            for picture, left in (((), (6, 60)), ([nested], (7, 59))):
                with mock.patch("time.monotonic", lambda: clock[0]), read.one_total() as total:
                    left_after(nested, picture=picture)
                    self.assertEqual((total.seconds, total.picture_seconds), left)

    def test_a_pdf_that_is_too_large_is_not_called_broken(self):
        errors = types.ModuleType("pypdf.errors")
        errors.PyPdfError = type("PyPdfError", (Exception,), {})
        errors.LimitReachedError = type("LimitReachedError", (errors.PyPdfError,), {})
        for error, said in ((errors.LimitReachedError, "too much text"), (errors.PyPdfError, "damaged")):
            with self.subTest(said), Integration(), mock.patch.dict(sys.modules, {"pypdf.errors": errors}), \
                    mock.patch.object(read, "_pdf_text_pure", side_effect=error()), mock.patch("builtins.print"), \
                    self.assertRaisesRegex(RuntimeError, said):
                read.pdf_text("r.pdf")

    def test_broken_pictures_are_tried_only_a_few_times(self):
        asked = []

        class Broken(dict):
            def __getitem__(self, name):
                asked.append(name)
                raise ValueError("limit reached")
        page = {"/Resources": {"/XObject": Broken.fromkeys(range(5000))}}
        with Integration(), mock.patch.dict(sys.modules, {"pypdf": fake_pypdf([{"/Resources": 7}, page, page])}):
            self.assertIs(read.pdf_photo_left("r.pdf"), False)
        self.assertEqual(len(asked), read.PHOTO_FAILS - 1)         # the broken page counts, too

    def test_error_cleans_up(self):
        class Reader:                                   # text first, then the pictures of the same reader fail
            looked = 0

            @property
            def pages(self):
                Reader.looked += 1
                if Reader.looked > 1:
                    raise RuntimeError("x")
                return [FakePage("")]
        made = mock.Mock(return_value=Reader())
        with Integration(), mock.patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=made)}), \
                self.assertRaises(RuntimeError):
            read.pdf_text("x.pdf")
        made.assert_called_once_with("x.pdf")            # parsed once for text and pictures (F7)

    def test_photo_goes_to_the_image_model(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "foto.jpg")
        with open(p, "wb") as f:
            f.write(png())
        r = {"title": "Kuchen", "ingredients": ["200 g Mehl", "2 Eier"], "steps": ["Backen."], "servings": None}
        with Integration(), mock.patch("read.ocr_image", side_effect=AssertionError("no OCR here")), \
                mock.patch("recipe_import.off_images_with_ai", return_value=(r, "gemini")) as m:
            res = recipe_import.off_files([p])
        m.assert_called_once()
        self.assertEqual(res["title"], "Kuchen")
        self.assertEqual(json.loads(json.dumps(res["ingredients"])), ["200 g Mehl", "2 Eier"])


if __name__ == "__main__":
    unittest.main()
