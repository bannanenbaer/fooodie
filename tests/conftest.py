# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fixtures: a Home Assistant with the Fooodie integration and its data in a temporary /config.

The core keeps module-level state (database connection, paths) for the whole process – as in Home Assistant, where the
integration lives once per run. All tests therefore share one config folder; each test starts with an empty one.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Generator
import os
import shutil
import sys

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant

from custom_components.fooodie.const import DOMAIN

ADMIN, USER = "Alex Example", "Sam Example"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load custom_components/ from this repository."""


@pytest.fixture(scope="session")
def shared_config_dir(tmp_path_factory: pytest.TempPathFactory) -> str:
    return str(tmp_path_factory.mktemp("config"))


@pytest.fixture
def hass_config_dir(shared_config_dir: str) -> Generator[str]:
    """One /config for all tests (see above), emptied before each test; the core reconnects to the fresh database."""
    folder = os.path.join(shared_config_dir, "fooodie")
    core = sys.modules.get("custom_components.fooodie.core.db")
    if core is not None:
        core.reconnect(core.PATH)               # close the old connection – con() opens and migrates the new file
    shutil.rmtree(folder, ignore_errors=True)
    settings = sys.modules.get("custom_components.fooodie.core.settings")
    if settings is not None:
        settings._values.clear()                # noqa: SLF001
    yield shared_config_dir


@pytest.fixture
async def setup_fooodie(hass: HomeAssistant, hass_admin_user, hass_read_only_user) -> AsyncGenerator[MockConfigEntry]:
    """Fooodie set up and ready (background preparation done); two people: an HA admin and a normal user."""
    hass_admin_user.name = ADMIN
    hass_read_only_user.name = USER
    entry = MockConfigEntry(domain=DOMAIN, title="Fooodie", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    fooodie = hass.data[DOMAIN]
    await fooodie.ready.wait()
    await hass.async_add_executor_job(fooodie.core.settings.apply, {"voters": [ADMIN, USER], "admins": [ADMIN]})
    yield entry
    if entry.state.recoverable:
        await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
