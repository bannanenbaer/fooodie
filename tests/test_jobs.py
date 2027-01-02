# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Background jobs on timers, the bridge into Home Assistant, the voice assistant."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import os
from pathlib import Path
import threading
import time
from unittest.mock import MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.setup import async_setup_component
import homeassistant.util.dt as dt_util

from custom_components.fooodie import voice as voice_module
from custom_components.fooodie.bridge import Bridge, BridgeError, Stopped
from custom_components.fooodie.const import DOMAIN, WORKERS

from .conftest import ADMIN

RECIPE = {"title": "Pasta", "ingredients": ["200 g Nudeln", "Salz"], "steps": ["Kochen."], "image": None}


async def _idle(hass: HomeAssistant, fooodie) -> None:
    for _n in range(200):
        await hass.async_block_till_done()
        if not fooodie._running:
            return
        await asyncio.sleep(0.02)


async def test_import_runs_in_the_pool_right_away(hass: HomeAssistant, setup_fooodie: MockConfigEntry, hass_client) -> None:
    fooodie = hass.data[DOMAIN]
    c = await hass_client()
    with patch("custom_components.fooodie.core.recipe_import.off_pasted", return_value=dict(RECIPE)) as off:
        r = await c.post("/api/fooodie/import", json={"text": "Pasta\n200 g Nudeln"})
        job = (await r.json())["job"]
        await _idle(hass, fooodie)
    off.assert_called_once()
    j = await (await c.get("/api/fooodie/import/%d" % job)).json()
    assert j["status"] == "done"
    assert j["recipe"]["title"] == "Pasta"


async def test_the_old_copy_of_the_database_goes(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """The copy made before a rebuild holds names and allergies: it goes after a month, without a restart."""
    fooodie = hass.data[DOMAIN]
    db = fooodie.core.db
    await _idle(hass, fooodie)
    copy = Path(db.PATH + db.COPY_SUFFIX)
    for days, there in ((db.COPY_DAYS - 1, True), (db.COPY_DAYS + 1, False)):
        await hass.async_add_executor_job(copy.write_bytes, b"copy")
        made = time.time() - days * 86400
        await hass.async_add_executor_job(os.utime, copy, (made, made))
        with patch.object(fooodie, "_ai_round"):
            fooodie._tick_ai_round()
            await _idle(hass, fooodie)
        assert await hass.async_add_executor_job(copy.exists) is there


async def test_timers_start_rounds_once(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    fooodie = hass.data[DOMAIN]
    core = fooodie.core
    core.classify.wake.clear()  # the trigger events live as long as the process
    core.filters.wake.clear()
    await _idle(hass, fooodie)                  # the first timers round right after start: done before the patches
    with patch.object(core.reminders, "check") as check, patch.object(core.api, "step_images_once", side_effect=[5, None, 3600]) as step, \
            patch.object(core.classify, "once") as cl, patch.object(core.filters, "once") as fi, \
            patch.object(core.timers, "check") as timers:
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
        await _idle(hass, fooodie)
        assert check.called
        assert timers.called                    # kitchen timers are checked every few seconds
        assert step.call_count == 3
        assert not cl.called                    # nothing triggered yet
        core.classify.trigger()
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=8))
        await _idle(hass, fooodie)
        assert cl.call_count == 1 and not fi.called
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=7))
        await _idle(hass, fooodie)
        assert cl.call_count == 2 and fi.call_count == 1
        assert core.filters.works[0] is False


async def test_a_running_job_is_not_started_twice(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    fooodie = hass.data[DOMAIN]
    gate = asyncio.Event()
    calls = []

    def slow() -> None:
        calls.append(1)
        asyncio.run_coroutine_threadsafe(gate.wait(), hass.loop).result(5)
    first = fooodie.job("x", slow)
    assert fooodie.job("x", slow) is None
    gate.set()
    await first
    assert calls == [1]
    fooodie.spawn(lambda: 1 / 0)                 # a failing job is logged, the worker lives on
    assert await fooodie.job("y", lambda: 42) == 42


async def test_a_service_not_done_in_time_is_withdrawn(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """It does not take effect later, when Fooodie runs again."""
    bridge: Bridge = hass.data[DOMAIN].core.ha.bridge
    done: list[float] = []

    async def volume(call: ServiceCall) -> None:
        await asyncio.sleep(call.data["takes"])
        done.append(call.data["takes"])
    hass.services.async_register("media_player", "volume_set", volume)

    def ask(takes: float, seconds: float) -> None:
        bridge.service_until("media_player", "volume_set", {"takes": takes}, time.monotonic() + seconds)
    await hass.async_add_executor_job(ask, 0, 5)
    for takes, seconds in ((0.5, 0.1), (0, -1)):          # too slow; held up until after the deadline
        with pytest.raises(TimeoutError):
            await hass.async_add_executor_job(ask, takes, seconds)
    await asyncio.sleep(0.6)
    assert done == [0]
    with pytest.raises(BridgeError):
        Stopped().service_until("media_player", "volume_set", {}, 1)


async def test_bridge_answers_the_rest_paths(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    bridge: Bridge = hass.data[DOMAIN].core.ha.bridge
    calls = async_mock_service(hass, "notify", "mobile_app_alex")
    hass.services.async_register("todo", "get_items", lambda call: {"todo.list": {"items": [{"summary": "Milch", "uid": "1"}]}},
                                 supports_response=SupportsResponse.ONLY)
    hass.states.async_set("todo.list", "1", {"friendly_name": "Liste"})

    def work() -> list:
        res = [bridge.call("/services/notify/mobile_app_alex", {"message": "hi"})]
        res.append(bridge.call("/services/todo/get_items?return_response", {"entity_id": "todo.list"}))
        res.append(bridge.call("/states/todo.list"))
        res.append(bridge.call("/states/sensor.none"))
        res.append(bridge.call("/states/sensor.fooodie_round", {"state": "active", "attributes": {"x": 1}}))
        res.append([s["entity_id"] for s in bridge.call("/states")])
        res.append(bridge.call("/config")["version"])
        res.append({d["domain"] for d in bridge.call("/services")})
        res.append([u["name"] for u in bridge.users()])
        try:
            bridge.call("/config/automation/config/x", {})
        except BridgeError as e:
            res.append(str(e))
        return res
    r = await hass.async_add_executor_job(work)
    assert len(calls) == 1 and calls[0].data == {"message": "hi"}
    assert r[1]["service_response"]["todo.list"]["items"][0]["summary"] == "Milch"
    assert r[2]["attributes"]["friendly_name"] == "Liste"
    assert r[3] is None
    assert r[4]["state"] == "active"
    assert "todo.list" in r[5]
    assert r[6]
    assert {"notify", "todo"} <= r[7]
    assert ADMIN in r[8]
    assert "Not available" in r[9]
    assert bridge.versions()["version"] == hass.data[DOMAIN].version
    with pytest.raises(RuntimeError):                # never from the event loop – it would wait for itself
        bridge.call("/config")


async def test_shopping_list_and_notification_through_home_assistant(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    core = hass.data[DOMAIN].core
    sent = async_mock_service(hass, "notify", "mobile_app_alex")
    await hass.async_add_executor_job(core.settings.apply, {"notify": ["%s=mobile_app_alex" % ADMIN]})
    reached = await hass.async_add_executor_job(core.api.message, [ADMIN], "Titel", "Text")
    assert reached == [ADMIN]
    assert sent[0].data["title"] == "Titel"


async def test_voice_assistant_answers_through_assist(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    fooodie = hass.data[DOMAIN]
    await hass.async_add_executor_job(fooodie.core.settings.apply, {"voice_assistant": "on"})
    await hass.async_add_executor_job(fooodie.core.assist.setup, True, False)
    await hass.async_block_till_done()
    assert fooodie.voice._unsubs
    with patch.object(fooodie.core.api, "assist_answer", return_value={"answer": "Heute gibt es Pasta."}) as answer:
        r = await conversation.async_converse(hass, "what's for dinner today", None, Context(), language="en")
    assert r.response.speech["plain"]["speech"] == "Heute gibt es Pasta."
    assert answer.call_args[0][0]["intent"] == "meal"
    assert answer.call_args[0][1] == ("household", None)
    # a logged-in person: who speaks comes from the conversation
    admin = next(u for u in await hass.auth.async_get_users() if u.name == ADMIN)
    with patch.object(fooodie.core.api, "assist_answer", return_value={"answer": "ok"}) as answer:
        await conversation.async_converse(hass, "what's on the meal plan", None, Context(user_id=admin.id), language="en")
    assert answer.call_args[0][1] == ("person", ADMIN)
    with patch.object(fooodie.core.api, "assist_answer", return_value={"answer": "ok"}) as answer:
        await conversation.async_converse(hass, "what's on the meal plan", None, Context(user_id="nobody"), language="en")
    assert answer.call_args[0][1] == ("no", None)
    await hass.async_add_executor_job(fooodie.core.assist.setup, False)
    await hass.async_block_till_done()
    assert not fooodie.voice._unsubs


async def test_voice_answers_in_its_own_pool(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """Gemini 3.3: a spoken question never waits behind minutes of imports or AI rounds in the small worker pool."""
    fooodie = hass.data[DOMAIN]
    assert fooodie.voice_pool is not None and fooodie.voice_pool is not fooodie.pool
    go = threading.Event()
    busy = [fooodie.pool.submit(go.wait, 30) for _ in range(WORKERS)]          # every worker has something long to do
    try:
        ui = MagicMock(language="en", satellite_id=None, device_id=None, context=None)
        with patch.object(fooodie, "assist_answer", return_value="Pasta."):
            answer = await asyncio.wait_for(fooodie.voice._callback("meal")(ui, MagicMock(entities={})), 10)
    finally:
        go.set()
    assert answer == "Pasta."
    assert all(f.result(10) for f in busy)


async def test_voice_limits_the_sentences_waiting(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """A script saying one sentence after the other fills no endless queue."""
    fooodie = hass.data[DOMAIN]
    voice = fooodie.voice
    work: list[asyncio.Future] = []

    def job(*_a, **_kw):
        work.append(hass.loop.create_future())
        return work[-1]

    def ask(user_id=None, device=None):
        ui = MagicMock(language="en", satellite_id=None, device_id=device, context=MagicMock(user_id=user_id))
        return hass.async_create_task(voice._callback("meal")(ui, MagicMock(entities={})))

    with patch.object(fooodie, "job", side_effect=job):
        first = [ask("u1") for _n in range(voice_module.PER_SPEAKER)]
        await asyncio.sleep(0)
        assert await ask("u1") == voice_module.BUSY
        other = ask(device="kitchen")                       # another speaker still gets an answer
        await asyncio.sleep(0)
        first[0].cancel()                                   # whoever asked went away: the work still counts
        await asyncio.sleep(0)
        assert await ask("u1") == voice_module.BUSY
        with patch.object(voice_module, "WAITING", 4):
            assert await ask("u2") == voice_module.BUSY     # too many of all together
        for f in work:
            f.set_result("Pasta.")
        assert await other == "Pasta."
        assert [await f for f in first[1:]] == ["Pasta."] * 2
        assert not voice._open
        again = ask("u1")
        await asyncio.sleep(0)
        work[-1].set_result(None)
        assert await again == voice_module.NO_ANSWER


async def test_voice_answers_the_next_sentence_while_a_cancelled_one_works(
        hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """The work outlives the sentence it is for: its name must not be free for the next one (id() is given out again)."""
    names: list[str] = []

    def job(name, *_a, **_kw):
        names.append(name)
        fut = hass.loop.create_future()
        fut.set_result("Pasta.")
        return fut

    fooodie = hass.data[DOMAIN]
    ui = MagicMock(language="en", satellite_id=None, device_id="kitchen", context=None)
    with patch.object(fooodie, "job", side_effect=job):
        for _n in range(2):
            assert await fooodie.voice._callback("meal")(ui, MagicMock(entities={})) == "Pasta."
    assert len(set(names)) == 2


async def test_voice_without_conversation(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    fooodie = hass.data[DOMAIN]
    with patch("homeassistant.components.conversation.agent_manager.get_agent_manager", side_effect=KeyError):
        fooodie.voice.set({"meal": ["what's for dinner"]})
    assert not fooodie.voice._unsubs
    with patch.object(fooodie, "job", return_value=None):
        cb = fooodie.voice._callback("meal")
        ui = MagicMock(language="en", satellite_id=None, device_id=None, context=None)
        assert await cb(ui, MagicMock(entities={})) == "Fooodie is not answering right now."
