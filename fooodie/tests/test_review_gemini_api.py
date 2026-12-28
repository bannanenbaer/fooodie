# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026), API and data: 1.3 the recipes page lists every recipe one can cook from (the
status values as migrate.py renamed them), 1.4 merging duplicates renames only a picture's file name – never a part of
the folder's path – and does it without following a link on the share."""
import base64
import contextlib
import errno
import os
import threading
from unittest import mock

import api
import db
import plan
import preferences
import recipe_import
from tests.test_coverage_api_server import A, Base, jpeg, write
from tests.test_folder_writes import FolderSystem


class RecipeList(Base):
    def test_every_recipe_one_can_cook_from(self):
        me = api.Caller(sidebar_who=A, sidebar_id="id-a", admin=True)
        for title, status in (("Dal", "ok"), ("Curry", "takeover"), ("Suppe", "import_error"), ("Brot", "without_source"),
                              ("Vorschau", "preview")):
            self.recipe(title, status=status)
        code, res = api.handle(me, "GET", "/recipes", {}, {})
        self.assertEqual(code, 200)
        self.assertEqual(sorted(r["title"] for r in res["recipes"]), ["Brot", "Curry", "Dal", "Suppe"])
        self.assertEqual(api.handle(me, "GET", "/recipes", {"status": "preview"}, {})[1]["recipes"][0]["title"], "Vorschau")


class MergePictures(Base):
    def setUp(self):
        super().setUp()
        self.me = api.Caller(sidebar_who=A, sidebar_id="id-a", admin=True)
        self.away = self.recipe("Weg", image=3)
        self.keep = self.recipe("Behalten")                            # no picture: it takes away's over
        # a NAS folder whose path starts with away's id: the old rename replaced that part of the path, not the file name
        self.nas = os.path.join(self.tmp, "%dtb" % self.away)
        self.local, self.share = self.images, os.path.join(self.nas, "images")
        for d in (self.local, self.share):
            os.makedirs(d)
            for n in ("%d.jpg", "%d_small.jpg", "%d_s2.jpg", "%d1.jpg"):        # the last one: another recipe
                write(os.path.join(d, n % self.away), jpeg())
        p = mock.patch.dict(os.environ, {"FOOODIE_NAS": self.nas})
        p.start()
        self.addCleanup(p.stop)
        recipe_import.trust_nas(again=True)

    def merge(self, code=200):
        with mock.patch.object(recipe_import, "DIR_FD", False):
            got, res = api.handle(self.me, "POST", "/duplicates/together", {}, {"keep": self.keep, "away": self.away})
        self.assertEqual(got, code, res)
        return res

    def files(self, folder):
        return sorted(n for n in os.listdir(folder) if n != "%d1.jpg" % self.away)

    def pictures(self, rid):
        return ["%d.jpg" % rid, "%d_small.jpg" % rid]

    def test_picture_taken_over_by_file_name_steps_dropped(self):
        self.merge()
        self.assertEqual((self.files(self.local), self.files(self.share)), (self.pictures(self.keep), []))
        for d in (self.local, self.share):                            # another recipe's, and the folder's own path untouched
            self.assertTrue(os.path.exists(os.path.join(d, "%d1.jpg" % self.away)))
        self.assertTrue(db.recipe(self.keep)["image"])                 # a picture version
        self.assertIsNone(db.recipe(self.away))

    def test_dropped(self):
        db.run("UPDATE recipes SET image=9 WHERE id=?", self.keep)      # keep has its own
        write(os.path.join(self.local, "%d.jpg" % self.keep), b"own")
        self.merge()
        self.assertEqual((self.files(self.local), self.files(self.share)), (["%d.jpg" % self.keep], []))
        self.assertEqual(db.recipe(self.keep)["image"], 9)

    def test_only_on_the_share_a_stale_local_copy_goes(self):
        for n in ("%d.jpg", "%d_small.jpg", "%d_s2.jpg"):
            os.remove(os.path.join(self.local, n % self.away))
        for n in self.pictures(self.keep):
            write(os.path.join(self.local, n), b"stale")                # would hide the picture on the share
        with mock.patch.object(recipe_import, "nas_needed", return_value=True):
            self.merge()
        self.assertEqual((self.files(self.local), self.files(self.share)), ([], self.pictures(self.keep)))

    def test_a_picture_that_cannot_be_taken_over_merges_nothing(self):
        # Copilot on #204: the recipe was gone already and “ok” the answer – its picture lost, no second try possible
        def nothing_changed():
            self.assertEqual(self.files(self.share), before)
            self.assertEqual(self.files(self.local), before)
            self.assertTrue(db.recipe(self.away))
            self.assertFalse(db.recipe(self.keep)["image"])
        before = self.files(self.local)
        with mock.patch.object(recipe_import, "write_safely", side_effect=OSError("full")):
            self.merge(503)
        nothing_changed()
        with mock.patch.object(recipe_import, "read_regular", side_effect=OSError("busy")):
            self.merge(503)
        nothing_changed()
        # an old copy at the other place that stays would hide the new one
        write(os.path.join(self.local, "%d.jpg" % self.keep), b"stale")
        with mock.patch.object(recipe_import, "nas_needed", return_value=True), \
                mock.patch.object(recipe_import, "_remove_in", return_value=False), mock.patch("builtins.print") as log:
            self.merge(503)
        self.assertIn("%d.jpg" % self.keep, log.call_args.args[1])
        self.assertTrue(db.recipe(self.away))
        # … and the second try does it
        self.merge()
        self.assertEqual((self.files(self.local), self.files(self.share)), (self.pictures(self.keep), []))

    def test_a_merge_that_fails_leaves_no_copy(self):
        before = self.files(self.local)
        for error, code in ((ValueError("no"), 400), (RuntimeError("no"), 500)):
            with mock.patch("preferences.merge", side_effect=error), mock.patch("traceback.print_exc"):
                self.merge(code)
            self.assertEqual(self.files(self.local), before)
            self.assertFalse(db.recipe(self.keep)["image"])

    def test_the_share_is_not_there(self):
        # review: not reachable was taken for “no picture” – merged without it, or its only copy deleted
        os.remove(os.path.join(self.local, "%d.jpg" % self.away))
        self.assertFalse(recipe_import.picture_data("%d.jpg" % self.keep))
        with mock.patch.object(recipe_import, "nas_images", return_value=None):
            self.merge(503)
        os.rename(self.share, self.share + "_away")                     # not mounted: only the empty folder is there
        self.merge(503)
        os.rename(self.share + "_away", self.share)
        real = os.stat

        def broken(path, *a, **k):
            if isinstance(path, str) and os.path.basename(path) == "%d.jpg" % self.away and path.startswith(self.share):
                raise OSError(5, "read error")
            return real(path, *a, **k)
        with mock.patch("os.stat", broken):
            self.merge(503)
        self.assertTrue(db.recipe(self.away))
        self.assertIn("%d.jpg" % self.away, self.files(self.share))
        self.merge()
        self.assertTrue(db.recipe(self.keep)["image"])
        self.assertEqual(self.files(self.local), self.pictures(self.keep))

    def test_the_folder_was_made_again_while_the_share_was_away(self):
        # review: one picture saved meanwhile made the folder in the empty mount point – “no picture”, and the merge lost it
        for d in (self.local, self.share):
            os.remove(os.path.join(d, "%d.jpg" % self.away))
        self.assertEqual(self.merge(503)["error"], api._(
            "The picture of the other recipe was not found – nothing was merged. Is the network folder connected? If the picture "
            "is gone for good, give that recipe a new one first."))
        self.assertIsNotNone(db.recipe(self.away))

    def test_a_local_folder_missing_on_the_share_hides_nothing(self):
        with mock.patch.object(recipe_import, "IMAGES", os.path.join(self.nas, "other")), \
                mock.patch.object(recipe_import, "DIR_FD", False):
            self.assertTrue(recipe_import.picture_data("%d.jpg" % self.away))

    def test_no_picture_anywhere(self):
        for d in (self.local, self.share):
            os.remove(os.path.join(d, "%d.jpg" % self.away))
        os.mkdir(os.path.join(self.share, "%d.jpg" % self.away))         # no file (or a link): none either
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": ""}):
            self.merge()
        self.assertFalse(db.recipe(self.keep)["image"])

    def test_the_small_copy_is_made_anew(self):
        for d in (self.local, self.share):
            os.remove(os.path.join(d, "%d_small.jpg" % self.away))
        self.merge()
        self.assertEqual(self.files(self.local), self.pictures(self.keep))

    def test_a_damaged_picture_does_not_stop_the_merge(self):
        # review: reported as “storage not readable, try again” – on every try
        for content in (jpeg()[:200], b"no picture"):
            write(os.path.join(self.local, "%d.jpg" % self.away), content)
            self.merge()
            for n in self.pictures(self.keep):
                with open(os.path.join(self.local, n), "rb") as f:
                    self.assertEqual(f.read(), content)
            self.away, self.keep = self.recipe("Weg 2", image=3), self.recipe("Behalten 2")

    def test_all_of_the_merge_or_nothing(self):
        # with the plan day and the rating moved already
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.away, A, "2026-12-01", 5, 1.0)
        real, before = preferences.merge, self.files(self.local)

        def merge(*a):
            real(*a)
            raise RuntimeError("late")
        with mock.patch("preferences.merge", merge), mock.patch("traceback.print_exc"):
            self.merge(500)
        self.assertTrue(db.recipe(self.away))
        self.assertEqual(db.one("SELECT recipe_id FROM ratings")["recipe_id"], self.away)
        self.assertEqual(self.files(self.local), before)

    def meanwhile(self, call):
        """call(), in a thread of its own while the merge copies the picture (before its database part) -> its answer."""
        real, got = recipe_import.pictures_take, []
        t = threading.Thread(target=lambda: got.append(call()))

        def take(*a):
            t.start()
            t.join(0.3)
            self.assertTrue(t.is_alive())                                # waits for the merge
            return real(*a)
        with mock.patch.object(recipe_import, "pictures_take", take):
            self.merge()
            t.join(10)
        return got[0]

    def test_a_delete_waits_for_the_merge(self):
        # Copilot on #204: keep deleted while the merge had read both recipes – then neither was left
        db.run("INSERT INTO suggestions (date, recipe_id) VALUES (?,?)", str(plan.today()), self.away)
        code, res = self.meanwhile(lambda: api.handle(self.me, "POST", "/recipe/%d/delete" % self.keep, {}, {}))
        self.assertEqual(code, 400, res)                                 # away's plan day is keep's now: not deleted
        self.assertTrue(db.recipe(self.keep))

    def test_deleting_goes_through_the_opened_folder(self):
        # Copilot on #204: removed by its path, a folder of the share swapped for a link led elsewhere
        with mock.patch.object(recipe_import, "_remove_in", return_value=True) as removed, mock.patch("os.remove") as by_path:
            self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/delete" % self.away, {}, {})[0], 200)
        by_path.assert_not_called()
        self.assertEqual(sorted(c.args for c in removed.call_args_list),
                         sorted((d, n % self.away) for d in (self.local, self.share) for n in ("%d.jpg", "%d_small.jpg", "%d_s2.jpg")))

    def test_the_same_folder_named_twice_keeps_the_picture(self):
        # Copilot on #204: the local folder named as the share's with another spelling (a trailing separator)
        with mock.patch.object(recipe_import, "IMAGES", self.share + os.sep):
            self.merge()
        self.assertEqual(self.files(self.share), self.pictures(self.keep))          # not removed again as a “stale copy”
        self.assertEqual(recipe_import.distinct_folders([None, self.share, os.path.join(self.tmp, "gone"),
                                                          os.path.join(self.tmp, "gone", ".")]),
                         [self.share, os.path.join(self.tmp, "gone")])       # not there: by its spelling

    def test_a_slash_at_the_end_is_the_shares_folder_too(self):
        # Copilot on #204: compared by its text “…/images/” counted as the local folder, opened following links
        for target in (self.share, self.share + "/", self.share + "//"):
            for nas in (self.nas, self.nas + "/"):
                with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "IMAGES", target), \
                        mock.patch.object(recipe_import, "open_nas") as share, mock.patch.object(recipe_import, "open_folder") as local:
                    recipe_import.target_folder(target)
                self.assertEqual(share.call_args.args, ("images", nas), (target, nas))
                local.assert_not_called()

    def test_another_folder_on_the_share_is_trusted_no_more_than_its_own(self):
        # Copilot on #204: a picture folder set below the share counted as local – opened following links, the share's too
        for target, name in (("other", "other"), ("a/pictures/", os.path.join("a", "pictures")), ("/x", "x"), ("./y", "y"), ("", ".")):
            for nas in (self.nas, self.nas + "/"):
                target_ = self.nas + "/" + target
                with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "IMAGES", target_), \
                        mock.patch.object(recipe_import, "open_nas") as share, mock.patch.object(recipe_import, "open_folder") as local:
                    recipe_import.target_folder(target_)
                self.assertEqual(share.call_args.args, (name, nas), (target_, nas))
                local.assert_not_called()
        # Copilot on #204: the folder trusted at the start counts, however it is spelled – never resolved again later
        nas = os.path.join(os.path.dirname(self.nas), ".", os.path.basename(self.nas))
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "IMAGES", self.share), \
                mock.patch.dict(recipe_import._TRUSTED, clear=True):
            trusted = recipe_import.trust_nas()
            with mock.patch("os.path.realpath", return_value="elsewhere"):
                self.assertEqual(recipe_import.trust_nas(nas=recipe_import.nas_place(self.share)[0]), trusted)
        for nas, target in (("//share/recipes", "/share/recipes/other"), ("/share/recipes", "//share/recipes/other")):
            with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "IMAGES", target):
                self.assertEqual(recipe_import.nas_place(target), (nas, "other"))
        for nas, target in ((self.nas, self.nas + "2/images"), ("", self.nas + "/images")):        # beside it, or no share: local
            with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "IMAGES", target):
                self.assertIsNone(recipe_import.nas_place(target))

    def test_no_upload_or_move_in_between(self):
        # Copilot on #204: merging, uploads and moving pictures to the share take turns – the version stored with them
        with mock.patch.object(recipe_import, "image_save",
                               lambda rid, raw: write(os.path.join(self.local, "%d.jpg" % rid), raw)):
            version = self.meanwhile(lambda: api._picture_set(self.keep, b"new"))
        self.assertEqual(db.recipe(self.keep)["image"], version)       # written after the merge: the newer one stays
        with open(os.path.join(self.local, "%d.jpg" % self.keep), "rb") as f:
            self.assertEqual(f.read(), b"new")

    def test_a_picture_for_a_recipe_gone_meanwhile(self):
        # merged into another while the AI painted or the link loaded: no files for nobody, and the reason is said
        def gone(*_a, **_k):
            db.run("DELETE FROM recipes WHERE id=?", self.keep)
            return b"x", False
        with mock.patch("image_ai.generate", gone), mock.patch.object(recipe_import, "image_save") as saved, \
                mock.patch("traceback.print_exc"):
            code, res = api.handle(self.me, "POST", "/recipe/%d/ai_image" % self.keep, {}, {})
            self.assertEqual((code, res["error"]), (400, api._("Recipe %s does not exist.") % self.keep))
            keep = self.keep = self.recipe("Noch einer")
            with mock.patch("recipe_import.image_load", lambda _u: gone()[0]):
                code, res = api.handle(self.me, "POST", "/recipe/%d/image" % keep, {}, {"url": "https://x.example/a.jpg"})
            self.assertEqual((code, res["error"]), (400, api._("Recipe %s does not exist.") % keep))
        saved.assert_not_called()

    def test_a_slow_picture_never_replaces_a_newer_one(self):
        # Copilot: painted or loaded from a link for a while, uploaded by hand meanwhile – the late one came over it
        files = []
        def slow(*_a):
            code, res = api.handle(self.me, "POST", "/recipe/%d/image" % self.keep, {}, {"data": base64.b64encode(b"mine").decode()})
            self.assertEqual(code, 200)
            versions.append(res["image"])
            return b"late"
        versions: list[int] = []
        with mock.patch.object(recipe_import, "image_save", lambda _rid, raw: files.append(raw)), \
                mock.patch("image_ai.generate", lambda _r, _wish="": (slow(), False)), mock.patch("recipe_import.image_load", slow), \
                mock.patch("traceback.print_exc"):
            for act, d in (("ai_image", {}), ("image", {"url": "https://x.example/a.jpg"})):
                code, res = api.handle(self.me, "POST", "/recipe/%d/%s" % (self.keep, act), {}, d)
                self.assertEqual((code, res["error"]), (400, api._("The recipe got another picture in the meantime – that one stays.")))
        self.assertEqual(files, [b"mine", b"mine"])
        self.assertLess(versions[0], versions[1])                    # within one second, too: the browser loads it anew
        self.assertEqual(db.recipe(self.keep)["image"], versions[1])

    def test_a_picture_set_while_a_page_is_imported_or_a_recipe_saved(self):
        # review: the import put the page's picture over it, the editor wrote back the version it had read before
        url = "https://x.example/r"
        db.run("UPDATE recipes SET mealie_slug='x', source=?, status='import_error' WHERE id=?", url, self.keep)
        def load(_url):
            api._picture_set(self.keep, b"mine")
            return {"title": "Neu", "ingredients": ["1 Ei"], "steps": ["Kochen"], "source": url, "image": b"page"}
        files = []
        with mock.patch.object(recipe_import, "image_save", lambda _rid, raw: files.append(raw)), \
                mock.patch.object(recipe_import, "import_recipe", load), mock.patch("classify.trigger"), mock.patch("filters.trigger"):
            api._import_job(1, {"url": url, "auto": True})
            version = db.recipe(self.keep)["image"]
            self.assertEqual((files, db.recipe(self.keep)["title"]), ([b"mine"], "Neu"))
            self.assertGreater(version, 1)
            db.run("UPDATE recipes SET mealie_slug='x', status='import_error', image=0, picture_removed=1 WHERE id=?", self.keep)
            with mock.patch.object(recipe_import, "import_recipe", lambda _url: {"title": "Neu", "ingredients": ["1 Ei"], "steps": ["Kochen"],
                                                                                 "source": url, "image": b"page"}):
                api._import_job(2, {"url": url, "auto": True})            # its picture was deleted by hand: the page's stays away
            self.assertEqual((files, db.recipe(self.keep)["image"]), ([b"mine"], 0))
            read = db.recipe
            def meanwhile(rid):
                r = read(rid)
                db.run("UPDATE recipes SET image=77 WHERE id=?", rid)
                return r
            for act in ("edit", "accept"):
                db.run("UPDATE recipes SET image=0 WHERE id=?", self.keep)
                with mock.patch.object(db, "recipe", meanwhile):
                    self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/%s" % (self.keep, act), {}, {"title": "Neuer"})[0], 200)
                self.assertEqual((read(self.keep)["image"], read(self.keep)["title"]), (77, "Neuer"))

    def test_a_picture_found_later_never_replaces_one(self):
        # review: the PDF's or Mealie's picture is loaded for a while – one uploaded or taken over meanwhile stays
        def save(rid, raw):
            write(os.path.join(self.local, "%d.jpg" % rid), raw)
        with mock.patch.object(recipe_import, "image_save", side_effect=save) as saved:
            self.assertTrue(recipe_import.image_add(self.keep, b"pdf"))
            self.assertEqual(db.recipe(self.keep)["image"], 1)
            self.assertFalse(recipe_import.image_add(self.keep, b"later"))
            self.assertFalse(recipe_import.image_add(99999, b"gone"))
        self.assertEqual(saved.call_count, 1)

    def test_no_merge_while_the_list_is_written(self):
        # CodeRabbit on #202: the list's notes would be stored for the deleted recipe, and the meal added once more
        with mock.patch.object(api, "FILL_WAIT", 0.01), api._FILL_LOCK, self.assertRaises(plan.Unavailable):
            api.route(self.me, "POST", "/duplicates/together", {}, {"keep": self.keep, "away": self.away})
        self.assertTrue(db.recipe(self.away))
        self.assertFalse(db.recipe(self.keep)["image"])
        for folder in (self.local, self.share):                         # its copied picture is taken back
            self.assertFalse([n for n in self.files(folder) if n.startswith("%d" % self.keep)])
        take, free = recipe_import.pictures_take, []

        def copying(*a):                                                # the list stays free while a slow share is copied to
            free.append(not api._FILL_LOCK.locked())
            return take(*a)
        with mock.patch.object(recipe_import, "pictures_take", copying):
            db.run("UPDATE recipes SET picture_removed=1 WHERE id=?", self.keep)       # deleted there once: this one is wanted again
            self.merge()
        self.assertEqual(free, [True])
        self.assertFalse(db.recipe(self.away))
        self.assertIsNone(db.one("SELECT picture_removed p FROM recipes WHERE id=?", self.keep)["p"])

    def test_deleting_waits_for_a_picture_being_written(self):
        write(os.path.join(self.local, "%d.jpg" % self.keep), b"x")
        t = threading.Thread(target=api.handle, args=(self.me, "POST", "/recipe/%d/delete" % self.keep, {}, {}))
        with recipe_import.PICTURES:
            t.start()
            t.join(0.3)
            self.assertTrue(t.is_alive())
            write(os.path.join(self.local, "%d_small.jpg" % self.keep), b"x")     # the second file of the same picture
        t.join(10)
        self.assertFalse([n for n in os.listdir(self.local) if n.startswith("%d" % self.keep)])

    def test_step_pictures_of_a_recipe_gone_meanwhile(self):
        db.run("UPDATE recipes SET step_images='[]'")
        db.run("UPDATE recipes SET step_images=NULL, source='https://x.example/r', steps='[\"Kochen\"]' WHERE id=?", self.keep)

        def loaded(*_a):
            db.run("DELETE FROM recipes WHERE id=?", self.keep)
            return [b"x"]
        with mock.patch.object(recipe_import, "step_images_by_page", loaded), \
                mock.patch.object(recipe_import, "step_images_save") as saved:
            self.assertEqual(api.step_images_once(), 5)
        saved.assert_not_called()


class NewPicture(Base):
    """Copilot on #204: the large picture was replaced already when the small copy failed, or the other way round – the
    original lost, or an old picture next to a new small copy."""
    def setUp(self):
        super().setUp()
        self.rid = self.recipe("Dal", image=3)
        self.large, self.small = "%d.jpg" % self.rid, "%d_small.jpg" % self.rid
        os.makedirs(self.images)

    def files(self):
        res = {}
        for n in os.listdir(self.images):
            with open(os.path.join(self.images, n), "rb") as f:
                res[n] = f.read()
        return res

    def fails(self, function, when, module=os):
        """image_save while the function raises for the calls (counted from 1) that when() names."""
        real, calls = getattr(module, function), []

        def broken(*a, **kw):
            calls.append(a)
            if when(len(calls)):
                raise OSError("full")
            return real(*a, **kw)
        with mock.patch.object(module, function, broken), self.assertRaises(OSError):
            recipe_import.image_save(self.rid, jpeg())
        return self.files()

    @mock.patch("time.sleep", mock.Mock())
    def test_a_failed_write_keeps_the_old_pair(self):
        old = {self.large: b"old", self.small: b"old small"}
        for n, data in old.items():
            write(os.path.join(self.images, n), data)
        for n in (1, 2, 3, 4):                # the disk is full at a new file or the copy of an old one, and stays so
            self.assertEqual(self.fails("write_safely", lambda i, n=n: i >= n, recipe_import), old, n)
        for n in (1, 2, 3, 4, 5, 6):          # new files and copies next to their places (1–4), small, large
            self.assertEqual(self.fails("replace", lambda i, n=n: i == n), old, n)
        real, calls, at = os.replace, [], [0]

        def late(*a, **kw):                   # carried out, but the share's answer got lost
            real(*a, **kw)
            calls.append(a)
            if len(calls) == at[0]:
                raise OSError("timed out")
        for at[0] in (4, 5):
            calls.clear()
            with mock.patch("os.replace", late), self.assertRaises(OSError):
                recipe_import.image_save(self.rid, jpeg())
            self.assertEqual(self.files(), old)
        # review: the new file taken away by another program before the last step is no success – nor when it cannot be told
        def taken(a, b, **kw):
            calls.append(a)
            if len(calls) == 6:
                os.remove(a)
            return real(a, b, **kw)
        read = recipe_import.read_regular

        def offline(*a, **kw):                # from the last step on
            if len(calls) >= 6:
                raise OSError(errno.EIO, "offline")
            return read(*a, **kw)
        # CodeRabbit: carried out, answered with an error and never readable again – the old large one is put back, too
        at[0] = 6
        for replace, reads in ((taken, read), (taken, offline), (late, offline)):
            calls.clear()
            with mock.patch("os.replace", replace), mock.patch.object(recipe_import, "read_regular", reads), \
                    self.assertRaises(OSError):
                recipe_import.image_save(self.rid, jpeg())
            self.assertEqual(self.files(), old)
        # the share does not answer before anything is exchanged: nothing is
        with mock.patch.object(recipe_import, "read_regular", side_effect=OSError(errno.EIO, "offline")), \
                self.assertRaises(OSError):
            recipe_import.image_save(self.rid, jpeg())
        self.assertEqual(self.files(), old)
        at[0] = 6                             # the last one: both new files are in their places, so it is no failure (Copilot)
        calls.clear()
        with mock.patch("os.replace", late):
            recipe_import.image_save(self.rid, jpeg())
        self.assertEqual(set(self.files()), set(old))
        self.assertFalse(set(self.files().values()) & set(old.values()))
        for name, data in old.items():
            write(os.path.join(self.images, name), data)
        # … and also when the share cannot be read at first (Copilot): else a new large picture stood next to the old small one
        calls.clear()
        asked = []

        def back_soon(*a, **kw):
            if len(calls) < 6:
                return read(*a, **kw)
            asked.append(a)
            if len(asked) < 3:
                raise OSError("offline")
            return read(*a, **kw)
        with mock.patch("os.replace", late), mock.patch.object(recipe_import, "read_regular", back_soon):
            recipe_import.image_save(self.rid, jpeg())
        self.assertEqual(len(asked), 3)
        self.assertFalse(set(self.files().values()) & set(old.values()))
        for name, data in old.items():
            write(os.path.join(self.images, name), data)
        self.assertFalse(recipe_import._holds(os.path.join(self.images, "none.jpg"), b"", None))
        # even putting the old ones back fails: they are still there
        left = self.fails("replace", lambda i: i >= 6)
        self.assertEqual(left.pop(self.large), b"old")
        self.assertIn(b"old small", left.values())
        self.assertIn(b"old", left.values())
        recipe_import.image_save(self.rid, jpeg())
        self.assertNotIn(self.files()[self.small], old.values())

    @mock.patch("time.sleep", mock.Mock())
    def test_done_but_answered_as_not_found(self):
        """Copilot on #204: NFS repeats a rename whose answer got lost – done, yet “not found”. The old pair is back, or
        the new one is complete; nothing else stays."""
        old = {self.large: b"old", self.small: b"old small"}
        real, calls = os.replace, []
        for step in (5, 6):
            for n, data in old.items():
                write(os.path.join(self.images, n), data)
            calls.clear()

            def nfs(*a, step=step, **kw):
                calls.append(a)
                real(*a, **kw)
                if len(calls) == step:
                    raise FileNotFoundError(errno.ENOENT, "asked twice")
            with mock.patch("os.replace", nfs), self.assertRaises(OSError) if step == 5 else contextlib.nullcontext():
                recipe_import.image_save(self.rid, jpeg())
            self.assertEqual(set(self.files()), set(old))
            self.assertEqual(self.files() == old, step == 5)

    @mock.patch("time.sleep", mock.Mock())
    def test_a_picture_is_never_missing_meanwhile(self):
        """Copilot on #204: the old small one was moved aside first – a recipes page loaded at that moment lost the picture."""
        for name in (self.large, self.small):
            write(os.path.join(self.images, name), b"old")
        real, seen = {"replace": os.replace, "remove": os.remove}, []

        def looked(function, fail_at=None):
            def call(*a, **kw):
                seen.append([recipe_import.read_picture(recipe_import.image_find(n))[:3] for n in (self.large, self.small)])
                if len(seen) == fail_at:
                    raise OSError("full")
                real[function](*a, **kw)
                seen[-1] += [recipe_import.read_picture(recipe_import.image_find(n))[:3] for n in (self.large, self.small)]
            return call
        with mock.patch("os.remove", looked("remove")):
            with mock.patch("os.replace", looked("replace", 6)), self.assertRaises(OSError):
                recipe_import.image_save(self.rid, jpeg())                 # put back
            with mock.patch("os.replace", looked("replace")):
                recipe_import.image_save(self.rid, jpeg())
        self.assertGreater(len(seen), 14)
        self.assertEqual(seen[-1], [b"\xff\xd8\xff"] * 4)

    def test_a_relative_folder(self):
        """CodeRabbit on #204: without folder handles the folder's name stood in front of the new files twice."""
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.tmp)
        with mock.patch.object(recipe_import, "DIR_FD", False):
            for data in (b"1", b"2"):
                recipe_import.write_together(os.path.basename(self.images), [(self.small, data), (self.large, data)])
        self.assertEqual(self.files(), {self.small: b"2", self.large: b"2"})

    def test_what_is_no_picture_file_is_replaced_without_a_copy(self):
        write(os.path.join(self.images, self.large), b"old")
        for e in (OSError("not a regular picture file"), OSError(errno.ELOOP, "link")):
            with mock.patch.object(recipe_import, "read_regular", side_effect=e):
                recipe_import.image_save(self.rid, jpeg())
            self.assertEqual(set(self.files()), {self.large, self.small})
            self.assertNotEqual(self.files()[self.large], b"old")

    def test_the_first_picture(self):
        os.rmdir(self.images)                                              # nothing stored yet: no folder either
        self.assertIsNone(recipe_import.picture_data(self.large))
        self.assertEqual(self.fails("replace", lambda i: i == 4), {})
        recipe_import.image_save(self.rid, jpeg())
        self.assertEqual(set(self.files()), {self.large, self.small})
        recipe_import.image_save(self.rid, jpeg())                         # over an old pair: nothing else stays
        self.assertEqual(set(self.files()), {self.large, self.small})

    @mock.patch("time.sleep", mock.Mock())
    def test_a_first_picture_nobody_can_confirm_is_taken_back(self):
        """Review: carried out, answered with an error and never readable again – no large picture stays alone."""
        real, read, calls = os.replace, recipe_import.read_regular, []

        def late(*a, **kw):
            calls.append(a)
            real(*a, **kw)
            if len(calls) == 4:
                raise OSError(errno.EIO, "timed out")

        def offline(*a, **kw):
            if len(calls) >= 4:
                raise OSError(errno.EIO, "offline")
            return read(*a, **kw)
        with mock.patch("os.replace", late), mock.patch.object(recipe_import, "read_regular", offline), \
                self.assertRaises(OSError):
            recipe_import.image_save(self.rid, jpeg())
        self.assertEqual(self.files(), {})

    @mock.patch("time.sleep", mock.Mock())
    def test_a_link_at_a_pictures_name_and_then_a_failure(self):
        """A link at either name is no old picture to put back: after a failure nothing of the new pair stays there."""
        real, read = os.replace, recipe_import.read_regular
        for link, step in ((self.small, 4), (self.large, 5)):
            other = self.large if link == self.small else self.small
            for n in (self.small, self.large):
                write(os.path.join(self.images, n), b"old")
            calls = []

            def late(*a, calls=calls, step=step, **kw):               # carried out, yet answered with an error
                calls.append(a)
                real(*a, **kw)
                if len(calls) == step:
                    raise OSError(errno.EIO, "timed out")

            def reads(path, *a, calls=calls, step=step, link=link, **kw):
                if len(calls) >= step:
                    raise OSError(errno.EIO, "offline")
                if os.path.basename(path) == link:
                    raise OSError(errno.ELOOP, "a link")
                return read(path, *a, **kw)
            with mock.patch("os.replace", late), mock.patch.object(recipe_import, "read_regular", reads), \
                    self.assertRaises(OSError):
                recipe_import.image_save(self.rid, jpeg())
            self.assertEqual(self.files(), {other: b"old"}, link)

    def test_in_the_folder_opened_once(self):
        fs = FolderSystem()
        write(os.path.join(self.images, self.small), b"old small")
        with contextlib.ExitStack() as stack:
            for p in fs.patches():
                stack.enter_context(p)
            recipe_import.image_save(self.rid, jpeg())
        self.assertEqual(set(self.files()), {self.large, self.small})
        for c in fs.calls:
            if c[0] in ("replace", "remove"):
                self.assertTrue(None not in c and os.sep not in c[1], c)


class RemovedWithoutFollowingLinks(Base):
    """On Linux the folder is opened once and the files removed in it (dir_fd); a link planted under a picture's name is
    left alone, and a folder that turned into a link is not touched at all."""
    def setUp(self):
        super().setUp()
        self.fs = FolderSystem()
        os.makedirs(self.images)
        for n in ("1.jpg", "1_small.jpg", "1_s0.jpg", "1_s10.jpg", "11.jpg", "1_sx.jpg"):
            write(os.path.join(self.images, n), b"x")
        self.fs.links.add(os.path.join(self.images, "1_small.jpg"))
        for p in (*self.fs.patches(), mock.patch("builtins.print")):
            p.start()
            self.addCleanup(p.stop)

    def test_removed_in_the_folder_links_left_alone(self):
        recipe_import.pictures_remove(1)
        self.assertEqual(sorted(os.listdir(self.images)), ["11.jpg", "1_small.jpg", "1_sx.jpg"])
        removed = [c for c in self.fs.calls if c[0] == "remove"]
        self.assertEqual([c[1] for c in removed], ["1.jpg", "1_s0.jpg", "1_s10.jpg"])
        self.assertTrue(all(c[2] is not None for c in removed))         # by name in the folder opened once

    def test_a_folder_that_is_a_link_now_is_not_touched(self):
        with mock.patch.object(recipe_import, "open_folder", side_effect=OSError("a link")):
            recipe_import.pictures_remove(1)
        self.assertEqual(len(os.listdir(self.images)), 6)

    def test_read_in_the_folder_opened_once(self):
        # Copilot on #204: read by its path, a folder of the share swapped for a link after the check led elsewhere
        self.assertEqual(recipe_import.picture_data("1.jpg"), b"x")
        self.assertIsNone(recipe_import.picture_data("1_small.jpg"))      # a planted link
        opened = [c for c in self.fs.calls if c[0] == "open" and c[1] == "1.jpg"]
        self.assertTrue(opened and all(c[2] is not None for c in opened))
        with mock.patch.object(recipe_import, "open_folder", side_effect=OSError("a link")), self.assertRaises(OSError):
            recipe_import.picture_data("1.jpg")

    def test_the_local_folder_is_the_one_of_a_share_that_is_away(self):
        # Copilot on #204: only the empty mount point is left – read as “no picture”, a merge would lose it
        nas = os.path.join(self.tmp, "share")
        os.makedirs(nas)
        for local in ("images", "images/", "other"):
            with self.subTest(local), mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), \
                    mock.patch.object(recipe_import, "IMAGES", os.path.join(nas, local)), self.assertRaises(OSError):
                recipe_import.picture_data("1.jpg")

    def test_a_folder_that_cannot_be_listed(self):
        with mock.patch("os.listdir", side_effect=OSError("no")):
            recipe_import.pictures_remove(1)
        self.assertNotIn("1.jpg", os.listdir(self.images))               # its fixed names all the same

    def test_what_cannot_be_removed_is_skipped(self):
        with mock.patch("os.remove", side_effect=OSError("busy")):
            recipe_import.pictures_remove(1)
        self.assertEqual(len(os.listdir(self.images)), 6)


class NasWritesWithoutFollowingLinks(Base):
    """Gemini 2.1: making the share's picture folder and removing the older copy at the other place go through the
    folder opened without following a link – not os.makedirs/os.remove on the path."""

    def test_the_share_folder_is_made_in_the_nas_folder(self):
        nas = os.path.join(self.tmp, "nas")
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "nas_needed", return_value=True), \
                mock.patch.object(recipe_import, "nas_images", return_value=os.path.join(nas, "images")), \
                mock.patch.object(recipe_import, "DIR_FD", True), \
                mock.patch.object(recipe_import, "open_nas", return_value=7) as opened, mock.patch("os.close") as closed, \
                mock.patch("os.makedirs") as made:
            self.assertEqual(recipe_import.write_folder(), os.path.join(nas, "images"))
        opened.assert_called_once_with("images", nas, make=True)
        closed.assert_called_once_with(7)
        made.assert_not_called()

    def test_the_local_folder_set_to_the_share_folder(self):
        # Copilot on #204: made by its path then – a NAS folder swapped for a link got the picture folder elsewhere
        nas = os.path.join(self.tmp, "nas")
        for end in ("", os.sep):
            images = os.path.join(nas, "images") + end
            with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "nas_needed", return_value=False), \
                    mock.patch.object(recipe_import, "IMAGES", images), mock.patch.object(recipe_import, "DIR_FD", True), \
                    mock.patch.object(recipe_import, "open_nas", side_effect=OSError("a link")) as opened, \
                    mock.patch("os.makedirs") as made, self.assertRaises(OSError):
                recipe_import.write_folder()
            opened.assert_called_once_with("images", nas, make=True)
            made.assert_not_called()

    def test_a_folder_outside_the_share_by_dots_is_refused(self):
        # Copilot on #204: opened part by part, “..” left the NAS folder
        nas, outside = os.path.join(self.tmp, "nas"), os.path.join(self.tmp, "outside")
        for d in (nas, outside):
            os.makedirs(d)
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), \
                mock.patch.object(recipe_import, "IMAGES", os.path.join(nas, "..", "outside", "images")), \
                contextlib.ExitStack() as stack:
            for p in FolderSystem().patches():
                stack.enter_context(p)
            for use in (recipe_import.write_folder, lambda: recipe_import.target_folder(recipe_import.IMAGES)):
                self.assertRaisesRegex(OSError, "not a folder in the NAS folder", use)
            for child in ("..", "a/../b", os.path.abspath(outside)):
                self.assertRaisesRegex(OSError, "not a folder in the NAS folder", recipe_import.open_nas, child, nas, make=True)
        self.assertEqual(os.listdir(outside), [])

    def test_the_marker_of_the_step_pictures(self):
        # Copilot on #204: made and written by its path – outside the share once the folder is swapped for a link
        nas = os.path.join(self.tmp, "nas")
        os.makedirs(nas)
        images, fs = os.path.join(nas, "images"), FolderSystem()
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch.object(recipe_import, "IMAGES", images), \
                mock.patch("builtins.print"), mock.patch("traceback.print_exc"), contextlib.ExitStack() as stack:
            recipe_import.trust_nas(again=True)
            for p in fs.patches():
                stack.enter_context(p)
            fs.links.add(images)                      # swapped for a link after the look at it
            os.mkdir(images)
            api._small_step_images_new()
            self.assertEqual(os.listdir(images), [])
            fs.links.clear()
            os.rmdir(images)                          # made again through the NAS folder, not by its path
            with mock.patch("os.makedirs") as made, \
                    mock.patch.object(recipe_import, "write_safely", wraps=recipe_import.write_safely) as wrote:
                api._small_step_images_new()
            made.assert_not_called()
            self.assertIsNotNone(wrote.call_args[1]["folder"])
            self.assertEqual(os.listdir(images), [".schrittbilder_large"])
            self.assertFalse(fs.folders)              # every folder closed again

    def test_the_marker_without_folder_handles(self):
        with mock.patch.object(recipe_import, "DIR_FD", False), mock.patch("builtins.print"), \
                mock.patch("traceback.print_exc") as failed:      # Windows
            api._small_step_images_new()
        failed.assert_not_called()
        self.assertEqual(os.listdir(self.images), [".schrittbilder_large"])

    def test_the_older_copy_goes_through_the_opened_folder(self):
        with mock.patch.object(recipe_import, "_remove_in", return_value=True) as removed, \
                mock.patch.object(recipe_import, "nas_images", return_value=self.images + "_nas"), \
                mock.patch.object(recipe_import, "write_folder", return_value=self.images + "_nas"), \
                mock.patch.object(recipe_import, "target_folder", return_value=None), \
                mock.patch.object(recipe_import, "write_safely"), mock.patch("os.path.lexists", return_value=True):
            from PIL import Image
            recipe_import._store("5.jpg", recipe_import._jpeg(Image.new("RGB", (4, 4))))
        removed.assert_called_once_with(self.images, "5.jpg")
