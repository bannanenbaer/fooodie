"""0.9.2: corrections from the complete test and the security scan."""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import ingredients  # noqa: E402

SPRITZ_INGREDIENTS = ["250 g Butter (zimmerwarm)", "125 g Puderzucker", "1 Päckchen Vanillezucker", "1 Prise Salz",
                      "4 Eigelbe (Größe M), zimmerwarm", "375 g Mehl", "100 g gemahlene Mandeln"]
SPRITZ_STEPS = ["Butter, Puderzucker, Vanillezucker und Salz cremig rühren. Die Eigelbe nach und nach unterrühren.",
                "Mehl und Mandeln mischen und kurz unter die zimmerwarme Masse kneten.",
                "Den Teig in einen Spritzbeutel mit Sterntülle füllen und Kringel auf ein Backblech spritzen.",
                "Bei 180 °C etwa 12 Minuten backen."]


class StepMapping(unittest.TestCase):
    def test_spritzgebaeck(self):
        m = ingredients.step_mapping(SPRITZ_INGREDIENTS, SPRITZ_STEPS)
        self.assertIn(4, m[0])                    # Eigelbe in step 1
        self.assertNotIn(4, m[1])                 # not in step 2 (“zimmerwarme Masse” is no egg yolk)
        self.assertEqual(sorted(m[1]), [5, 6])
        self.assertEqual(m[3], [])

    def test_plural_and_singular(self):
        self.assertEqual(ingredients.step_mapping(["4 Eigelbe"], ["Das Eigelb verquirlen."]), [[0]])
        self.assertEqual(ingredients.step_mapping(["1 Eigelb"], ["Die Eigelbe verquirlen."]), [[0]])

    def test_alternatives_in_a_line_stay(self):
        self.assertEqual(ingredients.step_mapping(["2 EL Öl oder Butter"], ["Die Butter schmelzen."]), [[0]])

    def test_crafted_recipe_is_fast(self):
        z = [" ".join("aaaa%s%s%s" % (chr(97 + (i * 7 + j) % 26), chr(97 + j % 26), chr(97 + i % 26)) for j in range(47))
             for i in range(200)]
        steps = [" ".join("aaaa%d" % k for k in range(444)) for _ in range(150)]
        t = time.time()
        ingredients.step_mapping(z, steps)
        self.assertLess(time.time() - t, 5)


class SlowServer(unittest.TestCase):
    def test_drip_hits_the_deadline(self):
        import socket
        import threading
        from unittest import mock

        import net
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]

        def drip():
            c, _ = srv.accept()
            c.recv(1000)
            c.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 100000\r\n\r\n")
            try:
                for _ in range(100):
                    c.sendall(b"x")
                    time.sleep(0.2)
            except OSError:
                pass
            c.close()
        threading.Thread(target=drip, daemon=True).start()
        self.addCleanup(srv.close)
        t = time.time()
        with mock.patch("net.resolve", return_value=["127.0.0.1"]):
            self.assertRaises(TimeoutError, net.request, "http://example.org:%d/" % port, timeout=1, deadline=1.5)
        self.assertLess(time.time() - t, 5)


class WeekHints(unittest.TestCase):
    def test_leftovers_and_empty_dishes_do_not_count(self):
        from unittest import mock

        import plan
        meat = {"meat": "meat", "side": None}
        steak = {"title": "Steak", "ingredients": ["1 Steak"], "status": "ok"}
        rest = {"title": "Reste", "ingredients": [], "status": "activity"}
        empty = {"title": "Bratwurst", "ingredients": [], "status": "ok"}
        with mock.patch("plan.classification", return_value=meat), mock.patch("settings.value", return_value=True):
            # Mon steak, Tue leftovers, Wed steak, Thu dish without ingredients, Fri steak: no hint at all
            week = [("2026-12-07", steak), ("2026-12-08", rest), ("2026-12-09", steak), ("2026-12-10", empty), ("2026-12-11", steak)]
            self.assertEqual(plan.variety(week), [])
            # unsorted input -> hints sorted by date
            h = plan.variety([("2026-12-11", steak), ("2026-12-10", steak), ("2026-12-08", steak), ("2026-12-07", steak)])
            self.assertEqual([x["days"][0] for x in h], ["2026-12-07", "2026-12-10"])


class Import(unittest.TestCase):
    def test_title_clean(self):
        import recipe_import
        self.assertEqual(recipe_import.title_clean("Spritzgebäck | Chefkoch"), "Spritzgebäck")
        self.assertEqual(recipe_import.title_clean("Spritzgebäck / Rezept / Seite"), "Spritzgebäck")
        self.assertEqual(recipe_import.title_clean("1/2 Hähnchen vom Grill"), "1/2 Hähnchen vom Grill")
        self.assertEqual(recipe_import.title_clean("Hack/Gemüse-Pfanne"), "Hack/Gemüse-Pfanne")
        self.assertEqual(recipe_import.title_clean(" | x"), "| x")          # nothing sensible left: keep it

    def test_upload_paths_only_below_uploads(self):
        import json
        import shutil
        import tempfile

        import api
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        old = api.UPLOADS
        api.UPLOADS = os.path.join(tmp, "uploads")
        self.addCleanup(setattr, api, "UPLOADS", old)
        os.makedirs(os.path.join(api.UPLOADS, "j1"))
        good = os.path.join(api.UPLOADS, "j1", "a.pdf")
        open(good, "wb").write(b"%PDF-")
        outside = os.path.join(tmp, "secret.db")
        open(outside, "wb").write(b"x")
        t = api.MARKER + json.dumps([good, outside, os.path.join(api.UPLOADS, "j1", "..", "..", "secret.db"), 5])
        self.assertEqual(api.upload_paths(t), [os.path.realpath(good)])
        self.assertEqual(api.upload_paths("@@files@@" + json.dumps([good])), [])          # marker must match exactly
        self.assertEqual(api.upload_paths(api.MARKER + "{broken"), [])


class Texts(unittest.TestCase):
    def test_translation_markup(self):
        import translation
        self.assertTrue(translation._same_markup("to <home-assistant>:<port>", "a <home-assistant>:<puerto>"))
        self.assertTrue(translation._same_markup("a <b>x</b>", "ein <b>y</b>"))
        self.assertFalse(translation._same_markup("Save", "Speichern <img src=x onerror=alert(1)>"))
        self.assertFalse(translation._same_markup("Save", "<x-y onclick=1>Speichern"))
        self.assertEqual(translation.verify("de", "Save", "<script>x</script>Speichern"), ["markup"])

    def test_notify_text_no_template(self):
        import api
        t = api._notify_text("Pizza {{ states('x') }} {% if %} <b>")
        self.assertNotIn("{", t)
        self.assertNotIn("<", t)
        self.assertEqual(len(api._notify_text("x" * 5000)), 1000)

    def test_printer_control_characters(self):
        import printer
        self.assertNotIn("\x1b", printer._latin("Milch\x1b%-12345X@PJL\x04"))
        self.assertNotIn("\x04", printer._latin("Milch\x04"))

    def test_pantry_amount_infinite(self):
        import pantry
        import plan
        for bad in ("-inf", "inf", "nan", -1, 2_000_000):
            self.assertRaises(plan.Error, pantry._amount_check, bad)
        self.assertEqual(pantry._amount_check("2.5"), 2.5)


if __name__ == "__main__":
    unittest.main()
