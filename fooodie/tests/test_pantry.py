# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for the pantry, minimum stock, “cooked”, the expiry bonus in the AI plan and the classification (without network)."""
import datetime as dt
import random
import unittest
from unittest import mock

import assist
import db as db
import i18n
import keys
import pantry
import plan
import shopping

B = "Alex Example"
NO_AI = mock.patch("ai.question_json", side_effect=RuntimeError("off"))


def day(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})



def device(who):
    """Person key as for a confirmed device (the sidebar creates it) – for tests over HTTP."""
    import secrets
    import time

    import db
    raw = "fp_" + secrets.token_urlsafe(16)
    db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES (?,?,?,?,?,?)",
                "Test", keys.key_hash(raw), who, "person", time.time(), keys.fast_hash(raw))
    return raw

class Pantry(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        pantry.setup()

    def test_amounts_off_package_text(self):
        self.assertEqual(pantry._amount_off("500 g"), (500, "g"))
        self.assertEqual(pantry._amount_off("1,5 l"), (1500, "ml"))
        self.assertEqual(pantry._amount_off("6 x 0,33 l"), (1980, "ml"))
        self.assertEqual(pantry._amount_off("Stück"), (1.0, "stk"))

    def test_a_frozen_product_keeps_longer_than_a_fresh_one(self):
        for name, days in (("TK-Himbeeren", 180), ("Himbeeren", 6)):
            answer = mock.MagicMock()
            answer.__enter__.return_value.read.return_value = (
                '{"status":1,"product":{"product_name":"%s"}}' % name).encode()
            with self.subTest(name), mock.patch("urllib.request.urlopen", return_value=answer):
                product = pantry.product("4008452027701")
                self.assertEqual((product["ingredient"], product["shelf_life_days"]), ("himbeere", days))

    def test_the_overview_puts_frozen_and_canned_packages_in_their_section(self):
        fresh, frozen, cans = "Obst & Gemüse", "Tiefkühl", "Nudeln, Reis & Konserven"
        for names, section in ((["Himbeeren"], fresh), (["TK-Himbeeren"], frozen), (["Frozen spinach"], frozen),
                               (["TK-Himbeeren", "Tiefgekühlte Himbeeren"], frozen),
                               (["TK-Himbeeren", "Himbeeren"], fresh), (["1 Dose Tomaten"], cans)):
            db.run("DELETE FROM stock")
            for name in names:
                pantry.check_in({"name": name, "amount": 300, "unit": "g"}, B)
            with self.subTest(names):
                self.assertEqual([g["section"] for g in pantry.overview()["pantry"]], [section])

    def test_cooked_answers_and_deducts_in_the_language_of_the_request(self):
        for name in ("Paprika", "Paprikapulver"):
            pantry.check_in({"name": name, "amount": 5, "unit": "stk"}, B)
        plan.suggest(day(0), recipe("Potatoes", ["2 paprika", "500 g potatoes"]), B)
        with i18n.temporarily("en"):
            pantry.cooked(day(0), B)
            with self.assertRaisesRegex(plan.Error, "already marked as cooked"):
                pantry.cooked(day(0), B)
        left = {r["ingredient"]: r["amount"] for r in db.rows("SELECT ingredient, amount FROM stock")}
        self.assertEqual(left, {"paprika": 5, "paprikapulver": 3})

    def test_the_voice_answer_is_about_the_ingredient_asked_for(self):
        for name, amount in (("TK-Spinat", 450), ("Iglo Rahmspinat", 300), ("Olivenöl", 500), ("Öl", 900)):
            pantry.check_in({"name": name, "amount": amount, "unit": "g"}, B)
        with mock.patch.dict("os.environ", {"FOOODIE_PANTRY": "true"}):
            for asked, answer in (("Spinat", "Ja, Spinat ist da – etwa 450 g."), ("Öl", "Ja, Öl ist da – etwa 900 g."),
                                  ("Rahmspinat", "Ja, Rahmspinat ist da – etwa 300 g.")):
                with self.subTest(asked):
                    self.assertEqual(assist.pantry_question(asked), answer)

    def test_the_section_of_a_package_is_the_same_in_every_language(self):
        pantry.check_in({"name": "TK-Paprika", "amount": 300, "unit": "g"}, B)
        for language in ("de", "en", "es", "fr", "it", "nl"):
            pantry._package_section.cache_clear()
            with self.subTest(language), i18n.temporarily(language):
                self.assertEqual([g["section"] for g in pantry.overview()["pantry"]], ["Tiefkühl"])

    def test_product_by_open_food_facts_and_remembered(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = (
            b'{"status":1,"product":{"product_name":"H-Milch 3,5%","brands":"Weihenstephan","product_quantity":1000,"product_quantity_unit":"ml"}}')
        with mock.patch("urllib.request.urlopen", return_value=answer):
            p = pantry.product("4008452027701")
        self.assertEqual((p["ingredient"], p["amount"], p["unit"], p["known"]), ("milch", 1000, "ml", False))
        pantry.check_in(dict(p, expiry=day(9)), B)
        p2 = pantry.product("4008452027701")
        self.assertEqual((p2["known"], p2["shelf_life_days"]), (True, 9))

    def test_kiosk_may_not_check_in(self):
        with self.assertRaises(plan.Error):
            pantry.check_in({"name": "Milch", "ingredient": "milch", "amount": 1000, "unit": "ml"}, "Kiosk")

    def test_a_brand_is_one_name_in_stock_and_recipe(self):
        import i18n
        i18n.apply("de")
        self.addCleanup(i18n.apply, None)
        pantry.check_in({"name": "Nutella", "amount": 400, "unit": "g"}, B)                 # scanned or typed with its brand
        pantry.check_in({"name": "Glas", "ingredient": "Nutella", "amount": 400, "unit": "g"}, B)
        self.assertEqual({r["ingredient"] for r in db.rows("SELECT ingredient FROM stock")}, {"nuss-nougat-creme"})
        pantry.deduct(["200 g Nutella"])                                                     # a recipe line with the brand
        self.assertEqual(db.one("SELECT SUM(amount) n FROM stock")["n"], 600)
        pantry.min_set("Nutella", 1000, "g", B)                                              # by its brand name, too
        self.assertEqual(pantry.low(), [{"ingredient": "nuss-nougat-creme", "missing": 400, "unit": "g"}])
        i18n.apply("en")                                                                     # another language: the same stock
        self.assertEqual(pantry.use_up(B, ingredient="Nutella"), "nuss-nougat-creme")
        before = db.one("SELECT SUM(amount) n FROM stock")["n"]
        pantry.deduct(["100 g Nutella"])
        pantry.deduct(["50 g hazelnut spread"])                                              # an English recipe read plain
        self.assertEqual(db.one("SELECT SUM(amount) n FROM stock")["n"], before - 150)
        pantry.check_in({"name": "Becher", "ingredient": "Philadelphia natur", "amount": 400, "unit": "g"}, B)
        self.assertEqual(pantry.key("Philadelphia natur"), "frischkäse")                     # as a recipe line is deducted

        i18n.apply("de")
        db.run("DELETE FROM min_stock")
        db.run("INSERT INTO min_stock VALUES ('nuss-nougat-creme', 1000, 'g')")
        db.run("INSERT INTO min_stock VALUES ('nutella', 400, 'g')")                         # kept by a version before 0.9.3.2
        db.run("UPDATE stock SET ingredient='nutella' WHERE id=(SELECT MIN(id) FROM stock)")
        db.run("UPDATE stock SET ingredient='hazelnut spread' WHERE ingredient<>'nutella'")      # typed in English once
        pantry.setup()
        self.assertEqual({r["ingredient"] for r in db.rows("SELECT ingredient FROM stock UNION SELECT ingredient FROM min_stock")},
                         {"nuss-nougat-creme"})
        self.assertEqual(db.one("SELECT amount FROM min_stock")["amount"], 1000)               # the one already there stays

    def test_always_at_home_marks_follow_the_brand_free_name(self):
        import i18n
        i18n.apply("de")
        self.addCleanup(i18n.apply, None)
        db.run("INSERT INTO pantry (name, staple, used_up) VALUES ('nutella', 1, 0), ('philadelphia', NULL, 1), "
               "('frischkäse', 0, 0), ('salz', 1, 0)")
        pantry.setup()
        rows = {r["name"]: (r["staple"], r["used_up"]) for r in db.rows("SELECT * FROM pantry")}
        self.assertEqual(rows, {"nuss-nougat-creme": (1, 0), "frischkäse": (0, 1), "salz": (1, 0)})
        self.assertTrue(shopping._pantry_db()["nuss-nougat-creme"])                          # the shopping list reads it

    def test_paprika_in_an_english_recipe_is_the_spice(self):
        pantry.check_in({"name": "Paprika", "ingredient": "paprika", "amount": 500, "unit": "g"}, B)          # vegetable
        pantry.check_in({"name": "Paprikapulver", "ingredient": "paprikapulver", "amount": 50, "unit": "g"}, B)
        pantry.deduct(["10 g paprika", "2 cups flour", "1 tbsp sugar"])
        pantry.deduct(["1 red bell pepper paprika 200 g", "1 tsp salt", "2 cups rice"])
        amounts = {r["ingredient"]: r["amount"] for r in db.rows("SELECT ingredient, amount FROM stock")}
        self.assertEqual(amounts["paprikapulver"], 40)
        import i18n
        self.addCleanup(i18n.apply, None)
        i18n.apply("en")
        pantry.deduct(["10 g paprika", "200 g rice"])                                        # unsure: the list's language
        i18n.apply("de")
        self.assertEqual({r["ingredient"]: r["amount"] for r in db.rows("SELECT ingredient, amount FROM stock")}["paprikapulver"], 30)
        pantry.deduct(["200 g Paprika", "1 EL Öl", "1 Prise Salz"])                         # German: the vegetable
        self.assertEqual({r["ingredient"]: r["amount"] for r in db.rows("SELECT ingredient, amount FROM stock")}["paprika"], 300)

    def test_expiring_stock_finds_its_recipes_in_any_language(self):
        import i18n
        self.addCleanup(i18n.apply, None)
        db.save_recipe({"title": "Gulasch", "ingredients": ["1 EL Paprika edelsüß", "50 g Nutella"], "steps": ["x"]})
        pantry.check_in({"name": "Nutella", "amount": 400, "unit": "g"}, B)
        i18n.apply("en")
        self.assertEqual([r["title"] for r in pantry.recipes_for("nuss-nougat-creme")], ["Gulasch"])
        self.assertEqual(pantry.names("Chili Bohnen"), [pantry.key("Chili Bohnen")])      # without an amount: the same name
        db.save_recipe({"title": "Goulash", "ingredients": ["1 g paprika", "1 cup flour", "1 tsp salt"], "steps": ["x"]})
        self.assertIn("Goulash", [r["title"] for r in pantry.recipes_for("paprikapulver")])   # as deduct() takes it
        self.assertNotIn("Goulash", [r["title"] for r in pantry.recipes_for("paprika")])
        db.run("INSERT INTO stock (ingredient, name, amount, unit) VALUES ('ground paprika', 'Paprika', 50, 'g')")   # kept in English
        pantry.setup()
        self.assertEqual(db.one("SELECT ingredient FROM stock WHERE name='Paprika'")["ingredient"], "paprikapulver")
        self.assertEqual({pantry.key("Ground Paprika"), pantry.key("sweet paprika")}, {"paprikapulver"})

    def test_an_own_seasoning_keeps_its_name(self):
        pantry.check_in({"name": "Mystery Gewürz", "amount": 50, "unit": "g"}, B)
        stored = db.one("SELECT ingredient FROM stock")["ingredient"]
        pantry.setup()                                                                       # a restart renames nothing
        self.assertEqual(db.one("SELECT ingredient FROM stock")["ingredient"], stored)
        self.assertEqual(pantry.key(stored), stored)
        self.assertEqual(pantry.use_up(B, ingredient=stored), stored)

    def test_a_variety_is_deducted_from_its_own_stock(self):
        pantry.check_in({"name": "Chili Bohnen", "amount": 500, "unit": "g"}, B)
        pantry.check_in({"name": "Kidneybohnen", "amount": 500, "unit": "g"}, B)
        pantry.deduct(["100 g Chili Bohnen"])
        amounts = {r["name"]: r["amount"] for r in db.rows("SELECT name, amount FROM stock")}
        self.assertEqual(amounts, {"Chili Bohnen": 400, "Kidneybohnen": 500})
        self.assertEqual(pantry.key("2 Eier"), pantry.key("Eier"))                           # an amount in the name already
        self.assertEqual({pantry.key("Mystery: 40 g"), pantry.key("circa 2 Mystery"), pantry.key("Mystery: 10 g")}, {"mystery"})

    def test_pantry_names_do_not_depend_on_the_language(self):
        import i18n
        self.addCleanup(i18n.apply, None)
        i18n.apply("de")
        pantry.check_in({"name": "Paprika edelsüß", "ingredient": "paprika", "amount": 100, "unit": "g"}, B)
        i18n.apply("en")
        self.assertEqual(pantry.key("paprika"), pantry.key("Paprika"))
        self.assertEqual(i18n.language(), "en")                                              # the request's language is back
        self.assertTrue(pantry.use_up(B, ingredient="paprika"))
        pantry.check_in({"name": "Paprika edelsüß", "ingredient": "paprika", "amount": 100, "unit": "g"}, B)
        pantry.setup()                                                                       # an English start renames nothing
        self.assertEqual([r["ingredient"] for r in db.rows("SELECT ingredient FROM stock")], ["paprika"])

    def test_use_up_oldest_first(self):
        pantry.check_in({"name": "Sahne", "ingredient": "sahne", "amount": 200, "unit": "ml", "expiry": day(5)}, B)
        pantry.check_in({"name": "Sahne", "ingredient": "sahne", "amount": 200, "unit": "ml", "expiry": day(2)}, B)
        pantry.use_up(B, ingredient="sahne")
        self.assertEqual([r["expiry"] for r in db.rows("SELECT expiry FROM stock")], [day(5)])

    def test_min_stock_comes_on_the_list(self):
        pantry.check_in({"name": "Milch", "ingredient": "milch", "amount": 1000, "unit": "ml"}, B)
        pantry.min_set("milch", 2000, "ml", B)
        self.assertEqual(pantry.low(), [{"ingredient": "milch", "missing": 1000, "unit": "ml"}])
        with NO_AI:
            self.assertEqual(shopping.compute([], days=0)["items"], ["Milch: 1 l"])
            # already on it -> not twice
            self.assertEqual(shopping.compute(["Milch: 1 l"], days=0)["items"], ["Milch: 1 l"])

    def test_cooked_pulls_from(self):
        rid = recipe("Gulasch", ["500 g Rindergulasch", "2 Zwiebeln", "100 ml Sahne"])
        plan.suggest(day(0), rid, B)
        pantry.check_in({"name": "Zwiebeln", "ingredient": "zwiebel", "amount": 1, "unit": "stk", "count": 3}, B)
        pantry.check_in({"name": "Sahne", "ingredient": "sahne", "amount": 200, "unit": "ml"}, B)
        res = pantry.cooked(day(0), B)
        self.assertEqual(sorted(res["deducted"]), ["Sahne", "Zwiebel"])
        s = pantry.sums()
        self.assertEqual((s["zwiebel"]["amount"], s["sahne"]["amount"]), (1, 100))
        with self.assertRaises(plan.Error):
            pantry.cooked(day(0), B)          # not twice

    def test_ai_plan_takes_soon_expiring(self):
        for i in range(8):
            recipe("Gericht %d" % i, ["200 g Reis", "1 Möhre"] if i % 2 else ["300 g Kartoffeln", "1 Zwiebel"])
        cream = recipe("Nudeln mit Sahnesoße", ["200 ml Sahne", "500 g Nudeln"])
        pantry.check_in({"name": "Sahne", "ingredient": "sahne", "amount": 200, "unit": "ml", "expiry": day(1)}, B)
        info = plan.ai_plan(B, days=3, rnd=random.Random(3))
        v = db.one("SELECT * FROM suggestions WHERE recipe_id=?", cream)
        self.assertIsNotNone(v, info)
        self.assertIn("Sahne", v["note"])


class CookingMode(unittest.TestCase):
    def test_ingredients_per_step(self):
        import ingredients
        z = ["4 Zwiebeln", "2 Knoblauchzehen", "4 EL Olivenöl", "500 g Hackfleisch (gemischt)", "1 Ei (M)", "1 TL Oregano", "60 g Mandeln"]
        s = ["Zwiebeln und Knoblauch würfeln, in 1 EL Öl andünsten.", "Hack und Ei verkneten, mit Oregano würzen.", "Mit Mandeln bestreuen."]
        self.assertEqual(ingredients.step_mapping(z, s), [[0, 1, 2], [3, 4, 5], [6]])

    def test_notes(self):
        import json as js
        import threading
        import urllib.request

        import server
        db.reconnect(":memory:")
        rid = recipe("Gulasch", ["500 g Gulasch"])
        srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)                # runs even when an assertion fails (cleanups: last in, first out)
        self.addCleanup(srv.shutdown)
        url = "http://127.0.0.1:%d/api/recipe/%d" % (srv.server_address[1], rid)

        def post(path, d):
            d = dict(d, key=device(d["who"])) if d.get("who") else d
            req = urllib.request.Request(url + path, js.dumps(d).encode(), {"Content-Type": "application/json"})
            try:
                return js.loads(urllib.request.urlopen(req).read())
            except urllib.error.HTTPError as e:
                return {"code": e.code}
        k = post("/comment", {"who": B, "text": "Weniger Salz", "step": 0})
        self.assertEqual(post("/comment", {"who": "Kiosk", "text": "x"}), {"code": 400})
        self.assertEqual(post("/comment_away", {"who": "Sam Example", "id": k["id"]}), {"code": 400})
        r = js.loads(urllib.request.urlopen(url).read())
        self.assertEqual([(x["who"], x["text"], x["step"]) for x in r["comments"]], [(B, "Weniger Salz", 0)])
        self.assertEqual(r["step_ingredients"], [[]])
        self.assertEqual(post("/comment_away", {"who": B, "id": k["id"]}), {"ok": True})


class ImageLater(unittest.TestCase):
    def test_image_upload_and_link(self):
        import base64
        import json as js
        import threading
        import urllib.request

        import server
        db.reconnect(":memory:")
        rid = recipe("Pasta", ["500 g Nudeln"])
        srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)                # runs even when an assertion fails (cleanups: last in, first out)
        self.addCleanup(srv.shutdown)
        url = "http://127.0.0.1:%d/api/recipe/%d/image" % (srv.server_address[1], rid)

        def post(d):
            if d.get("who"):                    # as a confirmed device of this person
                d = dict(d, key=device(d["who"]))
            req = urllib.request.Request(url, js.dumps(d).encode(), {"Content-Type": "application/json"})
            try:
                return js.loads(urllib.request.urlopen(req).read())
            except urllib.error.HTTPError as e:
                return {"code": e.code, **js.loads(e.read())}
        raw = b"\xff\xd8\xff\xe0BILD"
        data = base64.b64encode(raw).decode()
        with mock.patch("recipe_import.image_save") as save:
            self.assertEqual(post({"who": "Kiosk", "data": data})["code"], 400)
            v = post({"who": B, "data": data})["image"]
            self.assertGreater(v, 1)
            self.assertEqual(save.call_args[0][1], raw)
            with mock.patch("recipe_import.image_load", return_value=None):
                self.assertIn("Datei hochladen", post({"who": B, "url": "https://cdn.lidl.example/x.jpg"})["error"])
        self.assertEqual(db.one("SELECT image FROM recipes WHERE id=?", rid)["image"], v)


class PlanMove(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_move_and_swap(self):
        a, b = recipe("A", ["1 Ei", "100 g Mehl"]), recipe("B", ["2 Zwiebeln", "1 Möhre"])
        va = plan.suggest(day(2), a, B)
        plan.vote(va, "Sam Example", "yes")
        plan.suggest(day(3), b, B)
        plan.move(day(2), day(3), B)                 # taken -> swap
        self.assertEqual(plan.winner_recipe(day(3)), a)
        self.assertEqual(plan.winner_recipe(day(2)), b)
        self.assertEqual(plan.day(day(3))["status"], "majority")   # votes move along
        plan.move(day(3), day(5), B)                 # free -> move
        self.assertEqual((plan.winner_recipe(day(5)), plan.winner_recipe(day(3))), (a, None))
        with self.assertRaises(plan.Error):
            plan.move(day(3), day(4), B)             # empty day
        with self.assertRaises(plan.Error):
            plan.move(day(5), day(6), "Kiosk")


class RecipeEdit(unittest.TestCase):
    def test_edit(self):
        import json as js
        import threading
        import urllib.request

        import server
        db.reconnect(":memory:")
        rid = db.save_recipe({"title": "Tagliatele", "ingredients": ["1 Ei"], "steps": ["Kochen."], "status": "preview"})
        srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)                # runs even when an assertion fails (cleanups: last in, first out)
        self.addCleanup(srv.shutdown)
        url = "http://127.0.0.1:%d/api/recipe/%d/edit" % (srv.server_address[1], rid)

        def post(d):
            if d.get("who"):                    # as a confirmed device of this person
                d = dict(d, key=device(d["who"]))
            req = urllib.request.Request(url, js.dumps(d).encode(), {"Content-Type": "application/json"})
            try:
                return js.loads(urllib.request.urlopen(req).read())
            except urllib.error.HTTPError as e:
                return {"code": e.code}
        r = post({"who": B, "title": "Tagliatelle", "servings": "2", "ingredients": ["250 g Tagliatelle", " ", "1 Ei"], "steps": ["Kochen.", "Essen."]})
        self.assertEqual((r["title"], r["servings"], r["ingredients"], r["steps"], r["status"]),
                         ("Tagliatelle", 2, ["250 g Tagliatelle", "1 Ei"], ["Kochen.", "Essen."], "preview"))
        self.assertEqual(post({"who": B, "title": " "}), {"code": 400})
        self.assertEqual(post({"who": "Kiosk", "title": "x"}), {"code": 400})


class BatchImport(unittest.TestCase):
    def test_batch_import_and_message(self):
        import server
        db.reconnect(":memory:")
        db.save_recipe({"title": "Schon da", "source": "https://x.de/a", "ingredients": ["1 Ei"], "steps": ["x"]})
        with mock.patch("server.api.import_queue") as q:
            res = server.api.batch_import(["https://x.de/a", "https://x.de/b", "kein-link"], B)
        self.assertEqual((res["imports"], res["already_there"], len(res["error"])), (1, ["Schon da"], 1))
        jid = q.put.call_args[0][0]
        rid = db.save_recipe({"title": "Neu B", "source": "https://x.de/b", "ingredients": ["1 Ei"], "steps": ["x"]})
        db.run("UPDATE imports SET status='done', recipe_id=? WHERE id=?", rid, jid)
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call_service") as d:
            server.api._batch_check(jid)
        data = d.call_args[0][2]
        self.assertEqual(data["title"], "Fooodie: 1 Rezepte importiert, 1 Fehler")
        self.assertIn("- Neu B", data["message"])
        self.assertIn("Schon vorhanden", data["message"])
        with self.assertRaises(plan.Error):
            server.api.batch_import(["https://x.de/c"], "Kiosk")

    def test_batch_from_the_card_waits_for_review(self):
        import server
        db.reconnect(":memory:")
        with mock.patch("server.api.import_queue") as q:
            server.api.batch_import(["https://x.de/r", "https://x.de/s"], B, report=False, review=True)
            server.api.batch_import(["https://x.de/t"], B, report=False)
        auto = [db.one("SELECT auto FROM imports WHERE id=?", c[0][0])["auto"] for c in q.put.call_args_list]
        self.assertEqual([bool(a) for a in auto], [False, False, True])        # review: previews like a single link


class Classification(unittest.TestCase):
    def test_title_counts_only_without_ingredients(self):
        self.assertEqual(plan.classification({"title": "Pfannkuchen-Spaghetti", "ingredients": ["200 g Mehl", "2 Eier"]})["side"], None)
        self.assertEqual(plan.classification({"title": "Spaghetti Bolognese", "ingredients": []})["side"], "nudeln")


if __name__ == "__main__":
    unittest.main()
