# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The API view /api/fooodie/…: who may do what (Home Assistant admin, normal user, anonymous), body limits, pictures,
the static panel and card."""

from __future__ import annotations

import asyncio
import io
import json
import os
import threading
from unittest.mock import MagicMock, patch

from PIL import Image
import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.core import HomeAssistant

from custom_components.fooodie.const import DOMAIN

from .conftest import ADMIN, USER


async def _clients(hass: HomeAssistant, hass_client, hass_read_only_access_token: str):
    return await hass_client(), await hass_client(hass_read_only_access_token)


async def test_anonymous_gets_nothing(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client_no_auth) -> None:
    c = await hass_client_no_auth()
    for path in ("/api/fooodie/status", "/api/fooodie/plan", "/api/fooodie/settings", "/api/fooodie/image/1.jpg"):
        assert (await c.get(path)).status == 401
    assert (await c.post("/api/fooodie/vote", json={})).status == 401
    # the panel page and the card themselves carry no data and are public like every frontend file
    r = await c.get("/fooodie_static/panel.html")
    assert r.status == 200
    assert "integration" in await r.text()
    assert (await c.get("/fooodie_static/card.js")).status == 200


async def test_status_and_rights(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client,
                                 hass_read_only_access_token: str) -> None:
    admin, user = await _clients(hass, hass_client, hass_read_only_access_token)
    r = await admin.get("/api/fooodie/status")
    assert r.status == 200
    st = await r.json()
    assert st["variant"] == "integration"
    assert st["configure"] is True
    assert st["voters"] == [ADMIN, USER]
    assert (await (await user.get("/api/fooodie/status")).json())["configure"] is False
    assert (await (await admin.get("/api/fooodie/me")).json()) == {"who": ADMIN}
    # settings: Home Assistant administrators only
    r = await admin.get("/api/fooodie/settings")
    assert r.status == 200
    keys = [f["key"] for f in (await r.json())["fields"]]
    assert "voters" in keys and "nas_folder" not in keys          # app-only settings are left out
    r = await user.get("/api/fooodie/settings")
    assert r.status == 400
    assert "administrators" in (await r.json())["error"]
    assert (await user.post("/api/fooodie/settings", json={"values": {"days": 3}})).status == 400
    r = await admin.post("/api/fooodie/settings", json={"values": {"days": 3}})
    assert r.status == 200
    assert hass.data[DOMAIN].core.runtime.get("FOOODIE_DAYS") == "3"
    assert "FOOODIE_DAYS" not in os.environ or os.environ["FOOODIE_DAYS"] != "3"     # never Home Assistant's environment
    # app-only routes do not exist here
    assert (await admin.post("/api/fooodie/device", json={})).status == 404
    assert (await admin.get("/api/fooodie/key")).status == 404


async def test_person_comes_from_the_login(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client,
                                          hass_read_only_access_token: str) -> None:
    admin, user = await _clients(hass, hass_client, hass_read_only_access_token)
    r = await user.post("/api/fooodie/recipe/new", json={"title": "Pfannkuchen", "ingredients": ["200 g Mehl", "2 Eier"],
                                                         "who": ADMIN})
    assert r.status == 400                         # someone else's name does not count
    r = await user.post("/api/fooodie/recipe/new", json={"title": "Pfannkuchen", "ingredients": ["200 g Mehl", "2 Eier"]})
    assert r.status == 200
    rid = (await r.json())["id"]
    r = await user.post("/api/fooodie/recipe/%d/comment" % rid, json={"text": "Mit Apfel!"})
    assert r.status == 200
    r = await admin.get("/api/fooodie/recipe/%d" % rid)
    assert (await r.json())["comments"][0]["who"] == USER
    # deleting a recipe: admins (Fooodie's admin list) only
    assert (await user.post("/api/fooodie/recipe/%d/delete" % rid, json={})).status == 400
    assert (await admin.post("/api/fooodie/recipe/%d/delete" % rid, json={})).status == 200
    assert (await admin.get("/api/fooodie/recipe/%d" % rid)).status == 400
    # only listed users: someone not in the lists sees nothing
    fooodie = hass.data[DOMAIN]
    await hass.async_add_executor_job(fooodie.core.settings.apply, {"voters": [ADMIN], "only_listed_users": True})
    r = await user.get("/api/fooodie/plan")
    assert r.status == 403


async def test_bodies_and_errors(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    c = await hass_client()
    assert (await c.post("/api/fooodie/rating", data=b"{nope", headers={"Content-Type": "application/json"})).status == 400
    assert (await c.post("/api/fooodie/rating", data=b"[1, 2]", headers={"Content-Type": "application/json"})).status == 400
    r = await c.post("/api/fooodie/remember", data=json.dumps(json.dumps({"name": "view", "value": "list"})),
                     headers={"Content-Type": "application/json"})
    assert r.status == 200                          # JSON sent as text (rest_command) is understood
    big = b'{"x": "' + b"a" * (5 * 1024 * 1024) + b'"}'
    assert (await c.post("/api/fooodie/rating", data=big, headers={"Content-Type": "application/json"})).status == 413
    assert (await c.get("/api/fooodie/nothing/here")).status == 404
    with patch("custom_components.fooodie.core.api.route", side_effect=RuntimeError("boom")):
        r = await c.get("/api/fooodie/plan")
    assert r.status == 500
    # a larger body is parsed outside the event loop
    r = await c.post("/api/fooodie/import", json={"text": "Rezept " + "x" * 190000, "rest": "x" * 110000})
    assert r.status == 200
    assert (await c.post("/api/fooodie/import", json={"text": "Rezept " + "x" * 300000})).status == 400


async def test_pictures(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    c = await hass_client()
    fooodie = hass.data[DOMAIN]
    rid = (await (await c.post("/api/fooodie/recipe/new", json={"title": "Bild", "ingredients": ["1 Ei"]})).json())["id"]
    b = io.BytesIO()
    Image.new("RGB", (800, 600), (200, 100, 50)).save(b, "JPEG")
    import base64
    r = await c.post("/api/fooodie/recipe/%d/image" % rid, json={"data": base64.b64encode(b.getvalue()).decode()})
    assert r.status == 200
    r = await c.get("/api/fooodie/image/%d.jpg" % rid)
    assert r.status == 200
    assert r.headers["Content-Type"] == "image/jpeg"
    assert "max-age" in r.headers["Cache-Control"]
    assert len(await r.read()) > 1000
    assert (await c.get("/api/fooodie/image/99999.jpg")).status == 404
    r = await c.get("/api/fooodie/image64/%d" % rid)
    assert (await r.json())["image"].startswith("data:image/jpeg;base64,")
    assert os.path.exists(os.path.join(hass.config.path("fooodie"), "images", "%d.jpg" % rid))
    r = await c.get("/api/fooodie/")
    assert r.status == 200 and "fooodie-card" in await r.text()          # the page itself, also through the API
    assert fooodie.core.db.PATH.startswith(hass.config.path("fooodie"))


async def test_not_ready_and_not_set_up(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    c = await hass_client()
    fooodie = hass.data[DOMAIN]
    fooodie.ready.clear()
    with patch("custom_components.fooodie.runner.asyncio.wait_for", side_effect=TimeoutError):
        assert (await c.get("/api/fooodie/status")).status == 503
    fooodie.ready.set()
    hass.data.pop(DOMAIN)
    assert (await c.get("/api/fooodie/status")).status == 503
    hass.data[DOMAIN] = fooodie


async def test_large_uploads_one_per_user(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client, hass_admin_user) -> None:
    from custom_components.fooodie import views
    c = await hass_client()
    big = {"Content-Length": str(8 * 1024 * 1024), "Content-Type": "application/json"}
    views._LARGE.add(hass_admin_user.id)          # this user's large upload is still running
    try:
        assert (await c.post("/api/fooodie/import", data=b" " * (8 * 1024 * 1024), headers=big)).status == 503
        # a small URL import does not need a slot (0.9.2). An address, not a name: looking up a name runs on a thread of
        # its own, which could outlast this test
        assert (await c.post("/api/fooodie/import", json={"url": "https://192.0.2.1/r"})).status != 503
    finally:
        views._LARGE.discard(hass_admin_user.id)
    # another user's stalled upload does not block this user (F38); only when all slots are taken.
    # Real bodies of the declared size, read by the real _read.
    large = b"{}" + b" " * (5 * 1024 * 1024)                # above MAX_BODY: needs a slot, still valid JSON
    views._LARGE.add("someone-else")
    try:
        assert (await c.post("/api/fooodie/import", data=large, headers={"Content-Type": "application/json"})).status != 503
        assert not views._LARGE - {"someone-else"}           # the slot is given back after the request
        views._LARGE.update({"b", "c"})
        assert (await c.post("/api/fooodie/import", data=large, headers={"Content-Type": "application/json"})).status == 503
    finally:
        views._LARGE.clear()
    # the slot is held until the core is done with the parsed upload, not only while the body is read
    fooodie, seen = hass.data[DOMAIN], []
    real_api = fooodie.async_api

    async def api_sees_slot(*a):
        seen.append(hass_admin_user.id in views._LARGE)
        return await real_api(*a)

    with patch.object(fooodie, "async_api", new=api_sees_slot):
        await c.post("/api/fooodie/import", data=large, headers={"Content-Type": "application/json"})
    assert seen == [True] and not views._LARGE

    async def stalled(*_a):                                 # a real coroutine function: patch.object would make
        await asyncio.sleep(1)                                # an AsyncMock that returns the lambda's coroutine unawaited

    with patch.object(views, "READ_TIME", 0.01), patch.object(views, "_read", new=stalled):
        r = await c.post("/api/fooodie/import", data=large, headers={"Content-Type": "application/json"})
        assert r.status == 408
    assert not views._LARGE
    r = await c.post("/api/fooodie/import", data=b"x" * 10, headers={"Content-Length": str(80 * 1024 * 1024)})
    assert r.status == 413


async def test_large_upload_slot_outlives_a_cancelled_request(hass: HomeAssistant, setup_fooodie: MockConfigEntry,
                                                             hass_admin_user) -> None:
    """The client goes away while the core still works on its upload: the slot stays taken until that work ends."""
    from homeassistant.components.http import KEY_HASS, KEY_HASS_USER

    from custom_components.fooodie import views

    started, release = asyncio.Event(), asyncio.Event()

    async def working(*_a):
        started.set()
        await release.wait()
        return views._error("done", 200)

    class Request(dict):
        content_length = 8 * 1024 * 1024
        app = {KEY_HASS: hass}

    request = Request({KEY_HASS_USER: hass_admin_user})
    with patch.object(views.FooodieApiView, "_answer", new=working):
        call = asyncio.ensure_future(views.FooodieApiView()._go(request, "POST", "import"))
        await started.wait()
        call.cancel()                                       # the request handler is cancelled (client disconnected)
        await asyncio.gather(call, return_exceptions=True)
        assert hass_admin_user.id in views._LARGE           # the work goes on, so does the slot
        release.set()
        await hass.async_block_till_done(wait_background_tasks=True)
    assert not views._LARGE


async def test_uploads_only_for_someone_who_may_plan(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    """F9: a large upload is read only for a Home Assistant user whose Fooodie person may plan."""
    c = await hass_client()
    large = b"{}" + b" " * (5 * 1024 * 1024)
    fooodie = hass.data[DOMAIN]
    with patch.object(fooodie, "may_plan", return_value=False):
        assert (await c.post("/api/fooodie/import", data=large, headers={"Content-Type": "application/json"})).status == 413
    assert fooodie.may_plan(None) is False
    assert fooodie.may_plan(ADMIN) is True
    assert fooodie.may_plan("Nobody Here") is False


async def test_json_as_text_is_parsed_outside_the_loop(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    """F7: JSON sent as a JSON string (rest_command) is parsed in the executor when it is large, as the outer one."""
    from custom_components.fooodie import views
    c = await hass_client()
    inner = json.dumps({"x": "y" * (views.PARSE_IN_EXECUTOR + 10)})
    seen = []

    async def answered(user, method, path, q, data, language):
        seen.append(data)
        return 200, b"{}", "json"

    fooodie = hass.data[DOMAIN]
    with patch.object(hass, "async_add_executor_job", wraps=hass.async_add_executor_job) as job, \
            patch.object(fooodie, "async_api", new=answered):
        r = await c.post("/api/fooodie/vote", data=json.dumps(inner).encode(), headers={"Content-Type": "application/json"})
        assert r.status == 200
        assert sum(1 for x in job.call_args_list if x.args and x.args[0] is views._loads) == 2
    assert seen == [json.loads(inner)]
    assert (await c.post("/api/fooodie/vote", data=json.dumps("not json").encode())).status == 400


async def test_one_user_cannot_hold_every_worker(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client,
                                                hass_admin_user) -> None:
    """F10: at most MAX_PER_USER requests of one user at once; API calls run in Fooodie's own pool, a full queue is 503."""
    from custom_components.fooodie import views
    c = await hass_client()
    views._BUSY[hass_admin_user.id] = views.MAX_PER_USER
    try:
        r = await c.get("/api/fooodie/status", headers={"X-Language": "de"})
        assert (r.status, (await r.json())["error"][:13]) == (429, "Zu viele Anfr")     # in the language of the card
    finally:
        views._BUSY.pop(hass_admin_user.id, None)
    assert (await c.get("/api/fooodie/status")).status == 200
    assert not views._BUSY                                   # counted down again
    fooodie = hass.data[DOMAIN]
    from custom_components.fooodie import runner
    fooodie.api_open = runner.API_QUEUE
    try:
        r = await c.get("/api/fooodie/status", headers={"X-Language": "de"})
        assert (r.status, (await r.json())["error"][:13]) == (503, "Zu viele Anfr")
    finally:
        fooodie.api_open = 0
    core, fooodie.core = fooodie.core, None
    try:
        assert fooodie.said("Not valid JSON.", "de") == "Not valid JSON."              # not running: in English
    finally:
        fooodie.core = core
    pool, fooodie.api_pool = fooodie.api_pool, None
    try:
        assert (await c.get("/api/fooodie/status")).status == 503
    finally:
        fooodie.api_pool = pool


async def test_users_together_leave_a_worker_free(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client,
                                                  hass_admin_user) -> None:
    """scan 2026-12-19 F18: two users with slow POSTs cannot hold all six workers; someone new still gets one. The
    panel's parallel GETs are never refused for what others do (review of #183)."""
    from custom_components.fooodie import views
    c = await hass_client()
    me = hass_admin_user.id

    async def answered(user, method, path, q, data, language):
        await asyncio.sleep(0)
        return 200, b"{}", "json"

    others = {"someone-else": views.MAX_PER_USER, "a-third": views.SHARED - views.MAX_PER_USER}
    views._BUSY.update(others)
    views._POSTS.update(others)
    try:
        with patch.object(hass.data[DOMAIN], "async_api", new=answered):
            loads = await asyncio.gather(*(c.get("/api/fooodie/status") for _ in range(views.MAX_PER_USER)))
            assert [r.status for r in loads] == [200] * views.MAX_PER_USER          # a panel load at the same time
            assert (await c.post("/api/fooodie/vote", json={})).status == 200        # the first POST of a user is let in
            views._BUSY[me] = views._POSTS[me] = 1
            assert (await c.post("/api/fooodie/vote", json={})).status == 429        # a further one of a user already waiting
            assert (await c.get("/api/fooodie/status")).status == 200               # a GET of that user still goes
            assert views._BUSY[me] == views._POSTS[me] == 1                         # counted down again
    finally:
        for user in (me, *others):
            views._BUSY.pop(user, None)
            views._POSTS.pop(user, None)
    assert not views._BUSY and not views._POSTS


async def test_json_with_too_many_values_is_not_built(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    """scan 2026-12-19 F4: "[{},{},…]" is refused before it is parsed, as bytes and as JSON sent as text."""
    from custom_components.fooodie import views
    c = await hass_client()
    many = b'{"x": [' + b"{}," * (views.JSON_ITEMS + 1) + b'{}]}'
    r = await c.post("/api/fooodie/vote", data=many, headers={"Content-Type": "application/json"})
    assert r.status == 400
    # only views' own reference to json is replaced: HA's other threads keep the real json.loads
    with patch.object(views, "json") as parser:
        for raw in (many, many.decode()):
            with pytest.raises(ValueError):
                views._loads(raw)
    parser.loads.assert_not_called()                    # refused before the parser built anything
    assert views._loads('{"a": [1, 2]}') == {"a": [1, 2]}
    # deeply nested, with few values: refused with 400 (on 3.14 the parser takes it and the body is refused later), not
    # an error escaping the view
    deep = b"[" * 100_000 + b"]" * 100_000
    assert (await c.post("/api/fooodie/vote", data=deep, headers={"Content-Type": "application/json"})).status == 400
    # how deep the parser goes depends on the Python version (3.14 takes this one): the parser's RecursionError is
    # simulated, so its translation into invalid JSON is checked on every version
    with patch.object(views, "json", **{"loads.side_effect": RecursionError}), \
            pytest.raises(ValueError, match="nested too deep"):
        views._loads(deep)
    assert views._loads(b'{"a": [1, 2]}') == {"a": [1, 2]}


async def test_a_request_gone_away_keeps_its_places_until_the_job_is_done(hass: HomeAssistant, setup_fooodie: MockConfigEntry,
                                                                         hass_admin_user) -> None:
    """CodeRabbit on #176: a client that goes away does not free the queue place of a job that still holds a worker."""
    fooodie = hass.data[DOMAIN]
    started, release = threading.Event(), threading.Event()

    def slow(*_a):
        started.set()
        release.wait(10)
        return 200, b"{}", "json"

    with patch.object(fooodie, "_api", side_effect=slow):
        call = asyncio.ensure_future(fooodie.async_api(hass_admin_user, "GET", "/status", {}, {}, "en"))
        assert await hass.async_add_executor_job(started.wait, 10)
        assert fooodie.api_open == 1
        call.cancel()
        try:
            await call
        except asyncio.CancelledError:
            pass
        assert fooodie.api_open == 1                     # the job still runs: its place stays taken
        release.set()
        for _ in range(200):
            if not fooodie.api_open:
                break
            await asyncio.sleep(0.01)
        assert fooodie.api_open == 0                     # free once it is done


async def test_a_users_slot_stays_taken_until_the_work_is_done(hass: HomeAssistant, setup_fooodie: MockConfigEntry,
                                                              hass_admin_user) -> None:
    """CodeRabbit on #176: the per-user count keeps a request whose client went away until its work has ended."""
    from homeassistant.components.http import KEY_HASS, KEY_HASS_USER

    from custom_components.fooodie import views
    go_on = asyncio.Event()

    async def work(*_a):
        await go_on.wait()
        raise RuntimeError("failed after the client left")      # retrieved, not lost

    request = MagicMock()
    request.app = {KEY_HASS: hass}
    request.get = lambda key, default=None: hass_admin_user if key == KEY_HASS_USER else default
    view = views.FooodieApiView()
    views._BUSY[hass_admin_user.id] = 1                  # another request of the same user is running
    try:
        with patch.object(view, "_go_counted", side_effect=work):
            call = asyncio.ensure_future(view._go(request, "GET", "status"))
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            assert views._BUSY[hass_admin_user.id] == 2
            call.cancel()
            try:
                await call
            except asyncio.CancelledError:
                pass
            assert views._BUSY[hass_admin_user.id] == 2  # the work goes on: the slot stays taken
            go_on.set()
            await hass.async_block_till_done(wait_background_tasks=True)
        assert views._BUSY[hass_admin_user.id] == 1      # this one's slot is free, the other's still taken
    finally:
        views._BUSY.pop(hass_admin_user.id, None)

