# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Access to Home Assistant: through the Supervisor in the app (homeassistant_api: true), in-process in the integration.

The integration sets `bridge` to an object with call(path, data, timeout), versions(), users() and voice(triggers):
the same REST paths are then answered by Home Assistant itself, without a token and without the network."""
import contextlib
import contextvars
import functools
import sqlite3
import http.client
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any

import runtime
from i18n import _

URL = runtime.get("HA_URL", "http://supervisor/core/api")
bridge = None
# What a call to Home Assistant can raise: network and HTTP errors, an answer that is no JSON. The integration adds
# Home Assistant's own errors when it sets the bridge.
ERRORS = (OSError, ValueError, http.client.HTTPException)


def token():
    return runtime.get("SUPERVISOR_TOKEN", "")


def available():
    if bridge is not None:
        return not getattr(bridge, "stopped", False)      # the integration is being unloaded: nothing to ask any more
    return bool(token())


def call(path, data=None, timeout=30):
    if bridge is not None:
        return bridge.call(path, data, timeout)
    req = urllib.request.Request(URL + path, json.dumps(data).encode() if data is not None else None,
                                 {"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read().decode()
    return json.loads(b) if b else None


def call_service(domain, service, data=None, answer=False, until=None):
    """until: the time.monotonic() after which nobody waits for the call any more (TimeoutError) – a point in time, so
    that a thread that is held up on the way does not begin it later. The integration withdraws it then: what still
    waits in Home Assistant is not done later; what is on its way to the device already is. Without an answer only."""
    if until is not None:
        if bridge is not None:
            return bridge.service_until(domain, service, data or {}, until)
        left = until - time.monotonic()
        if left <= 0:
            raise TimeoutError
        return call("/services/%s/%s" % (domain, service), data or {}, left)
    return call("/services/%s/%s%s" % (domain, service, "?return_response" if answer else ""), data or {})


def fire_event(event_type, data=None):
    """Publish an internal Home Assistant event (for example a voice cooking step)."""
    return call("/events/" + event_type, data or {})


EINKAUFSLISTE = "einkaufsliste"


def list_entries(entity: str, status: str) -> list[dict]:
    """The entries of the shopping list with this status (of the Einkaufsliste integration: “open”). No list in the
    answer is not an empty list: plan.Unavailable – else what is on it would be added or sent again."""
    if entity == EINKAUFSLISTE:
        r = call_service(EINKAUFSLISTE, "get_items", {"status": status}, answer=True)
        found = (r.get("service_response") or r) if isinstance(r, dict) else None
    else:
        r = call_service("todo", "get_items", {"entity_id": entity, "status": status}, answer=True)
        found = (r.get("service_response") or {}).get(entity) if isinstance(r, dict) else None
    entries = found.get("items") if isinstance(found, dict) else None
    if not isinstance(entries, list):
        raise no_list()
    return [e for e in entries if isinstance(e, dict)]


def external_items() -> list[dict]:
    """Open entries exposed by the optional Einkaufsliste integration."""
    return list_entries(EINKAUFSLISTE, "open")


def external_label(item):
    quantity = str(item.get("quantity") or "").strip()
    name = str(item.get("name") or "").strip()
    return (quantity + " " + name).strip()


def _external_again(entries, pending):
    """Looked at again before these entries stand for a new one, or make room for it: someone may have changed them while the
    new list was worked out (CodeRabbit). -> (those that may go, those that count for the new one). One that is as it was
    counts, and it goes by its name: not while another one is called the same. When none is, what became of them counts –
    nothing with a store, a note or a person. The list cannot be read: it raises, and the list stays as before."""
    def fields(x):
        return [str(x.get(k) or "") for k in ("name", "quantity", "store", "note", "for_whom")]
    there = external_items()
    now, before, ours = ([fields(x) for x in z] for z in (there, pending, entries))
    stay = [x for x in entries if fields(x) in now]
    return ([x for x in stay if all(y in ours for y in now if _key(y[0]) == _key(x.get("name")))],
            stay or [x for x in there if fields(x) not in before and not any(fields(x)[2:])])


def add_shopping_item(entity, name):
    """Add a barcode/manual entry to either supported shopping list."""
    if entity == EINKAUFSLISTE:
        return call_service(EINKAUFSLISTE, "add_item", {"name": name, "added_by": "Fooodie"})
    return call_service("todo", "add_item", {"entity_id": entity, "item": name})


_versions: dict[str, str] = {}


def _version(text):
    """Only a plain version number (digits, letters, dots, dashes) – nothing else leaves the app in a bug report."""
    return text if isinstance(text, str) and re.fullmatch(r"[0-9A-Za-z.+-]{1,24}", text) else ""


def versions():
    """Fooodie and Home Assistant version for the “Report a bug” form – read once from the Supervisor, empty outside HA."""
    if bridge is not None:
        return {k: _version(v) for k, v in bridge.versions().items()}
    if available() and not _versions.get("version"):
        try:
            req = urllib.request.Request("http://supervisor/addons/self/info", headers={"Authorization": "Bearer " + token()})
            with urllib.request.urlopen(req, timeout=10) as r:
                _versions["version"] = _version((json.loads(r.read()).get("data") or {}).get("version"))
        except ERRORS:
            pass
    if available() and not _versions.get("ha_version"):      # each one on its own: one failing does not block the other
        try:
            _versions["ha_version"] = _version((call("/config", timeout=10) or {}).get("version"))
        except ERRORS:
            pass
    return {"version": _versions.get("version") or "", "ha_version": _versions.get("ha_version") or ""}


def host_addresses():
    """IPv4 addresses of the Home Assistant host (Supervisor network info) – for finding printers. Empty outside the app."""
    if bridge is not None or not available():
        return []
    import printer

    def call():
        req = urllib.request.Request("http://supervisor/network/info", headers={"Authorization": "Bearer " + token()})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    return printer.supervisor_addresses(call)


def state(entity_id):
    try:
        return call("/states/" + entity_id)
    except ERRORS:
        return None


LONG = 400                # characters of an entry that are read (as ingredients.split); a longer one is left alone as it was typed
_read: contextvars.ContextVar[dict[tuple[str, str], Any] | None] = contextvars.ContextVar("ha_read", default=None)


def too_long(text):
    """Too long to be read: nobody's product, never changed, merged, ticked off or taken off by the app."""
    return len(str(text or "")) > LONG


def _one_run(f):
    """While f runs, each text is read once (a list of a thousand entries is compared many times)."""
    @functools.wraps(f)
    def run(*a, **kw):
        token = _read.set({})
        try:
            return f(*a, **kw)
        finally:
            _read.reset(token)
    return run


def _once(f):
    """f(text) for the first LONG characters of a text, remembered while _one_run lasts."""
    @functools.wraps(f)
    def look(text):
        text, known = str(text or "")[:LONG], _read.get()
        if known is None:
            return f(text)
        if (f.__name__, text) not in known:
            known[f.__name__, text] = f(text)
        return known[f.__name__, text]
    return look


@_one_run
def shopping_list_new(entity, items, written=lambda text: None, fill=False, sorting=False):
    """Replace HA to-do entries or add missing ingredients to the shared Einkaufsliste. written(text): called for each
    entry of the new list once it is on the list. fill: the meals not on the list yet are put on it (not just sorted);
    "fresh": only their fresh things held back before. sorting: items() keeps every text as it is, just in another order."""
    import ingredients
    import shopping
    if entity == EINKAUFSLISTE:
        pending = external_items()
        # what a fill that was cut off had put on is not counted, but stays – it may be someone's, typed since: only a larger
        # amount of the same thing takes its place (review)
        before = _kept(entity, "list_left_over") if fill else {}
        if not (before.get("added") and 0 <= time.time() - before["when"] < CUT_OFF_TIME):
            back = before.get("back") or []      # (of an old note only what is still to be put back counts, review)
            before = {"names": before["names"] if back else [], "added": back, "back": back}
        # taken off for a larger amount that never got there: on it again first, however long ago, then it is one like the
        # others (CodeRabbit). An entry that was there before the write is not that amount.
        lost = [t for t in before.get("back", []) if not any(_within(t, external_label(x)) for x in pending if not too_long(external_label(x))
                                                             and _key(x.get("name")) not in map(_key, before["names"]))]
        for text in lost:
            call_service(EINKAUFSLISTE, "add_item", {"name": text, "added_by": "Fooodie"})
        if lost:
            pending = external_items()
        if before.get("back"):                   # done: ticked off from here on, it does not come back
            _store_added(entity, before["names"], before["added"])
        late = _of_ours(pending, before["names"], before["added"])
        names = [str(x.get("name") or "") for x in pending if x not in late]
        carried = [external_label(x) for x in late]
        new = items([label for label in (external_label(x) for x in pending if x not in late) if label and not too_long(label)])
        # Keep entries created outside Fooodie intact. The external service API mutates by name, not stable IDs.
        present = {value for item in pending if item not in late for value in (str(item.get("name") or "").strip().casefold(),
                                                            external_label(item).casefold()) if value}
        added: list[str] = []
        replaced: list[dict] = []
        try:
            for text in new["items"]:
                same = [x for x in late if _words(external_label(x)) == _words(text)]

                def enough(x, text=text):                # (“200 g + 2 Tassen” is more than its first amount)
                    t = external_label(x)
                    return _key(text) in (_key(x.get("name")), _key(t)) or (
                        len(ingredients.entry_lines(text)) == 1 and _words(t) == _words(text) and _unit(t) == _unit(text) and _amount(t) >= _amount(text))
                covered = text.strip().casefold() in present
                if same and not covered:
                    same, counts = _external_again(same, pending)
                    covered = any(map(enough, counts))
                    same = [x for x in same if _within(external_label(x), text)]     # (“500 g” beside “1 Tasse”: both stay)
                if not covered:
                    added.append(text)           # before the call: one that times out may have arrived all the same
                    if fill:                     # noted, too: the app itself may be gone before the end
                        _store_added(entity, names, carried + added, [external_label(x) for x in same])
                    for item in same:            # (refused: both stay – more, never less)
                        replaced.append(item)
                        with contextlib.suppress(Exception):
                            call_service(EINKAUFSLISTE, "check_item", {"name": item["name"]})
                    call_service(EINKAUFSLISTE, "add_item", {"name": text, "added_by": "Fooodie"})
                    if same:                     # its new amount is there
                        _store_added(entity, names, carried + added)
                written(text)
            # (the fresh things alone say nothing about the rest of a fill that was cut off: that stays noted)
            still_open = [external_label(x) for x in late if fill == "fresh" and x not in replaced]
            shopping.taken_over(lambda: _store_added(entity, names if still_open else [], still_open) if fill else None)
        except Exception:                # the list as before (the app keeps nothing of it either – shopping.deferred)
            def noted_back(texts, back):
                if fill:
                    with contextlib.suppress(sqlite3.Error):
                        _store_added(entity, names, texts, back)
            back = [external_label(x) for x in replaced]
            if back:                             # cut off from here on, they are put back by the next fill
                noted_back(carried + added, back)
            stays = carried if _check_off_new([{"name": x} for x in names], added) else carried + added
            for item in replaced:                # its new amount did not get there: as it was
                with contextlib.suppress(Exception):
                    if not any(_key(x.get("name")) == _key(item["name"]) for x in external_items()):
                        call_service(EINKAUFSLISTE, "add_item", {"name": external_label(item), "added_by": "Fooodie"})
                    back.remove(external_label(item))
            noted_back(stays, back)
            raise
        return new
    z = state(entity) or {}
    pending = _pending(entity)
    if not pending:                      # empty: looked at twice – it may only be loading (Copilot)
        time.sleep(LOOK_WAIT)
        pending = _pending(entity)
    if not pending and str(z.get("state")).isdigit() and int(z["state"]):         # its state is the number of open entries
        raise no_list()
    old = dict(shopping.for_remembered())                      # do not lose the “for …” of entries that are already on it
    old.update({e["summary"]: e.get("description") for e in pending if e.get("description")})
    features = int((z.get("attributes") or {}).get("supported_features") or 0)
    can_description = bool(features & 64)                # TodoListEntityFeature.SET_DESCRIPTION
    if pending and features and not features & 2:        # TodoListEntityFeature.DELETE_TODO_ITEM: every write would only add
        raise no_list()
    # an entry of the app that someone gave words of their own (“Ingwer” -> “Ingwer (Bio)”) is theirs: it stays as it is
    # – and so is one typed by hand with a note in brackets that the app would not write (“Ginger (organic)”)
    known = _written(entity)
    # – as does one too long to be read (no text of the app is known for it: shortened, it is read like a new one)
    known = {e["uid"]: known.get(e["uid"]) or _as_written(e["summary"]) for e in pending}
    own = {e["uid"]: known[e["uid"]] for e in pending if too_long(e["summary"]) or _own_words(known[e["uid"]], e["summary"])}
    # just sorted: one with a note goes along to its section, and is still someone's for the next fill
    noted_by_hand = {e["summary"]: own.pop(e["uid"]) for e in pending
                     if sorting and e["uid"] in own and _notes(e["summary"]) and not too_long(e["summary"])}
    everything = pending
    # what an earlier write could not take off or put back is not counted, nor what it added and the list shows only now
    unsure = _unsure(entity)                                                                       # (both Copilot)
    left = _left_over(entity, everything)
    # (an entry still to get its text counts with that one: a new thing put on twice to find out whether the list adds up)
    there = {e["uid"]: e["summary"] for e in everything}
    right = {u: x[1] for u, x in left.items() if x[1] and there.get(u) == x[0]}
    texts_there = [_key(e["summary"]) for e in everything]
    maybe = [{**e, "summary": right.get(e["uid"], e["summary"])} for e in everything
             if e["uid"] not in own or (texts_there.count(_key(e["summary"])) > 1 and not too_long(e["summary"]))]       # (the copy of a sort that was cut off)
    shown = _shown_late(unsure, maybe, fill, own) if fill else {}
    # (what is known to be of the write that was cut off is no one's: not “grown meanwhile” below)
    shown = {u: x for u, x in shown.items() if u not in left or left[u][0] != there[u] or (u in right and not x[1])}
    left |= {u: [there[u], *x[1:]] for u, x in shown.items()}
    gone, texts = _left_there(left, everything, _own_before(entity))
    left = {u: x for u, x in left.items() if u in gone or u in texts}         # (the others are entries like any other)
    # an entry with a note stays: what a sort that was cut off made it add up to goes back to its amount first
    for u in own.keys() & texts.keys():
        _rename(entity, u, there[u], texts[u])
    noted_by_hand |= {texts[e["uid"]]: noted_by_hand[e["summary"]] for e in everything if e["uid"] in texts and e["summary"] in noted_by_hand}
    own = {u: x for u, x in own.items() if u not in gone}                     # (of someone's own and its copy, the copy goes)
    pending = [e for e in everything if e["uid"] not in own]
    with shopping.beside(e["summary"] for e in everything if e["uid"] in own and not too_long(e["summary"])):
        new = items([texts.get(e["uid"], e["summary"]) for e in pending if e["uid"] not in gone])
    # one that turned up after a failed write, and these meals do not bring it: it stays, whoever it is from – as does an
    # amount grown meanwhile that they leave as it was before (review)
    grown = {_key(x[1]): x[0] for u, x in shown.items() if u in texts}
    new["items"] = [grown.get(_key(t), t) for t in new["items"]]
    products = {_words(t) for t in (*new["items"], *(there[u] for u in own if any(_key(there[u]) == _key(there[g]) for g in gone)))}
    new["items"] = [*new["items"], *(x[0] for u, x in shown.items() if u in gone and _words(x[0]) not in products)]
    # the new entries go on first, in shop order, and only once the list shows them all the old ones come off (Copilot,
    # Codex 2): a failure never leaves less on the list than before. An old entry with the same text as a new one goes
    # too – sorting needs the new order. Only what the list shows counts, never the answer to a call: a timeout may have
    # been carried out, and for a list that is unavailable Home Assistant answers “done” and does nothing. A failure
    # before the old ones come off takes the new ones off again; the app keeps nothing of them (shopping.deferred)
    write = _Write(entity, pending, everything, {u for u, x in left.items() if not x[1]})
    keep = {u: x for u, x in left.items() if u not in shown}             # (still unsure, not for tidy)
    adds_up = _kept(entity, "list_written").get("adds_up")               # (None: not known yet)

    def seen_adding():
        # (merging shows nothing on a list known to add up: its adds may just have got lost)
        return write.adds_up or (False if write.beside() or (write.merges and adds_up is None) else adds_up)

    def left_by(entries):
        """What earlier writes left over with what this one would (one left over already keeps what was to become of it)."""
        return keep | {u: [x[0], *left.get(u, x)[1:]] for u, x in entries.items()}
    # what a sort or the fresh things do not go by stays noted for the next fill of the meals: a new thing among it
    waiting = [x for x in unsure if fill is not True and (not fill or x[4] != "fresh")
               and _words(x[0]) not in [_words(s) for s in x[2].values()]]
    noting = True

    def owed():
        """Someone's own entries that did not get their amount back above: still to be done."""
        return {u: left[u] for u in own if u in texts and write.seen.get(u) == left[u][0]}

    def known_now():
        return {u: noted_by_hand.get(s, s) for u, s in write.known().items()} | own
    try:
        for n, t in enumerate(new["items"]):
            # noted before each entry: cut off in the middle (a restart, a power failure), the next write knows what this one
            # put on so far, and that this entry may be on the list, too. Not to be stored (disk full): the list as before –
            # only sorting, which has no meals to keep, goes on without any note
            try:
                if noting:
                    _store_left(entity, left_by(write.undone()), unsure,
                                [[x[0], x[1] or seen_adding() is not False, *x[2:], fill, list(write.gone)] for x in write.unsure(t)])
            except sqlite3.Error:
                if fill or n:
                    raise
                noting = False
            d = {"entity_id": entity, "item": t}
            desc = (new.get("descriptions") or {}).get(t) or old.get(t)
            if desc and can_description:
                d["description"] = desc          # “for Kassler mit Sauerkraut” – small below the entry (only if the list supports it)
            try:
                call_service("todo", "add_item", d)
            except Exception as e:
                if isinstance(e, OSError) and not isinstance(e, urllib.error.HTTPError):
                    write.late(t)            # no answer (a timeout): it may have been carried out all the same
                raise
            write.added(t)
            written(t)
        write.complete()
        # all is on the list. What the app remembers of it (the meals taken over …) is stored now, as one with what is
        # still to be tidied up: cut off from here on, neither is lost – and refused (disk full), the list is put back
        def noted():
            _store_left(entity, write.to_do() | owed(), waiting)
            _store_written(entity, known_now(), list(own), seen_adding())
        with contextlib.suppress(*(() if noting else (sqlite3.Error,))):
            shopping.taken_over(noted)
    except Exception:                    # whatever failed (a remote list's error too): the list as before, then report it
        # (not on KeyboardInterrupt/SystemExit: shutting down, the list may stay with more on it – never less)
        def note(entries):
            _remember_left(entity, left_by(entries), unsure + [[*x, fill] for x in write.unsure()])
        with contextlib.suppress(Exception):
            entries = write.take_back(note)
            # (Home Assistant itself is gone: what was noted before the last entry says more and stands, as if cut off)
            if not write.blind:
                note(entries)
        raise
    # all is on the list: what follows only tidies up – an amount reduced before that could not be put back (Copilot)
    wrong = write.texts()
    # it keeps failing: both stay on the list – more, never less. The new list is written all the same, and the app keeps
    # its note of it (else the next try added the same meals again, Copilot): the old ones go later (tidy)
    twice = write.settle()
    ticked = {u: [s, None, False] for u, s in write.ticked.items()}
    if twice:                            # noted before it is taken off: cut off here, it goes the next time (CodeRabbit)
        others = _left_entries({u: s for u, s in twice.items() if u not in ticked}, write.known(), own)
        _remember_left(entity, write.to_do() | others | ticked | owed(), waiting)
    rest = dict(_take_off(entity, write.ticked, others=bool(write.seen), own=own, stay={}))        # (its other one is ticked off)
    rest |= _take_off(entity, {u: s for u, s in twice.items() if u not in write.ticked}, others=bool(write.seen), own=own,
                      stay=write.known())                                                    # (each has its other one)
    old_ones = write.outdated()
    rest |= _take_off(entity, old_ones, others=len(write.seen) > len(old_ones), own=own, stay=write.holds)
    # (one whose other one is ticked off has none left on the list: it goes the next time)
    _remember_left(entity, _left_entries(rest, write.holds, own) | {u: [s, None, False] for u, s in rest.items() if u in write.ticked}
                   | wrong | owed(), waiting)
    with contextlib.suppress(sqlite3.Error):         # as noted above, now with what was tidied up
        # (own last: a list may put a new entry on it, it stays theirs)
        _store_written(entity, known_now(), list(own), seen_adding())
    # for the printout the app remembers the mapping itself (the simple HA shopping list knows no description)
    with contextlib.suppress(sqlite3.Error):        # the list is written: a failing note of “for …” must not undo it
        shopping.for_remember({t: (new.get("descriptions") or {}).get(t) or old.get(t) for t in new["items"]
                               if (new.get("descriptions") or {}).get(t) or old.get(t)})
    time.sleep(2)
    return new


LOOK_WAIT = 2             # seconds before looking at the list again
LOOK_TIME = 30            # seconds after which waiting for the list is given up (each call may take as long again)
CUT_OFF_TIME = 24 * 3600  # seconds in which a write that was cut off is still told from what someone wrote
UNSURE_TIME = 3600        # seconds in which an entry added without a trace may still turn up
LATE = 6                  # seconds a list may take to show a change (CalDAV, Habitica refresh in the background)


def _pending(entity):
    # (a list not loaded yet raises: its entries would turn up later and count as new ones)
    return list_entries(entity, "needs_action")


def no_list():
    import plan
    return plan.Unavailable(_("The shopping list in Home Assistant does not answer as it should – please try again in a "
                              "moment."))


def _left_over(entity, there=()):
    """Entries on this list that should not be there, or not with this text: an earlier write failed, was cut off, or could
    not take them off -> uid -> [text on the list, the text it should have or None = none at all, had another of that product].
    there: the open entries now – with them also the one entry a write was just putting on when it was cut off."""
    kept = _left_kept(entity)
    left = dict(kept.get("entries") or {})
    own, going, parts = _own_before(entity), {u for u, x in left.items() if not x[1]}, functools.cache(_parts)
    for text, adds_up, known, when, _fill, gone in kept.get("writing") or []:
        if not 0 <= time.time() - when < CUT_OFF_TIME:
            continue
        for e in there:
            uid, now, was = e["uid"], e["summary"], known.get(e["uid"])
            if uid in left and left[uid][0] == now:
                continue
            if was is None and _reads_same(text, now, parts) and _notes(now) <= _notes(text):
                entry = _left_entries({uid: now}, {u: s for u, s in known.items() if u not in going.union(gone)}, own)[uid]
                if entry[2]:           # one of a product that was not on the list may be someone's by now: only the next
                    left[uid] = entry  # fill goes by it (_unsure)
                break
            if was is not None and adds_up and now != was and _is_sum(was, text, now) and any(
                    _grew_by(was, text, now, n) or 0 < _count(was, text) == _count(now, text) - n for n in (1, 2)):
                before = left[uid][1] if uid in left and left[uid][0] == was else None
                left[uid] = [now, before or (None if uid in gone else was), False]        # (gone: that one was to go itself)
                break
    return left


def _left_kept(entity):
    return _kept(entity, "list_left_over")


def _kept(entity, name):
    """What the app remembers under name about this list; another list, or not to be read: {}."""
    import db
    with contextlib.suppress(sqlite3.Error, ValueError):
        # (for each list on its own; up to 0.9.3.5 there was one note, of the list written last)
        r = db.one("SELECT value FROM remembered WHERE who='_system' AND name IN (?,?) ORDER BY name=? LIMIT 1",
                   name + ":" + entity, name, name)
        kept = json.loads(r["value"]) if r else {}
        if kept.get("entity") == entity:
            return kept
    return {}


def _unsure(entity):
    """What a failed write added and the list did not show (no answer, or a list that shows it late): it may still turn
    up -> [[text, whether the list adds up, the entries then (uid -> text), when, what the write was: fill]] – of one that
    was cut off also the entries that were to go themselves (gone)."""
    kept, now = _left_kept(entity), time.time()
    # (of a write that was cut off, with what was left over then: the app may have been off for a while)
    return [x for x in [*(kept.get("unsure") or []), *(kept.get("writing") or [])] if 0 <= now - x[3] < (CUT_OFF_TIME if x[5:] else UNSURE_TIME)]


def _shown_late(unsure, pending, fill, own=()):
    """Those of them that are on the list now, as _left_over keeps them. Only the next fill goes by it, which puts the
    meals on anew; sorting and the job that tidies up leave such an entry alone: someone may have written it by hand
    after the failure (review). The fresh things that follow (fill "fresh") know only their own again: they do not bring
    what a fill of the meals left out."""
    res: dict[str, list] = {}
    parts = functools.cache(_parts)
    for text, adds_up, known, _when, by, *gone in unsure:
        if fill == "fresh" and by != "fresh":
            continue
        for e in pending:
            uid, now, was = e["uid"], e["summary"], known.get(e["uid"])
            if uid in res:
                continue
            if was is None and _reads_same(text, now, parts) and _notes(now) <= _notes(text):       # (a note: someone's, Copilot)
                res |= _left_entries({uid: now}, {u: s for u, s in known.items() if not any(u in x for x in gone)}, own)
                break
            if was is not None and adds_up and now != was and _is_sum(was, text, now) and _grew_by(was, text, now):
                res[uid] = [now, was, False]
                break
    return res


@_one_run
def counted(entity, entries):
    """The texts of open entries ({summary, uid}) without what an earlier write left over (for the retailer's cart, the
    printout, reminders)."""
    entries = [{"uid": e.get("uid"), "summary": str(e.get("summary") or "")} for e in entries if isinstance(e, dict)]
    gone, texts = _left_there(_left_over(entity, entries), entries, _own_before(entity))
    return [texts.get(e["uid"], e["summary"]) for e in entries if e["uid"] not in gone]


def _remember_left(entity, entries, unsure=None):
    """unsure: see _unsure; None: as it is."""
    if not entries and not unsure and not _left_kept(entity):
        return
    unsure = _unsure(entity) if unsure is None else unsure
    with contextlib.suppress(sqlite3.Error):         # not remembered: they count as entries of the list again
        _store_left(entity, entries, unsure)


def _store_left(entity, entries, unsure, writing=None):
    """writing: what a write is just putting on the list, as _unsure keeps it; any later note of the list ends it."""
    import db
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system',?,?)", "list_left_over:" + entity,
           json.dumps({"entity": entity, "entries": entries, "unsure": unsure, "writing": writing}, ensure_ascii=False))


def _store_added(entity, names, added, back=()):
    """What a fill of the Einkaufsliste puts on it (added) next to the names that were there: cut off, the next one goes by it.
    back: entries it takes off, to be put on again unless their larger amount is there."""
    import db
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system',?,?)", "list_left_over:" + entity,
           json.dumps({"entity": entity, "names": names, "added": added, "back": list(back), "when": int(time.time())}, ensure_ascii=False))


def _written(entity):
    """The app's entries of the last write to this list -> uid -> text, to see what someone changed since."""
    return _kept(entity, "list_written").get("entries") or {}


def _own_before(entity):
    """The entries that were someone's own (_own_words) at the last write already: none of them is the other one of an
    entry left over then."""
    return _kept(entity, "list_written").get("own") or []


def _store_written(entity, entries, own, adds_up):
    """adds_up: the list was seen adding amounts up, or not doing so; None: not known."""
    import db
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system',?,?)", "list_written:" + entity,
           json.dumps({"entity": entity, "entries": entries, "own": own, "adds_up": adds_up}, ensure_ascii=False))


def _own_words(was, now):
    """Whether someone gave an entry of the app words that adding up would lose (“Ingwer (Bio)”) – another amount, unit or
    product is read as usual."""
    if was is None or was == now or _words(was) != _words(now):
        return False
    import unicodedata
    was, now = (unicodedata.normalize("NFKC", _plain(t)) for t in (was, now))          # (Mealie: “1 ¹/₂ Liter Milch”)
    def words(t):
        return set(re.findall(r"[^\W\d_]+", _key(t)))
    if "%" in now and "%" not in was:                # “Milch 3,5 %”
        return True
    units = set(re.findall(r"\d\s*([^\W\d_]+)", _key(now))) if any(unit for _name, unit, _amount in _parts(now)) else set()
    # (“2 Zwiebeln” after “Zwiebel” says nothing new)
    product = _words(now)
    return any(not _words(w) <= product for w in words(now) - words(was) - units)


def _as_written(text):
    """The text the app would write for an entry with a note in brackets; None without one, or when it is not one product."""
    import ingredients
    if too_long(text) or not _notes(text):
        return None
    new = ingredients.summarize([x for z in ingredients.entry_lines(text) for x in ingredients.split(z)])
    return new[0]["text"] if len(new) == 1 else None


def _left_entries(entries, others, own):
    """What _left_over keeps for entries (uid -> text) to be taken off; others: those that stay on the list. Someone's own
    entry (see _own_words) is never the other one of the same product (CodeRabbit)."""
    other = _other_one(others, own)
    return {u: [s, None, other(s)] for u, s in entries.items()}


def _other_one(entries, own):
    """-> whether one of these entries (uid -> text) is the other one of a text: of the same product. Someone's own entry
    is it only for the very same text (its copy, sorting was cut off)."""
    products, exact = {_words(s) for u, s in entries.items() if u not in own}, {_key(s) for u, s in entries.items() if u in own}
    return lambda text: _words(text) in products or _key(text) in exact


def _left_there(left, pending, own):
    """Of these, the entries still on the list as they were left -> (the ones to go: uid -> text, the ones to get their
    text back: uid -> that text). One edited since counts as any other; so does one whose twin of the same product is
    gone: ticked off or deleted by someone who saw both – the last one is never taken away. own: see _own_before."""
    now = {e["uid"]: e["summary"] for e in pending}
    left = {u: x for u, x in left.items() if now.get(u) == x[0]}
    # (one that goes by itself is there as well: a new thing of a fill that was cut off, and its copy of a sort that was, too)
    other = _other_one({u: s for u, s in now.items() if u not in left or left[u][1] or not left[u][2]}, own)
    return ({u: s for u, (s, back, twin) in left.items() if not back and (not twin or other(s))},
            {u: back for u, (_s, back, _twin) in left.items() if back})


@_one_run
def tidy(entity):
    """Try again what an earlier write could not take off or put back (a background job). Call it under the list's lock."""
    kept = _left_kept(entity)
    pending = _open_entries(entity) if kept.get("entries") or kept.get("writing") else None
    left = _left_over(entity, pending or ())
    if not pending:
        if pending is not None and str((state(entity) or {}).get("state")) == "0":        # empty for sure, not loading
            _remember_left(entity, {})
        return
    own = _own_before(entity)
    gone, texts = _left_there(left, pending, own)
    for uid, text in texts.items():
        _rename(entity, uid, left[uid][0], text)
    # asked once only: whoever changes the list waits meanwhile, and the next round is not far
    rest = _take_off(entity, gone, others=len(pending) > len(gone), limit=0, own=own,
                     stay={e["uid"]: e["summary"] for e in pending if e["uid"] not in gone})
    _remember_left(entity, {u: x for u, x in left.items() if u in rest or u in texts})     # (renamed: gone next time)


def _rename(entity, uid, was, text):
    """Give an entry its text, if it still reads as it was: the rename before may have taken a while, and what someone
    wrote meanwhile stays (review). Not to be read: left as it is, tried again later."""
    if not any(e["uid"] == uid and e["summary"] == was for e in _open_entries(entity) or []):
        return
    with contextlib.suppress(Exception):         # its answer does not count: the list is read again
        call_service("todo", "update_item", {"entity_id": entity, "item": uid, "rename": text})


def _take_off(entity, entries, others, stay, own, limit=None):
    """Take these entries (uid -> text) off the list, until the list shows that they are gone (a removal carried out
    late counted as failed once: every entry stood there twice, and the next try added the amounts up). What is still
    there is asked for again – not one edited by someone meanwhile (Copilot); while the list cannot be read, it is only
    looked at. others: there are other entries for sure – an empty list is then one not loaded yet. stay: those
    that stay (uid -> text) – an entry of the same product goes only while another one is there: who deleted that one or ticked it off
    saw both, and the last one is never taken away (Copilot). The list is read again first, always: what came
    before may have taken a while, and nothing goes unseen (CodeRabbit). Given up after a while (limit: seconds) -> the
    entries still there. own: someone's own entries (_own_words), which never count as the other one."""
    twins = {u for u, x in _left_entries(entries, stay, own).items() if x[2]}

    def still(there):
        now = {e["uid"]: e["summary"] for e in there}
        same = {u: s for u, s in entries.items() if now.get(u) == s}
        other = _other_one({u: s for u, s in now.items() if u not in same}, own)
        return {u: s for u, s in same.items() if u not in twins or other(s)}
    end, ask = time.monotonic() + (LOOK_TIME if limit is None else limit), True
    while entries and not (there := _open_entries(entity)):
        if time.monotonic() >= end:
            return entries
        time.sleep(LOOK_WAIT)
    entries = entries and still(there)
    while entries:
        if ask:
            with contextlib.suppress(Exception):         # its answer does not count, whatever a remote list raises
                call_service("todo", "remove_item", {"entity_id": entity, "item": list(entries)})
        for wait in (0, LOOK_WAIT):                      # at once, and again a little later (a list that shows it late)
            time.sleep(wait)
            there = _open_entries(entity)
            if others and not there:
                there = None
            if there is not None:
                entries = still(there)
            if not entries:
                return {}
        if time.monotonic() >= end:
            break
        ask = there is not None
    return entries


def _key(text):
    return str(text or "").strip().casefold()


def _plain(text):
    """“3x Tee” (the Einkaufsliste integration) as “3 Tee” – “2x 400 g Tomaten” has a unit of its own and stays."""
    return re.sub(r"^\s*(\d+)\s*[x×]\s+(?=[^\W\d])", r"\1 ", str(text or ""))


@_once
def _parts(text):
    """The products of an entry with unit and amount; fractions in small digits (“1 ¹/₂”, “1½”) read too."""
    import unicodedata

    import ingredients
    text = "".join(" " + x if "\u2044" in (x := unicodedata.normalize("NFKC", c)) else x for c in _plain(text))
    # as decimals: “1 ¹/₁₀ kg” (Mealie's 1,1 kg) is not read otherwise (review)
    # (six digits each at most: a row of digits is no fraction, and costs no time)
    text = re.sub(r"(?<!\d)(?:(\d{1,6})\s+)?(\d{1,6})[/\u2044](\d{1,6})(?!\d)", lambda m: "%.2f" % (int(m[1] or 0) + int(m[2]) / int(m[3])) if int(m[3])
                  else m[0], text)
    return [(x["name"], x["unit"], x["amount"]) for x in ingredients.split(text)]


def _amount(text):
    """The amount of an entry as a number, to tell what it grew by: as the app reads it, else its first number; 1 when
    it has none (“Tee”, then “2 Tee”)."""
    parts = _parts(text)
    if len(parts) == 1 and parts[0][2] is not None:
        return float(parts[0][2]) if any(parts[0][:2]) else 1.0      # (only a number, “7”: the thing itself)
    m = re.search(r"\d+(?:[.,]\d+)?", str(text))
    return float(m[0].replace(",", ".")) if m else 1.0


def _grew_by(old, text, now, times=1):
    """Whether now is old with exactly the amount of text more, all in one unit. times: put on that often (_Write.added does
    it twice to find out whether a list adds up)."""
    parts = [_parts(t) for t in (old, text, now)]
    if any(len(p) != 1 or not p[0][0] or p[0][2] is None for p in parts) or len({p[0][1] for p in parts}) > 1:
        return False
    return _close(_amount(now) - _amount(old), times * _amount(text))


def _close(a, b):
    """Whether two amounts are the same (a list may round) – measured by themselves, not by the total: 995 g after
    1000 g is not “2 g more” (Copilot)."""
    return a > 0 and b > 0 and abs(a - b) <= 0.05 * b


def _same_amount(text, stored):
    """Whether stored has the amount of text (“9 Eier” is someone else's, not “2 Eier”, nor “2 TL” of what are “2 EL”,
    Copilot), or a list left it out."""
    if not (re.search(r"\d", stored) or any(x[2] is not None for x in _parts(stored))):
        return True
    units = [_unit(text), _unit(stored)]
    return (units[0] == units[1] or "?" in units) and _close(_amount(text), _amount(stored))


def _unit(text):
    """The unit of an entry as the app reads it, "" without one, "?" when it has a word the app cannot place (a list may
    write a unit out its own way: “500 grams flour”)."""
    text = _plain(text)
    unit = " ".join(str(x[1] or "") for x in _parts(text)).strip()
    more = len(re.findall(r"[^\W\d_]+", text)) > sum(len(re.findall(r"[^\W\d_]+", x[0] or "")) for x in _parts(text))
    return unit or ("?" if more else "")


def _within(text, other):
    """Whether an entry of the list is contained in another one of the same thing: each of its amounts in one of the same unit,
    at least as large. One without an amount is in any; units that cannot be compared (g and cups) are not."""
    import ingredients
    if _words(text) != _words(other):
        return False
    lines = ingredients.entry_lines(other)
    return not any(c.isnumeric() for c in text) or all(any(_unit(a) == _unit(b) != "?" and _amount(a) <= _amount(b) for b in lines)
                                                        for a in ingredients.entry_lines(text))


@_once
def _words(text):
    """The words of an entry that name the product, as the app reads it – whatever way a list spells the amount (Mealie:
    “500 Gramm Mehl”, “3 Zwiebeln”, “1 ¹/₂ Liter Milch”); all its words when it names none (“2 Becher”)."""
    names = " ".join(name for name, _unit, _number in _parts(text))
    return frozenset(re.findall(r"[^\W\d_]+", _key(names) or _key(text)))


def _alike(text, stored):
    """Whether a list may have stored text this way: no other product (“Salz und Pfeffer” is not “2 Salz”, “Zwiebeln” not
    “4 Rote Zwiebeln”, Copilot) and no note of someone (“Milch (laktosefrei)”)."""
    words = _words(stored)
    return not too_long(stored) and bool(words) and words == _words(text) and _notes(stored) <= _notes(text)


def _notes(text):
    """The words an entry has in brackets (“je 400 g”; a number alone is no note)."""
    return {w for note in re.findall(r"\(([^()]*)", str(text)) if re.search(r"[^\W\d_]", note) for w in re.findall(r"\w+", _key(note))}


def _count(entry, text):
    """How often entry stands for text: “3 Rote Zwiebeln” three times for “Rote Zwiebeln”; 0: another one."""
    if too_long(entry) or too_long(text):
        return 0
    m = re.fullmatch(r"(?:(\d+)(?:\s*[x×])?\s+)?" + re.escape(_key(text)), _key(entry))
    return int(m.group(1) or 1) if m else 0


def _is_sum(old, text, now):
    """Whether now may be the entry old with the amount of text added: still that product, the amount in the list's own
    spelling – or the same text counted (“2 Rote Zwiebeln”, then “3 Rote Zwiebeln”). Asked for a changed entry only."""
    if too_long(now):                       # someone wrote more to it than is read here: theirs
        return False
    if 0 < _count(old, text) == _count(now, text) - 1:
        return True
    return _alike(text, old) and _words(now) == _words(old) and _notes(now) <= _notes(old)


def _reads_same(a, b, parts=_parts):
    """The same product and amount, perhaps spelled differently (“500 Gramm Mehl”, “500 g Mehl”). parts: one that keeps what
    it read, for who compares many."""
    if too_long(a) or too_long(b) or _key(a) == _key(b):
        return _key(a) == _key(b)
    first, second = parts(a), parts(b)
    # (of two products, “Salz und Pfeffer”, no amount is read)
    return first == second and len(first) == 1 and first[0][2] is not None


class _Write:
    """What one write put on a To-do list, found out by looking at the list after each entry: a new entry is this
    write's; a list may also add it to an old entry – of the same name (Bring!), or adding the amounts up (Mealie: that
    one gets the new text)."""
    def __init__(self, entity, pending, everything, gone=()):
        """gone: old entries that an earlier write left over; none is the other one of an entry of this write."""
        self.entity = entity
        self.gone = set(gone)
        self.kin: dict[str, dict[str, str]] = {}                      # text added -> the entries of its product before that
        self.before = {e["uid"]: e["summary"] for e in pending}       # the old entries
        self.seen = {e["uid"]: e["summary"] for e in everything}      # all entries at the last look
        self.own = self.seen.keys() - self.before.keys()              # someone's own (_own_words): not looked after here
        self.ours: set[str] = set()                                   # new entries of this write
        self.holds: dict[str, str] = {}                               # entry -> the new text it stands for
        self.summed: dict[str, str] = {}                              # entries to get the text in holds: the sum there now
        self.was: dict[str, str] = {}                                 # … and their text before this write
        self.open: list[str] = []                                     # added, but not found on the list yet
        self.adds_up = False                                          # the list was seen adding amounts up
        self.merges = False                                           # … or leaving an entry of the same text and amount as it was
        self.twice: list[str] = []                                    # texts put on a second time to find that out
        self.ticked: dict[str, str] = {}                              # entries to go, as their other one is ticked off
        self.found_twice: list[str] = []                              # … whose second entry turned up
        self.blind = False                                            # the list could not be read to take anything back

    def added(self, text):
        self.open.append(text)
        self.kin[text] = self._kin(text)
        seen = self.seen
        uid = self._look(text)
        if not uid:
            return
        total = self.seen[uid]
        is_sum = self.adds_up and _grew_by(seen[uid], text, total)
        if not is_sum:
            # the sum – or someone's edit that looks like it, and the add got lost (Copilot): only a list that adds up
            # does so again, any other shows the text as an entry of its own now
            with contextlib.suppress(Exception):                # its answer does not count
                call_service("todo", "add_item", {"entity_id": self.entity, "item": text})
            if self._look(text) != uid and self._look(text) != uid:                       # (a look may fail)
                self.twice.append(text)
                return
            self.adds_up = True
            is_sum = _close(_amount(total) - _amount(seen[uid]), _amount(self.seen[uid]) - _amount(total))
        self.open.remove(text)
        self.summed[uid] = self.seen[uid]
        if is_sum:
            # gets its new text at the end; when it holds another new text, or is someone else's: the sum
            self.holds[uid] = text if uid in self.before and uid not in self.holds else total
            if self.holds[uid] == text and seen[uid] != self.before[uid]:
                # someone set the amount since the list was read: theirs counts – with what the meals add to it, if they do
                self.holds[uid] = seen[uid] if _reads_same(text, self.before[uid]) else total
            self.was.setdefault(uid, seen[uid])
        else:                                # it grew by something else: someone set the amount meanwhile – theirs counts
            # (or set it only between the last two looks)
            self.holds[uid] = self.was[uid] = total if _grew_by(total, text, self.seen[uid]) else self.seen[uid]

    def late(self, text):
        """The add of text got no answer: when the list shows it now, it is this write's and goes again with the rest."""
        self.open.append(text)
        seen = self.seen
        now = self._entries()
        if now is None:
            return
        self._new_ones(now, lambda _t, _stored: False)
        uid = next((u for u, s in seen.items() if self.adds_up and text in self.open and now.get(u, s) != s
                    and _is_sum(s, text, now[u]) and _grew_by(s, text, now[u])), None)
        if uid:
            self.open.remove(text)
            self.holds[uid] = self.summed[uid] = now[uid]
            self.was.setdefault(uid, seen[uid])
        self.seen = now

    def _entries(self):
        """The list now (uid -> text); None: not to be read – or empty though it had entries: not loaded yet (Copilot)."""
        there = _open_entries(self.entity)
        return None if there is None or (self.seen and not there) else {e["uid"]: e["summary"] for e in there}

    def _look(self, text):
        """Look at the list after adding text -> the entry the list seems to have added its amount to, or None."""
        now, seen = self._entries(), self.seen
        if now is None:
            return None                              # not readable right now: looked for at the end
        self._new_ones(now)
        self.seen = now
        if text not in self.open:
            return None
        return next((u for u, s in seen.items() if now.get(u, s) != s and _is_sum(s, text, now[u])), None)

    def _new_ones(self, now, alike=_alike):
        """Entries that are new on the list, for the texts still open: of the same text first, then one alike."""
        # (not alike for a text an old entry has just like that: the list would store the new one the same way, too)
        old = {_key(s) for u, s in self.before.items() if u not in self.holds}
        # one that was there at an earlier look and was nobody's then is someone else's: of the very same text it stands
        # for the new one, too (a list that merges them), but is never taken off again
        exact = sorted((u for u in now if u not in self.before), key=lambda u: u in self.seen)
        fresh = [u for u in exact if u not in self.seen]
        for uids, same in ((exact, lambda t, stored: _key(t) == _key(stored)),
                           (fresh, lambda t, stored: _key(t) not in old and alike(t, stored)
                            and _same_amount(t, stored))):
            for text in list(self.open):
                uid = next((u for u in uids if u not in self.holds and same(text, now[u])), None)
                if uid:
                    if uid not in self.seen:
                        self.ours.add(uid)
                    self.holds[uid] = now[uid]       # (a list may store the text its own way)
                    self.open.remove(text)

    def _wait(self, done):
        """Look at the list until done(entries, late) -> the entries {uid: text}; Unavailable when that takes too long. An
        empty list that must have entries is one not loaded yet."""
        start = time.monotonic()
        while True:
            there, passed = _open_entries(self.entity), time.monotonic() - start
            if there or (there is not None and not self.holds and not self.open):
                now = {e["uid"]: e["summary"] for e in there}
                if done(now, passed >= min(LATE, LOOK_TIME)):
                    return now
            if passed >= LOOK_TIME:
                raise no_list()
            time.sleep(LOOK_WAIT)

    def _all_there(self, now, late):
        self._new_ones(now)
        for text in list(self.open) if late else []:         # not just shown late: put into an entry of the same name
            uid = next((u for u, s in now.items() if _key(s) == _key(text)), None)
            if uid:
                self.merges = self.merges or bool(re.search(r"\d", text))
                self.holds[uid] = now[uid]
                self.open.remove(text)
        if self.twice and not late:                          # both of them may still turn up
            return False
        # one that was there and is not any more: looked again – only being loaded, or ticked off by someone
        return not self.open and (late or all(u in now for u in self.ours))

    def complete(self):
        """Wait until the list shows every new entry. Unavailable when not all turn up (an add answered “done” by an
        unavailable list) or the list cannot be read."""
        self.seen = self._wait(self._all_there)

    def to_do(self):
        """What is still to be done once all is on the list, for _left_over: the old entries go, a sum gets its text."""
        old = {u: s for u, s in self.before.items() if u not in self.holds and self.seen.get(u) == s}
        return _left_entries(old | self._doubles(self.seen), self.holds, self.own) | {u: [s, self.holds[u], False] for u, s in self.summed.items()
                                                           if self.seen.get(u) == s and not _reads_same(s, self.holds[u])}

    def texts(self):
        """Entries holding a sum get their new text -> those that do not have it yet, for _left_over."""
        sums = [u for u, text in self.summed.items() if self.seen.get(u) == text and not _reads_same(text, self.holds[u])]
        for uid in sums:
            _rename(self.entity, uid, self.summed[uid], self.holds[uid])
        if sums:
            # (the list may spell the new text its own way: it is enough that the sum is gone)
            with contextlib.suppress(Exception):
                self.seen = self._wait(lambda now, _late: all(now.get(u) != self.summed[u] for u in sums))
                return {}
        now = self._entries() if sums else None
        self.seen = self.seen if now is None else now
        return {u: [self.summed[u], self.holds[u], False] for u in sums if self.seen.get(u) == self.summed[u]}

    def _open_and_done(self):
        """The list now: its open entries and those ticked off (uid -> text). None: not to be read, or not loaded yet."""
        now, done = {}, {}
        with contextlib.suppress(Exception):
            r = call_service("todo", "get_items", {"entity_id": self.entity, "status": ["needs_action", "completed"]},
                             answer=True)
            there = r["service_response"][self.entity]["items"]
            now = {e["uid"]: e["summary"] for e in there if e.get("status") != "completed"}
            done = {e["uid"]: e["summary"] for e in there if e.get("status") == "completed"}
        return (now, done) if now or self.seen.keys() <= done.keys() else None

    def settle(self):
        """While the list is written, an entry is on it twice, old and new. What someone did to one of the two counts: one
        ticked off -> the other goes (ticked as well, it stood among the done ones twice; see ticked); one given another
        text -> the other goes. Only where both say the same and nothing else on the list does – in doubt both stay, as
        when it is another product now: a dish may need the first one. -> the entries to take off (uid -> text)."""
        state = self._open_and_done()
        if state is None:                            # both stay
            return {}
        self.seen, done = state
        texts = {u: s for u, s in self.before.items() if u not in self.holds}
        texts |= {u: self.holds[u] for u in self.ours if u not in self.summed}
        off: dict[str, str] = {}
        of: dict[frozenset[str], list[str]] = {}                # product -> its entries (each looked up once)
        for u, s in texts.items():
            of.setdefault(_words(s), []).append(u)
        others: dict[frozenset[str], int] = {}                  # product -> how many more entries of it the list has
        for u, s in self.seen.items():
            if u not in self.own:
                others[_words(s)] = others.get(_words(s), 0) + 1
        for old in [u for u in self.before if u in texts]:
            same = of[_words(texts[old])]
            # (one more of it that someone put on meanwhile: which of them a tick means is not known, CodeRabbit)
            third = others.get(_words(texts[old]), 0) > sum(1 for u in same if u in self.seen and u not in self.own
                                                            and _words(self.seen[u]) == _words(texts[old]))
            if third or len(same) != 2 or same[1] not in self.ours or not _reads_same(texts[old], texts[same[1]]):
                continue
            for one, other in (same, same[::-1]):
                now = self.seen
                if now.get(other) != texts[other]:
                    continue                         # (both changed: both are someone's)
                if one in done and _words(done[one]) == _words(texts[one]):       # (not “Zitronen” by now, CodeRabbit)
                    off[other] = self.ticked[other] = now.pop(other)
                elif one in now and now[one] != texts[one] and _words(now[one]) == _words(texts[one]):
                    off[other] = now.pop(other)
        return off

    def known(self):
        """The entries of the app with their texts, for _written: the new ones and the old ones. Also those that are gone
        by now: which of them stay is only known after the last look, and one that is gone is never asked for (CodeRabbit)."""
        return self.before | self.holds

    def outdated(self):
        """The old entries to take off (uid -> text): those that stand for no new one. One ticked off, deleted or edited
        meanwhile is not this write's to remove (Copilot)."""
        now = self.seen
        old = {u: s for u, s in self.before.items() if u not in self.holds and now.get(u) == s}
        twins = {u for u, x in _left_entries(old, self.holds, ()).items() if x[2]}
        products = {_words(s) for u, s in now.items() if u not in old and u not in self.own}        # (the new one deleted already: the old one stays)
        return {u: s for u, s in old.items() if u not in twins or _words(s) in products} | self._doubles(now)

    def unsure(self, text=None):
        """What was added and is not on the list so far, for _unsure (after take_back). text: one that is added next."""
        texts = self.open + [t for t in self.twice if t not in self.found_twice] + ([] if text is None else [text])
        # (as they were before it was added: the last look may show the sum already)
        return [[t, self.adds_up, {u: (was if (was := self.kin.get(t, {}).get(u, s)) != s and (self.adds_up or _is_sum(was, t, s)) else s)
                                   for u, s in self._kin(t).items()}, int(time.time())] for t in texts]

    def _kin(self, text):
        """The entries of the product of text at the last look (the others say nothing about it)."""
        words, key = _words(text), _key(text)
        return {u: s for u, s in self.seen.items() if _words(s) == words or _key(s) == key}

    def beside(self):
        """Whether the list put a new entry next to an old one of the same product: it does not add up. (Of another unit, “3 Becher
        Sahne” next to “500 ml Sahne”, or with another note, “(je 200 ml)”, that says nothing.)"""
        def kind(text):
            return _words(text), _unit(text), frozenset(_notes(text))
        ours = {kind(self.holds[u]) for u in self.ours}
        return any(kind(s) in ours for u, s in self.before.items() if u not in self.holds)

    def undone(self):
        """What there would be to do to take back what is on the list so far, for _left_over."""
        now = {u: s for u, s in self.seen.items() if s == self.summed.get(u, self.holds.get(u))}
        off = {u: s for u, s in now.items() if u in self.ours} | self._doubles(self.seen)
        back = {u: [now[u], self.was[u], False] for u in self.summed if u in now and u not in self.ours}
        twins = {_words(s) for u, s in self.before.items() if u not in self.gone}
        return {u: [s, None, _words(s) in twins] for u, s in off.items()} | back

    def _doubles(self, now):
        """The second one of a text put on twice (added), if both turned up."""
        res = {}
        for text in self.twice:
            free = [u for u, s in now.items() if _key(s) == _key(text) and u not in self.before and u not in self.own
                    and u not in self.holds]       # (own: never this write's to take off, CodeRabbit)
            if free and any(_key(now.get(u)) == _key(text) for u in self.ours):
                res[free[0]] = now[free[0]]
                self.found_twice += [text] if text not in self.found_twice else []
        return res

    def take_back(self, note):
        """The write failed: its own entries come off again, an old one given a new text gets its old one back. One whose
        add was refused is left (it may be someone else's entry of the same text: rather once more on the list than one
        less, Copilot); one without an answer: see late. -> what is still to be done, for _left_over. note: called with it as
        soon as a tick or new words on one of two are known, before the other one goes: cut off here, it goes the next time."""
        there = self._entries()
        # (not to be read: as it was at the last look – nothing is done now)
        self.blind = there is None
        now = self.seen if there is None else there
        self._new_ones(now, lambda _t, _stored: False)
        self.seen = every = now
        doubles = self._doubles(now)
        if there is not None:            # a tick or new words on one of the two count for the other one here, too (review)
            undone = self.undone()       # (before settle takes these off what is there)
            twice = self.settle()
            old = {u: s for u, s in twice.items() if u not in self.ticked and u not in self.ours}      # (its new one has new words)
            if self.ticked or old:
                note(undone | _left_entries(old, self.before, self.own) | {u: [s, None, False] for u, s in self.ticked.items()})
            left = dict(_take_off(self.entity, self.ticked, others=bool(self.seen), own=self.own, stay={}))
            every = now = self.seen | {u: s for u, s in twice.items() if u not in self.ticked or u in left}
        # edited by someone since: stays – a sum has not got its new text yet, so whoever wrote that one, it is theirs (Copilot)
        now = {u: s for u, s in now.items() if s == self.summed.get(u, self.holds.get(u))}
        back = {u: self.was[u] for u in self.summed if u in now and u not in self.ours}
        off = {u: s for u, s in now.items() if u in self.ours} | doubles
        if there is not None:
            off |= old
            for uid, text in back.items():
                _rename(self.entity, uid, now[uid], text)
            # (the other one of a ticked entry was asked for above: left, it goes by that)
            off = _take_off(self.entity, {u: s for u, s in off.items() if u not in left}, others=len(every) > len(off), own=self.own,
                            stay=self.before) | left
        after = self._entries() if back else {}
        texts = now if after is None else after
        back = {u: text for u, text in back.items() if texts.get(u) == now[u]}
        off_too = {u: [s, None, False] for u, s in off.items() if u in self.ticked}         # (none is left beside it)
        others = {u: s for u, s in self.before.items() if u not in self.gone}
        return _left_entries(off, others, self.own) | off_too | {u: [now[u], text, False] for u, text in back.items()}


def _of_ours(there, names, added):
    """The open entries that a write put on (the texts added): of a name that was not there before (names), and only where
    exactly one matches the text – with its amount: one changed since, “Brot”, now “2x Brot”, is someone's (CodeRabbit); the
    integration keeps the amount apart and writes “1x” where there was none. One with a store, a note or a person is someone's:
    the app sets none (Copilot, CodeRabbit)."""
    names = {str(n or "").strip().casefold() for n in names}
    found: list[dict] = []
    fresh = [i for i in there if str(i.get("name") or "").strip().casefold() not in names
             and not any(i.get(k) for k in ("store", "note", "for_whom"))]
    for text in dict.fromkeys(t.strip().casefold() for t in added):
        match = [i for i in fresh if _alike(text, external_label(i)) and _same_amount(text, external_label(i))]
        if len(match) == 1 and match[0] not in found:
            found.append(match[0])
    return found


def _check_off_new(pending, added):
    """Einkaufsliste after a write that failed half-way: check off the entries this write added (also the one whose
    add failed – it may have arrived) – only those whose name was on no open entry before (the integration merges an
    add into an entry of the same name: that one is someone's and stays), and only where exactly one open entry
    matches the text: two (someone added the same for another store meanwhile) are left alone. Read again first; each
    on its own, best effort. -> whether the list could be read and all of them were checked off."""
    done = True
    with contextlib.suppress(Exception):
        there = external_items()
        for item in _of_ours(there, [e.get("name") for e in pending], added):
            if sum(_key(x.get("name")) == _key(item["name"]) for x in there) > 1:        # by its name another one would go, too
                done = False
                continue
            refused = True
            with contextlib.suppress(Exception):
                call_service(EINKAUFSLISTE, "check_item", {"name": item["name"]})
                refused = False
            done = done and not refused
        return done
    return False


def _open_entries(entity):
    """The open entries ({summary, uid}) of a To-do list as Home Assistant has them now, or None when it does not answer
    (or without the list)."""
    with contextlib.suppress(Exception):
        r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
        return [{"summary": x["summary"], "uid": x["uid"]}
                for x in r["service_response"][entity]["items"]]
    return None


def _name_matches(entry, name):
    """Does a list entry stand for the scanned product? Whole words only, so "Ei" does not tick off "Weizenmehl";
    a word of four letters or more may end a compound ("Milch" -> "Vollmilch")."""
    entry, name = (entry or "").strip().casefold(), (name or "")[:LONG].casefold()
    if not entry or len(entry) > len(name):
        return False
    if re.search(r"\W", entry):          # several words or "Coca-Cola": the whole entry, not one token
        return re.search(r"(?<!\w)" + re.escape(entry) + r"(?!\w)", name) is not None
    return any(w == entry or (len(entry) >= 4 and w.endswith(entry)) for w in re.findall(r"\w+", name))


def shopping_rename(entity, old, new, there=False):
    """Only for the Einkaufsliste integration: its entries are changed by name, so a renamed entry is ticked off
    and the new name added (the HA to-do lists are rewritten as a whole by shopping_list_new). The new entry comes
    first: if adding fails, the old one stays open. there: the new one is on the list already, the old one only goes."""
    if old == new:
        return
    found = next((item for item in external_items()
                  if external_label(item) == old or str(item.get("name") or "").strip() == old), None)
    if not there:
        call_service(EINKAUFSLISTE, "add_item", {"name": new, "added_by": "Fooodie"})
    # the same name (“1 l Milch” -> “Milch”) and nothing else that tells them apart: the Einkaufsliste merges the new entry
    # into the old one (same name, note, for whom and store) – ticking off by name would close the renamed entry, so the
    # old one stays (it now is the new one). With a note, a person or a store it adds a second entry: the old one closes.
    if found is None:
        return
    merged = (not there and str(found["name"]).strip().casefold() == new.strip().casefold()
              and not any(found.get(k) for k in ("note", "for_whom", "store")))
    if not merged:
        data = {"name": found["name"]}
        if found.get("store"):
            data["store"] = found["store"]
        call_service(EINKAUFSLISTE, "check_item", data)


def shopping_tick_off(entity, ingredient, name=None):
    """Tick off the first open entry that matches the ingredient. -> ticked text or None."""
    import ingredients
    if entity == EINKAUFSLISTE:
        for item in external_items():
            label = external_label(item)
            if too_long(label):
                continue
            parts = ingredients.split(label)
            if any(t["name"] == ingredient for t in parts) or _name_matches(label, name):
                data = {"name": item["name"]}
                if item.get("store"):
                    data["store"] = item["store"]
                call_service(EINKAUFSLISTE, "check_item", data)
                return label
        return None
    for e in list_entries(entity, "needs_action"):
        if too_long(e["summary"]):
            continue
        parts = ingredients.split(e["summary"])
        if any(t["name"] == ingredient for t in parts) or _name_matches(e["summary"], name):
            call_service("todo", "update_item", {"entity_id": entity, "item": e["uid"], "status": "completed"})
            return e["summary"]
    return None
