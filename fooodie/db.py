# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""SQLite database of the service (one file under /data)."""
import contextlib
import datetime as dt
import json
import os
import re
import sqlite3
import threading
import time
from collections.abc import Iterable, Iterator
from typing import Any
from urllib.parse import urlsplit

import kept
import migrate
import runtime

PATH = runtime.get("FOOODIE_DB", "/data/fooodie.db")
COPY_SUFFIX = ".before-rebuild"      # the copy made before tables are built again (_numbers_once) …
COPY_DAYS = 30                       # … and how long it is kept
NUMBERS_GAP = 1000                   # left free at the rebuild: rows deleted before it, which a page may still show
# tables whose rows are picked by number on a page that may be old, and the columns of others that name such a row
NUMBERS_ONCE: dict[str, tuple[tuple[str, str], ...]] = {
    "suggestions": (("votes", "suggestion_id"),), "preferences": (), "stock": (), "comments": (),
    "filter": (("recipe_tags", "filter_id"),), "activities": (), "api_keys": ()}
_lock = threading.RLock()
_con = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS recipes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, source TEXT, image INTEGER DEFAULT 0, servings INTEGER,
  minutes INTEGER, ingredients TEXT DEFAULT '[]', steps TEXT DEFAULT '[]',
  status TEXT DEFAULT 'ok',            -- ok | preview | without_source | import_error
  origin TEXT, hint TEXT, created REAL, mealie_slug TEXT
);
CREATE TABLE IF NOT EXISTS ratings (recipe_id INTEGER, who TEXT, date TEXT, stars INTEGER, ts REAL,
                                        PRIMARY KEY (recipe_id, who, date));
-- the last rating of each open page and its number there (preferences.py). Temporary: gone when Fooodie ends, as is
-- every request still on its way
CREATE TEMP TABLE IF NOT EXISTS rated (who TEXT, recipe_id INTEGER, date TEXT, page TEXT, number INTEGER,
                                       PRIMARY KEY (who, recipe_id, date, page));
CREATE TABLE IF NOT EXISTS preferences (id INTEGER PRIMARY KEY AUTOINCREMENT, who TEXT, kind TEXT,
                                        value TEXT, ts REAL);   -- value encrypted
CREATE TABLE IF NOT EXISTS reminded (kind TEXT, date TEXT, PRIMARY KEY (kind, date));
CREATE TABLE IF NOT EXISTS bought (name TEXT PRIMARY KEY, amount REAL, unit TEXT, day TEXT, until TEXT);
CREATE TABLE IF NOT EXISTS list_open (text TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS list_skip (text TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS list_done (text TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS scan_recent (ingredient TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS left_out (date TEXT, recipe_id INTEGER, name TEXT, PRIMARY KEY (date, recipe_id, name));
CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, date TEXT NOT NULL, kind TEXT NOT NULL, recipe_id INTEGER,
                                   text TEXT, who TEXT, ts REAL);   -- menu: starter, side, dessert for the day's dish
CREATE TABLE IF NOT EXISTS activities (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, emoji TEXT,
                                         recipe_id INTEGER, frequency REAL DEFAULT 0, weekdays TEXT,
                                         position INTEGER);   -- leftovers, eating out …
CREATE TABLE IF NOT EXISTS ingredient_line_cache (raw TEXT, language TEXT, new TEXT, ts REAL, PRIMARY KEY (raw, language));
CREATE TABLE IF NOT EXISTS remembered (who TEXT, name TEXT, value TEXT, PRIMARY KEY (who, name));
CREATE TABLE IF NOT EXISTS api_keys (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, hash TEXT UNIQUE, who TEXT, permission TEXT, created REAL,
  last_used REAL, fast TEXT, device TEXT
);
CREATE TABLE IF NOT EXISTS polls (
  id INTEGER PRIMARY KEY, author TEXT, start TEXT, end_date TEXT, ts REAL
);
CREATE TABLE IF NOT EXISTS plans (
  id INTEGER PRIMARY KEY, kind TEXT, author TEXT, start TEXT, end_date TEXT, ts REAL
);
CREATE TABLE IF NOT EXISTS suggestions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, recipe_id INTEGER NOT NULL, author TEXT, ts REAL,
  source TEXT,                         -- manual | ai | plan | change | mealie | voice | search
  plan_id INTEGER, note TEXT
);
CREATE TABLE IF NOT EXISTS votes (
  suggestion_id INTEGER, who TEXT, value TEXT, ts REAL, PRIMARY KEY (suggestion_id, who)
);
CREATE TABLE IF NOT EXISTS approvals (
  plan_id INTEGER, who TEXT, ts REAL, PRIMARY KEY (plan_id, who)
);
CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS section_memory (name TEXT PRIMARY KEY, section TEXT);
-- when the AI was asked for it; a table of its own, so that an older version can still write section_memory
CREATE TABLE IF NOT EXISTS section_asked (name TEXT PRIMARY KEY, ts REAL);
CREATE TABLE IF NOT EXISTS shopped (date TEXT, recipe_id INTEGER, ts REAL, PRIMARY KEY (date, recipe_id));
-- shopping at retailers: what went into which retailer's cart (sent once, not again unless asked)
CREATE TABLE IF NOT EXISTS retailer_sent (item TEXT, retailer TEXT, ts REAL, PRIMARY KEY (item, retailer));
-- kitchen timers: kept with their end time, so they survive closing cooking mode, a restart and a crash (timers.py)
CREATE TABLE IF NOT EXISTS timers (
  id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT, recipe_id INTEGER, step INTEGER, who TEXT, seconds REAL, end_ts REAL NOT NULL,
  rang REAL, stopped REAL, created REAL, every REAL, times INTEGER, remind TEXT, series INTEGER
);
CREATE TABLE IF NOT EXISTS comments (
  id INTEGER PRIMARY KEY AUTOINCREMENT, recipe_id INTEGER NOT NULL, who TEXT, text TEXT NOT NULL, step INTEGER, ts REAL
);
CREATE TABLE IF NOT EXISTS learn_log (id INTEGER PRIMARY KEY, ts REAL, date TEXT, recipe_id INTEGER, kind TEXT, who TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS filter (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT,
                                   rule TEXT, group_name TEXT, position INTEGER, preselected INTEGER DEFAULT 0,
                                   changed REAL, rule_old TEXT);
CREATE TABLE IF NOT EXISTS recipe_tags (recipe_id INTEGER, filter_id INTEGER, fits INTEGER, source TEXT, ts REAL,
                                        PRIMARY KEY (recipe_id, filter_id));
-- “fresh shortly before”: fresh lines of a meal held back from the list until a few days before it (shopping.py)
-- lang: the list language the name was split in (the job splits the recipe in it again, not in the app's default)
CREATE TABLE IF NOT EXISTS fresh_later (date TEXT, recipe_id INTEGER, name TEXT, title TEXT, ts REAL, lang TEXT,
                                        PRIMARY KEY (date, recipe_id, name));
-- “whole day at home”: everything for the day's meals is there, the shopping list leaves the day out (shopping.py)
CREATE TABLE IF NOT EXISTS home_days (date TEXT PRIMARY KEY, what TEXT, who TEXT, ts REAL);   -- what: the meals marked
CREATE TABLE IF NOT EXISTS imports (
  id INTEGER PRIMARY KEY, url TEXT, who TEXT, status TEXT, recipe_id INTEGER, error TEXT, ts REAL, auto INTEGER DEFAULT 0,
  text TEXT
);
-- 0.9.3: the plan, week and recipe views look these up on every load
CREATE INDEX IF NOT EXISTS suggestions_date ON suggestions (date);
CREATE INDEX IF NOT EXISTS suggestions_plan ON suggestions (plan_id);
CREATE INDEX IF NOT EXISTS courses_date ON courses (date);
CREATE INDEX IF NOT EXISTS ratings_who ON ratings (who, date);
CREATE INDEX IF NOT EXISTS activities_recipe ON activities (recipe_id);
CREATE INDEX IF NOT EXISTS comments_recipe ON comments (recipe_id);
CREATE INDEX IF NOT EXISTS imports_status ON imports (status);
CREATE INDEX IF NOT EXISTS recipes_status ON recipes (status);
"""


def con():
    if _con is not None:
        return _con
    with _lock:                 # two threads at the start: one opens and migrates, the other takes that connection
        return _con or _open()


def _open():
    global _con
    os.makedirs(os.path.dirname(PATH) or ".", exist_ok=True)
    c = sqlite3.connect(PATH, check_same_thread=False, isolation_level=None)
    try:
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        migrate.database(c, PATH)
        c.executescript(SCHEMA)
        _upgrade(c)
        migrate.old_key_hashes(c)
    except BaseException:
        # kept only once it is up to date: after a failed start (database busy, disk full) the next call starts
        # again, instead of going on with a connection that may still hold an open transaction
        c.close()
        raise
    _con = c
    return c


def _upgrade(c):
    """Columns added after version 1.0.0."""
    columns = {r[1] for r in c.execute("PRAGMA table_info(timers)")}
    for s, kind in (("every", "REAL"), ("times", "INTEGER"), ("remind", "TEXT"), ("series", "INTEGER")):   # 0.9.3.3: own timers (repeat, push)
        if s not in columns:
            c.execute("ALTER TABLE timers ADD COLUMN %s %s" % (s, kind))
    # sections remembered by an older version: asked again some day, counted from now
    c.execute("INSERT OR IGNORE INTO section_asked SELECT name, ? FROM section_memory", (time.time(),))
    columns = {r[1] for r in c.execute("PRAGMA table_info(imports)")}
    if "text" not in columns:
        c.execute("ALTER TABLE imports ADD COLUMN text TEXT")
    if "fixed" not in {r[1] for r in c.execute("PRAGMA table_info(suggestions)")}:      # 1.8.0: fixed by an admin
        c.execute("ALTER TABLE suggestions ADD COLUMN fixed TEXT")
    if "step_images" not in {r[1] for r in c.execute("PRAGMA table_info(recipes)")}:   # 1.10.0: pictures per step
        c.execute("ALTER TABLE recipes ADD COLUMN step_images TEXT")   # NULL = not checked yet, "[]" = none
    if "only" not in {r[1] for r in c.execute("PRAGMA table_info(polls)")}:     # 1.9.1: test for one person only
        c.execute("ALTER TABLE polls ADD COLUMN only TEXT")
    columns = {r[1] for r in c.execute("PRAGMA table_info(recipes)")}
    for s in ("kind", "effort", "cost", "classification"):        # 1.16.0: classification for the AI plan
        if s not in columns:
            c.execute("ALTER TABLE recipes ADD COLUMN %s TEXT" % s)   # classification: rule | ai | manual | search
    if "groups_checked" not in columns:                       # 1.17.0: subheadings fetched from the source
        c.execute("ALTER TABLE recipes ADD COLUMN groups_checked INTEGER")
    if "ingredients_before" not in columns:                   # 0.9.3.4: the list before headings were fetched for it
        c.execute("ALTER TABLE recipes ADD COLUMN ingredients_before TEXT")
    if "groups_tried" not in columns:                         # 0.9.3.4: when its page could not be reached last
        c.execute("ALTER TABLE recipes ADD COLUMN groups_tried REAL")
    if "picture_order" not in columns:                        # 0.9.3.4: what the picture AI is told to paint
        c.execute("ALTER TABLE recipes ADD COLUMN picture_order TEXT")
    if "picture_removed" not in columns:                      # 0.9.3.4: taken away by hand – none is added by itself
        c.execute("ALTER TABLE recipes ADD COLUMN picture_removed INTEGER")
    # read_partly: what an import could not read (PARTS_NOT_READ), None: nothing known. The ingredients count as
    # incomplete until a person has compared them with the original
    for s, kind in (("read_partly", "TEXT"), ("compared_by", "TEXT"), ("compared_at", "REAL")):
        if s not in columns:
            c.execute("ALTER TABLE recipes ADD COLUMN %s %s" % (s, kind))
    if c.execute("PRAGMA user_version").fetchone()[0] < 1:
        # pasted text and bookmarklet data saved before origin "pasted" existed: their address is what the page said, not
        # one Fooodie loaded – such a recipe never shares an AI request either (scan 2026-12-19 F23). Once only: an
        # import row moved by preferences.merge later must not mark the recipe it was merged into
        c.execute("""UPDATE recipes SET origin='pasted' WHERE origin='import' AND id IN
                     (SELECT recipe_id FROM imports WHERE recipe_id IS NOT NULL AND COALESCE(text, '')<>'')""")
        c.execute("PRAGMA user_version = 1")
    # rating days written in another form before the date check ("2026-W51-7", "20261220"): one form now, so such a
    # rating can still be changed or taken back (scan 2026-12-19 F15)
    _migrate_once(c, 2, "rating_days", _rating_days)
    # recipe ids are never handed out twice (scan 2026-12-19 F24, follow-up)
    _migrate_once(c, 3, "recipe_ids", _recipe_ids)
    # every start, not once: a NAS share that was offline at the migration counts as soon as it is back
    _counter_above(c, "recipes", _image_ids())
    _numbers_once(c)
    # the last course id given counts from the first start on, also when that course goes before a new one comes (plan._course_id)
    c.execute("""INSERT OR IGNORE INTO remembered SELECT '_system', 'course_last_id', CAST(m AS TEXT)
                 FROM (SELECT MAX(id) AS m FROM courses) WHERE m IS NOT NULL""")
    # courses of a recipe that is gone (older versions left them behind): before version 3 recipe ids were used again,
    # such a course would come back as another recipe (scan 2026-12-19 F24)
    c.execute("DELETE FROM courses WHERE recipe_id IS NOT NULL AND recipe_id NOT IN (SELECT id FROM recipes)")
    # shopping marks of courses that are gone (removed with a recipe, or by an older version): nothing points at them
    for table in ("shopped", "fresh_later", "left_out"):
        c.execute("DELETE FROM %s WHERE recipe_id<0 AND -recipe_id NOT IN (SELECT id FROM courses)" % table)
    if "fast" not in {r[1] for r in c.execute("PRAGMA table_info(api_keys)")}:     # 0.9.2: cheap key lookup (keys.lookup)
        c.execute("ALTER TABLE api_keys ADD COLUMN fast TEXT")
    c.execute("CREATE INDEX IF NOT EXISTS api_keys_fast ON api_keys (fast)")
    if "device" not in {r[1] for r in c.execute("PRAGMA table_info(api_keys)")}:   # 0.9.2: one key per device
        c.execute("ALTER TABLE api_keys ADD COLUMN device TEXT")


@contextlib.contextmanager
def _as_one(c: sqlite3.Connection, name: str) -> Iterator[None]:
    """What is done inside counts as a whole or not at all (a savepoint: inside a transaction, too)."""
    c.execute("SAVEPOINT " + name)
    try:
        yield
        c.execute("RELEASE " + name)      # in here: a failed commit is rolled back, not left open
    except BaseException:
        if c.in_transaction:          # SQLite may already have rolled back after some errors (disk full, I/O)
            c.execute("ROLLBACK TO " + name)
            c.execute("RELEASE " + name)
        raise


def _migrate_once(c, version, name, work):
    """Run work(c) once and set user_version to version – all or nothing, so a crash halfway changes nothing and the
    next start tries again."""
    if c.execute("PRAGMA user_version").fetchone()[0] >= version:
        return
    with _as_one(c, name):
        work(c)
        c.execute("PRAGMA user_version = %d" % version)


def _rating_days(c):
    """Of two rows for the same day the newer one stays. Text that is no day at all is left as it is."""
    for rid, who, day, stars, ts in c.execute("SELECT recipe_id, who, date, stars, ts FROM ratings").fetchall():
        try:
            iso = dt.date.fromisoformat(str(day)).isoformat()
        except ValueError:
            continue
        if iso != day:
            # IS: a row of an old table without person or recipe is found as well (= never matches NULL); such a key
            # may even be there twice already: the newest of them counts
            n, newest = c.execute("SELECT COUNT(*), MAX(COALESCE(ts, 0)) FROM ratings WHERE recipe_id IS ? AND "
                                  "who IS ? AND date=?", (rid, who, iso)).fetchone()
            if not n or newest < (ts or 0):
                # removed first, not replaced: a key with NULL in it never conflicts, REPLACE would add a row
                c.execute("DELETE FROM ratings WHERE recipe_id IS ? AND who IS ? AND date=?", (rid, who, iso))
                c.execute("INSERT INTO ratings VALUES (?,?,?,?,?)", (rid, who, iso, stars, ts))
            c.execute("DELETE FROM ratings WHERE recipe_id IS ? AND who IS ? AND date=?", (rid, who, day))


def _numbers_kept(c: sqlite3.Connection, table: str) -> bool:
    """Does this table never give a number twice?"""
    sql = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()[0]
    return "AUTOINCREMENT" in sql.upper()


def _keep_numbers(c: sqlite3.Connection, table: str) -> None:
    """Build a table again with AUTOINCREMENT: same columns, rows, indexes and UNIQUE."""
    new = table + "_new"
    columns = c.execute("PRAGMA table_info(%s)" % table).fetchall()
    parts = []
    for _cid, name, kind, notnull, default, key in columns:
        # a default in brackets: table_info gives "1+1" for DEFAULT (1+1), which alone would be no valid default
        parts.append('"%s" %s%s%s%s' % (name, kind, " PRIMARY KEY AUTOINCREMENT" if key else "",
                                       " NOT NULL" if notnull else "",
                                       " DEFAULT (%s)" % default if default is not None else ""))
    for _seq, index, _unique, origin, _partial in c.execute("PRAGMA index_list(%s)" % table).fetchall():
        if origin == "u":              # UNIQUE in the table itself: no CREATE INDEX to repeat below
            parts.append("UNIQUE (%s)" % ", ".join('"%s"' % r[2] for r in c.execute('PRAGMA index_info("%s")' % index)))
    names = ", ".join('"%s"' % r[1] for r in columns)
    c.execute("CREATE TABLE %s (%s)" % (new, ", ".join(parts)))
    c.execute("INSERT INTO %s (%s) SELECT %s FROM %s" % (new, names, names, table))
    # the old table goes only once the new one holds every row; any error up to the end brings it back (_as_one)
    had, has = (c.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in (table, new))
    if had != has:
        raise sqlite3.DatabaseError("%d of %d %s copied" % (has, had, table))
    indexes = [r[0] for r in c.execute("SELECT sql FROM sqlite_master WHERE type='index' AND tbl_name=? "
                                       "AND sql IS NOT NULL", (table,)).fetchall()]
    c.execute("DROP TABLE " + table)
    # legacy: a view or trigger naming the table is not checked (and fails) while it is briefly missing
    c.execute("PRAGMA legacy_alter_table = ON")
    try:
        c.execute("ALTER TABLE %s RENAME TO %s" % (new, table))
    finally:
        c.execute("PRAGMA legacy_alter_table = OFF")
    for sql in indexes:
        c.execute(sql)


def _recipe_ids(c):
    """Without AUTOINCREMENT SQLite gives a new recipe the id of the newest deleted one – and with it every plan day,
    vote, tag, timer, import or log entry still pointing at that id. The table is built again with AUTOINCREMENT, and
    its counter starts above every recipe id still named in a recipe_id column (and, at every start, in a picture's
    file name): such history stays as it is (learning reads it), it just never names another recipe."""
    if not _numbers_kept(c, "recipes"):
        _keep_numbers(c, "recipes")
    high = c.execute("SELECT COALESCE(MAX(id), 0) FROM recipes").fetchone()[0]
    for (table,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        if "recipe_id" in {r[1] for r in c.execute('PRAGMA table_info("%s")' % table)}:
            n = c.execute('SELECT MAX(recipe_id) FROM "%s" WHERE typeof(recipe_id)=\'integer\'' % table).fetchone()[0]
            high = max(high, n or 0)
    _counter_above(c, "recipes", [high])


def _counter_above(c: sqlite3.Connection, table: str, ids: Iterable[int]) -> None:
    """New rows of this table get ids above all of these (the counter never goes down)."""
    high = max(ids, default=0)
    if not c.execute("UPDATE sqlite_sequence SET seq=MAX(seq, ?) WHERE name=?", (high, table)).rowcount:
        c.execute("INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", (table, high))


def _numbers_once(c: sqlite3.Connection) -> None:
    """A new row of NUMBERS_ONCE never gets the id of a deleted one: a page still open would change the new one instead,
    such as delete an allergy it does not even show. Built again as the recipes were, all at once, but the app must not
    stay closed for it: without a copy of the database, or after an error, everything stays as it was and the next
    start tries again. So this is decided by the tables themselves, not by user_version."""
    path = c.execute("PRAGMA database_list").fetchone()[2]                  # empty: in memory (tests)
    # stock is only there once the pantry was set up
    there = {name for name, in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    old = [table for table in NUMBERS_ONCE if table in there and not _numbers_kept(c, table)]
    part = path + COPY_SUFFIX + ".part"
    if old:
        try:
            if path:
                _copy_made(c, part)
            with _as_one(c, "numbers_once"):
                for table in old:
                    _keep_numbers(c, table)
                    for named_in, column in ((table, "id"), *NUMBERS_ONCE[table]):
                        high = "SELECT MAX(%s) FROM %s WHERE typeof(%s)='integer'" % (column, named_in, column)
                        _counter_above(c, table, [(c.execute(high).fetchone()[0] or 0) + NUMBERS_GAP])
        except (OSError, sqlite3.Error, MemoryError) as e:       # the app starts with the table as it was
            if c.in_transaction:          # not even undone: what is entered from now on would never be stored
                raise
            with contextlib.suppress(OSError):
                os.remove(part)          # nothing was changed: the copy would only take up the space
            print("Database: some tables are built again at the next start (%s)" % e, flush=True)
            return
    if path and os.path.exists(part):
        # Only now it replaces the copy of an earlier rebuild, which is still needed after an error. The rebuild began
        # once this one was whole: if the start is cut off here, or this fails, the next start does it.
        try:
            os.replace(part, path + COPY_SUFFIX)
            print("Database copied to " + path + COPY_SUFFIX, flush=True)
        except OSError as e:
            print("The copy of the database stays at %s until the next start (%s)" % (part, e), flush=True)


def _copy_made(c: sqlite3.Connection, target: str) -> None:
    """A whole, readable copy of the database at target, or an error."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(target)                          # from a start that was cut off; its space may be the one missing
    if not room_for_copy(c.execute("PRAGMA database_list").fetchone()[2]):
        raise OSError("not enough free space for a copy of the database")
    with contextlib.closing(sqlite3.connect(target)) as copy:
        c.backup(copy)
        state = copy.execute("PRAGMA quick_check").fetchone()[0]
    if state != "ok":
        raise sqlite3.DatabaseError("copy: " + state)


def room_for_copy(path: str) -> bool:
    """Is there room for a copy of this database, with enough left for everything else?"""
    import recipe_import          # late: it imports this module
    size = sum(os.path.getsize(p) for p in (path, path + "-wal") if os.path.isfile(p))
    free = recipe_import.free_mb(os.path.dirname(os.path.abspath(path)))
    return bool(free * 1024 * 1024 >= 2 * size + 64 * 1024 * 1024)


def old_copy_away() -> None:
    """The copy made before the rebuild holds the same names and allergies as the database: gone once it is old."""
    copy = one("PRAGMA database_list")["file"] + COPY_SUFFIX     # as it was named: PATH may be a link to the file
    for name in (copy, copy + ".part"):                          # .part: it could not get its name yet
        with contextlib.suppress(FileNotFoundError):
            if os.path.getmtime(name) < time.time() - COPY_DAYS * 86400:
                os.remove(name)


def _image_ids():
    """Recipe ids in the names of picture files (<id>.jpg, <id>_small.jpg, <id>_s<step>.jpg): a deleted recipe's pictures
    stay when its folder could not be reached (NAS offline) – a new recipe must not take them over."""
    import recipe_import          # late: it imports this module
    found = []
    for folder in (recipe_import.IMAGES, recipe_import.nas_images()):
        try:
            names = os.listdir(folder) if folder else []
        except OSError:
            names = []
        # at most 9 digits: others can write the NAS share, a huge number must not break the start or use up the ids
        found += [int(m.group(1)) for m in map(re.compile(r"(\d{1,9})(?:_[a-z0-9]+)?\.jpg").fullmatch, names) if m]
    return found


def reconnect(path):
    """For tests: use another file (or ':memory:')."""
    global _con, PATH
    with _lock:
        if _con:
            _con.close()
        _con, PATH = None, path
        if path == ":memory:":
            _con = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
            _con.row_factory = sqlite3.Row
            _con.executescript(SCHEMA)
            _upgrade(_con)


def rows(sql, *a):
    with _lock:
        return [dict(r) for r in con().execute(sql, a).fetchall()]


def one(sql, *a):
    r = rows(sql, *a)
    return r[0] if r else None


def run(sql, *a):
    """One statement; the id of the row it inserted (lastrowid) – for UPDATE/DELETE use changed()."""
    with _lock:
        return con().execute(sql, a).lastrowid


def changed(sql, *a):
    """One UPDATE or DELETE; how many rows it changed (rowcount)."""
    with _lock:
        return con().execute(sql, a).rowcount


@contextlib.contextmanager
def transaction():
    """Several statements as one: all are stored or none (an error rolls back everything). Yields run(sql, *a);
    db.run, db.rows … inside the with block belong to it as well."""
    with _lock:
        c = con()
        c.execute("BEGIN IMMEDIATE")
        try:
            yield lambda sql, *a: c.execute(sql, a).lastrowid
            c.execute("COMMIT")
        except BaseException:
            if c.in_transaction:          # SQLite may already have rolled back after some errors
                c.execute("ROLLBACK")
            raise


def step_keep(r):
    """Stored steps of a recipe with a picture: they stay steps of their own when shown (also a “Tipp:” one) – one place
    for card, print and voice, so all count the steps alike. Notes do not count: adding or deleting one must not shift
    the steps of a cooking session (a note on a tip step stays in the recipe's list of notes)."""
    return {i for i, v in enumerate(r.get("step_images") or []) if v}


# lists and steps without brand names, by the stored text: the plan reads the same recipe for every day (scan 2026-12-23 F36)
_plain = kept.Kept(8_000_000)


def _without_brands(ingredients_, steps):
    """The stored ingredients and steps (JSON) without brand names, in the recipe's own language."""
    import brands
    import ingredients as _z
    # as save_recipe keeps them: a line stored longer before (headings fetched later, F8) costs no more when read
    lines = [str(x)[:_z.LINE_MAX] for x in json.loads(ingredients_ or "[]")][:_z.LINES_MAX]
    language = brands.language_of(lines)        # unsure: product brands stay (shop names still go)
    lines = [brands.plain(x, language) for x in lines]
    keep = brands.kept(lines)
    return lines, [brands.plain(x, language, prose=True, keep=keep) if isinstance(x, str) else x for x in json.loads(steps or "[]")]


# why the ingredients of an import may be incomplete (stored as these keys): only a part of a long text, of the pages of
# a PDF or of the pictures was read, or the recipe is longer than save_recipe keeps
PARTS_NOT_READ = ("text", "pages", "pictures", "length")


def compared(rid: int) -> dict[str, Any] | None:
    """Who compared a partly read recipe with its original, and when; None: nobody (or it was read completely)."""
    r = one("SELECT compared_by who, compared_at ts FROM recipes WHERE id=? AND compared_at IS NOT NULL", rid)
    return r and dict(r)


def compared_now(rid: int, who: str, seen: Any) -> bool:
    """A person says that the ingredients they saw are complete; the first one stays. -> False: others are stored."""
    with transaction():
        r = recipe(rid)
        if not r or r["ingredients"] != seen:
            return False
        run("UPDATE recipes SET compared_by=?, compared_at=? "
            "WHERE id=? AND read_partly IS NOT NULL AND compared_at IS NULL", who, time.time(), rid)
        return True


def recipe(rid, full=True):
    import ingredients            # brand names out (also recipes saved before 0.9.3.2)
    r = one("SELECT * FROM recipes WHERE id=?", rid)
    if r:
        for own in ("groups_tried", "picture_order", "picture_removed"):
            r.pop(own, None)
        # what was not read, as long as nobody has compared it; who did is told by compared() only
        _by, at, partly = r.pop("compared_by"), r.pop("compared_at"), r["read_partly"]
        r["read_partly"] = partly.split(",") if partly and at is None else []
        r["source_text"] = source_stored(r["source"])                # the card shows this as text (a link only for http/https)
        r["source"] = source_web(r["source"])                        # every other client gets only a safe web value (old data too)
        r["headings_undo"] = _headings_undoable(r["ingredients"], r.pop("ingredients_before", None))
        stored = r["ingredients"], r["steps"]
        lines, steps = _plain.get((*stored, ingredients.list_language()), sum(len(x or "") for x in stored),
                                  lambda: _without_brands(*stored))
        r["ingredients"], r["steps"] = list(lines), list(steps)         # copies: callers change them
        r["step_images"] = json.loads(r["step_images"]) if r.get("step_images") else []
        if not full:
            r.pop("steps")
    return r


def _headings_undoable(now, before):
    """Is the list still the one of before with nothing but other headings? Then the old one can come back unharmed."""
    if not before or now == before:
        return False
    import ingredients
    lines, lines_before = ([z for z in json.loads(x or "[]") if not ingredients.is_heading(z)] for x in (now, before))
    return lines == lines_before


def headings_undo(rid):
    """Put back the ingredients as they were before headings were fetched. -> False if they were changed since."""
    with transaction():
        r = one("SELECT ingredients, ingredients_before FROM recipes WHERE id=?", rid)
        if not r or not _headings_undoable(r["ingredients"], r["ingredients_before"]):
            return False
        run("UPDATE recipes SET ingredients=ingredients_before, ingredients_before=NULL, groups_checked=3 WHERE id=?", rid)
        return True


def text_list(x, count, length):
    """Force a list of texts and limit it (protects against huge or broken recipes)."""
    if not isinstance(x, (list, tuple)):
        return []
    return [str(t)[:length] for t in x if t is not None and str(t).strip()][:count]


def too_long(lines: list[Any], steps: list[Any]) -> bool:
    """Would save_recipe leave out a part of these ingredients or steps?"""
    import ingredients as _z
    return (len(lines) > _z.LINES_MAX or len(steps) > _z.STEPS_MAX
            or any(_z.kept_length(z) > _z.LINE_MAX for z in lines) or any(len(str(z)) > _z.STEP_MAX for z in steps))


def _number(x):
    try:
        return int(float(x)) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def source_stored(text):
    """A source as it is kept: the text as typed, trimmed – nothing is refused or dropped (“Omas Kochbuch”, “WhatsApp: Oma”)."""
    return str(text or "").strip()[:1000] or None


def source_web(text):
    """The one rule: the address only if it is a clean web address – http:// or https:// with a real host and no
    whitespace anywhere, otherwise None. A link is made only from this, so anything else is shown as plain text and
    can never run as a script or open an app."""
    text = source_stored(text)
    if not text or re.search(r"[\s\x00-\x1f\x7f]", text):   # whitespace or a control char is never part of a web address
        return None
    try:                                              # malformed (e.g. “http://[bad”) raises in urlsplit or on .hostname
        parts = urlsplit(text)
        return text if parts.scheme in ("http", "https") and parts.hostname else None
    except ValueError:
        return None


def _ingredients_json(lines: Any) -> str:
    """Ingredients as they are stored: headings in one form (“Für die Soße:” -> “## Für die Soße”)."""
    import ingredients as _z
    return json.dumps(_z.groups_normal(text_list(lines, _z.LINES_MAX, _z.LINE_MAX)), ensure_ascii=False)


def ingredients_saved(lines: Any) -> list[str]:
    """Ingredients as recipe() gives them back once they are saved."""
    return _without_brands(_ingredients_json(lines), "[]")[0]


def save_recipe(d, rid=None):
    import ingredients as _z
    steps = text_list(d.get("steps"), _z.STEPS_MAX, _z.STEP_MAX)
    fields = {"title": str(d.get("title") or "Ohne Titel")[:200], "source": source_stored(d.get("source")),
                  "servings": _number(d.get("servings")), "minutes": _number(d.get("minutes")),
                  "ingredients": _ingredients_json(d.get("ingredients")),
                  "steps": json.dumps(steps, ensure_ascii=False), "status": d.get("status", "ok"),
                  "origin": d.get("origin"), "hint": d.get("hint"), "mealie_slug": d.get("mealie_slug")}
    if "image" in d:
        fields["image"] = (d["image"] if isinstance(d["image"], int) and d["image"] > 1 else 1) if d["image"] else 0
    if d.get("not_read"):              # an import, read in part (again): what was compared before does not count for it
        fields.update(read_partly=",".join(k for k in PARTS_NOT_READ if k in d["not_read"]),
                      compared_by=None, compared_at=None)
    if rid:
        run("UPDATE recipes SET " + ",".join(k + "=?" for k in fields) + " WHERE id=?", *fields.values(), rid)
        return rid
    fields["created"] = time.time()
    return run("INSERT INTO recipes (" + ",".join(fields) + ") VALUES (" + ",".join("?" * len(fields)) + ")",
              *fields.values())
