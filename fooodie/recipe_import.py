# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recipe import: load the page with Chromium (or take pasted text), read the schema.org Recipe, otherwise AI; save the picture locally."""
import contextlib
import errno
import net
import html
import http.client
import json
import os
import re
import secrets
import shutil
import signal
import tempfile
import threading
import time
import typing
import urllib.parse

import ai
import ingredients
import pathlib
import recipe_text
from i18n import _
import runtime

IMAGES = runtime.get("FOOODIE_IMAGES", "/data/images")

try:      # do not unpack huge pictures (decompression bomb)
    from PIL import Image as _Image
    _Image.MAX_IMAGE_PIXELS = 30_000_000          # PIL gives up above 60 MP
except ImportError:
    pass


# ---------------------------------------------------------------- pictures on the NAS if needed (setting nas_folder)
def nas_images():
    """Picture folder on the NAS or None (not set, or the share is not there right now).
    The share can be written by others: a folder that is a link (or points elsewhere) is not used."""
    n = (runtime.get("FOOODIE_NAS") or "").strip()
    if not n or not os.path.isdir(n) or os.path.islink(n):
        return None
    d = os.path.join(n, "images")
    if os.path.islink(d) or (os.path.exists(d) and os.path.realpath(d) != os.path.join(trust_nas(), "images")):
        return None
    return d


def regular_file(path, folder=None):
    """True only for a real file – never a link planted on the share (it could point at /data), dangling or not.
    folder: a folder from open_folder to look the file name of path up in."""
    import stat
    try:
        if folder is None:
            return stat.S_ISREG(os.lstat(path).st_mode)
        return stat.S_ISREG(os.stat(os.path.basename(path), dir_fd=folder, follow_symlinks=False).st_mode)
    except OSError:
        return False


def read_regular(path, limit=60 * 1024 * 1024, folder=None):
    """Read a picture without following a link: open with O_NOFOLLOW and check the opened file itself.
    A link swapped in after regular_file() (another app on the share) is refused -> OSError. O_NONBLOCK: a named pipe
    swapped in is opened at once (and refused below) instead of waiting forever for a writer (F20).
    folder: a folder from open_folder to read the file name of path in."""
    import stat
    nonblock = getattr(os, "O_NONBLOCK", 0)
    at = {} if folder is None else {"dir_fd": folder}
    fd = os.open(path if folder is None else os.path.basename(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | nonblock
                 | getattr(os, "O_NOCTTY", 0) | getattr(os, "O_BINARY", 0), **at)
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
            raise OSError("not a regular picture file")
        if nonblock:                   # a real file: blocking again, so a FUSE share (SMB, NFS) gives no short read
            os.set_blocking(f.fileno(), True)
        return f.read(limit + 1)[:limit]


# Linux: yes. os.replace and os.remove take dir_fd too, but CPython registers them as os.rename and os.unlink
DIR_FD = {os.open, os.rename, os.unlink} <= os.supports_dir_fd and hasattr(os, "O_DIRECTORY")


def open_folder(path, child=None, readable=False):
    """A folder opened once (Linux): what is written relative to it stays in it, even if a name on the way to it is
    swapped for a link later. child: a folder directly in path, opened without following a link (OSError if it is one).
    readable: its list of names is needed too – otherwise O_PATH, so a folder one may write into but not list (0300)
    works as before. None where the system cannot do this (Windows: tests)."""
    if not DIR_FD:
        return None
    handle = getattr(os, "O_PATH", os.O_RDONLY)          # Linux: no read permission needed to write inside
    fd = os.open(path, handle | os.O_DIRECTORY)
    if child is None and not readable:
        return fd
    try:
        return os.open(child or ".", (os.O_RDONLY if readable else handle) | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
    finally:
        os.close(fd)


_TRUSTED: dict[str, str] = {}        # NAS folder as configured -> its real path, resolved once when the setting is taken in


def trust_nas(again=False, nas=None):
    """The NAS folder's real path, resolved once per configured value – when the setting is taken in (start, admin
    saves it): links the admin set up count. Later checks and openings use this path and never resolve the configured
    one again, so a part of it swapped for a link on the share afterwards is not followed (F18). again: the admin saved
    it (perhaps the same path, after moving the share): resolve it anew. nas: a NAS folder chosen earlier (a write that
    began before the admin changed the setting) instead of the one set now."""
    n = ((runtime.get("FOOODIE_NAS") or "").strip() if nas is None else nas) or "."
    drive, rest = os.path.splitdrive(n)      # “/a/” and the “/a” a picture folder in it names: one folder, one key;
    n = drive + (rest.rstrip("/" + os.sep) or rest)   # a root (“/”, “C:\\”) stays one
    if again or n not in _TRUSTED:           # otherwise as written: a “..” after a link must be resolved, not cut
        _TRUSTED[n] = os.path.realpath(n)
    return _TRUSTED[n]


def open_nas(child, nas=None, readable=False, make=False):
    """A folder in the NAS folder (“images”, “backup”, “fooodie/images”), opened without following a link anywhere on the way:
    the NAS folder's path as trusted when the setting was taken in (trust_nas), then every part of it and the child
    are opened one by one with O_NOFOLLOW – a part swapped for a link by someone on the share afterwards is refused
    (OSError) instead of followed (F18). nas: see trust_nas. readable: see open_folder. make: the child is created in
    the NAS folder opened this way if it is not there (F31). None where the system cannot do this (Windows: tests).
    A child that could lead out of the NAS folder (“..”, a root of its own) is refused: OSError (Copilot on #204)."""
    if pathlib.PurePath(child).anchor or ".." in pathlib.PurePath(child).parts:
        raise OSError("not a folder in the NAS folder")
    if not DIR_FD:
        return None
    real = pathlib.PurePath(trust_nas(nas=nas))
    handle = getattr(os, "O_PATH", os.O_RDONLY)
    fd = os.open(real.anchor, handle | os.O_DIRECTORY)
    try:
        for part in real.parts[1:]:                          # below the root (“/”), one part at a time
            nxt = os.open(part, handle | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        *way, last = pathlib.PurePath(child).parts or (".",)
        for part in way:
            if make:
                with contextlib.suppress(FileExistsError):
                    os.mkdir(part, dir_fd=fd)
            nxt = os.open(part, handle | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        if make:
            with contextlib.suppress(FileExistsError):
                os.mkdir(last, dir_fd=fd)
        return os.open(last, (os.O_RDONLY if readable else handle) | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
    finally:
        os.close(fd)


def target_folder(target):
    """The folder to write pictures into, opened once. The local picture folder as it is; any other is a picture folder
    on the NAS (write_folder, nas_care) – opened from the NAS folder it was chosen in, as trusted then, without following
    a link on the way (someone on the share could swap a part for one after nas_images() looked, F18). The setting is not
    read again here: an admin who changes it meanwhile neither moves this write nor lets it follow a link.
    Close it with os.close; None where the system cannot do this (Windows: tests)."""
    place = nas_place(target)
    if place is None:
        # a link at its name is refused here too: however the local folder is spelled, it may lie on the share
        bare = target.rstrip("/" + os.sep) or target
        return open_folder(os.path.dirname(bare) or ".", os.path.basename(bare))
    return open_nas(place[1], place[0])


def nas_place(target):
    """A picture folder on the NAS -> (the NAS folder it lies in, its name); None for the local one – unless that is set
    to a folder on the share, its own picture folder or another one (Copilot on #204)."""
    nas = (runtime.get("FOOODIE_NAS") or "").strip()
    # compared as chosen (write_folder, nas_images), not normalized: a “..” after a link leads elsewhere than its text –
    # only separators at the end do not count (“/share/images/” is the share's folder too, Copilot on #204)
    if target == IMAGES:
        # “//” and “/./” do not count either, “..” does; two slashes at the start are a root of their own to pathlib
        path, root = (pathlib.PurePath(re.sub(r"^/{2,}", "/", x)) for x in (target, nas))
        # nas as it is set: its real path is remembered under that spelling since the start (trust_nas, Copilot on #204)
        return (nas, str(path.relative_to(root))) if nas and path.is_relative_to(root) else None
    bare = target.rstrip("/" + os.sep) or target               # “/x/images/” – the name is “images”, not “”
    return os.path.dirname(bare), os.path.basename(bare)


def write_safely(path, data, mode=0o644, folder=None):
    """Write bytes without following a link at the target name: new file next to it, then rename over it. The folder is
    looked up once (open_folder) – both steps happen in it, even if its name is swapped for a link meanwhile.
    data: bytes, or an open binary file that is copied in pieces (a large file never sits in memory whole).
    folder: a folder from open_folder to write the file name of path into."""
    own = folder is None and DIR_FD
    if own:
        folder = open_folder(os.path.dirname(path) or ".")
    name = path if folder is None else os.path.basename(path)
    at = {} if folder is None else {"dir_fd": folder}
    tmp = "%s.%d.%s.tmp" % (name, os.getpid(), secrets.token_hex(4))     # own name per call: two threads, one picture
    try:
        if folder is None:
            try:
                os.remove(tmp) if os.path.lexists(tmp) else None
            except OSError:
                pass
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0),
                     mode, **at)
        try:
            with os.fdopen(fd, "wb") as f:
                if isinstance(data, (bytes, bytearray, memoryview)):
                    f.write(data)
                else:
                    shutil.copyfileobj(data, f)
            os.replace(tmp, name, **({} if folder is None else {"src_dir_fd": folder, "dst_dir_fd": folder}))
        except BaseException:          # the replace above replaces a planted link itself, never its target
            try:
                os.remove(tmp, **at)
            except OSError:
                pass
            raise
    finally:
        if own:
            os.close(folder)


# (never “….tmp.old”: the picture from before that could not be put back, perhaps the only copy – see write_together)
_LEFT_OVER = re.compile(r"\d+(?:_small|_s\d+)?\.jpg\.\d+\.[0-9a-f]{8}\.tmp(?:\..*)?(?<!\.tmp\.old)")


def left_overs_away(target, older=24 * 3600):
    """New files whose writing was cut off by a power failure (write_safely, write_together) go after a day: only names
    Fooodie gives, a link is removed itself, never followed. target: a picture folder. -> how many"""
    gone = 0
    folder = target_folder(target)
    try:
        at = {} if folder is None else {"dir_fd": folder}
        for name in os.listdir(target):
            if _LEFT_OVER.fullmatch(name):
                path = os.path.join(target, name) if folder is None else name
                with contextlib.suppress(OSError):
                    if time.time() - os.stat(path, follow_symlinks=False, **at).st_mtime > older:
                        os.remove(path, **at)
                        gone += 1
    finally:
        if folder is not None:
            os.close(folder)
    return gone


def write_together(target, files, folder=None):
    """Write files (name, bytes) that belong together into target, all or none (Copilot on #204): every new one lies next
    to its place before the first takes it, and so does a copy of every old one – a full disk is met while the old ones
    are untouched –, and changing places needs no room, nor does putting an old one back. Each takes its place in a
    single step: whoever reads meanwhile finds the old one or the new one, never none (Copilot on #204).
    folder: target opened once (target_folder)."""
    if len(files) == 1:
        write_safely(os.path.join(target, files[0][0]), files[0][1], folder=folder)
        return
    with _exchanged(target, files, folder):
        pass


@contextlib.contextmanager
def _exchanged(target, files, folder):
    """write_together, with the copies of the old files kept until the block has ended: an error in it puts them back."""
    at = {} if folder is None else {"dir_fd": folder}
    both = {} if folder is None else {"src_dir_fd": folder, "dst_dir_fd": folder}
    names = [os.path.join(target, name) if folder is None else name for name, _data in files]
    new = ["%s.%d.%s.tmp" % (name, os.getpid(), secrets.token_hex(4)) for name in names]
    kept: list[tuple[str, str | None]] = []             # taken places -> where the copy of the old file is
    try:
        for tmp, (_name, data) in zip(new, files, strict=True):
            write_safely(tmp, data, folder=folder)       # (tmp has target in front already if there is no folder)
        old_ones = [_spare_copy(name, tmp + ".old", folder) for name, tmp in zip(names, new, strict=True)]
        for name, tmp, old in zip(names[:-1], new, old_ones, strict=False):
            kept += old or [(name, None)]                # before: a share may do it and still answer with an error
            os.replace(tmp, name, **both)
        kept += old_ones[-1] or [(names[-1], None)]
        try:
            os.replace(new[-1], names[-1], **both)
        except OSError:
            # a share may do it and still answer with an error: with the new picture in its place all is done
            if not _holds(os.path.join(target, files[-1][0]), files[-1][1], folder):
                raise
        yield
    except BaseException:
        for name, old in kept:
            with contextlib.suppress(OSError):           # (not put back: it is still there as old)
                os.replace(old, name, **both) if old else os.remove(name, **at)
        in_use = [old for _name, old in kept]
        for tmp in [*new, *(t for t in (n + ".old" for n in new) if t not in in_use)]:    # a copy not put back stays
            with contextlib.suppress(OSError):
                os.remove(tmp, **at)
        raise
    for _name, old in kept:
        if old:
            with contextlib.suppress(OSError):
                os.remove(old, **at)


def _spare_copy(name, spare, folder):
    """Copy the old file at name to spare -> what write_together puts back: [(name, spare)], [(name, None)] if there is none.
    A share may exchange a file, answer with an error and then not be readable: only with the copy is the old one still
    there (CodeRabbit on #204). A link or anything else that is no picture file is not worth keeping: []."""
    try:
        data = read_regular(name, folder=folder)
    except FileNotFoundError:
        return [(name, None)]
    except OSError as e:
        if e.errno not in (None, errno.ELOOP):           # the share does not answer: nothing has been touched yet
            raise
        return []
    write_safely(spare, data, folder=folder)
    return [(name, spare)]


def _holds(path, data, folder):
    """Whether a picture file has exactly these bytes. A share that just failed is asked again for a few seconds: the
    small copy is only put back once it is known which large one is there (Copilot). Not to be told at all: no."""
    for wait in (0, 1, 2, 4):
        time.sleep(wait)
        try:
            return read_regular(path, folder=folder) == data
        except FileNotFoundError:
            return False
        except OSError:
            continue
    return False


def free_mb(path):
    try:
        st = os.statvfs(path)
        return st.f_bavail * st.f_frsize // (1024 * 1024)
    except (AttributeError, OSError):          # Windows (tests) or folder missing
        return 10 ** 9


def nas_needed():
    mode = runtime.get("FOOODIE_NAS_MODE", "if_full")
    if not nas_images() or mode == "never":
        return False
    return mode == "always" or free_mb(os.path.dirname(IMAGES) or "/") < int(runtime.get("FOOODIE_NAS_FROM_MB") or 1024)


def write_folder():
    d = nas_images() if nas_needed() else IMAGES
    make_folder(d)
    return d


def make_folder(d):
    """Make a picture folder if it is not there yet."""
    place = nas_place(d) if DIR_FD else None
    if place:                         # on the share: made in the NAS folder opened without following a link (Gemini 2.1)
        os.close(open_nas(place[1], place[0], make=True))
    else:
        os.makedirs(d, exist_ok=True)


def image_find(name):
    """Find a picture file – first on the VM, then on the NAS. If it is nowhere: path on the VM."""
    for d in (IMAGES, nas_images()):
        if d and regular_file(os.path.join(d, name)):
            return os.path.join(d, name)
    return os.path.join(IMAGES, name)


def read_picture(path):
    """A picture where image_find found it. Its folder is opened without following a link, too: one on the share swapped
    for a link meanwhile is refused (OSError), as is a link at the picture's own name. Moved to the other place since it
    was found (local folder to the share): looked up once more."""
    try:
        return _read_picture(path)
    except FileNotFoundError:
        return _read_picture(image_find(os.path.basename(path)))


def _read_picture(path):
    name = os.path.basename(path)
    d = next((d for d in (IMAGES, nas_images()) if d and os.path.join(d, name) == path), None)
    if d is None:
        raise FileNotFoundError(path)
    folder = target_folder(d)
    try:
        return read_regular(path, folder=folder)
    finally:
        if folder is not None:
            os.close(folder)


def _jpeg(in_, **kw):
    import io
    b = io.BytesIO()
    in_ = in_.copy()
    in_.info = {}                           # no comment or other data of the page's picture: it could reach a printer (F8)
    in_.save(b, "JPEG", **kw)
    return b.getvalue()


def _store(name, data):
    """Store a picture and remove an older version at the other place (otherwise the old one would be found first)."""
    store_together([(name, data)])


@contextlib.contextmanager
def _opened(target):
    """target_folder, closed again after the block."""
    folder = target_folder(target)
    try:
        yield folder
    finally:
        if folder is not None:
            os.close(folder)


def store_together(files):
    """Store these picture files (name, bytes), all or none."""
    target = write_folder()
    with PICTURES:
        with _opened(target) as folder:
            write_together(target, files, folder)
        _only_in(target, files)


@contextlib.contextmanager
def stored_with(files, here=False):
    """Store these picture files (name, bytes) together with what the block saves about them: an error in it puts the
    files back as they were. Until it has ended every old one stays on the disk, in place or as a copy beside it – putting
    it back writes nothing (CodeRabbit on #238). here: on the VM in any case (it is looked at first)."""
    if here:
        make_folder(IMAGES)
    target = IMAGES if here else write_folder()
    with PICTURES:
        with _opened(target) as folder, _exchanged(target, files, folder):
            yield
        _only_in(target, files)          # only now that all is saved: until then the old ones there are the ones to be shown


def _only_in(target, files):
    """The files just stored in target go at the other places: an old one there would hide them or be left over."""
    for d in distinct_folders([target, nas_images(), IMAGES])[1:]:
        for name, _data in files:
            if os.path.lexists(os.path.join(d, name)):
                # in that folder opened once, without following a link (a part of the share swapped for one would
                # have the remove delete a file of that name elsewhere – Gemini 2.1)
                _remove_in(d, name)


# held while picture files are written, moved to the share or renamed – and with it what is stored about them (whether a
# recipe takes a picture over, its version): one of them in between would remove the only copy (Copilot on #204)
PICTURES = threading.RLock()


def picture_data(name):
    """A picture file's bytes, first on the VM, then on the NAS; None: at neither place. OSError when that cannot be told
    right now (share not mounted – its empty folder may be there –, a read error): then the picture is not gone."""
    import stat
    nas = (runtime.get("FOOODIE_NAS") or "").strip()
    on_nas, away = os.path.join(os.path.abspath(nas), "") if nas else None, False
    for d in [IMAGES, nas_images()] if nas else [IMAGES]:
        if d is None or not os.path.isdir(d):
            # by where it lies: the local folder may be set to one on the share, too (Copilot on #204)
            away = away or d is None or bool(on_nas and os.path.abspath(d).startswith(on_nas))
            continue                              # (else: no picture stored on the VM yet)
        folder = target_folder(d)                 # opened once: a folder of the share swapped for a link is refused (Copilot)
        try:
            path, at = (os.path.join(d, name), {}) if folder is None else (name, {"dir_fd": folder})
            if stat.S_ISREG(os.stat(path, follow_symlinks=False, **at).st_mode):        # never a link planted on the share
                return read_regular(path, folder=folder)
        except FileNotFoundError:
            continue
        finally:
            if folder is not None:
                os.close(folder)
    if away:
        raise OSError("the picture folder on the NAS cannot be reached")
    return None


class PictureMissing(OSError):
    """A recipe has a picture, but its file is nowhere."""


def pictures_take(away, keep):
    """The picture of recipe away also as keep's, which has none: copied, away's files stay until the recipes are
    merged – so a merge that stops half-way, even with the app, can simply be tried again (Copilot on #204). Only the
    file name differs, never a part of the folder's path (“/share/1tb” with recipe 1, Gemini 1.4).
    Under PICTURES, held by the caller together with the merge. -> whether there was one; OSError: it cannot be
    taken over right now, nothing of it is left."""
    from PIL import ImageOps
    data = picture_data("%d.jpg" % away)
    if data is None:
        if (runtime.get("FOOODIE_NAS") or "").strip():
            # perhaps just the empty place of a share that is away, with a folder made in it since (review)
            raise PictureMissing(away)
        return False
    try:
        try:
            with _IMAGE_LOCK:                  # the small copy is made anew: away's may be missing or out of reach
                small = _jpeg(ImageOps.fit(image_small(data, 1600), (480, 360)), quality=78)
        except (OSError, ValueError):                      # a damaged file (cut off, no picture): taken over as it is, no reason not to merge
            small = data
        for name, content in (("%d.jpg" % keep, data), ("%d_small.jpg" % keep, small)):
            _store(name, content)
            if picture_data(name) != content:                   # an old one at the other place would hide it
                raise OSError("an old picture cannot be removed")
    except BaseException:
        pictures_remove(keep, steps=False)
        raise
    return True


def pictures_remove(rid, steps=True):
    """Remove a recipe's picture files (steps: its step pictures, too). What cannot be removed is only logged: ids are
    never used again (db._image_ids), so no other recipe gets it."""
    names = {"%d.jpg" % rid, "%d_small.jpg" % rid}
    for d in distinct_folders([nas_images(), IMAGES]) if steps else []:
        try:
            names |= {n for n in os.listdir(d) if re.fullmatch(r"%d_s\d+\.jpg" % rid, n)}
        except OSError:                               # not there, or not to be listed
            continue
    left = _remove_files(sorted(names))
    if left:
        print("Pictures not removed:", ", ".join(left), flush=True)


def _remove_files(names):
    """Remove these picture files at both places -> those still there."""
    there = [(d, n) for d in distinct_folders([nas_images(), IMAGES]) for n in names if os.path.lexists(os.path.join(d, n))]
    return [n for d, n in there if not _remove_in(d, n)]


def distinct_folders(paths):
    """The picture folders, each once: the same folder named twice ("/share/images/" and "/share/images", Copilot on
    #204) would have its picture just renamed removed again as a stale copy."""
    res, seen = [], set()
    for d in paths:
        if not d:
            continue
        try:
            st = os.stat(d)
            key: object = (st.st_dev, st.st_ino)
        except OSError:
            key = os.path.normcase(os.path.abspath(d))
        if key not in seen:
            seen.add(key)
            res.append(d)
    return res


def _remove_in(d, name):
    """Remove a file in picture folder d – opened once without following a link, only a real file. -> whether it was
    done."""
    try:
        folder = target_folder(d)
    except OSError:
        return False                          # a link on the way: nothing touched there
    try:
        if not regular_file(os.path.join(d, name), folder):
            return False
        os.remove(os.path.join(d, name)) if folder is None else os.remove(name, dir_fd=folder)
        return True
    except OSError:
        return False
    finally:
        if folder is not None:
            os.close(folder)


def browser_end(p):
    """The browser script and what it started ended, and the script waited for (no orphans holding memory, no zombie –
    Gemini 2.2). The script runs in a process group of its own with Playwright's driver; Chromium has a group of its own
    that the driver ends itself on SIGTERM (and removes its temporary profile) – so first SIGTERM to the script's group,
    a moment for that, then SIGKILL for whatever is left."""
    import subprocess
    group = getattr(os, "killpg", None)        # not on Windows: the script alone
    if not group:
        with contextlib.suppress(OSError):
            p.kill()
    else:
        with contextlib.suppress(OSError):
            group(p.pid, signal.SIGTERM)
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(5)
        # the script ends at once (its SIGTERM closes the browser – browser_run), but the driver may still be closing:
        # the group is watched until it is empty, a moment at most, then whatever is left is killed (review)
        end = time.monotonic() + 5
        while time.monotonic() < end and _group_alive(group, p.pid):
            time.sleep(0.1)
        with contextlib.suppress(OSError):
            group(p.pid, signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired):
        p.wait(10)


def _group_alive(group, pgid):
    """Is a process of the group still there? (signal 0 only asks)"""
    try:
        group(pgid, 0)
    except OSError:                # ProcessLookupError: all gone; PermissionError: not ours any more
        return False
    return True


BROWSER = threading.Lock()      # import and catching up step pictures never at the same time with Chromium


def plain_text(x):
    if x is None:
        return ""
    if isinstance(x, (int, float)):
        return str(x)
    if isinstance(x, dict):
        return plain_text(x.get("text") or x.get("name") or "")
    if isinstance(x, list):
        return " ".join(plain_text(y) for y in x)
    # <[^<>]*> instead of <[^>]+>: linear even on "<<<<…" (otherwise quadratic, the whole process stops)
    t = re.sub(r"<[^<>]*>", " ", html.unescape(re.sub(r"<[^<>]*>", " ", str(x)[:200000])))     # also &lt;img&gt; after decoding
    return re.sub(r"\s+", " ", t).strip()


def search_recipe(o):
    if isinstance(o, list):
        for x in o:
            r = search_recipe(x)
            if r:
                return r
    elif isinstance(o, dict):
        field_type = o.get("@type")
        types = field_type if isinstance(field_type, list) else [field_type]
        if "Recipe" in types:
            return o
        for k in ("@graph", "mainEntity", "itemListElement"):
            if k in o:
                r = search_recipe(o[k])
                if r:
                    return r
    return None


def _step_pairs(x):
    """recipeInstructions -> [(step text, picture URL or None)] – stored as the page has them; long steps are split
    only when shown (ingredients.view_steps), so step pictures keep their steps"""
    if not x:
        return []
    if isinstance(x, str):
        parts = [t.strip() for t in re.split(r"\n+|(?<=\.)\s+(?=\d+\.\s)", _text_with_wrap(x)) if t.strip()]
        return [(re.sub(r"^\d+[.)]\s*", "", t), None) for t in parts]
    if isinstance(x, dict):
        if _faq(x.get("name")):                    # questions and answers in the steps (“Wie lange ist … haltbar?”): no step
            return []
        if x.get("itemListElement"):
            return _step_pairs(x["itemListElement"])
        t = plain_text(x.get("text") or x.get("name"))
        return [(t, _image_url(x.get("image")))] if t else []
    res = []
    if not isinstance(x, list):
        return []                                  # numbers or other odd values from a page
    for y in x:
        res += _step_pairs(y)
    return res


def _faq(name):
    """Name of a step or section that is a question or an FAQ heading – some pages (Dr. Oetker) put their FAQ into
    recipeInstructions as HowToSteps."""
    n = plain_text(name or "").strip()
    return n.endswith("?") or bool(_FAQ_HEADING.fullmatch(n))


# in the languages of the app, also with a topic ("Häufig gestellte Fragen zum Rezept", "FAQ: Lagerung")
_FAQ_HEADING = re.compile(
    r"(?i)(faqs?|häufig(e| gestellte) fragen|fragen (und|&) antworten|(frequently asked )?questions( (and|&) answers)?"
    r"|questions fréquentes|foire aux questions|questions (et|&) réponses|preguntas frecuentes|preguntas (y|&) respuestas"
    r"|veel ?gestelde vragen|vragen (en|&) antwoorden|domande frequenti|domande (e|&) risposte)"
    r"(\s*[:–-]\s*\S.*|\s+(zu[mr]?|über|about|on|for|sur|de|du|des|sobre|del?|over|bij|su|sul|sull[aoe]|sui|sugli|per|di)\s.*)?\W*")


def _steps(x):
    return [t for t, _ in _step_pairs(x)]


def _text_with_wrap(s):
    s = re.sub(r"<\s*(br|/p|/li)\s*/?>", "\n", str(s), flags=re.I)
    return html.unescape(re.sub(r"<[^<>]*>", " ", s))


def _image_url(x):
    if not x:
        return None
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return _image_url(x[0]) if x else None
    if isinstance(x, dict):
        # the address may be a list or an object of its own; what is no text is no address
        return _image_url(x.get("url")) or _image_url(x.get("contentUrl"))
    return None


def minutes_of(iso):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?", str(iso or ""))
    if not m or not any(m.groups()):
        return None
    d, h, mi = (int(g or 0) for g in m.groups())
    return d * 1440 + h * 60 + mi or None


def servings_of(x):
    if isinstance(x, list):
        x = next((y for y in x if re.search(r"\d", str(y))), x[0] if x else None)
    m = re.search(r"\d+", str(x or ""))
    return int(m.group()) if m else None


def off_jsonld(blocks):
    """blocks: list of texts from <script type="application/ld+json">. -> dict or None."""
    for b in blocks:
        try:
            r = _recipe_from_block(b)
        except (ValueError, RecursionError):       # broken or absurdly deeply nested data from a page
            continue
        if r:
            return r
    return None


LINES_READ = 2000             # ingredients or steps taken from a page's data – far more than a recipe keeps (db.save_recipe)


def _recipe_from_block(b):
    r = search_recipe(json.loads(b, strict=False))
    if not r:
        return None
    ingr = r.get("recipeIngredient") or r.get("ingredients") or []
    if isinstance(ingr, str):
        ingr = [z for z in re.split(r"\n|,\s(?=\d)", ingr) if z.strip()]
    elif not isinstance(ingr, list):
        ingr = []
    steps = [(s, b) for s, b in _step_pairs(r.get("recipeInstructions")) if s][:LINES_READ]
    return {
        "title": plain_text(r.get("name")),
        "ingredients": [z for z in map(plain_text, ingr) if z][:LINES_READ],
        "steps": [s for s, _ in steps],
        "step_image_urls": [b for _, b in steps],
        "servings": servings_of(r.get("recipeYield")),
        "minutes": minutes_of(r.get("totalTime")) or minutes_of(r.get("cookTime")),
        "image_url": _image_url(r.get("image")),
        "url": r.get("url") if isinstance(r.get("url"), str) else None,
    }


# Steps read directly from a page (without recipe data) often contain ads, FAQ, links to other recipes
# and the shop footer (“order value”, “shipping” …). The real steps come first.
_STOP = re.compile(r"offene fragen|bestellwert|warenkorb|kostenlose[nr]? versand|zurück ?senden|recycelten|newsletter|cookie|"
                    r"^fazit|^❓|^faq|alles was du brauchst|wusstest du|wie kann man|^häufige fragen|^das könnte dich", re.I)
_TELLS = re.compile(r"ursprünglich|stammt|einfachheit|geschmackserlebnis|nächste[ns]? level|unglaublich lecker|perfekte[n]? einstieg|"
                       r"wer also lust|liebhaber|ideal für (?:jede|alle)|ein echter klassiker|beliebten klassiker", re.I)


def steps_clean(steps):
    """Remove ads, FAQ, links and shop text from steps read from the page."""
    number: dict[str, int] = {}
    for x in steps:
        number[x] = number.get(x, 0) + 1
    res: list[str] = []
    for x in steps:
        t = re.sub(r"^\s*(schritt|step)\s*\d+\s*[:.)-]\s*", "", x, flags=re.I).strip()
        if _STOP.search(t):
            break                                  # from here on only the rest of the page follows
        if number[x] > 1 or not t:
            continue                               # several times = list of links (“Cremige Tomaten Pasta …” ×7)
        if len(res) >= 2 and len(t) > 150 and _TELLS.search(t):
            break                                  # after the steps: advertising/story text about the dish
        res.append(t)
    return res



def _count(items):
    """How many ingredients, headings (“## Dough”) not counted."""
    return sum(1 for z in items or [] if not ingredients.is_heading(z))


def _enough(items):
    return _count(items) >= 2


def complete(r):
    return bool(r and r.get("title") and _enough(r.get("ingredients")) and r.get("steps"))


AI_PROMPT = (
    'Below is text from a web page, from a PDF or from text recognition of a photo of a cookbook page\n'
    '(in which case it may contain recognition errors). Check whether it contains a recipe.\n'
    'Answer ONLY with JSON in this form:\n'
    '{"recipe_found": true or false, "title": "", "servings": null, "ingredients": [], "steps": []}\n'
    'Rules:\n'
    '- If the text contains no recipe (e.g. error page, blocking page, home page), then "recipe_found": false and everything else empty.\n'
    '- Only take what is in the text. Invent nothing, add nothing. You may fix obvious recognition errors (e.g. "0nion").\n'
    '- Ingredients with quantity and unit as in the text, one ingredient per entry. Steps complete, in order, without numbers.\n'
    '- Keep the language of the recipe (do not translate).\n'
    '\n'
    'Text:\n'
)

LOCK = ("nur einen moment", "access denied", "just a moment", "attention required", "kein roboter",
          "are you a robot", "zugriff verweigert", "request blocked", "captcha")


class Locked(RuntimeError):
    pass


def found_in(r, source_text):
    """How many of the ingredients are really in the text. -> (found, all)"""
    import ingredients
    text = source_text.lower()
    hits = 0
    items = [z for z in r.get("ingredients") or [] if not ingredients.is_heading(z)]
    for z in items:
        parts = ingredients.split(z)
        names = [t["name"] for t in parts] + list(re.findall(r"[a-zäöüß]{4,}", z.lower()))
        if any(n and n.split(" ")[-1][:6] in text for n in names):
            hits += 1
    return hits, len(items)


def plausible(r, source_text):
    """Are the ingredients really in the text? Protects against invented AI recipes."""
    hits, n = found_in(r, source_text)
    return n >= 2 and hits >= max(2, 0.7 * n)


# progress of the running import (set by server.py per job; the import worker runs alone)
def report(percent, text):
    """Replaced per job by the import worker and by browser_run.py."""


def _answer(res):
    """The recipe in an AI's answer in our form; None if it says there is none; ValueError if it cannot be understood."""
    k = recipe_text.from_answer(res)
    if k is None:
        return None
    return {"title": plain_text(k["title"]), "ingredients": [z for z in map(plain_text, k["ingredients"]) if z],
            "steps": [z for z in map(plain_text, k["steps"]) if z], "servings": servings_of(k["servings"])}


def _usable(res, text, steps_there=False):
    """Raises ai.Unusable if the answer is no use for this text (it goes to the next AI then)."""
    r = _answer(res)
    if r is None:
        if recipe_text.has_list(text):
            raise ai.Unusable(_('“no recipe”, although the text lists ingredients'))
        return
    hits, n = found_in(r, text)
    count = _('%d ingredients, %d of them in the text, %d steps') % (n, hits, len(r["steps"]))
    if n < max(2, recipe_text.listed(text) / 2) or not (r["steps"] or steps_there):
        raise ai.Unusable(_('incomplete: %s') % count)
    if not plausible(r, text):
        raise ai.Unusable(_('does not match the text: %s') % count)
    there, here = recipe_text.language(text), recipe_text.language(" ".join(r["steps"]))
    if there and here and there != here and not recipe_text.speaks(text, here):
        raise ai.Unusable(_('another language than the text (%s instead of %s)') % (here, there))


def _next_ai(name):
    report(60, _('The AI before could not manage it, %s is trying …') % name)


AI_PER_DAY = 300                  # recipes read by the AI per day, of all people together (a paid provider: money)
_ai_read: dict[str, int] = {}     # today's date -> how many
_ai_read_lock = threading.Lock()


class AiEnough(RuntimeError):
    """The AI has read AI_PER_DAY recipes today."""


@contextlib.contextmanager
def _ai_day():
    """Count one more recipe for the AI to read; AiEnough if there were AI_PER_DAY today (as image_ai.PRO_DAY does).
    None answered: it does not count – else an evening without the AI would use up the day."""
    today = time.strftime("%Y-%m-%d")
    with _ai_read_lock:
        n = _ai_read.get(today, 0)
        if n >= AI_PER_DAY:
            raise AiEnough(_('The AI has read enough recipes for today (%d) – please try again tomorrow.') % AI_PER_DAY)
        _ai_read.clear()
        _ai_read[today] = n + 1
    try:
        yield
    except ai.NoAnswer:
        with _ai_read_lock:
            if _ai_read.get(today):
                _ai_read[today] -= 1
        raise


AI_READS = 9000                   # characters of a recipe text that the AI gets, from about where the recipe starts


def _for_ai(text):
    """As much of the text as the AI gets: all of it, or what lies around the start of the recipe."""
    first = min(recipe_text.start(text) - 1500, len(text) - AI_READS)
    return text[max(0, first):][:AI_READS]


def off_text_with_ai(text, title=None, steps_there=False):
    """steps_there: the page gave the steps already, only the ingredients are missing."""
    t = _for_ai(text)
    with _ai_day():
        report(55, _('AI is reading the recipe …'))
        res, source = ai.question_json(AI_PROMPT + t, check=lambda a: _usable(a, t, steps_there), change=_next_ai)
    _usable(res, t, steps_there)
    r = _answer(res)
    if r is None:
        raise RuntimeError(_('There is no recipe in the text.'))
    r["title"] = r["title"] or title or ""
    r["ai"] = ai.label(source)
    print(_('Recipe read by %s: %d ingredients, %d of them in the text, %d steps')
          % (r["ai"], *reversed(found_in(r, t)), len(r["steps"])), flush=True)
    return r


# Pages without recipe data (e.g. BR “Wir in Bayern”): read ingredient lists and method paragraphs directly from the page –
# takes seconds instead of minutes with the AI. A list counts as an ingredient list if most entries look like ingredients.
HTML_RECIPE_JS = r"""() => {
  const ingredient = (t) => /^(\d|[½¼¾⅓⅔⅛]|ca\.?\s|etwas|einige|ein\s|eine\s|einen\s|1\/)/i.test(t)
    || /^(Salz|Pfeffer|Prise|Msp|n\.\s?B\.|nach Geschmack|evtl\.|Öl|Butter|Zucker|Mehl)/i.test(t);
  // Überschrift: die sichtbare h1, die nicht Navigation/Logo ist (sonst og:title ohne „Sendung | Rezept:“ und „| Seite“)
  const h1 = [...document.querySelectorAll("h1")].find((h) => h.offsetParent !== null && !h.closest("nav,header")
    && h.innerText.trim().length > 3 && !/navigation|logo/i.test(h.className + " " + h.innerText));
  const og = (document.querySelector('meta[property="og:title"]') || {}).content || "";
  let title = h1 ? h1.innerText.replace(/\s+/g, " ").trim() : og.split("|").map((x) => x.trim()).sort((a, b) => b.length - a.length)[0] || "";
  title = title.replace(/^Rezept(\s+von\s+[^:]{2,60})?\s*:\s*/i, "");   // „Rezept:“ / „Rezept von Andreas Geitl :“ weg
  let part = "", parts = 0, ingredients = [], steps = [], seen = false, last = "";
  for (const e of document.querySelectorAll("h2,h3,h4,ul,ol,p")) {
    if (e.closest("nav,header,footer,aside,form,[role=navigation],[class*=comment],[class*=teaser]")) continue;
    const tag = e.tagName;
    if (/^H[2-4]$/.test(tag)) {
      if (seen && /kommentar|mehr zum thema|das könnte|weitere rezepte|newsletter/i.test(e.innerText)) break;
      part = e.textContent.replace(/\s+/g, " ").trim();   // textContent: ohne CSS-Großschrift
      continue;
    }
    if (tag === "UL" || tag === "OL") {
      // a box or bullet in front of each line (“▢ 250 ml Rotwein”, WP Recipe Maker) is no part of it
      const li = [...e.querySelectorAll(":scope > li")]
        .map((x) => x.innerText.replace(/\s+/g, " ").trim().replace(/^[^\p{L}\p{N}½¼¾⅓⅔⅛]+/u, "")).filter(Boolean);
      if (li.length >= 2 && li.filter(ingredient).length >= 0.6 * li.length) {
        if (part && part !== title && part !== last) { parts++; ingredients.push("§" + part); last = part; }
        ingredients.push(...li); seen = true; continue;
      }
      if (tag === "OL" && seen) steps.push(...li);
      continue;
    }
    // Kurzer Absatz direkt vor einer Liste („Für die Rösti:“, oft nur fett) = Überschrift dieser Liste
    const after = e.nextElementSibling;
    if (tag === "P" && after && /^(UL|OL)$/.test(after.tagName) && !e.closest("li")) {
      const t = e.textContent.replace(/\s+/g, " ").trim();
      if (t && t.length <= 50 && !/^\d/.test(t)) { part = t.replace(/:\s*$/, ""); continue; }
    }
    if (tag === "P" && seen && !e.closest("li")) {
      let t = e.innerText.replace(/\s+/g, " ").trim();
      const m = t.match(/^(Zubereitung|Anrichten|Tipp)\s*:?\s*/i);
      if (m) t = t.slice(m[0].length);
      if (/^teilen sie|^share|datenverarbeitung|cookie|newsletter/i.test(t)) break;   // ab hier kein Rezept mehr
      if (t.length < 40 || /viel spaß|guten appetit|nachkochen wünscht/i.test(t)) continue;
      if (/^(sendung|quelle|stand|bildrechte|foto|rezept von)\s*:/i.test(t)) continue;   // Sendungs-/Quellenangaben sind keine Schritte
      const prefix = m && /anrichten|tipp/i.test(m[1]) ? m[1]
        : (parts > 1 && part && part !== title && !/^(zubereitung|so geht|anleitung|zutaten)/i.test(part) ? part : "");
      steps.push(prefix ? prefix + ": " + t : t);
    }
  }
  // Abschnittsnamen nur bei mehreren Zutatenlisten behalten (als „## …“; Einkaufsliste und Mengen überspringen sie)
  ingredients = parts > 1 ? ingredients.map((z) => z.startsWith("§") ? "## " + z.slice(1).replace(/:\s*$/, "") : z)
    : ingredients.filter((z) => !z.startsWith("§"));
  return {title, ingredients, steps};
}"""


# Step pictures directly from the page: for every step text find the smallest element containing it, and in it
# (or a few levels above, as long as no other step is inside) take a large picture.
STEP_IMAGE_JS = r"""(steps) => {
  const norm = (t) => (t || "").replace(/\s+/g, " ").trim().toLowerCase();
  const keys = steps.map((s) => norm(s).slice(0, 40));
  const source = (img) => {
    // größte Fassung aus srcset (auch Lazy-Load-Attribute), sonst currentSrc/src – nicht das kleine Vorschaubild
    const ss = img.getAttribute("data-lazy-srcset") || img.getAttribute("data-srcset") || img.getAttribute("srcset") || "";
    const set = ss.split(/,\s+(?=\S)/)
      .map((x) => { const [u, w] = x.trim().split(/\s+/); return { u, w: parseFloat(w) || 0 }; })
      .filter((x) => x.u && !x.u.startsWith("data:"));
    set.sort((a, b) => b.w - a.w);
    const offSet = set.length ? set[0].u : null;
    const src = img.getAttribute("data-lazy-src") || img.getAttribute("data-src") || img.currentSrc || img.getAttribute("src") || "";
    const u = offSet || (src && !src.startsWith("data:") ? src : null);
    try { return u ? new URL(u, location.href).href : null; } catch (e) { return null; }
  };
  const large = (img) => {
    const src = (img.getAttribute("src") || "") + (img.getAttribute("data-src") || "");
    if (/\.svg|icon|logo|avatar|emoji|gravatar/i.test(src + " " + img.className)) return false;
    const w = Math.max(img.naturalWidth || 0, Number(img.getAttribute("width")) || 0, img.getBoundingClientRect().width);
    return w >= 200 || (!!(img.getAttribute("srcset") || img.getAttribute("data-srcset")) && w === 0);
  };
  const all = [...document.querySelectorAll("li, div, section, p, article, figure")].filter((e) => !e.closest("nav,header,footer,aside,[class*=comment]"));
  const texts = all.map((e) => (e.childElementCount > 60 ? "" : norm(e.textContent)));
  return keys.map((key, i) => {
    if (key.length < 15) return null;
    let el = null;
    all.forEach((e, j) => { if (texts[j].includes(key) && (!el || el.contains(e))) el = e; });
    if (!el) return null;
    const other = keys.filter((k, j) => j !== i && k.length >= 15);
    for (let c = el, depth = 0; c && depth < 4; c = c.parentElement, depth++) {
      const t = norm(c.textContent);
      if (other.some((k) => t.includes(k))) break;          // da steht schon ein anderer Schritt drin
      const img = [...c.querySelectorAll("img")].find(large);
      if (img) return source(img);
    }
    return null;
  });
}"""


def _norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip().lower()


def step_image_urls(steps, ld_pairs=None, dom_urls=None, main_image=None):
    """Picture URLs per step: first from the recipe data (matched via the text), otherwise from the page.
    A picture that is the same for (almost) all steps or is the recipe picture itself does not count."""
    ld = {_norm(t)[:40]: b for t, b in (ld_pairs or []) if b}
    urls = []
    for i, s in enumerate(steps):
        u = ld.get(_norm(s)[:40]) or ((dom_urls or [None] * len(steps))[i] if dom_urls and i < len(dom_urls) else None)
        urls.append(u if u and u != main_image else None)
    is_set = [u for u in urls if u]
    if len(is_set) >= 3 and len(set(is_set)) == 1:
        return [None] * len(steps)
    seen = set()                              # the same picture for several steps: only for the first (linear, also for 1000 steps)
    for j, x in enumerate(urls):
        if x in seen:
            urls[j] = None
        elif x:
            seen.add(x)
    return urls


def _large_url(u):
    """WordPress & co.: “bild-225x150.jpg” is a thumbnail – try the original “bild.jpg” first."""
    # linear: the query is split off first and the pattern has a fixed length (a nested “.*” was a ReDoS, scan 2026-12-19 F6)
    path, mark, query = (u or "").partition("?")
    m = re.search(r"-\d{2,4}x\d{2,4}(\.(?:jpe?g|png|webp))\Z", path, re.I)
    return [path[:m.start()] + m.group(1) + mark + query, u] if m else [u]


IMPORT_TIME = 300                 # seconds a whole import may spend fetching (page, pictures, step pictures)
STEP_IMAGES_TIME = 100            # … and its step pictures alone, so that the main picture still gets its turn


def _referer(url):
    """The page a picture belongs to, as a header can carry it: ä, spaces … quoted, without its #fragment – a header that
    cannot be sent would lose the picture. No address: no header."""
    url = urllib.parse.quote(_split(str(url or ""))[0], safe="%/:?=&;,+@!$'()*[]~", errors="replace")
    return {"Referer": url} if url else {}


def _step_images_load(ctx, urls, referer, until=None):
    """Fetch step pictures through the network guard (every redirect checked), at most 30 MB together and none after
    `until` (the end of the whole import: a slow picture server must not hold the import queue for hours). As many
    as a recipe keeps steps."""
    res, total = [], 0
    end = time.monotonic() + STEP_IMAGES_TIME
    until = end if until is None else min(until, end)
    for u in urls[:ingredients.STEPS_MAX]:
        b = None
        for candidate in (_large_url(u) if u else []):
            if total > 30 * 1024 * 1024:
                break
            try:
                content, field_type, _end = net.fetch(candidate, _referer(referer), timeout=20, max_bytes=8 * 1024 * 1024,
                                                      until=until)
                if len(content) > 1000 and "image" in (field_type or "image"):
                    b = content
                    total += len(b)
                    break
            except (OSError, ValueError, http.client.HTTPException):
                continue
        res.append(b)
    return res + [None] * (len(urls) - len(res))


def step_images_small(images: list[bytes | None]) -> list[bytes | None]:
    """The step pictures as the JPEGs they are kept as; a broken or tiny one: None, the step just goes without."""
    res: list[bytes | None] = []
    for data in images:
        small = None
        with runtime.keep_going():
            if data:
                with _IMAGE_LOCK:
                    in_ = image_small(data, 1600, min_side=120)     # judged by its size as sent, not as made smaller
                if in_ is not None:
                    in_.thumbnail((1200, 1200))
                    small = _jpeg(in_, quality=84)
        res.append(small)
    return res


def step_images_save(rid: int, images: list[bytes | None]) -> list[int | None]:
    """The pictures of step_images_small -> files <rid>_s<i>.jpg; the picture version of each or None (for the DB)."""
    v = int(time.time()) % 100000 or 1               # (0 would be no picture)
    res: list[int | None] = []
    for i, data in enumerate(images):
        version = None
        with runtime.keep_going():              # not to be written: the step goes without
            if data:
                _store("%d_s%d.jpg" % (rid, i), data)
                version = v
        res.append(version)
    return res


def groups_by_page(url, ingr):
    """Insert the ingredient subheadings from the source into a stored list (for catching up)."""
    import ingredients
    s = page_load(url, still=True, only_page=True)
    return ingredients.groups_insert(ingr, [plain_text(z) for z in (s["page"].get("ingredients") or []) if plain_text(z)],
                                     same=True)


def step_images_by_page(url, steps, main_image_present=False):
    """For a recipe already stored, fetch the step pictures from the source (for catching up). -> list bytes|None."""
    s = page_load(url, steps=steps, still=True)
    return s.get("step_images") or [None] * len(steps)


_BROWSER_INFO: list[int] = []


def _browser_headers(abbr):
    """Answer headers for route.fulfill: repeated Set-Cookie fields stay apart (Playwright takes them one per line),
    other repeated fields are joined; length and transfer encoding are set anew."""
    out: dict[str, str] = {}
    for a, b in abbr:
        k = a.lower()
        if k in ("transfer-encoding", "content-length", "content-encoding"):
            continue
        out[k] = out[k] + ("\n" if k == "set-cookie" else ", ") + b if k in out else b   # Set-Cookie and set-cookie are one
    return out


def _plain_body(abbr, content, limit=20 * 1024 * 1024):
    """The body as the browser must get it: a server that compressed it although we asked for none (gzip, deflate) is
    unpacked here – at most `limit` bytes, a bomb stays one. Another encoding: ValueError (not loaded)."""
    import zlib
    kind = next((b.strip().lower() for a, b in abbr if a.lower() == "content-encoding"), "identity")
    if kind in ("", "identity"):
        return content
    if kind not in ("gzip", "x-gzip", "deflate"):
        raise ValueError("unknown content encoding")
    if "gzip" in kind:
        return _gunzip(content, limit)
    d = zlib.decompressobj(15)
    try:
        out = d.decompress(content, limit + 1)
    except zlib.error:
        d = zlib.decompressobj(-15)                  # deflate without its zlib header, as some servers send it
        try:
            out = d.decompress(content, limit + 1)
        except zlib.error:
            raise ValueError("broken compression") from None
    if len(out) > limit or d.unconsumed_tail:
        raise ValueError("response too large")
    return out


GZIP_MEMBERS = 64          # real servers send one member; thousands of empty ones would only cost work
GZIP_CHUNK = 64 * 1024
_DATA = re.compile(rb"[^\0]")


def _gunzip(content, limit):
    """A gzip answer of one or more members, zero padding between and after them allowed (as gzip.decompress does).
    The input is fed in pieces, so a member's leftover is never more than one piece: the work grows with the size of
    the answer, not with the number of members squared. At most `limit` bytes out and GZIP_MEMBERS members, otherwise
    ValueError; a last member cut short keeps what it gave (as before)."""
    import zlib
    view, pos, out, size, members = memoryview(content), 0, [], 0, 0
    while pos < len(view):
        if members:
            m = _DATA.search(content, pos)               # zero padding after a member
            if not m:
                break
            pos = m.start()
        members += 1
        if members > GZIP_MEMBERS:
            raise ValueError("too many gzip members")
        d = zlib.decompressobj(31)
        while not d.eof and pos < len(view):
            data: bytes | memoryview = view[pos:pos + GZIP_CHUNK]
            pos += len(data)
            while data:
                try:
                    part = d.decompress(data, limit + 1 - size)
                except zlib.error:
                    raise ValueError("broken compression") from None
                out.append(part)
                size += len(part)
                if size > limit:
                    raise ValueError("response too large")
                data = d.unconsumed_tail
        pos -= len(d.unused_data)                         # the next member starts here
    return b"".join(out)


REDIRECTS = 20                   # as many as Chromium follows itself: a chain it loaded still loads


ROUNDS = 5                       # chains the page starts on its own while loading, after the first one


def _split(url):
    """Address and #fragment, split at the first # as the browser has them (urldefrag rebuilds and drops an empty ?)."""
    here, _sep, fragment = url.partition("#")
    return here, fragment


def _settle(p, moved, answer, until=None):
    """The page answered with a redirect (_awake): open the checked next address, as often as this chain goes on –
    at most REDIRECTS steps, as many as Chromium follows itself. -> the answer of the page now shown."""
    steps = 0
    while True:
        here, fragment = _split(p.url)                    # the browser keeps a #fragment, the request not
        target = moved.pop(here, None)
        if target is None:
            return answer
        steps += 1
        if steps > REDIRECTS:
            raise RuntimeError(_('The page redirects too often – check the link.'))
        # resolved by the browser itself, in the empty page of the redirect: its rules, not urljoin's (an empty ?
        # or #, spaces around the value) – then checked again before anything is asked from it
        step = p.evaluate("([t, b]) => new URL(t, b).href", [target, here])
        # (the page may have replaced URL: no text, or one of any length; net.internal: http and https only)
        if not isinstance(step, str) or len(step) > URL_MAX or net.internal(step, until):
            raise _refused(str(step))
        if "#" not in target and fragment:
            step += "#" + fragment               # a target without a fragment keeps the old one (RFC 9110 10.2.2)
        answer = p.goto(step, wait_until="domcontentloaded", timeout=45000)
        if answer is None and _split(step)[0] == here:
            # only the #fragment differs: goto just scrolls and asks nothing (answer None) – the address is loaded
            # anew, now with the cookies the redirect set (a cookie gate that sends back to itself)
            answer = p.reload(wait_until="domcontentloaded", timeout=45000)


class Moves(dict):
    """The import page's redirects: {address: its Location} (_awake records, _settle resolves, checks and opens). page: the import
    page – another page of the browser (a popup) never puts a step here; its redirects are not loaded."""
    page: typing.Any = None


def _main_frame_navigation(req, moved):
    """A navigation of the import page itself (not a frame, not another page of the browser)."""
    from playwright.sync_api import Error as PlaywrightError
    try:
        own = getattr(moved, "page", None)
        return req.is_navigation_request() and req.frame.parent_frame is None and (own is None or req.frame.page is own)
    except PlaywrightError:              # a request without a frame (service worker): no page of its own
        return False


NOWHERE = "http://127.0.0.1:9"       # the import browser's proxy: nothing listens there, so nothing gets through


def _awake(route, until=None, moved=None):
    """Every request of the page in the import browser: public targets only, fetched from the checked address (no DNS
    rebinding). A redirect is never handed to Chromium – it followed every further step on its own, so neither the
    next address nor a later redirect (into the home network, say) came back here to be checked:
    - the page itself (main frame): its redirect is answered with an empty page carrying that step's cookies, and the
      checked next address goes into moved {address: next address}; the import opens it itself (_settle), so the
      browser really is on the final address, with its own URL, base and cookie rules;
    - anything else (scripts, data, pictures, frames): a redirect is not loaded. Following it here would serve the
      final answer under the first address (wrong base for relative imports, wrong origin and cookie scope); the
      recipe pictures are fetched by the app itself, with every redirect checked (net.fetch)."""
    from playwright.sync_api import Error as PlaywrightError
    req = route.request
    u = req.url
    if u.startswith(("data:", "blob:")):
        return route.continue_()
    try:
        left = (until - time.monotonic()) if until is not None else 90.0     # never past the end of the import
        if left <= 0 or req.resource_type in ("media", "font") or net.internal(u, until):
            return route.abort()
        # http and https alike through net.request: the checked address, no compression (a gzip bomb stays a few MB),
        # at most 20 MB a response (route.fetch had no limit and unpacked whatever came, F6)
        if req.method != "GET":
            return route.abort()
        page = moved is not None and _main_frame_navigation(req, moved)
        if page:
            moved.pop(u, None)               # a new answer for this address: an older next step no longer counts
        # all_headers(): with the cookies the browser would send for this address (request.headers leaves them out)
        header = {k: v for k, v in req.all_headers().items() if k.lower() in ("accept", "accept-language", "referer", "cookie", "user-agent")}
        left = (until - time.monotonic()) if until is not None else 90.0
        status, abbr, content = net.request(u, header, timeout=min(30.0, max(1.0, left)), max_bytes=20 * 1024 * 1024,
                                            until=until)
        target = next((b for a, b in abbr if a.lower() == "location"), None)
        if 300 <= status < 400 and target:
            target = target.strip(" \t")        # HTTP allows spaces and tabs around the value
            step = urllib.parse.urljoin(u, target)              # a first check; _settle checks what the browser resolves
            if not page or urllib.parse.urlsplit(step).scheme not in ("http", "https") or net.internal(step, until):
                return route.abort()
            moved[u] = target
            kept = {k: v for k, v in _browser_headers(abbr).items() if k == "set-cookie"}
            return route.fulfill(status=200, body=b"", headers={**kept, "content-type": "text/html"})
        return route.fulfill(status=status, body=_plain_body(abbr, content), headers=_browser_headers(abbr))
    except (OSError, ValueError, http.client.HTTPException, PlaywrightError):      # when in doubt, do not load
        try:
            route.abort()
        except PlaywrightError:
            pass


def _small(json_text):
    """Result from the page (already JSON text there, at most 3 MB) – large or deeply nested structures do not get through."""
    try:
        return json.loads(json_text) if isinstance(json_text, str) else None
    except ValueError:
        return None


def _as_json(js, with_argument=False):
    return ("(a) => { const s = JSON.stringify((%s)(a)); return s && s.length < 3000000 ? s : null; }" if with_argument else
            "() => { const s = JSON.stringify((%s)()); return s && s.length < 3000000 ? s : null; }") % js


def separated():
    """In the container the app runs as root – the browser for foreign pages must not: its own process as pwuser."""
    if os.name != "posix" or runtime.get("FOOODIE_BROWSER_DIRECT") or os.geteuid() != 0:
        return False
    try:
        import pwd
        pwd.getpwnam("pwuser")
        return True
    except (ImportError, KeyError):
        return False


LINE_READ = 4000               # characters of a line of the import browser's own output (progress, errors)
URL_MAX = 8000                 # longest address opened
TEXTS_MAX = 1_000_000          # characters of a page's visible text: more than any real page has
# not document.body: an <img name="body"> in the page would take its place
PAGE_TEXT_JS = "() => { const b = document.querySelector('body'); return ((b && b.innerText) || '').slice(0, %d); }" % TEXTS_MAX


def _texts(x, count, size):
    """A list of texts from the page: whatever its scripts made of the limits in the page, at most this much goes on."""
    return [t[:size] for t in (x if isinstance(x, list) else [])[:count] if isinstance(t, str)]


def page_load(url, steps=None, still=False, only_page=False):
    """Load the page with Chromium – in the container in its own process without root rights (browser_run.py).
    The integration has no browser: there the page is fetched as delivered (page_load_plain)."""
    if runtime.integration():
        return page_load_plain(url, steps, still, only_page)
    if not separated():
        return page_load_direct(url, steps, still, only_page)
    import base64
    import json
    import subprocess
    import sys
    language = None
    with runtime.keep_going():
        import i18n
        language = i18n.language()
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/home/pwuser", "LANG": "C.UTF-8",
                "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/ms-playwright"),
                # the Playwright driver (Node) must not look for optional modules in HOME – the browser could plant them there
                "WS_NO_BUFFER_UTIL": "1", "WS_NO_UTF_8_VALIDATE": "1"}
    with BROWSER:
        # our own script without a shell; the temporary folder is only the working folder of the browser process
        p = subprocess.Popen([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_run.py")],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=tempfile.gettempdir(), env=env,
                             user="pwuser", group="pwuser", extra_groups=[], text=True,
                             start_new_session=True)    # its own group with Playwright's driver (see browser_end)
        # all three are pipes, so always set
        stdin, stdout, stderr = (typing.cast(typing.IO[str], f) for f in (p.stdin, p.stdout, p.stderr))
        off: list[str] = []
        error_text: list[str] = []

        def progress():
            # in pieces: a page can make the browser print one line of any length, which would be read whole
            goes_on = False
            for z in iter(lambda: stderr.readline(LINE_READ), ""):
                rest, goes_on = goes_on, not z.endswith("\n")
                if rest:                              # of a line too long: left out
                    continue
                if not z.startswith("#"):
                    error_text.append(z.rstrip())
                    del error_text[:-40]
                if z.startswith("#I sandbox=") and not _BROWSER_INFO:
                    _BROWSER_INFO.append(1)
                    print("Import browser runs without root rights (pwuser), Chromium sandbox: %s" % ("on" if z.strip().endswith("1") else "off"), flush=True)
                if z.startswith("##") and not still:
                    try:
                        pr, t = z[2:].split(" ", 1)
                        report(int(pr), t.strip())
                    except ValueError:
                        pass

        def result():
            off.append(stdout.read(80 * 1024 * 1024))
        fs = [threading.Thread(target=progress, daemon=True), threading.Thread(target=result, daemon=True)]
        for f in fs:
            f.start()
        try:
            stdin.write(json.dumps({"url": url, "steps": steps, "still": still, "only_page": only_page, "language": language}))
            stdin.close()
            p.wait(timeout=300)
        except subprocess.TimeoutExpired:
            browser_end(p)
            raise RuntimeError(_("The page took too long (over 5 minutes).")) from None
        except OSError as e:                  # the script ended before it read the job (BrokenPipeError)
            browser_end(p)
            for f in fs:
                f.join(10)
            print("Import browser:\n" + "\n".join(error_text), flush=True)    # why it ended (it said so on stderr)
            raise RuntimeError(_("The import browser crashed.")) from e
        fs[1].join(10)
    try:
        a = json.loads((off or [""])[0] or "{}")
    except ValueError:
        a = {}
    if "locked" in a:
        raise Locked(a["locked"])
    if "ok" not in a:
        fs[0].join(10)                        # all it said on stderr belongs into the log
        if error_text:
            print("Import browser:\n" + "\n".join(error_text), flush=True)
        raise RuntimeError(a.get("error") or _("The import browser crashed."))
    r = a["ok"]
    def de(x):
        return base64.b64decode(x) if isinstance(x, str) else None

    if "image" in r:
        r["image"] = de(r["image"])
    if r.get("step_images"):
        r["step_images"] = [de(x) for x in r["step_images"]]
    return r


def page_load_direct(url, steps=None, still=False, only_page=False):
    """Load with Chromium (for pages that only show their recipe via JavaScript). No disguise:
    pages with bot protection (e.g. REWE, EDEKA) block it – then “Paste recipe text” remains."""
    from playwright.sync_api import Error as PlaywrightError, sync_playwright
    with BROWSER, sync_playwright() as pw:
        until = time.monotonic() + IMPORT_TIME      # from now on, not while waiting for the browser: page and pictures
        # The browser gets no credentials (HA token, AI key) – in case a page ever breaks out of it
        without = ("SUPERVISOR_TOKEN", "HASSIO_TOKEN", "GEMINI_KEY", "CLAUDE_KEY", "FOOODIE_PREFERENCES_KEY")
        # Every connection Chromium would make itself goes to a proxy that is not there (loopback included): what the
        # page loads is answered by _awake (ctx.route), which fetches checked public addresses itself – so a WebSocket or
        # WebTransport from a worker (the init scripts and route_web_socket do not reach workers, F5) goes nowhere
        kw = {"args": ["--disable-gpu", "--disable-quic", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
              "env": {k: v for k, v in os.environ.items() if k not in without},
              "proxy": {"server": NOWHERE, "bypass": "<-loopback>"}}
        if os.name == "posix" and os.geteuid() != 0:
            import sys
            try:
                b = pw.chromium.launch(chromium_sandbox=True, **kw)        # without root: with the Chromium sandbox if the kernel allows it
                print("#I sandbox=1", file=sys.stderr, flush=True)
            except PlaywrightError:
                b = pw.chromium.launch(**kw)
                print("#I sandbox=0", file=sys.stderr, flush=True)
        else:
            b = pw.chromium.launch(**kw)
        try:
            # accept_downloads=False: a page's downloads (a Blob of any size) must not fill /tmp (scan 2026-12-19 F8)
            ctx = b.new_context(locale="de-DE", timezone_id="Europe/Berlin", viewport={"width": 1366, "height": 900},
                                service_workers="block", accept_downloads=False)      # service workers bypassed the check
            # The page (and its JavaScript) must not reach anything in the local network: not the app itself, not HA,
            # not the Supervisor, no other devices – only public addresses
            moved = Moves()                        # the page's redirects: {address: checked next address} (_awake)
            ctx.route("**/*", lambda route: _awake(route, until, moved))
            ctx.route_web_socket(re.compile(r".*"), lambda ws: ws.close())      # never WebSockets (they bypassed the check)
            # SharedWorker: its requests are not routed through _awake (F9)
            ctx.add_init_script("delete window.WebTransport; delete window.RTCPeerConnection; delete window.webkitRTCPeerConnection;"
                                " delete window.SharedWorker;")
            if net.internal(url, until):
                raise _refused(url)
            p = ctx.new_page()
            moved.page = p
            if not still:
                report(15, _('Loading page …'))
            try:
                answer = p.goto(url, wait_until="domcontentloaded", timeout=45000)
            except PlaywrightError as e:          # e.g. net::ERR_NETWORK_CHANGED: try once more
                if "net::" not in str(e):
                    raise
                time.sleep(3)
                answer = p.goto(url, wait_until="domcontentloaded", timeout=45000)
            answer = _settle(p, moved, answer, until)            # the page redirected: the next, checked address
            for _round in range(ROUNDS):         # a page that keeps going on to redirecting addresses is read as it is
                try:
                    p.wait_for_load_state("networkidle", timeout=12000)
                except PlaywrightError:          # some pages keep loading forever
                    pass
                later = _settle(p, moved, answer, until)      # the page went on to an address that redirects, own chain
                if later is answer:
                    break
                answer = later                   # the page now shown gets its own wait before it is read
            title = p.title()[:1000]
            text = "".join(_texts([p.evaluate(PAGE_TEXT_JS)], 1, TEXTS_MAX))
            status = answer.status if answer else 0
            if status in (401, 402, 403, 429) or any(w in (title + " " + text[:600]).lower() for w in LOCK):
                raise Locked(_('The site blocks automatic downloads (bot protection). Please open the recipe in your own browser, select all, copy '
                               'and paste it under “Paste text”.'))
            if status >= 400:
                raise RuntimeError(_('Page not found (HTTP %d) – check the link.') % status)
            if not still:
                report(40, _('Reading recipe …'))
            # the recipe data and the address of the page it came from, read in one go: a page that goes on meanwhile
            # cannot lend its address (and later its step pictures) to the data of the page before
            final, blocks = p.eval_on_selector_all('script[type="application/ld+json"]',
                                                   "e => [location.href, e.slice(0, 50).map(x => (x.textContent || '').slice(0, 2000000))]")
            og = _texts(p.eval_on_selector_all('meta[property="og:image"]', "e => e.slice(0, 5).map(x => (x.content || '').slice(0, 8000))"), 5, URL_MAX)
            final = str(final)[:URL_MAX]
            r = off_jsonld(_texts(blocks, 50, 2000000))
            try:
                page = _small(p.evaluate(_as_json(HTML_RECIPE_JS)))
            except PlaywrightError:
                page = None
            if _split(p.url)[0] != _split(final)[0]:
                page, og = None, []              # the page went on meanwhile: its text and picture are not this recipe's
            if only_page:
                return {"page": page or {}}
            image_url = (r or {}).get("image_url") or (og[0] if og else None)
            # step pictures: for the steps from the recipe data or the page (or the stored ones when catching up)
            base = steps or ((r or {}).get("steps") if complete(r) else None) or (page or {}).get("steps") or []
            step_images = []
            if base:
                ld_pairs = list(zip((r or {}).get("steps") or [], (r or {}).get("step_image_urls") or [], strict=False))
                dom = None
                if sum(1 for _x, b in ld_pairs if b) < len(base):
                    try:
                        p.evaluate("window.scrollTo(0, document.body.scrollHeight)")   # pictures that only load when scrolling
                        p.wait_for_timeout(1200)
                        # the page may have gone on meanwhile (a redirect gets the empty page of _awake): pictures are
                        # read only from the recipe page that was read above (a #fragment of its own may change)
                        dom = _small(p.evaluate(_as_json(STEP_IMAGE_JS, True), base)) if _split(p.url)[0] == _split(final)[0] else None
                    except PlaywrightError:
                        dom = None
                urls = step_image_urls(base, ld_pairs, dom, image_url)
                if any(urls):
                    if not still:
                        report(46, _('Loading step pictures …'))
                    step_images = _step_images_load(ctx, urls, final, until)
            if still:
                return {"step_images": step_images, "steps_base": base}
            image = None
            if image_url:
                report(48, _('Loading picture …'))
                try:
                    image = net.fetch(image_url, _referer(final), timeout=20, max_bytes=15 * 1024 * 1024, until=until)[0]
                except (OSError, ValueError, http.client.HTTPException):
                    image = None
            return {"recipe": r, "text": text, "title": title, "image": image, "url": final, "page": page,
                    "step_images": step_images, "steps_base": base}
        finally:
            b.close()


_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def _ascii_lower(s):
    """Lower case with the same length: str.lower() makes “İ” two characters, and offsets in the lowered text would
    no longer fit the page (tag names are ASCII anyway)."""
    return s.translate(_ASCII_LOWER)


def tag_blocks(page, name, limit=50):
    """[(opening tag, content)] of <name …>…</name> – a linear scan, also on broken pages (a lazy regex like
    <script…>(.*?)</script> needs quadratic time on many unclosed tags)."""
    res: list[tuple[str, str]] = []
    low, pos, close = _ascii_lower(page), 0, "</" + name
    opening = re.compile(r"<%s\b[^<>]*>" % name, re.I)
    while len(res) < limit:
        m = opening.search(page, pos)
        if not m:
            break
        end = low.find(close, m.end())
        if end < 0:
            break
        res.append((m.group(0), page[m.end():end]))
        pos = end + len(close)
    return res


def ld_json_blocks(page, limit=50):
    return [b for t, b in tag_blocks(page, "script", 400) if re.search(r"application/ld\+json", t, re.I)][:limit]


def og_images(page):
    return [m for m in re.findall(r"<meta\b[^<>]*>", page[:3000000], re.I)[:2000]
            if re.search(r"(?:property|name)=[\"']og:image[\"']", m, re.I)]


_SKIP_BLOCK = re.compile(r"<(script|style|noscript|template|svg)\b[^<>]*>", re.I)


def _without_blocks(h):
    """Drop script/style/… blocks – linear (an unclosed block cuts off the rest)."""
    low, out, pos = _ascii_lower(h), [], 0
    while True:
        m = _SKIP_BLOCK.search(h, pos)
        if not m:
            out.append(h[pos:])
            break
        out.append(h[pos:m.start()])
        out.append(" ")
        end = low.find("</" + m.group(1).lower(), m.end())
        if end < 0:
            break
        gt = h.find(">", end)
        pos = gt + 1 if gt >= 0 else len(h)
    return "".join(out)


_CONTENT = re.compile(r"content=[\"']([^\"']+)[\"']", re.I)


def _html_text(h):
    """Visible text of an HTML page (rough, for the AI): no scripts, styles or tags."""
    h = _without_blocks(h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|section|article)>", "\n", h)
    t = html.unescape(re.sub(r"<[^<>]*>", " ", h))
    return "\n".join(z for z in (re.sub(r"[ \t\xa0]+", " ", x).strip() for x in t.splitlines()) if z)


# Text charsets a page may name; decoders like punycode/idna are quadratic (scan 2026-12-19 F13), others are no text
_CHARSETS = {"utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be", "ascii", "koi8-r",
             "koi8-u", "shift_jis", "euc_jp", "gbk", "gb2312", "gb18030", "big5", "euc_kr", "mac-roman", "big5hkscs",
             "euc_jis_2004", "euc_jisx0213", "shift_jis_2004", "shift_jisx0213", "johab", "hz", "tis-620", "ptcp154",
             "kz1048"}


def _charset(name):
    """The codec for a page's charset – only a known text charset, otherwise UTF-8."""
    import codecs
    try:
        c = codecs.lookup(name).name
    except LookupError:
        return "utf-8"
    # every code page (cp1252, cp932, cp949, cp950, cp874 …) is plain text, decoded in linear time
    return c if c in _CHARSETS or c.startswith(("iso8859-", "cp", "mac-", "iso2022_", "koi8-")) else "utf-8"


def not_loaded():
    return RuntimeError(
        _('The page could not be loaded (no answer, or the connection broke off) – please try again later.'))


def _refused(url: str) -> RuntimeError:
    """Why an address is not opened: it leads into the local network – or its name gave no address."""
    return not_loaded() if net.unanswered(url) else RuntimeError(_('Addresses in the local network are not imported.'))


def page_load_plain(url, steps=None, still=False, only_page=False):
    """Integration (no import browser): fetch the page as the server delivers it – through the network guard – and read
    the recipe data (schema.org JSON-LD), og:image and the text. Pages that only build their recipe with JavaScript
    are not found this way; then the bookmarklet or “Paste text” remain."""
    if net.internal(url):
        raise _refused(url)
    if only_page:
        return {"page": {}}              # subheadings come from the page's DOM – only the import browser sees that
    if not still:
        report(15, _('Loading page …'))
    import urllib.error
    until = time.monotonic() + IMPORT_TIME
    try:
        raw, field_type, final = net.fetch(url, {"Accept": "text/html,application/xhtml+xml"}, timeout=30, max_bytes=8 * 1024 * 1024,
                                           until=until)
    except urllib.error.HTTPError as e:
        if e.code in (401, 402, 403, 429):
            raise Locked(_('The site blocks automatic downloads (bot protection). Please open the recipe in your own browser, select all, '
                           'copy and paste it under “Paste text”.')) from None
        raise RuntimeError(_('Page not found (HTTP %d) – check the link.') % e.code) from None
    except net.Internal as e:                       # (a page that goes on to one)
        raise _refused(str(e)) from e
    except net.TooLarge as e:
        raise RuntimeError(_('The page is too large to be read – please copy the text of the recipe and paste it.')) from e
    except (OSError, ValueError, http.client.HTTPException) as e:
        print("Import %s: %s" % (url, e or type(e).__name__), flush=True)
        raise not_loaded() from e
    m = re.search(r"charset=([\w-]+)", field_type or "")
    page = raw.decode(_charset(m.group(1) if m else ""), "replace")
    t = tag_blocks(page, "title", 1)
    title = html.unescape(t[0][1][:500]).strip() if t else ""
    text = _html_text(page)
    if any(w in (title + " " + text[:600]).lower() for w in LOCK):
        raise Locked(_('The site blocks automatic downloads (bot protection). Please open the recipe in your own browser, select all, copy '
                       'and paste it under “Paste text”.'))
    if not still:
        report(40, _('Reading recipe …'))
    r = off_jsonld([b[:2000000] for b in ld_json_blocks(page)])
    og = [c.group(1) for c in (_CONTENT.search(x) for x in og_images(page)) if c]
    image_url = (r or {}).get("image_url") or (html.unescape(og[0]) if og else None)
    if image_url:
        try:
            image_url = urllib.parse.urljoin(final, image_url)
        except ValueError:                          # no address (“https://[…”): the recipe comes without its picture
            image_url = None
    base = steps or ((r or {}).get("steps") if complete(r) else None) or []
    step_images = []
    if base:
        ld_pairs = list(zip((r or {}).get("steps") or [], (r or {}).get("step_image_urls") or [], strict=False))
        urls = step_image_urls(base, ld_pairs, None, image_url)
        if any(urls):
            if not still:
                report(46, _('Loading step pictures …'))
            step_images = _step_images_load(None, urls, final, until)
    if still:
        return {"step_images": step_images, "steps_base": base}
    image = None
    if image_url:
        report(48, _('Loading picture …'))
        try:
            image = net.fetch(image_url, _referer(final), timeout=20, max_bytes=15 * 1024 * 1024, until=until)[0]
        except (OSError, ValueError, http.client.HTTPException):
            image = None
    return {"recipe": r, "text": text, "title": title, "image": image, "url": final, "page": None,
            "step_images": step_images, "steps_base": base}



_IMAGE_LOCK = threading.BoundedSemaphore(2)


def image_open(data, size=2400, least=0):
    """Open a picture without unpacking it at full size in memory (JPEG is read already scaled down). Other formats are
    decoded in full: at most read.FULL_DECODE_PIXELS (as for pictures to the AI, F31; a 60 MP PNG was 0.5 GB, F6).
    least: draft() makes no side smaller than this. What is refused: read.open_picture."""
    import read
    in_ = read.open_picture(data)
    in_.draft("RGB", read.draft_size(in_, size, least))
    # draft() makes a JPEG at most 8 times smaller: a 65535 x 915 one stays too large (scan 2026-12-19 F16)
    if in_.width * in_.height > read.FULL_DECODE_PIXELS:
        raise ValueError("image too large")
    return in_


def image_small(data, size, min_side=0):
    """A picture at most `size` px, upright and RGB: made smaller first, so turning and converting copy only the small
    one (not the full size two times over, F6). None if its shorter side is below min_side before it is made smaller."""
    import read
    in_ = image_open(data, size, min_side)          # draft() keeps every side at min_side or more: judged as sent
    if min(in_.size) < min_side:
        return None
    with read.damaged():
        in_.thumbnail((size, size))
        in_.load()                                  # thumbnail leaves a small picture undecoded
    return read.upright(in_).convert("RGB")


def picture_jpeg(data):
    """A picture as the JPEG of the size it would be stored in."""
    in_ = image_small(data, 1600)
    in_.thumbnail((1200, 1200))
    return _jpeg(in_, quality=90)


def image_save(rid, data):
    """Save the picture as JPEG (max. 1200 px) and a thumbnail of 480x360."""
    from PIL import ImageOps
    with PICTURES, _IMAGE_LOCK:              # both files as one; always in this order
        in_ = image_small(data, 1600)
        large = in_.copy()
        large.thumbnail((1200, 1200))
        # together: when a write fails, the recipe's own picture is still there with its small copy (Copilot)
        store_together([("%d_small.jpg" % rid, _jpeg(ImageOps.fit(in_, (480, 360)), quality=78)),
                         ("%d.jpg" % rid, _jpeg(large, quality=85))])


def image_add(rid, data):
    """A picture found later (PDF, Mealie), only for a recipe that is still there and still has none: one set or taken
    over meanwhile is never replaced (Copilot on #204). -> whether it was saved."""
    import db
    with PICTURES:
        r = db.one("SELECT image, picture_removed FROM recipes WHERE id=?", rid)
        if not r or r["image"] or r["picture_removed"]:             # (taken away by hand: it does not come back by itself)
            return False
        image_save(rid, data)
        db.run("UPDATE recipes SET image=1 WHERE id=?", rid)
    return True


PHOTO_TEXT_MIN = 20               # characters: less is no part of a recipe that was read from a photo
AI_TEXT_MIN = 150                 # characters: a shorter text is no recipe, no AI is asked


def _read_plain(text, own):
    """recipe_text.read() – not of a text or file longer than that looks at: what follows would be missing without a word. An AI
    reads it (and the hint says how far), or it becomes a draft, which keeps all of it."""
    return None if own and len(text) > recipe_text.TEXT_MAX else recipe_text.read(text)


def _off_source(r, text, title, own=False):
    """Complete or replace the structured data with the AI from the text. own: a text or file someone gave to be read, not a
    page with its comments below the recipe – the hint says when the AI did not get all of it."""
    if complete(r):
        return r, None
    if len(text or "") < AI_TEXT_MIN:
        raise RuntimeError(_('No recipe found (too little text).'))
    try:
        k = off_text_with_ai(text, (r or {}).get("title") or title, bool((r or {}).get("steps")))
        hint = _('Ingredients/steps read from the text by the AI (%s) – please check briefly.') % k["ai"]
        not_read = ["text"] if own and len(text) > AI_READS else []
    except RuntimeError as e:
        k = _read_plain(text, own)      # no AI could: the text itself, if it is laid out clearly
        if not k and not isinstance(e, ai.Unusable):
            raise                       # none answered, or there is no recipe: that says it already
        if not k:                       # what each AI did wrong is in the log
            raise RuntimeError(_('No AI could read the recipe from this text.')) from e
        k["title"] = title or k["title"]
        hint, not_read = _('Read without AI – please check briefly.'), []
    old = r or {}
    r = {"title": old.get("title") or k["title"] or _('Recipe without a name'),
         "ingredients": old.get("ingredients") if _enough(old.get("ingredients")) else k["ingredients"],
         "steps": old.get("steps") or k["steps"], "servings": old.get("servings") or k["servings"],
         "minutes": old.get("minutes"), "not_read": not_read}
    return r, hint


def title_clean(title):
    """“Spritzgebäck | Chefkoch”, “Spritzgebäck / Rezept / Seite” -> “Spritzgebäck”: page and site names after “ | ” or “ / ”
    (with spaces around – “1/2” or “Hack/Gemüse” stay). Only for new imports; saved titles are not touched."""
    t = re.sub(r"\s+", " ", str(title or "")).strip()
    first = re.split(r" [|/] ", t, maxsplit=1)[0].strip(" -–—·:")
    first = first if len(first) >= 3 else t
    # “… – dein neues Lieblingsrezept”, “… - so gelingt es”: advertising after a dash (“Pasta – mit Tomaten” stays)
    parts = re.split(r" [-–—] ", first)
    while len(parts) > 1 and _ADVERT.search(parts[-1].strip()):
        parts.pop()                    # only the advertising at the end (“Pasta – mit Tomaten – dein neues Lieblingsrezept”)
    cleaned = " – ".join(p.strip() for p in parts)
    return cleaned if len(cleaned) >= 2 else first          # “Ei – so gelingt es” -> “Ei”


_ADVERT = re.compile(r"lieblingsrezept|^(?:das|dein|mein|unser)?\s*(?:beste[ns]?|neues?|liebstes?|perfekte[ns]?)?\s*rezept\b|"
                     r"so gelingt|gelingt (?:immer|garantiert)|einfach (?:und|&) lecker|schnell (?:und|&) einfach|"
                     r"^(?:fertig )?in \d+ minuten|^(?:the )?best\b|recipe$|^(?:super )?easy\b|^quick (?:and|&) easy|favou?rite", re.I)


def import_recipe(url):
    """-> dict(title, ingredients, steps, servings, minutes, source, image(bytes|None), hint)."""
    report(5, _('Loading page …') if runtime.integration() else _('Starting browser …'))
    s = page_load(url)
    r, hint = s["recipe"], None
    h = s.get("page") or {}
    if not complete(r) and h.get("ingredients") and h.get("steps"):
        k = {"title": (r or {}).get("title") or h.get("title") or s["title"], "servings": (r or {}).get("servings"),
             "minutes": (r or {}).get("minutes"), "ingredients": [plain_text(z) for z in h["ingredients"] if plain_text(z)],
             "steps": steps_clean([plain_text(x) for x in h["steps"] if plain_text(x)])}
        if complete(k) and len(k["ingredients"]) >= 3:
            r, hint = k, _('Ingredients and steps read directly from the page – please check briefly.')
    r, hint2 = _off_source(r, s["text"], s["title"])
    hint = hint or hint2
    if h.get("ingredients"):      # recipe data know no subheadings – take them from the page
        r["ingredients"] = ingredients.groups_insert(r["ingredients"], [plain_text(z) for z in h["ingredients"] if plain_text(z)])
    # step pictures only if the steps are those of the page (not reworded by the AI)
    r["step_images"] = s.get("step_images") if s.get("steps_base") == r.get("steps") else None
    r["source"] = url
    r["image"] = s["image"]
    r["hint"] = hint
    return r


def image_load(url, until=None):
    """Fetch the recipe picture from the picture address (public picture servers); if that fails, go without a picture.
    Through the network guard: every redirect is checked, nothing in the local network; nothing after `until`."""
    try:
        data = net.fetch(url, timeout=15, max_bytes=10 * 1024 * 1024, until=until)[0]
        return data or None
    except (OSError, ValueError, http.client.HTTPException):
        return None


def off_pasted(text, url=None):
    """Recipe text pasted by the user, or the recipe data (JSON-LD) that the bookmarklet
    “To Fooodie” copied in the user's own browser (then with page address and picture)."""
    import db
    text = (text or "").strip()
    report(20, _('Reading text …'))
    r = off_jsonld([text]) if text.startswith(("{", "[")) else None
    if r and not r.get("title") and _enough(r.get("ingredients")) and r.get("steps"):
        r["title"] = _('Recipe without a name')         # all else is there, and no AI could find a name in the data either
    if r and not complete(r):                       # however long the data are: say what is missing in them
        raise RuntimeError(_('The recipe data contains no steps – please copy the text of the page and paste it.')
                           if _enough(r.get("ingredients")) else
                           _('The recipe data contains no list of ingredients – please copy the text of the page and paste it.'))
    if not url:
        m = re.match(r"^(https?://\S+)\s", text)
        url = db.source_web((r or {}).get("url")) or (db.source_web(m.group(1)) if m else None)      # (the data are anybody's: only a web address, one rule)
    image_url = (r or {}).get("image_url")
    until = time.monotonic() + IMPORT_TIME          # all its pictures together, not 21 × 6 hops × 60 s (F12)
    own = None if r else _read_plain(text, True)         # clear headings and lists: no AI needed
    if own and (own["title"] or len(text) < 150):        # an AI is asked only for a name that is missing
        r = own
        r["title"] = r["title"] or _('Recipe without a name')
        print(_('Recipe read without AI: %d ingredients, %d steps')
              % (_count(own["ingredients"]), len(own["steps"])), flush=True)
    if not r and len(text) < 150:                   # pasted text is read by the AI only: say so, not just “too little”
        raise RuntimeError(_('No recipe found: a pasted text is read by the AI and needs at least 150 characters.'))
    read_so = r
    r, hint = _off_source(read_so, text if not read_so else "", None, own=True)
    if own and read_so is own:
        hint = _('Read without AI – please check briefly.')
    r["source"] = url
    if image_url:
        report(85, _('Loading picture …'))
    r["image"] = image_load(image_url, until) if image_url else None
    if r.get("step_image_urls") and any(r["step_image_urls"]):          # bookmarklet: step pictures from the recipe data
        urls = step_image_urls(r["steps"], list(zip(r["steps"], r["step_image_urls"], strict=False)), None, image_url)
        r["step_images"] = _step_images_load(None, urls, url or "", until)          # 30 MB together, as from a link
    r["hint"] = hint or (_('Taken over via the bookmarklet.') if image_url or url else _('Taken over from pasted text.'))
    return r


IMAGE_PROMPT = (
    'The picture (or pictures) shows a page from a cookbook or a recipe.\n'
    'Copy the recipe. Answer ONLY with JSON:\n'
    '{"recipe_found": true or false, "title": "", "servings": null, "ingredients": [], "steps": []}\n'
    'Rules: Only copy what can be read – invent or add nothing. If no recipe can be recognised,\n'
    '"recipe_found": false. Ingredients with quantity and unit, one per entry. Steps in order, without numbers. Keep the language of '
    'the recipe.'
)


def _unreadable():
    return RuntimeError(_('This picture cannot be read (too large or in an unusual format) – please save it again as a normal JPEG and try once more.'))


def off_images_with_ai(image_paths, left_out=None, counted=False):
    """Second try: the image model reads the photo itself (if text recognition delivers too little).
    left_out: a list that gets the pictures that could not be opened or are too many. counted: this import counts for today already."""
    import read
    report(70, _('Image model is reading the photo …'))
    pictures = []
    for p in image_paths[:4]:
        try:
            pictures.append(read.jpeg_b64(p))
        except (ValueError, OSError):        # too large for the model (or unreadable): the other pictures are read
            if left_out is not None:
                left_out.append(p)
    if not pictures:
        raise _unreadable()
    if left_out is not None:
        left_out.extend(image_paths[4:])

    def usable(a):
        r = _answer(a)
        if not complete(r):             # “no recipe”, too: another model may read a photo this one cannot
            raise ai.Unusable(_('incomplete: %s') % _('%d ingredients, %d steps') % (
                _count((r or {}).get("ingredients")), len((r or {}).get("steps") or [])))
    try:
        with contextlib.nullcontext() if counted else _ai_day():
            res, source = ai.question_json(IMAGE_PROMPT, images=pictures, check=usable, change=_next_ai)
        usable(res)
    except ai.Unusable as e:
        raise RuntimeError(_('No AI could read a complete recipe from the picture.')) from e
    return _answer(res), ai.label(source)


def ocr_correction(z):
    """Typical text recognition errors in ingredients: “1,2 1 Brühe” -> “1,2 l Brühe”, “2ELÖl” -> “2 EL Öl”."""
    z = re.sub(r"^(\d+(?:[.,]\d+)?)\s+1\s+(?=[A-ZÄÖÜ])", r"\1 l ", z)
    z = re.sub(r"(\d)(EL|TL|kg|g|ml|l)(?=[A-ZÄÖÜ])", r"\1 \2 ", z)
    z = re.sub(r"\b(EL|TL)(?=[A-ZÄÖÜ])", r"\1 ", z)
    return re.sub(r"\s+", " ", z).strip()


def off_files(paths, url=None):
    """Like _from_files – afterwards no temporary files stay in /tmp."""
    import shutil
    away: list[str] = []
    try:
        return _off_files(paths, url, away)
    finally:
        for x in away:
            if os.path.isdir(x):
                shutil.rmtree(x, ignore_errors=True)
            else:
                try:
                    os.remove(x)
                except OSError:
                    pass


def _off_files(paths: list[str], url: str | None, away: list[str]) -> dict[str, typing.Any]:
    """Photos (cookbook) and/or PDFs -> recipe. First text recognition + AI, then the image model as a second try."""
    import read
    texts: list[str] = []
    images: list[str] = []
    photo: str | None = None
    pdf_photo: str | None = None
    empty = False                    # a photo without a text
    pages_missing = False            # a page of a PDF was not read
    only_text = False                # a PDF whose pages the image model does not get
    for i, p in enumerate(paths):
        step = _('page %d of %d') % (i + 1, len(paths)) if len(paths) > 1 else _('running')
        report(5 + int(40 * i / max(1, len(paths))), _('Text recognition %s …') % step)
        if read.is_pdf(p):
            with read.one_total(1.5):           # text and photo of a PDF count together
                t, pages = read.pdf_text(p)
                away.extend({os.path.dirname(x) for x in pages})
                if not pdf_photo:
                    pdf_photo = read.pdf_image(p)
                    if pdf_photo:
                        away.append(pdf_photo)
            if not getattr(t, "whole", True):
                pages_missing = True
            only_text = only_text or bool(t.strip()) and not pages
            texts.append(t)
            images += pages
        else:
            if read.ocr_available():          # without Tesseract (integration) the image model reads the photo
                try:
                    texts.append(read.ocr_image(p))
                    empty = empty or len(texts[-1].strip()) < PHOTO_TEXT_MIN
                except (ValueError, OSError, read.ToolFailed) as e:
                    if getattr(e, "errno", None) is not None:       # the system's own error (storage full), not the picture's
                        raise
                    raise _unreadable() from e
            images.append(p)
            photo = photo or p
    text = "\n\n".join(texts)
    # a photo with hardly a word on it, or pictures nobody read (integration): the text is that of the others
    pictures_missing = empty or bool(images) and not read.ocr_available()
    try:
        r, _hint = _off_source(None, text, None, own=True)
        hint = _('Read by text recognition – please check briefly.')
        pictures_missing = pictures_missing and bool(photo or not pages_missing)      # (pages of the PDF: said once)
    except AiEnough:
        raise
    except RuntimeError as e:
        if not images and pages_missing and len(text) < AI_TEXT_MIN:
            raise RuntimeError(
                _('The pages of this PDF are pictures that cannot be read here – please send them as photos.')) from e
        if not images:
            raise RuntimeError(_('No recipe found in the PDF: %s') % e) from e
        left_out: list[str] = []
        r, source = off_images_with_ai(images, left_out, counted=len(text) >= AI_TEXT_MIN and not isinstance(e, ai.NoAnswer))     # its text was with the AI
        hint = (_('Text recognition was not enough – the image model (%s) read the photo. Please check carefully, reading errors are possible.') % source)
        if only_text:
            pages_missing = True
        pictures_missing = bool(left_out)
    r["not_read"] = [*r.get("not_read", []), *["pages"] * pages_missing, *["pictures"] * pictures_missing]
    r["ingredients"] = [ocr_correction(z) for z in r["ingredients"]]
    r["source"] = url
    r["hint"] = hint
    r["image"] = None
    first = photo or pdf_photo
    if first:
        r["image"] = pathlib.Path(first).read_bytes()
    elif images:
        r["image"] = pathlib.Path(images[0]).read_bytes()
    elif any(read.is_pdf(p) and read.pdf_photo_left(p) for p in paths):
        r["hint"] += " " + _("The photo in the PDF could not be taken over – you can add one yourself.")
    return r
