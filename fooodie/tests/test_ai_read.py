# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ai.py (Ollama, Gemini, Claude, Gemini via HA, order of the providers, busy file) and read.py (OCR, PDF text and
pictures). No AI service and no helper program is called: HTTP and subprocess are mocked."""
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import ai
import read


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def answers(*bodies):
    """urlopen replacement: returns the given JSON bodies one after another and remembers the requests."""
    seen = []

    def urlopen(req, timeout=None):
        seen.append(req)
        return Answer(json.dumps(bodies[len(seen) - 1]).encode())
    return urlopen, seen


def picture(path, size=(600, 400), mode="RGB"):
    from PIL import Image
    Image.new(mode, size, 128 if mode == "L" else (200, 100, 50)).save(path)
    return path


class Providers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_ai_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.busy = os.path.join(self.tmp, ".ollama_busy")
        p = mock.patch.object(ai, "BUSY", self.busy)
        p.start()
        self.addCleanup(p.stop)

    def test_ollama(self):
        with mock.patch.dict(os.environ, {"OLLAMA_URL": ""}):
            self.assertRaises(RuntimeError, ai.ollama_json, "x")
        urlopen, seen = answers({"response": '{"ok": true}'})
        with mock.patch.dict(os.environ, {"OLLAMA_URL": "http://ollama.example:11434/", "OLLAMA_MODEL": "m"}), \
                mock.patch("urllib.request.OpenerDirector.open", side_effect=urlopen):
            self.assertEqual(ai.ollama_json("frage", images=["b64"]), {"ok": True})
        body = json.loads(seen[0].data)
        self.assertEqual((seen[0].full_url, body["model"], body["images"]), ("http://ollama.example:11434/api/generate", "m", ["b64"]))
        self.assertFalse(os.path.exists(self.busy))           # our busy file is gone again

    def test_busy_file_of_others_waits(self):
        pathlib.Path(self.busy).write_text("other", encoding="utf-8")
        clock = iter([0, 0, 0, 10, 10_000, 10_000])
        with mock.patch("time.time", side_effect=lambda: next(clock, 10_000)), mock.patch("time.sleep"), \
                mock.patch("os.path.getmtime", return_value=0):
            with ai.BusyLock() as lk:
                self.assertFalse(lk.own)
        os.remove(self.busy)
        pathlib.Path(self.busy).write_text("fooodie", encoding="utf-8")  # left behind by ourselves: taken over
        with ai.BusyLock() as lk:
            self.assertTrue(lk.own)
        self.assertFalse(os.path.exists(self.busy))
        pathlib.Path(self.busy).write_text("other", encoding="utf-8")
        os.utime(self.busy, (time.time() - 2000, time.time() - 2000))       # stale: ignored
        with ai.BusyLock() as lk:
            self.assertFalse(lk.own)
        with mock.patch("os.path.getmtime", side_effect=OSError()):
            with ai.BusyLock():
                pass

    def test_busy_file_cleanup_at_start(self):
        pathlib.Path(self.busy).write_text("fooodie", encoding="utf-8")
        ai.own_lock_cleanup()
        self.assertFalse(os.path.exists(self.busy))
        pathlib.Path(self.busy).write_text("other", encoding="utf-8")
        ai.own_lock_cleanup()
        self.assertTrue(os.path.exists(self.busy))
        with mock.patch("os.path.exists", side_effect=OSError()):
            ai.own_lock_cleanup()

    def test_gemini_and_claude(self):
        with mock.patch.dict(os.environ, {"GEMINI_KEY": "", "CLAUDE_KEY": ""}):
            self.assertRaises(RuntimeError, ai.gemini_json, "x")
            self.assertRaises(RuntimeError, ai.claude_json, "x")
        g = {"candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]}
        c = {"content": [{"type": "text", "text": '```json\n{"b": 2}\n```'}, {"type": "other"}]}
        urlopen, seen = answers(g, c)
        with mock.patch.dict(os.environ, {"GEMINI_KEY": "g", "CLAUDE_KEY": "c"}), mock.patch("urllib.request.OpenerDirector.open", side_effect=urlopen):
            self.assertEqual(ai.gemini_json("x", images=["b64"]), {"a": 1})
            self.assertEqual(ai.claude_json("x", images=["b64"]), {"b": 2})
        self.assertEqual(seen[0].get_header("X-goog-api-key"), "g")
        self.assertEqual(seen[1].get_header("X-api-key"), "c")

    def test_json_off(self):
        self.assertEqual(ai._json_off('Sure: {"a": [1]} done'), {"a": [1]})
        self.assertEqual(ai._json_off("```\n[]\n```"), [])

    def test_google_search_links(self):
        with mock.patch("providers.items", return_value=[]):
            self.assertRaises(RuntimeError, ai.google_left, "dal")
        r = {"candidates": [{"groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://a"}}, {"web": {"uri": "https://a"}}, {}]}}, {}]}
        urlopen, _seen = answers(r)
        with mock.patch("providers.items", return_value=[{"kind": "gemini", "key": "k"}]), \
                mock.patch("urllib.request.OpenerDirector.open", side_effect=urlopen):
            self.assertEqual(ai.google_left("dal"), ["https://a"])


class GeminiViaHa(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(ai._gemini, {"last_used": 0.0, "day": "", "count": 0, "pause_until": 0.0, "sequence": 0})
        p.start()
        self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.gemini"})
        e.start()
        self.addCleanup(e.stop)

    def test_not_available(self):
        with mock.patch("ha.available", return_value=False):
            self.assertRaises(RuntimeError, ai.ha_gemini_json, "x")

    def test_unloading_the_integration_is_no_used_up_quota(self):
        """A job that outlived the unloading: the integration loaded next uses the same module, its AI is not paused."""
        with mock.patch("ha.available", side_effect=[True, False]), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", side_effect=OSError("Fooodie is stopping")):
            self.assertRaises(RuntimeError, ai.ha_gemini_json, "x")
        self.assertEqual((ai._gemini["pause_until"], ai._gemini["sequence"]), (0.0, 0))
        self.assertTrue(ai.gemini_free())

    def test_answer_limits_and_pauses(self):
        with mock.patch("ha.available", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", return_value={"service_response": {"data": {"ok": 1}}}):
            self.assertEqual(ai.ha_gemini_json("x"), {"ok": 1})
        with mock.patch("ha.available", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", return_value={"service_response": {"data": '{"ok": 2}'}}):
            self.assertEqual(ai.ha_gemini_json("x"), {"ok": 2})
        with mock.patch("ha.available", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", side_effect=OSError("503 UNAVAILABLE")):
            self.assertRaises(RuntimeError, ai.ha_gemini_json, "x")
        self.assertLess(ai._gemini["pause_until"] - time.time(), 100)      # overloaded: a minute
        self.assertFalse(ai.gemini_free())
        with mock.patch("ha.available", return_value=True):
            self.assertRaises(RuntimeError, ai.ha_gemini_json, "x")         # paused
        ai._gemini.update(pause_until=0)
        with mock.patch("ha.available", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", side_effect=OSError("quota")):
            self.assertRaises(RuntimeError, ai.ha_gemini_json, "x")
        self.assertGreater(ai._gemini["pause_until"] - time.time(), 3000)  # anything else: an hour


class Order(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(ai._gemini, {"last_used": 0.0, "day": "", "count": 0, "pause_until": 0.0, "sequence": 0})
        p.start()
        self.addCleanup(p.stop)

    def test_first_working_provider(self):
        own = [{"kind": "ollama"}, {"kind": "claude"}]
        with mock.patch("providers.items", return_value=own), mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}), \
                mock.patch("providers.question", side_effect=[RuntimeError("down"), {"ok": 1}]):
            self.assertEqual(ai.question_json("x"), ({"ok": 1}, "claude"))
        with mock.patch("providers.items", return_value=own), mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}), \
                mock.patch("providers.question", return_value={"ok": 1}) as q:
            ai.question_json("x", images=["b"])
        self.assertEqual(q.call_args[0][2], ["b"])
        with mock.patch("providers.items", return_value=[]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}):
            with self.assertRaises(RuntimeError) as e:          # nothing set up: says where to set it up, not an empty reason
                ai.question_json("x")
        self.assertRegex(str(e.exception), "Planning & AI|Planung & KI")
        with mock.patch("providers.items", return_value=[]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.g"}):
            with self.assertRaises(RuntimeError) as e:          # only HA's AI, which gets no pictures: says so
                ai.question_json("x", images=["b"])
        self.assertRegex(str(e.exception), "Home Assistant")

    def test_urgent_goes_to_ha_first_and_waits_once(self):
        with mock.patch("providers.items", return_value=[{"kind": "ollama"}]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.g"}), \
                mock.patch.object(ai, "ha_gemini_json", return_value={"ok": "ha"}):
            self.assertEqual(ai.question_json("x", urgent=True), ({"ok": "ha"}, "ha"))
        ai._gemini["pause_until"] = time.time() + 30
        calls = []

        def ha_answer(prompt):
            calls.append(prompt)
            if len(calls) == 1:
                raise RuntimeError("busy")
            return {"ok": "again"}
        with mock.patch("providers.items", return_value=[]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.g"}), \
                mock.patch.object(ai, "ha_gemini_json", side_effect=ha_answer), mock.patch("time.sleep"):
            self.assertEqual(ai.question_json("x", urgent=True), ({"ok": "again"}, "ha"))
        with mock.patch("providers.items", return_value=[]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.g"}), \
                mock.patch.object(ai, "ha_gemini_json", side_effect=RuntimeError("no")), mock.patch("time.sleep"):
            ai._gemini["pause_until"] = time.time() + 30
            self.assertRaises(RuntimeError, ai.question_json, "x", urgent=True)


class Read(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_read_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_run_limits_and_errors(self):
        py = sys.executable
        with mock.patch("shutil.which", return_value=None):
            self.assertEqual(read._run([py, "-c", "print('out', end='')"]), b"out")
            self.assertRaisesRegex(RuntimeError, "kaputt", read._run, [py, "-c", "import sys; sys.stderr.write('kaputt'); sys.exit(1)"])
            # a helper that prints too much is stopped (crafted PDF and pdfimages -list, 0.9.2)
            self.assertRaisesRegex(RuntimeError, "too large", read._run, [py, "-c", "print('x' * 200000)"], 10, 1000)
            self.assertRaises(subprocess.TimeoutExpired, read._run, [py, "-c", "import time; time.sleep(5)"], 0.5)
        with mock.patch("shutil.which", return_value="/usr/bin/prlimit"), mock.patch("subprocess.Popen") as popen:
            popen.return_value.stdout.read.side_effect = [b"out", b""]
            popen.return_value.wait.return_value = 0
            self.assertEqual(read._run(["tesseract", "x"]), b"out")
        self.assertEqual(popen.call_args[0][0][0], "prlimit")

    def test_ocr_prepares_the_picture(self):
        small = picture(os.path.join(self.tmp, "s.jpg"), (300, 200))
        with mock.patch.object(read, "_run", return_value="Zutaten".encode()) as run:
            self.assertEqual(read.ocr_image(small), "Zutaten")
        self.assertEqual(run.call_args[0][0][0], "tesseract")
        big = picture(os.path.join(self.tmp, "b.png"), (4500, 300), "L")
        with mock.patch.object(read, "_run", return_value=b""):
            read.ocr_image(big)
        with mock.patch("PIL.Image.Image.width", new_callable=mock.PropertyMock, return_value=10_000), \
                mock.patch("PIL.Image.Image.height", new_callable=mock.PropertyMock, return_value=10_000):
            self.assertRaises(ValueError, read._prepare, small, os.path.join(self.tmp, "x.png"))
            self.assertRaises(ValueError, read.jpeg_b64, small)

    def test_pdf_text_and_scanned_pages(self):
        long_text = "Zutaten: 200 g Linsen, 1 Zwiebel. " * 5
        with mock.patch.object(read, "_run", return_value=long_text.encode()):
            self.assertEqual(read.pdf_text("r.pdf"), (long_text, []))

        def run(command, timeout=180):
            if command[0] == "pdftoppm":
                picture(command[-1] + "-1.png", (800, 1000))
            return b""
        with mock.patch.object(read, "_run", side_effect=run), mock.patch.object(read, "ocr_image", return_value="Seite"):
            text, pages = read.pdf_text("r.pdf")
        self.assertEqual((text, len(pages)), ("Seite", 1))
        shutil.rmtree(os.path.dirname(pages[0]), ignore_errors=True)

        def broken(command, timeout=180):
            if command[0] == "pdftoppm":
                raise RuntimeError("pdftoppm: kaputt")
            return b""
        with mock.patch.object(read, "_run", side_effect=broken):
            self.assertRaises(RuntimeError, read.pdf_text, "r.pdf")

    def test_pdf_image_takes_the_largest_photo(self):
        listing = b"page num type width height\n----\n1 0 image 800 600\n1 1 image 50 50\n"

        def run(command, timeout=180, max_output=None):
            if "-list" in command:
                return listing
            folder = os.path.dirname(command[-1])
            picture(os.path.join(folder, "b-000.png"), (800, 600))
            picture(os.path.join(folder, "b-001.png"), (50, 50))
            picture(os.path.join(folder, "b-002.png"), (1000, 100))         # narrow strip
            pathlib.Path(os.path.join(folder, "b-003.png")).write_bytes(b"broken")
            return b""
        with mock.patch.object(read, "_run", side_effect=run):
            best = read.pdf_image("r.pdf")
        self.addCleanup(os.remove, best)
        from PIL import Image
        with Image.open(best) as i:
            self.assertEqual(i.size, (800, 600))
        huge = b"x\n-\n" + b"\n".join(b"1 %d image 9000 9000" % i for i in range(2))
        many = b"x\n-\n" + b"\n".join(b"1 %d image 6000 6000" % i for i in range(5))      # each one allowed, together too much
        for listing in (huge, many):
            with mock.patch.object(read, "_run", return_value=listing) as only_list:
                self.assertIsNone(read.pdf_image("r.pdf"))
            only_list.assert_called_once()                   # nothing unpacked: only "pdfimages -list" ran
            self.assertIn("-list", only_list.call_args.args[0])
        with mock.patch.object(read, "_run", side_effect=RuntimeError()):
            self.assertIsNone(read.pdf_image("r.pdf"))
            self.assertIs(read.pdf_photo_left("r.pdf"), False)
        head = b"page num type width height color comp bpc enc\n-\n"
        for line, photo in ((b"1 0 image 9000 9000 rgb 3 8 jpeg", True), (b"1 0 smask 900 900 gray 1 8 image", False),
                            (b"1 0 image 900 900 gray 1 1 ccitt", False), (b"1 0 image 90 90 rgb 3 8 jpeg", False)):
            with self.subTest(line), mock.patch.object(read, "_run", return_value=head + line):
                self.assertIs(read.pdf_photo_left("r.pdf"), photo)

    def test_jpeg_b64_and_is_pdf(self):
        p = picture(os.path.join(self.tmp, "a.png"), (2000, 1000))
        self.assertTrue(read.jpeg_b64(p).startswith("/9j/"))
        self.assertFalse(read.is_pdf(p))


if __name__ == "__main__":
    unittest.main()
