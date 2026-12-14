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
from unittest.mock import patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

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
    assert fooodie.core.ha.bridge is None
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
