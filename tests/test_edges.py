# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Edge cases: the cooking-step event, the voice assistant after a restart, AI rounds, a Fooodie that never started,
unreadable pictures, chunked, stalled and empty bodies, a cancelled large upload."""

from __future__ import annotations

import asyncio
import contextlib
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import time
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, callback

from custom_components.fooodie import views
from custom_components.fooodie.const import DOMAIN, MAX_BODY, STEP_IMAGES_PER_ROUND
from custom_components.fooodie.runner import Fooodie


async def test_bridge_fires_the_cooking_step_event(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    bridge = hass.data[DOMAIN].core.ha.bridge
    seen: list[dict] = []
    hass.bus.async_listen("fooodie_cooking_step", callback(lambda e: seen.append(dict(e.data))))
    r = await hass.async_add_executor_job(bridge.call, "/events/fooodie_cooking_step", {"step": 2})
    await hass.async_block_till_done()
    assert r == {"message": "Event fired"}
    assert seen == [{"step": 2}]


async def test_voice_assistant_set_up_again_after_a_restart(hass: HomeAssistant, setup_fooodie: MockConfigEntry,
                                                             caplog: pytest.LogCaptureFixture) -> None:
    fooodie = hass.data[DOMAIN]
    core = fooodie.core
    value = core.settings.value

    def on(key: str, *a: object) -> object:
        return "on" if key == "voice_assistant" else value(key, *a)
    with patch.object(core.settings, "value", side_effect=on), patch.object(core.assist, "setup") as setup:
        await hass.async_add_executor_job(fooodie._prepare)
    setup.assert_called_once_with(True, ai=False)
    # if it fails, Fooodie starts anyway and says why
    with patch.object(core.settings, "value", side_effect=on), patch.object(core.assist, "setup", side_effect=RuntimeError("no assist")):
        await hass.async_add_executor_job(fooodie._prepare)
    assert "voice assistant not set up" in caplog.text


async def test_ai_rounds_only_do_what_was_triggered(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    fooodie = hass.data[DOMAIN]
    core = fooodie.core
    core.classify.wake.clear()
    core.filters.wake.clear()
    with patch.object(fooodie, "job") as job:
        fooodie._tick_ai()                       # nothing triggered: no round
    assert not job.called
    core.filters.wake.set()                      # only the filters were triggered
    with patch.object(core.classify, "once") as cl, patch.object(core.filters, "once") as fi:
        await hass.async_add_executor_job(fooodie._ai_round, False)
    assert not cl.called
    assert fi.call_count == 1
    assert not core.filters.wake.is_set()


async def test_the_old_copy_of_the_database_goes(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """The copy made before a rebuild holds names and allergies: it goes after a month, without a restart."""
    fooodie = hass.data[DOMAIN]
    db = fooodie.core.db
    copy = Path(db.PATH + db.COPY_SUFFIX)
    for days, there in ((db.COPY_DAYS - 1, True), (db.COPY_DAYS + 1, False)):
        await hass.async_add_executor_job(copy.write_bytes, b"copy")
        made = time.time() - days * 86400
        await hass.async_add_executor_job(os.utime, copy, (made, made))
        with patch.object(fooodie, "_ai_round"):
            fooodie._tick_ai_round()
            await hass.async_block_till_done()
        assert await hass.async_add_executor_job(copy.exists) is there


async def test_no_speaker_stays_loud_when_home_assistant_stops(hass: HomeAssistant,
                                                               setup_fooodie: MockConfigEntry) -> None:
    """Home Assistant does not unload integrations when it stops: Fooodie hears of it itself."""
    announce = hass.data[DOMAIN].core.announce
    with patch.object(announce, "stop") as stop:
        hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
        await hass.async_block_till_done()
    stop.assert_called_once_with(5)


async def test_a_fooodie_that_never_started_stops_quietly(hass: HomeAssistant) -> None:
    f = Fooodie(hass, "1")
    await f.async_quiet()                        # nothing loaded: nothing to end
    assert f.spawn(print) is None                # no pool: nothing runs
    f.pool = ThreadPoolExecutor(1)
    f.pool.shutdown()
    assert f.spawn(print) is None                # shut down between the look and the start: the same
    f.pool = None
    f._voice_set({"x": 1})                       # no voice assistant wired: nothing to tell
    await f.async_stop()
    assert f.pool is None
    assert f.core is None and f.locked("en") is None


async def test_a_picture_that_cannot_be_read_is_not_found(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    core = hass.data[DOMAIN].core
    c = await hass_client()
    with patch.object(core.api, "handle", return_value=(200, ("image", "/nowhere.jpg"))), \
            patch.object(core.api.recipe_import, "read_picture", side_effect=OSError("gone")) as read:
        r = await c.get("/api/fooodie/image/1.jpg")
    assert r.status == 404
    assert await r.json() == {"error": "not found"}
    read.assert_called_once_with("/nowhere.jpg")


async def test_bodies_without_length_stalled_or_empty(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    c = await hass_client()

    async def chunks():
        for _n in range(MAX_BODY // (256 * 1024) + 1):
            yield b"a" * (256 * 1024)
    # no Content-Length (chunked): the limit is checked while reading
    r = await c.post("/api/fooodie/rating", data=chunks(), headers={"Content-Type": "application/json"})
    assert r.status == 413

    async def stalled(_request: object, _limit: int) -> bytes:
        await asyncio.sleep(5)
        return b"{}"
    with patch.object(views, "_read", stalled), patch.object(views, "READ_TIME", 0.01):
        r = await c.post("/api/fooodie/rating", json={})
    assert r.status == 408
    # an empty body is an empty object, not invalid JSON
    core = hass.data[DOMAIN].core
    with patch.object(core.api, "handle", return_value=(200, {"ok": True})) as handle:
        r = await c.post("/api/fooodie/remember")
    assert r.status == 200
    assert handle.call_args.args[4] == {}            # the core gets an empty object


async def test_too_large_while_locked_says_locked(hass: HomeAssistant, setup_fooodie: MockConfigEntry,
                                                  hass_client) -> None:
    """The card takes its saved plans away when it hears that: said before “too large”."""
    c = await hass_client()

    async def chunks():
        for _n in range(MAX_BODY // (256 * 1024) + 1):
            yield b"a" * (256 * 1024)
    # the length announced only comes last: this connection is of no use afterwards
    announced = {"Content-Type": "application/json", "Content-Length": str(MAX_BODY + 1), "Connection": "close"}
    with patch.object(hass.data[DOMAIN].core.plan, "locked", return_value="It is locked."):
        for body, headers in ((chunks(), {"Content-Type": "application/json"}), (b"{}", announced)):
            r = await c.post("/api/fooodie/rating", data=body, headers=headers)
            assert (r.status, await r.json()) == (503, {"error": "It is locked.", "code": "locked"})


async def test_a_cancelled_large_upload_frees_its_slot() -> None:
    task = asyncio.ensure_future(asyncio.sleep(10))
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    views._LARGE.add("someone")
    try:
        views._done(task, "someone")
        assert "someone" not in views._LARGE
    finally:
        views._LARGE.discard("someone")            # never left for the other tests


async def test_step_pictures_stop_after_one_round_of_work(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    fooodie = hass.data[DOMAIN]
    with patch.object(fooodie.core.api, "step_images_once", return_value=5) as step:     # always more to do
        await hass.async_add_executor_job(fooodie._step_images_round)
    assert step.call_count == STEP_IMAGES_PER_ROUND             # one round at most, the rest on the next timer


async def test_bridge_lists_an_integrations_entries(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """Shopping at retailers asks whether an integration is set up and signed in (its entries and their state)."""
    bridge = hass.data[DOMAIN].core.ha.bridge
    found = await hass.async_add_executor_job(bridge.call, "/config/config_entries/entry?domain=%s" % DOMAIN)
    assert found == [{"entry_id": setup_fooodie.entry_id, "domain": DOMAIN, "state": "loaded"}]
    assert await hass.async_add_executor_job(bridge.call, "/config/config_entries/entry?domain=picnic") == []
