# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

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

    def test_spritzgebaeck_from_the_complete_test(self):
        """The recipe of the complete test (0.9.1 put the egg yolks into step 2, butter into step 6, chocolate into step 9)."""
        z = ["250 g Butter, zimmerwarm (bitte echte Markenbutter (Süßrahm) verwenden und keine Streichzart-Variante)",
             "250 g Mehl (Type 405)", "150 g Zucker", "100 g Speisestärke (alternativ Maisstärke)",
             "1 Päck. Bourbon Vanillezucker (alternativ das Mark einer Vanilleschote)", "4 Eigelbe, zimmerwarm",
             "50 g gemahlene, geschälte Mandeln (blanchiert)", "2 EL Milch", "1 Prise Salz", "200 g Zartbitterkuvertüre (alternativ Kuchenglasur)"]
        s = ["Den Backofen heizt du rechtzeitig auf 180 °C Ober- / Unterhitze vor.",
             "In einer Rührschüssel verrührst du 250 g zimmerwarme, sehr weiche Butter, 150 g Zucker und 1 Päckchen Bourbon Vanillezucker "
             "mit den Quirlen des Handmixers oder der Küchenmaschine ca. 2 bis 3 Minuten hellcremig.",
             "Danach rührst du die 4 Eigelbe vorsichtig und sanft für ca. 15 Sekunden unter.",
             "Im Anschluss vermengst du in einer zweiten, kleineren Schüssel 250 g Mehl, 100 g Speisestärke, 1 Prise Salz sowie 50 g gemahlene Mandeln.",
             "Gemeinsam mit 2 EL Milch rührst du die Mehl-Mischung unter die Butter-Zucker-Masse.",
             "Den kompakten, leicht weichen Teig füllst du in einen (Einweg-)Spritzbeutel mit einer gezackten Spritztülle. Ich habe für die "
             "Bilder eine 12-mm-Spritztülle verwendet für etwas größeres Spritzgebäck. Du kannst aber selbstverständlich auch schmalere "
             "Spritztüllen für kleinere Plätzchen verwenden. TIPP: Den Spritzbeutel stabilisierst du beim Befüllen in einem Rührbecher.",
             "Nun spritzt du dein Spritzgebäck in beliebige Formen wie zum Beispiel Kringel, S-Form und / oder Stäbchen auf ein Backblech. "
             "Im vorgeheizten Backofen für ca. 10 bis 15 Minuten backen, bis sie leicht gebräunt sind. Danach komplett auskühlen lassen.",
             "Die 200 g Zartbitterkuvertüre hackst du klein und lässt sie im Wasserbad schmelzen. Alternativ Kuchenglasur nach "
             "Packungsanweisung zubereiten. Je eine Hälfte des erkalteten Spritzgebäcks in die Schokolade tauchen.",
             "Das Spritzgebäck am besten in einer Keksdose aufbewahren. Es bleibt dann bis zu 3 Wochen zart und mürbe.",
             "Ich wünsche dir mit meinem Spritzgebäck-Rezept viel Freude und einen süßen Appetit."]
        m = ingredients.step_mapping(z, s)
        self.assertEqual(m[1], [0, 2, 4])          # butter, sugar, vanilla sugar – no egg yolks
        self.assertEqual(m[2], [5])
        self.assertEqual(m[3], [1, 3, 6, 8])
        self.assertEqual(m[5], [])                 # “verwendet” is not the butter line's “verwenden”
        self.assertEqual(m[7], [9])
        self.assertEqual(m[8], [])                 # “zart und mürbe” is no Zartbitterkuvertüre

    def test_a2_live_recipe_156(self):
        """Recipe 156 of the live check: notes after the comma or in brackets must not assign anything,
        and “Mehl-Mischung” / “Butter-Zucker-Masse” mean a finished mixture, not the raw flour or butter."""
        z = ["250 g Butter, zimmerwarm (bitte echte Markenbutter (Süßrahm) verwenden und keine Streichzart-Variante)",
             "250 g Mehl (Type 405)",
             "150 g Zucker",
             "100 g Speisestärke (alternativ Maisstärke)",
             "1 Päck. Bourbon Vanillezucker (alternativ das Mark einer Vanilleschote)",
             "4 Eigelbe, zimmerwarm",
             "50 g gemahlene, geschälte Mandeln (blanchiert)",
             "2 EL Milch",
             "1 Prise Salz",
             "200 g Zartbitterkuvertüre (alternativ Kuchenglasur)"]
        s = ["Den Backofen heizt du rechtzeitig auf 180 °C Ober- / Unterhitze vor.",
             "In einer Rührschüssel verrührst du 250 g zimmerwarme, sehr weiche Butter, 150 g Zucker und 1 Päckchen Bourbon Vanillezucker "
             "mit den Quirlen des Handmixers oder der Küchenmaschine ca. 2 bis 3 Minuten hellcremig.",
             "Danach rührst du die 4 Eigelbe vorsichtig und sanft für ca. 15 Sekunden unter.",
             "Im Anschluss vermengst du in einer zweiten, kleineren Schüssel 250 g Mehl, 100 g Speisestärke, 1 Prise Salz sowie 50 g gemahlene Mandeln.",
             "Gemeinsam mit 2 EL Milch rührst du die Mehl-Mischung unter die Butter-Zucker-Masse."]
        self.assertEqual(ingredients.step_mapping(z, s), [[], [0, 2, 4], [5], [1, 3, 6, 8], [7]])

    def test_mixture_compounds_stay_fast(self):
        """A crafted step (one 4000-letter word, endless hyphen chains) must not make the mixture regex quadratic."""
        steps = ["x" * 3999 + "-", "a-" * 2000, "-".join(["butter"] * 570)] * 20
        t = time.monotonic()
        ingredients.step_mapping(["250 g Butter"] * 50, steps)
        self.assertLess(time.monotonic() - t, 2)

    def test_comma_keeps_the_noun_after_an_adjective(self):
        self.assertEqual(ingredients.step_mapping(["50 g gemahlene, geschälte Mandeln"], ["Die Mandeln rösten."]), [[0]])
        self.assertEqual(ingredients.step_mapping(["250 g Butter, zimmerwarm"], ["Den Teig zimmerwarm ruhen lassen."]), [[]])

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


class TriageFixes(unittest.TestCase):
    def test_f4_picture_read_refuses_links_and_specials(self):
        import shutil
        import tempfile

        import recipe_import
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        good = os.path.join(tmp, "1.jpg")
        with open(good, "wb") as f:
            f.write(b"\xff\xd8 picture")
        self.assertEqual(recipe_import.read_regular(good), b"\xff\xd8 picture")
        self.assertRaises(OSError, recipe_import.read_regular, tmp)                  # a folder
        self.assertRaises(OSError, recipe_import.read_regular, good, limit=3)        # too large
        secret = os.path.join(tmp, "secret.key")
        with open(secret, "wb") as f:
            f.write(b"secret")
        link = os.path.join(tmp, "2.jpg")
        try:
            os.symlink(secret, link)
        except (OSError, NotImplementedError):
            self.skipTest("no symlinks here")
        if not getattr(os, "O_NOFOLLOW", 0):
            self.skipTest("no O_NOFOLLOW on this system")
        self.assertRaises(OSError, recipe_import.read_regular, link)

    def test_f7_searches_limited_per_day_and_one_job_in_the_integration(self):
        from unittest import mock

        import recipe_search
        import runtime
        started = []
        self.addCleanup(recipe_search.running.clear)
        self.addCleanup(recipe_search._started.clear)
        self.addCleanup(recipe_search._jobs.__setitem__, 0, 0)
        recipe_search._started.clear()
        recipe_search._jobs[0] = 0

        def day(n):
            return {"date": "2027-01-%02d" % n}
        with mock.patch.object(runtime, "spawn", side_effect=lambda f, *a: started.append(a)), \
                mock.patch.object(recipe_search, "MAX_PER_DAY", 3):
            self.assertEqual(recipe_search.launch("anna", "2027-01-01", 7, [day(1), day(2)]), ["2027-01-01", "2027-01-02"])
            recipe_search._finished([day(1), day(2)])          # the job is done – the daily budget stays used
            self.assertEqual(recipe_search.launch("anna", "2027-01-01", 7, [day(3), day(4)]), ["2027-01-03"])
            recipe_search._finished([day(3)])
            self.assertEqual(recipe_search.launch("anna", "2027-01-01", 7, [day(5)]), [])
            recipe_search._started.clear()
            with mock.patch.object(runtime, "integration", return_value=True):
                self.assertEqual(recipe_search.launch("anna", "2027-01-01", 7, [day(6)]), ["2027-01-06"])
                self.assertEqual(recipe_search.launch("anna", "2027-01-01", 7, [day(7)]), [])      # one job at a time
                recipe_search._finished([day(6)])
                self.assertEqual(recipe_search.launch("anna", "2027-01-01", 7, [day(7)]), ["2027-01-07"])
        self.assertEqual(len(started), 4)


if __name__ == "__main__":
    unittest.main()
