# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""No blocking call in the event loop: Home Assistant's own detection (block_async_io – open, sleep, os.listdir, glob,
HTTP requests, SSL, import_module …) is switched on while Fooodie starts, answers its main API calls, runs its timers
and unloads. Any "Detected blocking call" fails the test.

The same run measures the start and the answer times of the most important calls (printed with -s, see the PR)."""

from __future__ import annotations

import asyncio
import base64
from datetime import timedelta
import io
import json
import logging
import time
from unittest.mock import patch

from PIL import Image
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from homeassistant import block_async_io
from homeassistant.core import HomeAssistant
import homeassistant.util.dt as dt_util

from custom_components.fooodie.const import DOMAIN

from .conftest import ADMIN, USER

CALLS = [("GET", "status", None), ("GET", "plan?days=7", None), ("GET", "recipes", None), ("GET", "settings", None),
         ("GET", "poll", None), ("GET", "stock", None), ("POST", "shopping", {"days": 7, "present": []}),
         ("GET", "languages", None), ("GET", "image64/1", None), ("GET", "recipe/1", None)]


async def test_no_blocking_call_in_the_event_loop(hass: HomeAssistant, hass_admin_user, hass_read_only_user, hass_client,
                                                  caplog, disable_block_async_io) -> None:
    caplog.set_level(logging.WARNING)
    block_async_io.enable()
    hass_admin_user.name, hass_read_only_user.name = ADMIN, USER
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)

    start = time.perf_counter()
    assert await hass.config_entries.async_setup(entry.entry_id)
    setup_ms = (time.perf_counter() - start) * 1000
    fooodie = hass.data[DOMAIN]
    await fooodie.ready.wait()
    ready_ms = (time.perf_counter() - start) * 1000
    await hass.async_add_executor_job(fooodie.core.settings.apply, {"voters": [ADMIN, USER], "admins": [ADMIN]})

    c = await hass_client()
    for _n in range(30):                              # some data: 30 recipes
        r = await c.post("/api/fooodie/recipe/new", json={"title": "Rezept %d" % _n, "ingredients": ["200 g Mehl", "2 Eier", "1 l Milch"],
                                                          "steps": ["Rühren.", "Backen."]})
        assert r.status == 200
    b = io.BytesIO()
    await hass.async_add_executor_job(lambda: Image.new("RGB", (1600, 1200), (90, 160, 60)).save(b, "JPEG"))
    r = await c.post("/api/fooodie/recipe/1/image", json={"data": base64.b64encode(b.getvalue()).decode()})
    assert r.status == 200
    with patch("custom_components.fooodie.core.recipe_import.off_pasted",
               return_value={"title": "Pasta", "ingredients": ["200 g Nudeln", "Salz"], "steps": ["Kochen."], "image": None}):
        assert (await c.post("/api/fooodie/import", json={"text": "Pasta\n200 g Nudeln"})).status == 200
        await asyncio.sleep(0.3)

    times = {}
    for method, path, data in CALLS:
        best = None
        for _n in range(5):
            t = time.perf_counter()
            r = await (c.get("/api/fooodie/" + path) if method == "GET" else c.post("/api/fooodie/" + path, json=data))
            await r.read()
            assert r.status == 200, (path, r.status)
            ms = (time.perf_counter() - t) * 1000
            best = ms if best is None else min(best, ms)
        times[path.split("?")[0]] = round(best, 1)
    t = time.perf_counter()
    r = await c.get("/api/fooodie/image/1.jpg")
    await r.read()
    times["image/1.jpg"] = round((time.perf_counter() - t) * 1000, 1)

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=7))      # every timer once
    await hass.async_block_till_done()
    await asyncio.sleep(0.5)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    blocking = [r.getMessage() for r in caplog.records if "blocking call" in r.getMessage().lower()]
    assert not blocking, blocking
    print("\nFOOODIE_TIMINGS " + json.dumps({"setup_ms": round(setup_ms, 1), "ready_ms": round(ready_ms, 1),
                                             "core_import_ms": fooodie.timings["load_ms"], "prepare_ms": fooodie.timings["prepare_ms"],
                                             "api_ms": times}))
