# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026), API and data: 1.3 the recipes page lists every recipe one can cook from (the
status values as migrate.py renamed them), 1.4 merging duplicates renames only a picture's file name – never a part of
the folder's path – and does it without following a link on the share."""
import os
import threading
from unittest import mock

import api
import db
import recipe_import
from tests.test_coverage_api_server import A, Base, write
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
                write(os.path.join(d, n % self.away), b"x")
        p = mock.patch.dict(os.environ, {"FOOODIE_NAS": self.nas})
        p.start()
        self.addCleanup(p.stop)
        recipe_import.trust_nas(again=True)

    def merge(self, take):
        with mock.patch("preferences.merge", return_value={"image_accept": take}), \
                mock.patch("preferences.duplicates", return_value=[]), mock.patch.object(recipe_import, "DIR_FD", False):
            code, res = api.handle(self.me, "POST", "/duplicates/together", {}, {"keep": self.keep, "away": self.away})
        self.assertEqual((code, res), (200, {"ok": True, "duplicates": []}))

    def test_picture_taken_over_by_file_name_steps_dropped(self):
        self.merge(True)
        k, other = self.keep, "%d1.jpg" % self.away
        for d in (self.local, self.share):
            self.assertEqual(sorted(os.listdir(d)), sorted([other, "%d.jpg" % k, "%d_small.jpg" % k]), d)
        self.assertTrue(os.path.isdir(self.nas))                      # the folder's own path untouched
        self.assertTrue(db.recipe(k)["image"])                         # a picture version

    def test_dropped(self):
        self.merge(False)
        for d in (self.local, self.share):
            self.assertEqual(os.listdir(d), ["%d1.jpg" % self.away])
        self.assertFalse(db.recipe(self.keep)["image"])                # nothing taken over

    def test_only_on_the_share_a_stale_local_copy_goes(self):
        for n in ("%d.jpg", "%d_small.jpg", "%d_s2.jpg"):
            os.remove(os.path.join(self.local, n % self.away))
        write(os.path.join(self.local, "%d.jpg" % self.keep), b"stale")   # would hide the picture moved on the share
        self.merge(True)
        self.assertEqual(os.listdir(self.local), ["%d1.jpg" % self.away])
        self.assertIn("%d.jpg" % self.keep, os.listdir(self.share))

    def test_the_same_folder_named_twice_keeps_the_picture(self):
        # Copilot on #204: the local folder named as the share's with another spelling (a trailing separator)
        with mock.patch.object(recipe_import, "IMAGES", self.share + os.sep), mock.patch.object(recipe_import, "DIR_FD", False):
            self.assertTrue(recipe_import.pictures_merge(self.away, self.keep, True))
        self.assertIn("%d.jpg" % self.keep, os.listdir(self.share))          # not removed again as a “stale copy”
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
                self.assertEqual(share.call_args.args, ("images", self.nas), (target, nas))
                local.assert_not_called()

    def test_no_upload_or_move_in_between(self):
        # Copilot on #204: merging, uploads and moving pictures to the share take turns – the version stored with them
        waited = []

        def merge(*_a):
            t = threading.Thread(target=api._picture_set, args=(self.keep, b"new"))
            t.start()
            t.join(0.3)
            waited.append((t, t.is_alive()))
            return {"image_accept": True}
        with mock.patch("preferences.merge", merge), mock.patch("preferences.duplicates", return_value=[]), \
                mock.patch.object(recipe_import, "DIR_FD", False), \
                mock.patch.object(recipe_import, "image_save", lambda rid, raw: write(os.path.join(self.local, "%d.jpg" % rid), raw)):
            api.handle(self.me, "POST", "/duplicates/together", {}, {"keep": self.keep, "away": self.away})
            thread, alive = waited[0]
            thread.join(10)
        self.assertTrue(alive)                                         # waited for the merge, then written: the newer one stays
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

    def test_no_picture_no_new_version(self):
        for d in (self.local, self.share):
            os.remove(os.path.join(d, "%d.jpg" % self.away))
        self.assertFalse(recipe_import.pictures_merge(self.away, self.keep, True))   # only the small copy moved


class MergeWithoutFollowingLinks(Base):
    """On Linux the folder is opened once and the files renamed or removed in it (dir_fd); a link planted under a
    picture's name is left alone, and a folder that turned into a link is not touched at all."""
    def setUp(self):
        super().setUp()
        self.fs = FolderSystem()
        os.makedirs(self.images)
        write(os.path.join(self.images, "1.jpg"), b"main")
        write(os.path.join(self.images, "1_small.jpg"), b"planted")
        self.fs.links.add(os.path.join(self.images, "1_small.jpg"))
        for p in self.fs.patches():
            p.start()
            self.addCleanup(p.stop)

    def test_renamed_in_the_folder_links_left_alone(self):
        self.assertTrue(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(sorted(os.listdir(self.images)), ["1_small.jpg", "7.jpg"])
        moved = [c for c in self.fs.calls if c[0] == "replace"]
        self.assertEqual([c[1:3] for c in moved], [("1.jpg", "7.jpg")])
        self.assertIsNotNone(moved[0][3])                              # by name in the folder opened once

    def test_removed_in_the_folder(self):
        self.assertFalse(recipe_import.pictures_merge(1, 7, False))
        self.assertEqual(os.listdir(self.images), ["1_small.jpg"])

    def test_a_folder_that_is_a_link_now_is_not_touched(self):
        with mock.patch.object(recipe_import, "open_folder", side_effect=OSError("a link")):
            self.assertFalse(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(sorted(os.listdir(self.images)), ["1.jpg", "1_small.jpg"])


class MergeRefused(Base):
    def test_what_cannot_be_done_is_skipped(self):
        os.makedirs(self.images)
        write(os.path.join(self.images, "1.jpg"), b"main")
        with mock.patch.object(recipe_import, "DIR_FD", False):
            with mock.patch("os.replace", side_effect=OSError("busy")):
                self.assertFalse(recipe_import.pictures_merge(1, 7, True))
            with mock.patch("os.listdir", side_effect=OSError("gone")):
                self.assertFalse(recipe_import.pictures_merge(1, 7, True))
            self.assertEqual(os.listdir(self.images), ["1.jpg"])
            os.mkdir(os.path.join(self.images, "1_s3.jpg"))            # no file: never removed (the path way, Windows)
            self.assertTrue(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(sorted(os.listdir(self.images)), ["1_s3.jpg", "7.jpg"])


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

    def test_the_older_copy_goes_through_the_opened_folder(self):
        with mock.patch.object(recipe_import, "_in_folder", return_value=True) as removed, \
                mock.patch.object(recipe_import, "nas_images", return_value=self.images + "_nas"), \
                mock.patch.object(recipe_import, "write_folder", return_value=self.images + "_nas"), \
                mock.patch.object(recipe_import, "target_folder", return_value=None), \
                mock.patch.object(recipe_import, "write_safely"), mock.patch("os.path.lexists", return_value=True):
            from PIL import Image
            recipe_import._save(Image.new("RGB", (4, 4)), "5.jpg")
        removed.assert_called_once_with(self.images, "5.jpg")
