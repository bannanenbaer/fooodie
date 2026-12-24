# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Writes on the share happen relative to a folder opened once (Linux: dir_fd), so a folder name swapped for a link
meanwhile cannot redirect them. Windows has no dir_fd: a small stand-in records what the code asks of the system."""
import datetime as dt
import errno
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
import unittest
from unittest import mock

import api
import db as db
import migrate
import recipe_import
import server
import settings

O_DIRECTORY, O_NOFOLLOW = 0x1000000, 0x2000000


class FolderSystem:
    """os.open/replace/remove/close/listdir with dir_fd, on top of plain paths. links: paths that count as links."""
    def __init__(self):
        self.folders, self.links, self.calls, self.next = {}, set(), [], 10_000
        self.real = {n: getattr(os, n) for n in ("open", "replace", "remove", "close", "listdir", "stat", "mkdir")}

    def _at(self, name, dir_fd):
        return os.path.join(self.folders[dir_fd], name) if dir_fd is not None else name

    def open(self, name, flags, mode=0o777, *, dir_fd=None):
        self.calls.append(("open", name, dir_fd))
        p = self._at(name, dir_fd)
        if flags & O_NOFOLLOW and p in self.links:
            raise OSError(errno.ELOOP, "a link")
        if flags & O_DIRECTORY:
            if not os.path.isdir(p):
                raise NotADirectoryError(p)
            self.next += 1
            self.folders[self.next] = p
            return self.next
        return self.real["open"](p, flags & ~(O_DIRECTORY | O_NOFOLLOW), mode)

    def replace(self, a, b, *, src_dir_fd=None, dst_dir_fd=None):
        self.calls.append(("replace", a, b, src_dir_fd, dst_dir_fd))
        self.real["replace"](self._at(a, src_dir_fd), self._at(b, dst_dir_fd))

    def remove(self, p, *, dir_fd=None):
        self.calls.append(("remove", p, dir_fd))
        self.real["remove"](self._at(p, dir_fd))

    def close(self, fd):
        if self.folders.pop(fd, None) is None:
            self.real["close"](fd)

    def stat(self, p, *, dir_fd=None, follow_symlinks=True):
        path = self._at(p, dir_fd)
        if not follow_symlinks and path in self.links:
            return os.stat_result((stat.S_IFLNK | 0o777,) + (0,) * 9)
        return self.real["stat"](path, follow_symlinks=follow_symlinks)

    def mkdir(self, p, mode=0o777, *, dir_fd=None):
        self.calls.append(("mkdir", p, dir_fd))
        self.real["mkdir"](self._at(p, dir_fd), mode)

    def listdir(self, p):
        return self.real["listdir"](self.folders[p] if isinstance(p, int) else p)

    def patches(self):
        return [mock.patch.object(recipe_import, "DIR_FD", True), mock.patch("os.O_DIRECTORY", O_DIRECTORY, create=True),
                mock.patch("os.O_NOFOLLOW", O_NOFOLLOW, create=True)] + \
               [mock.patch("os." + n, getattr(self, n)) for n in ("open", "replace", "remove", "close", "listdir", "stat", "mkdir")]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fs = FolderSystem()
        for p in self.fs.patches():
            p.start()
            self.addCleanup(p.stop)


class Platform(unittest.TestCase):
    def test_linux_writes_relative_to_the_folder(self):
        """Not mocked: on Linux (the app, CI) the folder way is chosen; elsewhere the path way."""
        self.assertEqual(recipe_import.DIR_FD, sys.platform.startswith("linux"))

    @unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() != 0, "Linux, not root (root ignores 0300)")
    def test_a_folder_one_may_write_into_but_not_list(self):
        """Not mocked: a picture folder with mode 0300 (write and enter, no read) keeps working (O_PATH)."""
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        folder = os.path.join(tmp, "pictures")
        os.mkdir(folder, 0o300)
        self.addCleanup(os.chmod, folder, 0o700)
        recipe_import.write_safely(os.path.join(folder, "1.jpg"), b"x")
        os.chmod(folder, 0o700)
        self.assertEqual(os.listdir(folder), ["1.jpg"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "real links and dir_fd: Linux")
    def test_a_real_link_swapped_in_after_the_check_is_refused(self):
        """Not mocked: the NAS folder is replaced by a link to another folder after the setting was taken in."""
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        nas, data = os.path.join(tmp, "share", "recipes"), os.path.join(tmp, "data")
        os.makedirs(os.path.join(nas, "images"))
        os.makedirs(os.path.join(data, "images"))
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}):
            recipe_import.trust_nas()
            os.rename(nas, nas + ".old")
            os.symlink(data, nas)
            self.assertIsNone(recipe_import.nas_images())
            self.assertRaises(OSError, recipe_import.open_nas, "images")


class OldNamesOnTheShare(Base):
    """migrate.nas: the names of 0.7.0 are changed in folders opened once, never through a link on the share."""
    def setUp(self):
        super().setUp()
        self.nas = os.path.join(self.tmp, "nas")
        for d, n in (("bilder", "3_klein.jpg"), ("bilder", "3.jpg"), ("sicherung", "essen-2026-11-30.db")):
            self.put(d, n)
        p = mock.patch.object(migrate, "_log")
        self.log = p.start()
        self.addCleanup(p.stop)
        recipe_import.trust_nas(again=True, nas=self.nas)

    def put(self, folder, name):
        os.makedirs(os.path.join(self.nas, folder), exist_ok=True)
        with open(os.path.join(self.nas, folder, name), "w") as f:
            f.write(name)

    def names(self):
        return {d: sorted(os.listdir(os.path.join(self.nas, d))) for d in sorted(os.listdir(self.nas))}

    def test_in_the_folders_opened_once(self):
        migrate.nas(self.nas)
        self.assertEqual(self.names(), {"backup": ["fooodie-2026-11-30.db"], "images": ["3.jpg", "3_small.jpg"]})
        moved = [c for c in self.fs.calls if c[0] == "replace"]
        self.assertEqual(len(moved), 4)
        self.assertTrue(all(None not in c and os.sep not in c[1] + c[2] for c in moved), moved)
        self.assertEqual(self.fs.folders, {})                                    # all closed again

    def test_by_their_paths_where_folders_cannot_be_opened(self):
        """Windows (tests, development) has no dir_fd – on every system this way is tested, too."""
        with mock.patch.object(recipe_import, "DIR_FD", False):
            migrate.nas(self.nas)
        self.assertEqual(self.names(), {"backup": ["fooodie-2026-11-30.db"], "images": ["3.jpg", "3_small.jpg"]})
        self.assertEqual([c for c in self.fs.calls if c[0] == "open"], [])

    def test_a_folder_that_is_a_link_is_left_alone(self):
        self.put("images", "4_klein.jpg")
        self.fs.links.add(os.path.join(self.nas, "images"))
        migrate.nas(self.nas)
        self.assertEqual(self.names(), {"backup": ["fooodie-2026-11-30.db"], "bilder": ["3.jpg", "3_klein.jpg"], "images": ["4_klein.jpg"]})
        self.assertIn("old names not changed", self.log.call_args_list[1].args[0])

    def test_what_has_the_new_name_already_stays(self):
        self.put("bilder", "3_small.jpg")
        migrate.nas(self.nas)
        self.assertEqual(self.names()["images"], ["3.jpg", "3_klein.jpg", "3_small.jpg"])

    def test_a_share_that_fails_does_not_stop_the_start(self):
        with mock.patch("os.replace", side_effect=OSError(errno.EIO, "offline")):
            migrate.nas(self.nas)
        self.assertEqual(sorted(self.names()), ["bilder", "sicherung"])


class PictureFolderOnTheShare(Base):
    """Copilot on #204: FOOODIE_IMAGES set to a folder of the share, which someone there swaps for a link meanwhile."""
    def setUp(self):
        super().setUp()
        self.nas = os.path.join(self.tmp, "nas")
        self.other, self.images = os.path.join(self.nas, "other"), os.path.join(self.nas, "images")
        for d in (self.other, self.images):
            os.makedirs(d)
        self.picture = os.path.join(self.other, "1.jpg")
        with open(self.picture, "wb") as f:
            f.write(b"picture")
        for p in (mock.patch.dict(os.environ, {"FOOODIE_NAS": self.nas, "FOOODIE_NAS_MODE": "always"}),
                  mock.patch.object(recipe_import, "IMAGES", self.other), mock.patch("builtins.print")):
            p.start()
            self.addCleanup(p.stop)
        recipe_import.trust_nas(again=True)

    def test_moved_within_the_folders_opened_once(self):
        server._pictures_to_nas()
        with open(os.path.join(self.images, "1.jpg"), "rb") as f:
            self.assertEqual(f.read(), b"picture")
        self.assertFalse(os.path.exists(self.picture))
        [gone] = [c for c in self.fs.calls if c[:2] == ("remove", "1.jpg")]
        self.assertIsNotNone(gone[2])                                            # inside the opened folder, not by its path
        self.assertEqual(self.fs.folders, {})                                    # both closed again

    def test_a_picture_that_cannot_be_dated_does_not_stop_the_others(self):
        """A dangling link among the pictures, or one removed since the folder was read."""
        gone, real = os.path.join(self.other, "0.jpg"), os.lstat

        def lstat(path, *a, **kw):
            if path == gone:
                raise FileNotFoundError(path)
            return real(path, *a, **kw)
        with mock.patch.object(server.glob, "glob", return_value=[gone, self.picture]), mock.patch("os.lstat", lstat):
            server._pictures_to_nas()
        self.assertEqual(os.listdir(self.images), ["1.jpg"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "real links: Linux")
    def test_a_real_dangling_link_does_not_stop_the_others(self):
        os.symlink(os.path.join(self.tmp, "nowhere.jpg"), os.path.join(self.other, "0.jpg"))
        server._pictures_to_nas()
        self.assertEqual(os.listdir(self.images), ["1.jpg"])

    def test_found_here_and_read_there(self):
        """The picture moves to the share between finding and reading it: looked up once more, no 404."""
        path = recipe_import.image_find("1.jpg")
        os.rename(self.picture, os.path.join(self.images, "1.jpg"))
        self.assertEqual(recipe_import.read_picture(path), b"picture")
        os.remove(os.path.join(self.images, "1.jpg"))
        self.assertRaises(FileNotFoundError, recipe_import.read_picture, path)

    def test_moving_while_the_address_is_answered(self):
        here, there = os.path.join(self.other, "1.jpg"), os.path.join(self.images, "1.jpg")
        os.rename(here, there)
        with mock.patch.object(recipe_import, "image_find", side_effect=[here, there]):
            self.assertEqual(api.handle(api.Caller(), "GET", "/image/1.jpg", {}, {}), (200, ("image", there)))
        with mock.patch.object(recipe_import, "image_find", return_value=here):
            self.assertEqual(api.handle(api.Caller(), "GET", "/image/1.jpg", {}, {})[0], 404)

    def test_a_link_at_a_pictures_name_stays(self):
        self.fs.links.add(self.picture)
        server._pictures_to_nas()
        self.assertEqual((os.listdir(self.other), os.listdir(self.images)), (["1.jpg"], []))

    def test_swapped_for_a_link_nothing_is_read_or_removed(self):
        self.assertEqual(recipe_import.read_picture(recipe_import.image_find("1.jpg")), b"picture")
        path = recipe_import.image_find("1.jpg")
        self.fs.links.add(self.other)
        self.assertRaises(OSError, recipe_import.read_picture, path)
        self.assertRaises(OSError, server._pictures_to_nas)
        self.assertRaises(OSError, recipe_import.read_picture, os.path.join(self.tmp, "1.jpg"))       # no picture folder
        self.assertEqual((os.path.exists(self.picture), os.listdir(self.images)), (True, []))
        self.assertEqual(self.fs.folders, {})

    def test_the_backup_comes_all_the_same(self):
        self.fs.links.add(self.other)
        stop = RuntimeError("stop")
        with mock.patch.object(server, "_backup") as backup, mock.patch("time.sleep", side_effect=stop), \
                self.assertRaises(RuntimeError):
            server.nas_care()
        backup.assert_called_once()


class WriteSafely(Base):
    def test_written_relative_to_the_folder_opened_once(self):
        target = os.path.join(self.tmp, "a.jpg")
        recipe_import.write_safely(target, b"data")
        with open(target, "rb") as f:
            self.assertEqual(f.read(), b"data")
        opened = [c for c in self.fs.calls if c[0] == "open"]
        self.assertEqual(opened[0], ("open", self.tmp, None))                   # the folder, once
        self.assertTrue(all(c[2] is not None for c in opened[1:]))               # the file: inside it
        [rep] = [c for c in self.fs.calls if c[0] == "replace"]
        self.assertEqual((rep[2], rep[3] is not None, rep[3] == rep[4]), ("a.jpg", True, True))
        self.assertEqual(self.fs.folders, {})                                    # the folder is closed again

    def test_a_failed_rename_removes_the_temporary_file_in_the_folder(self):
        target = os.path.join(self.tmp, "b.jpg")
        with mock.patch.object(self.fs, "real", dict(self.fs.real, replace=mock.Mock(side_effect=OSError("disk")))):
            self.assertRaisesRegex(OSError, "disk", recipe_import.write_safely, target, b"data")
        self.assertEqual(os.listdir(self.tmp), [])
        self.assertTrue(any(c[0] == "remove" and c[2] is not None for c in self.fs.calls))
        with mock.patch.object(self.fs, "real", dict(self.fs.real, replace=mock.Mock(side_effect=OSError("disk")),
                                                     remove=mock.Mock(side_effect=OSError("gone")))):
            self.assertRaisesRegex(OSError, "disk", recipe_import.write_safely, target, b"data")
        self.assertEqual(self.fs.folders, {})

    def test_a_child_folder_that_is_a_link_is_not_opened(self):
        os.makedirs(os.path.join(self.tmp, "backup"))
        self.fs.links.add(os.path.join(self.tmp, "backup"))
        self.assertRaises(OSError, recipe_import.open_folder, self.tmp, "backup")
        self.assertEqual(self.fs.folders, {})                                    # the parent is closed again
        fd = recipe_import.open_folder(self.tmp, readable=True)                 # the folder itself, to list it
        self.assertEqual(self.fs.folders, {fd: os.path.join(self.tmp, ".")})
        os.close(fd)


class Backup(Base):
    def setUp(self):
        super().setUp()
        self.nas = os.path.join(self.tmp, "nas")
        self.backup = os.path.join(self.nas, "backup")
        os.makedirs(self.backup)
        dbfile = os.path.join(self.tmp, "f.db")
        db.reconnect(dbfile)
        self.addCleanup(db.reconnect, ":memory:")
        self.today = "fooodie-%s.db" % dt.date.today().isoformat()
        room = mock.patch.object(recipe_import, "free_mb", return_value=10 ** 9)   # the local-file way, whatever the disk
        room.start()
        self.addCleanup(room.stop)

    def test_backup_inside_the_opened_folder_and_only_the_last_seven(self):
        for i in range(8):
            with open(os.path.join(self.backup, "fooodie-2020-01-0%d.db" % (i + 1)), "wb"):
                pass
        with mock.patch("builtins.print"):
            server._backup(self.nas, self.backup, sqlite3)
        names = sorted(os.listdir(self.backup))
        self.assertEqual(len(names), 7)
        self.assertEqual(names[-1], self.today)
        with open(os.path.join(self.backup, self.today), "rb") as f:
            self.assertTrue(f.read().startswith(b"SQLite format 3"))
        pruned = [c for c in self.fs.calls if c[0] == "remove" and os.path.basename(c[1]).startswith("fooodie-")]
        self.assertTrue(pruned and all(c[2] is not None and c[1] == os.path.basename(c[1]) for c in pruned))  # in the folder
        self.assertEqual(self.fs.folders, {})
        with mock.patch.object(recipe_import, "write_safely") as wrote:
            server._backup(self.nas, self.backup, sqlite3)
        wrote.assert_not_called()                                               # today's copy exists: not twice

    def test_a_link_at_todays_name_does_not_count_as_todays_backup(self):
        today = os.path.join(self.backup, self.today)
        with open(today, "wb"):
            pass
        self.fs.links.add(today)                                                # e.g. a dangling link planted on the share
        with mock.patch("builtins.print"):
            server._backup(self.nas, self.backup, sqlite3)
        with open(today, "rb") as f:
            self.assertTrue(f.read().startswith(b"SQLite format 3"))         # replaced by a real backup
        self.assertEqual(len(os.listdir(self.backup)), 1)

    def test_copies_left_by_an_earlier_stop_are_removed_first(self):
        for n in (".backup-abc.db", ".backup-def.db"):
            with open(os.path.join(self.tmp, n), "wb") as f:
                f.write(b"old copy")
        with mock.patch("builtins.print"):
            server._backup(self.nas, self.backup, sqlite3)
        self.assertEqual([n for n in os.listdir(self.tmp) if n.startswith(".backup-")], [])
        self.assertEqual(os.listdir(self.backup), [self.today])
        with open(os.path.join(self.tmp, ".backup-locked.db"), "wb"):
            pass
        os.remove(os.path.join(self.backup, self.today))
        real_remove = os.remove

        def remove(p, **kw):
            if p.endswith(".backup-locked.db"):
                raise PermissionError(p)
            return real_remove(p, **kw)
        with mock.patch("builtins.print"), mock.patch("os.remove", side_effect=remove):
            server._backup(self.nas, self.backup, sqlite3)              # one that cannot be removed: the backup goes on
        self.assertEqual(os.listdir(self.backup), [self.today])

    def test_the_copy_goes_through_a_local_file_that_is_always_removed(self):
        class Source:
            def backup(self, copy):
                raise sqlite3.OperationalError("disk I/O error")

            def close(self):
                pass
        broken = mock.Mock(connect=lambda p: Source() if p == db.PATH else sqlite3.connect(p))
        with self.assertRaises(sqlite3.OperationalError):
            server._backup(self.nas, self.backup, broken)
        self.assertEqual([n for n in os.listdir(self.tmp) if n.startswith(".backup-")], [])
        self.assertEqual(os.listdir(self.backup), [])
        def connect(p):
            self.assertNotEqual(p, ":memory:")                                  # no copy in memory
            return sqlite3.connect(p)
        with mock.patch("builtins.print"):
            server._backup(self.nas, self.backup, mock.Mock(connect=connect))
        self.assertEqual([n for n in os.listdir(self.tmp) if n.startswith(".backup-")], [])
        self.assertEqual(os.listdir(self.backup), [self.today])

    def test_short_of_local_space_a_read_error_publishes_nothing(self):
        class Source:
            def backup(self, copy):
                raise sqlite3.DatabaseError("disk I/O error")

            def serialize(self):
                raise AssertionError("serialize would fill an unreadable page with zeros")

            def close(self):
                pass
        broken = mock.Mock(connect=lambda p: Source() if p == db.PATH else sqlite3.connect(p))
        with mock.patch.object(recipe_import, "free_mb", return_value=0), \
                mock.patch.object(recipe_import, "write_safely") as wrote, self.assertRaises(sqlite3.DatabaseError):
            server._backup(self.nas, self.backup, broken)
        wrote.assert_not_called()

    def test_short_of_local_space_the_copy_is_made_once_in_memory(self):
        with mock.patch.object(recipe_import, "free_mb", return_value=0), mock.patch("builtins.print"), \
                mock.patch("tempfile.mkstemp", side_effect=AssertionError("no local file")), \
                mock.patch.object(recipe_import, "write_safely", wraps=recipe_import.write_safely) as wrote:
            server._backup(self.nas, self.backup, sqlite3)
        self.assertTrue(wrote.call_args[0][1].startswith(b"SQLite format 3"))    # bytes, one copy in memory
        with open(os.path.join(self.backup, self.today), "rb") as f:
            self.assertTrue(f.read().startswith(b"SQLite format 3"))

    def test_a_backup_folder_that_is_a_link_gets_no_backup(self):
        self.fs.links.add(self.backup)
        with mock.patch.object(recipe_import, "write_safely") as wrote:
            server._backup(self.nas, self.backup, sqlite3)
        wrote.assert_not_called()

    def test_the_path_way_keeps_the_last_seven_too(self):
        """Where the system cannot open folders (Windows): the path check, then old backups are removed by path."""
        for i in range(8):
            with open(os.path.join(self.backup, "fooodie-2020-01-0%d.db" % (i + 1)), "wb"):
                pass
        with mock.patch.object(recipe_import, "DIR_FD", False), mock.patch("builtins.print"):
            server._backup(self.nas, self.backup, sqlite3)
        self.assertEqual(len(os.listdir(self.backup)), 7)
        self.assertTrue(all(c[2] is None for c in self.fs.calls if c[0] == "remove"))          # by path, no folder


if __name__ == "__main__":
    unittest.main()


class NasPath(Base):
    """F18 (scan of 2026-12-18): no part of the way to the NAS picture folder may be a link swapped in later."""

    def test_every_part_is_opened_without_following_a_link(self):
        nas = os.path.join(self.tmp, "nas")
        os.makedirs(os.path.join(nas, "images"))
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}):
            fd = recipe_import.open_nas("images")
            self.assertEqual(os.path.normpath(self.fs.folders[fd]), os.path.normpath(os.path.realpath(os.path.join(nas, "images"))))
            os.close(fd)
            self.assertEqual(self.fs.folders, {})
            self.fs.links.add(os.path.realpath(nas))                              # the NAS folder swapped for a link
            self.assertRaises(OSError, recipe_import.open_nas, "images")
            self.assertEqual(self.fs.folders, {})                                    # nothing left open
            local = os.path.join(self.tmp, "local")
            os.mkdir(local)
            with mock.patch.object(recipe_import, "IMAGES", local):
                other = recipe_import.target_folder(local)                           # the local folder: as it is
                self.assertEqual(os.path.normpath(self.fs.folders[other]), os.path.normpath(local))
                os.close(other)
                self.fs.links.add(local)                                             # … but never through a link
                self.assertRaises(OSError, recipe_import.target_folder, local)
            os.environ["FOOODIE_NAS"] = os.path.join(self.tmp, "new")               # the admin changed the setting
            self.assertRaises(OSError, recipe_import.target_folder, os.path.join(nas, "images"))   # still no link followed
            self.fs.links.clear()
            fd = recipe_import.target_folder(os.path.join(nas, "images"))            # … and the old NAS folder it is
            self.assertEqual(os.path.normpath(self.fs.folders[fd]), os.path.normpath(os.path.realpath(os.path.join(nas, "images"))))
            os.close(fd)
        with mock.patch.object(recipe_import, "DIR_FD", False):
            self.assertIsNone(recipe_import.open_nas("images"))

    def test_a_folder_further_down_is_made_and_opened_the_same_way(self):
        # Copilot on #204: “images/images” – both parts of one name, made one by one, none of them a link
        nas = os.path.join(self.tmp, "nas3")
        os.mkdir(nas)
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}):
            for name in ("images/images", "images/images", "."):
                fd = recipe_import.open_nas(name, make=True)
                self.assertEqual(os.path.normpath(self.fs.folders[fd]), os.path.normpath(os.path.join(os.path.realpath(nas), name)))
                os.close(fd)
            self.assertEqual(self.fs.folders, {})
            self.fs.links.add(os.path.join(os.path.realpath(nas), "images"))
            self.assertRaises(OSError, recipe_import.open_nas, "images/images")
            self.assertEqual(self.fs.folders, {})

    def test_the_nas_path_is_resolved_once_when_the_setting_is_taken_in(self):
        """CodeRabbit on #175: the configured path is not resolved again later – a part of it swapped for a link
        afterwards (here: realpath now leads elsewhere) does not redirect the opening."""
        nas, elsewhere = os.path.join(self.tmp, "nas2"), os.path.join(self.tmp, "elsewhere")
        for d in (nas, elsewhere):
            os.makedirs(os.path.join(d, "images"))
        with mock.patch.dict(os.environ):
            settings._set_env("nas_folder", nas)                                  # the admin saves the setting
            with mock.patch("os.path.realpath", return_value=elsewhere):          # later: the path leads elsewhere
                fd = recipe_import.open_nas("images")
            self.assertEqual(os.path.normpath(self.fs.folders[fd]), os.path.normpath(os.path.join(os.path.realpath(nas), "images")))
            os.close(fd)
            settings._set_env("nas_mode", "always")                               # another setting: nothing taken in
            trusted = recipe_import.trust_nas()
            old = dict(settings.current)
            self.addCleanup(lambda: (settings.current.clear(), settings.current.update(old)))
            with mock.patch("os.path.realpath", return_value=elsewhere):
                settings._set_env("nas_folder", nas)                              # a reload (export) sets it again
                self.assertEqual(recipe_import.trust_nas(), trusted)              # … and keeps the trusted path
                with mock.patch("options.save", return_value=True):
                    settings.apply({"nas_folder": nas})                           # the admin saves it: resolved anew
                self.assertEqual(recipe_import.trust_nas(), elsewhere)
