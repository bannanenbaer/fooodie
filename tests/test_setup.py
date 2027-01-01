# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Config flow, setup and unload, panel and card, the app check, migrations in the background."""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant import config_entries
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, DATA_PANELS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir

from custom_components.fooodie.const import DOMAIN, ISSUE_APP_RUNNING, PANEL_PATH


async def test_config_flow_creates_one_entry(hass: HomeAssistant) -> None:
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] is FlowResultType.FORM
    assert r["step_id"] == "user"
    assert not r["errors"]
    with patch("custom_components.fooodie.async_setup_entry", return_value=True):
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["title"] == "Fooodie"
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] is FlowResultType.ABORT
    assert r["reason"] == "single_instance_allowed"


async def test_config_flow_warns_about_the_app(hass: HomeAssistant) -> None:
    hass.config.components.add("hassio")
    with patch("homeassistant.components.hassio.get_addons_info", return_value={"6f55c9f0_fooodie": {"state": "started"},
                                                                                "local_familie_essen": {"state": "started"}}):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["errors"] == {"base": "app_running"}
    assert r["description_placeholders"]["app"] == "6f55c9f0_fooodie"


def test_panel_loads_the_card_of_this_release() -> None:
    """The bundled panel.html asks for card.js with this release's version – a fixed one kept an old card in the browser."""
    folder = os.path.join(os.path.dirname(os.path.dirname(__file__)), "custom_components", "fooodie")
    with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as f:
        version = json.load(f)["version"]
    with open(os.path.join(folder, "www", "panel.html"), encoding="utf-8") as f:
        page = f.read()
    assert page.count('src="card.js?v=') == 1
    assert 'src="card.js?v=%s"' % version in page


async def test_setup_registers_panel_card_and_view_then_unloads(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    fooodie = hass.data[DOMAIN]
    panel = hass.data[DATA_PANELS][PANEL_PATH]
    assert panel.component_name == "iframe"
    assert panel.config["url"].startswith("/fooodie_static/panel.html?integration=1")
    assert any(u.startswith("/fooodie_static/card.js") for u in hass.data[DATA_EXTRA_MODULE_URL].urls)
    assert fooodie.timings["setup_ms"] < 5000
    assert os.path.isdir(hass.config.path("fooodie"))
    assert setup_fooodie.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(setup_fooodie.entry_id)
    await hass.async_block_till_done()
    assert PANEL_PATH not in hass.data[DATA_PANELS]
    assert not any(u.startswith("/fooodie_static/card.js") for u in hass.data[DATA_EXTRA_MODULE_URL].urls)
    assert DOMAIN not in hass.data
    assert fooodie.pool is None
    # a job that outlived the shutdown gets the error the core handles, a late request a clear 503 (Gemini 3.2)
    from custom_components.fooodie.bridge import BridgeError
    with pytest.raises(BridgeError):
        fooodie.core.ha.call("/states")
    with pytest.raises(BridgeError):                      # a job that asked “available?” just before the stop
        fooodie.core.ha.bridge.users()
    assert fooodie.core.ha.bridge.versions() == {}
    # nobody is remembered as “no admin” for the integration that is loaded again: not known is not the same as none
    from custom_components.fooodie.core import ha_users
    ha_users._cache.update({"ts": 0, "user": None})
    assert ha_users.user() is None
    assert fooodie.core.ha.bridge.voice(None) is None
    status, body, _kind = await fooodie.async_api(None, "GET", "/status", {}, {}, "en")
    assert (status, json.loads(body)["error"]) == (503, "Fooodie is stopping – try again in a moment.")
    # set up again in the same run: views are not registered twice, the stored settings come back
    assert await hass.config_entries.async_setup(setup_fooodie.entry_id)
    await hass.async_block_till_done()
    await hass.data[DOMAIN].ready.wait()
    assert hass.data[DOMAIN].core.plan.voters() == ["Alex Example", "Sam Example"]


async def test_migrations_run_in_the_background(hass: HomeAssistant, hass_admin_user) -> None:
    """Setup returns before the database is migrated; an old database file gets its new columns."""
    folder = hass.config.path("fooodie")

    def old_database() -> None:
        os.makedirs(folder, exist_ok=True)
        c = sqlite3.connect(os.path.join(folder, "fooodie.db"))
        c.execute("CREATE TABLE imports (id INTEGER PRIMARY KEY, url TEXT, who TEXT, status TEXT, recipe_id INTEGER, error TEXT, "
                  "ts REAL, auto INTEGER DEFAULT 0)")
        c.execute("INSERT INTO imports (url, who, status, ts) VALUES ('https://x.example/r', 'A', 'running', 1)")
        c.commit()
        c.close()
    await hass.async_add_executor_job(old_database)
    gate = threading.Event()
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    from custom_components.fooodie.runner import Fooodie
    real = Fooodie._prepare

    def slow(self: Fooodie) -> None:
        gate.wait(10)
        real(self)
    with patch.object(Fooodie, "_prepare", slow):
        assert await hass.config_entries.async_setup(entry.entry_id)
        fooodie = hass.data[DOMAIN]
        assert not fooodie.ready.is_set()              # setup is done, the migration still waits
        gate.set()
        await asyncio.wait_for(fooodie.ready.wait(), 10)
    db = fooodie.core.db
    columns = await hass.async_add_executor_job(lambda: {r["name"] for r in db.rows("PRAGMA table_info(imports)")})
    assert "text" in columns
    job = await hass.async_add_executor_job(db.one, "SELECT status, error FROM imports")
    assert job["status"] == "error"
    assert "Interrupted" in job["error"]
    assert fooodie.timings["prepare_ms"] > 0
    await hass.config_entries.async_unload(entry.entry_id)


async def test_a_failed_start_is_said_and_tried_again(hass: HomeAssistant, hass_admin_user) -> None:
    """Codex 18: a preparation that fails once (a locked database) is not left “starting” for good – the API says so
    at once, the next try succeeds, the timers start once."""
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    from custom_components.fooodie import runner
    from custom_components.fooodie.runner import Fooodie
    real, tries = Fooodie._prepare, []

    def once_locked(self: Fooodie) -> None:
        tries.append(1)
        if len(tries) == 1:
            raise sqlite3.OperationalError("database is locked")
        real(self)
    with patch.object(Fooodie, "_prepare", once_locked), patch.object(runner, "PREPARE_RETRY", (0.2,)), \
            patch.object(runner, "async_track_time_interval", wraps=runner.async_track_time_interval) as track:
        assert await hass.config_entries.async_setup(entry.entry_id)
        fooodie = hass.data[DOMAIN]
        for _ in range(50):
            if fooodie.start_error:
                break
            await asyncio.sleep(0.02)
        status, body, _kind = await fooodie.async_api(hass_admin_user, "GET", "/status", {}, {}, "en")
        assert status == 503
        assert "database is locked" in json.loads(body)["error"]     # at once, not after 20 s
        assert "tries again by itself" in json.loads(body)["error"]
        _status, body, _kind = await fooodie.async_api(hass_admin_user, "GET", "/status", {}, {}, "de")
        assert json.loads(body)["error"] == ("Fooodie konnte nicht starten – es versucht es von selbst noch einmal; "
                                             "siehe Protokoll von Home Assistant. (database is locked)")
        _status, body, _kind = await fooodie.async_api(None, "GET", "/status", {}, {}, "en")
        assert "database is locked" not in json.loads(body)["error"]    # the reason is for administrators
        await asyncio.wait_for(fooodie.ready.wait(), 10)
    assert len(tries) == 2
    assert fooodie.start_error is None
    assert track.call_count == 6                                       # the timers, once
    await hass.config_entries.async_unload(entry.entry_id)


async def test_a_start_that_keeps_failing_gives_up(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    from custom_components.fooodie import runner
    from custom_components.fooodie.runner import Fooodie
    with patch.object(Fooodie, "_prepare", side_effect=OSError("share offline")), patch.object(runner, "PREPARE_RETRY", (0.05,)):
        assert await hass.config_entries.async_setup(entry.entry_id)
        fooodie = hass.data[DOMAIN]
        await hass.async_block_till_done(wait_background_tasks=True)
    assert not fooodie.ready.is_set()
    assert fooodie.start_error == "share offline"
    status, body, _kind = await fooodie.async_api(None, "GET", "/status", {}, {}, "en")
    assert (status, json.loads(body)["error"]) == (503, "Fooodie could not start – reload the integration; see the Home "
                                                        "Assistant log.")
    await hass.config_entries.async_unload(entry.entry_id)


async def test_starting_and_stopping_are_said_in_the_persons_language(hass: HomeAssistant,
                                                                      setup_fooodie: MockConfigEntry) -> None:
    from custom_components.fooodie import runner
    fooodie = hass.data[DOMAIN]
    settled, fooodie.settled = fooodie.settled, asyncio.Event()
    fooodie.ready.clear()
    real = asyncio.wait_for
    waits = SimpleNamespace(**{**vars(asyncio), "wait_for": lambda job, _seconds: real(job, 0.01)})
    with patch.object(runner, "asyncio", waits):
        status, body, _kind = await fooodie.async_api(None, "GET", "/status", {}, {}, "de")
    fooodie.settled = settled
    fooodie.ready.set()
    assert (status, json.loads(body)["error"]) == (503, "Fooodie startet noch – bitte gleich noch einmal versuchen.")
    fooodie.stopping = True
    try:
        status, body, _kind = await fooodie.async_api(None, "GET", "/status", {}, {}, "nl")
    finally:
        fooodie.stopping = False
    assert (status, json.loads(body)["error"]) == (503, "Fooodie wordt afgesloten – probeer het zo nog eens.")


async def test_a_start_that_ends_during_unloading_starts_no_timers(hass: HomeAssistant) -> None:
    from custom_components.fooodie import runner
    from custom_components.fooodie.runner import Fooodie
    fooodie = Fooodie(hass, "0")

    def unloaded_meanwhile() -> None:
        fooodie.stopping = True
    with patch.object(fooodie, "_prepare", unloaded_meanwhile), patch.object(runner, "async_track_time_interval") as track:
        await fooodie.async_prepare()
    assert track.call_count == 0
    assert not fooodie.ready.is_set()
    with patch.object(fooodie, "_prepare") as prepare:       # waited for the one before: not begun any more
        await hass.async_add_executor_job(fooodie._prepare_alone)
    assert not prepare.called


async def test_a_hanging_old_preparation_is_said(hass: HomeAssistant) -> None:
    from custom_components.fooodie import runner
    from custom_components.fooodie.runner import Fooodie
    fooodie = Fooodie(hass, "0")
    with runner._PREPARING, patch.object(runner, "PREPARE_WAIT", 0.05), patch.object(fooodie, "_prepare") as prepare, \
            pytest.raises(TimeoutError, match="still running"):
        await hass.async_add_executor_job(fooodie._prepare_alone)
    assert not prepare.called
    with patch.object(fooodie, "_prepare") as prepare:       # it ended: the next try goes on
        await hass.async_add_executor_job(fooodie._prepare_alone)
    assert prepare.called


async def test_no_further_try_while_unloading(hass: HomeAssistant) -> None:
    """The wait for the next try ends while the integration is being unloaded: the preparation does not begin again."""
    from custom_components.fooodie import runner
    from custom_components.fooodie.runner import Fooodie
    fooodie = Fooodie(hass, "0")
    go_on = asyncio.Event()

    async def held(_seconds: float) -> None:                  # the wait ends when this test says so, not by the clock
        await go_on.wait()
    waits = SimpleNamespace(**{**vars(asyncio), "sleep": held})
    with patch.object(fooodie, "_prepare", side_effect=OSError("locked")) as prepare, patch.object(runner, "asyncio", waits):
        run = hass.async_create_task(fooodie.async_prepare())
        await asyncio.wait_for(fooodie.settled.wait(), 10)
        await fooodie.async_stop()
        go_on.set()
        await asyncio.wait_for(run, 10)
    assert prepare.call_count == 1
    assert not fooodie.ready.is_set()


async def test_a_waiting_request_hears_of_the_failure(hass: HomeAssistant) -> None:
    """A request that came before the first try failed is answered then, not after 20 seconds; the same when unloading."""
    from custom_components.fooodie.runner import Fooodie
    for reason, text in (("failed", "could not start"), ("stopped", "is stopping")):
        fooodie = Fooodie(hass, "0")
        request = hass.async_create_task(fooodie.async_api(None, "GET", "/status", {}, {}, "en"))
        await asyncio.sleep(0)
        assert not request.done()
        if reason == "failed":
            fooodie.start_error = "locked"
            fooodie.settled.set()
        else:
            await fooodie.async_stop()
        status, body, _kind = await asyncio.wait_for(request, 5)
        assert status == 503
        assert text in json.loads(body)["error"]


async def test_voice_sentences_stay_removed_after_unloading(hass: HomeAssistant) -> None:
    from custom_components.fooodie.runner import Fooodie
    fooodie = Fooodie(hass, "0")
    fooodie.voice = Mock()
    fooodie._voice_set({"x": ["y"]})
    await fooodie.async_stop()
    fooodie._voice_set({"x": ["y"]})                    # a preparation still running: too late
    fooodie._voice_set(None)                             # taking them away always works
    assert [c.args[0] for c in fooodie.voice.set.call_args_list] == [{"x": ["y"]}, None, None]


async def test_a_queued_request_is_answered_when_unloading(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    """All workers busy: a request still queued when Fooodie stops gets the 503; one whose sender left just ends."""
    from custom_components.fooodie import runner
    fooodie = hass.data[DOMAIN]
    gate, inside = threading.Event(), threading.Semaphore(0)

    def busy(*_a: object) -> tuple[int, bytes, str]:
        inside.release()
        gate.wait(10)
        return 200, b"{}", "json"
    with patch.object(fooodie, "_api", busy):
        running = [hass.async_create_task(fooodie.async_api(None, "GET", "/x", {}, {}, "en")) for _ in range(runner.API_WORKERS)]
        gone, queued = (hass.async_create_task(fooodie.async_api(None, "GET", "/x", {}, {}, "en")) for _ in range(2))
        try:
            for _ in range(runner.API_WORKERS):               # every worker is at it, and the other two are in the queue
                assert await hass.async_add_executor_job(inside.acquire, True, 5)
            async with asyncio.timeout(5):
                while fooodie.api_open < runner.API_WORKERS + 2:
                    await asyncio.sleep(0)
            gone.cancel()
            with pytest.raises(asyncio.CancelledError):
                await gone
            fooodie.api_pool.shutdown(wait=False, cancel_futures=True)
            status, body, _kind = await asyncio.wait_for(queued, 5)
            assert (status, json.loads(body)["error"]) == (503, runner.STOPPING)
        finally:
            gate.set()
        assert [r[0] for r in await asyncio.gather(*running)] == [200] * runner.API_WORKERS


async def test_app_on_the_same_home_assistant_raises_an_issue(hass: HomeAssistant, setup_fooodie: MockConfigEntry) -> None:
    from custom_components.fooodie.detect import check_app
    registry = ir.async_get(hass)
    assert check_app(hass) is None
    hass.config.components.add("hassio")
    with patch("homeassistant.components.hassio.get_addons_info", return_value={"local_fooodie": {"state": "started"}}):
        assert check_app(hass) == "local_fooodie"
    assert registry.async_get_issue(DOMAIN, ISSUE_APP_RUNNING)
    with patch("homeassistant.components.hassio.get_addons_info", side_effect=KeyError("hassio_addons_info")):
        assert check_app(hass) is None
    assert registry.async_get_issue(DOMAIN, ISSUE_APP_RUNNING) is None
    with patch("homeassistant.components.hassio.get_addons_info", return_value={"local_fooodie": {"state": "stopped"}}):
        assert check_app(hass) is None
