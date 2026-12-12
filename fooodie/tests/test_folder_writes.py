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
import sys
import tempfile
import unittest
from unittest import mock

import db as db
import recipe_import
import server

O_DIRECTORY, O_NOFOLLOW = 0x1000000, 0x2000000


class FolderSystem:
    """os.open/replace/remove/close/listdir with dir_fd, on top of plain paths. links: paths that count as links."""
    def __init__(self):
        self.folders, self.links, self.calls, self.next = {}, set(), [], 10_000
        self.real = {n: getattr(os, n) for n in ("open", "replace", "remove", "close", "listdir")}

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

    def listdir(self, p):
        return self.real["listdir"](self.folders[p] if isinstance(p, int) else p)

    def patches(self):
        return [mock.patch.object(recipe_import, "DIR_FD", True), mock.patch("os.O_DIRECTORY", O_DIRECTORY, create=True),
                mock.patch("os.O_NOFOLLOW", O_NOFOLLOW, create=True)] + \
               [mock.patch("os." + n, getattr(self, n)) for n in ("open", "replace", "remove", "close", "listdir")]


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
        self.assertTrue(all(c[2] is not None for c in self.fs.calls if c[0] == "remove"))   # removed inside the folder
        self.assertEqual(self.fs.folders, {})
        with mock.patch.object(recipe_import, "write_safely") as wrote:
            server._backup(self.nas, self.backup, sqlite3)
        wrote.assert_not_called()                                               # today's copy exists: not twice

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
