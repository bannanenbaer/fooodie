# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Gemini, 21.12.2026), API and data: 1.3 the recipes page lists every recipe one can cook from (the
status values as migrate.py renamed them), 1.4 merging duplicates renames only a picture's file name – never a part of
the folder's path – and does it without following a link on the share."""
import os
import tempfile
import shutil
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
        # a NAS folder whose path holds “/1”: the old rename replaced that part of the path instead of the file name
        self.nas = os.path.join(self.tmp, "1tb")
        os.makedirs(os.path.join(self.nas, "images"))
        os.makedirs(self.images)
        for d in (self.images, os.path.join(self.nas, "images")):
            write(os.path.join(d, "1.jpg"), b"main")
            write(os.path.join(d, "1_s2.jpg"), b"step")
            write(os.path.join(d, "11.jpg"), b"another recipe")
        p = mock.patch.dict(os.environ, {"FOOODIE_NAS": self.nas})
        p.start()
        self.addCleanup(p.stop)
        recipe_import.trust_nas(again=True)

    def merge(self, take):
        keep = self.recipe("Behalten", image=5)
        while keep < 5:                       # ids 1…4 taken by placeholders: keep is 5
            keep = self.recipe("Behalten", image=5)
        with mock.patch("preferences.merge", return_value={"image_accept": take}), \
                mock.patch("preferences.duplicates", return_value=[]), mock.patch.object(recipe_import, "DIR_FD", False):
            code, res = api.handle(self.me, "POST", "/duplicates/together", {}, {"keep": keep, "away": 1})
        self.assertEqual((code, res), (200, {"ok": True, "duplicates": []}))
        return keep

    def test_taken_over_by_file_name_in_every_folder(self):
        keep = self.merge(True)
        for d in (self.images, os.path.join(self.nas, "images")):
            self.assertEqual(sorted(os.listdir(d)), ["11.jpg", "%d.jpg" % keep, "%d_s2.jpg" % keep], d)
        self.assertTrue(os.path.isdir(self.nas))                      # the folder's own path untouched
        self.assertNotEqual(db.recipe(keep)["image"], 5)               # a new picture version

    def test_dropped(self):
        keep = self.merge(False)
        for d in (self.images, os.path.join(self.nas, "images")):
            self.assertEqual(os.listdir(d), ["11.jpg"])
        self.assertEqual(db.recipe(keep)["image"], 5)                  # nothing taken over: the version stays

    def test_no_picture_no_new_version(self):
        for d in (self.images, os.path.join(self.nas, "images")):
            os.remove(os.path.join(d, "1.jpg"))
        keep = self.merge(True)
        self.assertEqual(db.recipe(keep)["image"], 5)                  # only a step picture moved


class MergeWithoutFollowingLinks(Base):
    """On Linux the folder is opened once and the files renamed or removed in it (dir_fd); a link planted under a
    picture's name is left alone, and a folder that turned into a link is not touched at all."""
    def setUp(self):
        super().setUp()
        self.fs = FolderSystem()
        os.makedirs(self.images)
        write(os.path.join(self.images, "1.jpg"), b"main")
        write(os.path.join(self.images, "1_s1.jpg"), b"planted")
        self.fs.links.add(os.path.join(self.images, "1_s1.jpg"))
        for p in self.fs.patches():
            p.start()
            self.addCleanup(p.stop)

    def test_renamed_in_the_folder_links_left_alone(self):
        self.assertTrue(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(sorted(os.listdir(self.images)), ["1_s1.jpg", "7.jpg"])
        moved = [c for c in self.fs.calls if c[0] == "replace"]
        self.assertEqual([c[1:3] for c in moved], [("1.jpg", "7.jpg")])
        self.assertIsNotNone(moved[0][3])                              # by name in the folder opened once

    def test_removed_in_the_folder(self):
        self.assertFalse(recipe_import.pictures_merge(1, 7, False))
        self.assertEqual(os.listdir(self.images), ["1_s1.jpg"])

    def test_a_folder_that_is_a_link_now_is_not_touched(self):
        self.fs.links.add(self.images)
        with mock.patch.object(recipe_import, "open_folder", side_effect=OSError("a link")):
            self.assertFalse(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(sorted(os.listdir(self.images)), ["1.jpg", "1_s1.jpg"])


class MergeRefused(Base):
    def test_a_rename_refused_by_the_system_is_skipped(self):
        os.makedirs(self.images)
        write(os.path.join(self.images, "1.jpg"), b"main")
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with mock.patch.object(recipe_import, "DIR_FD", False), mock.patch("os.replace", side_effect=OSError("busy")):
            self.assertFalse(recipe_import.pictures_merge(1, 7, True))
        with mock.patch.object(recipe_import, "DIR_FD", False), mock.patch("os.listdir", side_effect=OSError("gone")):
            self.assertFalse(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(os.listdir(self.images), ["1.jpg"])
        os.mkdir(os.path.join(self.images, "1_s3.jpg"))                # no file: never renamed (the path way, Windows)
        with mock.patch.object(recipe_import, "DIR_FD", False):
            self.assertTrue(recipe_import.pictures_merge(1, 7, True))
        self.assertEqual(sorted(os.listdir(self.images)), ["1_s3.jpg", "7.jpg"])
