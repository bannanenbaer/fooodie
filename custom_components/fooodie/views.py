# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The Fooodie API as a Home Assistant view: /api/fooodie/<path> – the same paths as the app's /api/<path>.

Who is asking is the logged-in Home Assistant user (requires_auth): the panel and dashboard cards of a person, or a
script with that person's long-lived access token. Administrators are Home Assistant administrators. Device keys and
nonces of the app are not needed here. Bodies are read with a size limit and parsed outside the event loop when large;
pictures are read by the core without following links.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from aiohttp import web

from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView

from .const import API_URL, DOMAIN, MAX_BODY, MAX_UPLOAD, PARSE_IN_EXECUTOR, UPLOAD_PATH

_LARGE: set[str] = set()               # HA users with a large upload in memory right now
MAX_LARGE = 3                          # large uploads at the same time; one per user, so one user cannot block the others
_BUSY: dict[str, int] = {}              # requests of each HA user being answered right now
MAX_PER_USER = 4                       # more at once from one user: 429 – fewer than the pool's 6 threads, so one user
#                                        never holds every worker (F10)
_POSTS: dict[str, int] = {}             # POST requests of each HA user being answered right now
SHARED = 5                             # POSTs of all users together: a further POST of someone who already has one waiting
#                                        is 429 from here on – a worker of the 6 stays for someone else (scan 2026-12-19
#                                        F18). Only POSTs (AI, imports, printers: the slow ones) – the panel's parallel
#                                        GETs are quick reads and never refused for what others do
JSON_ITEMS = 200_000                   # commas, brackets and braces of one body: "[{},{},…]" made 24 times its size in
#                                        objects inside Home Assistant (F4); far more than any real request has
READ_TIME = 120                         # seconds for the whole body – a stalled client must not hold the lock for ever


def _error(message: str, status: int, code: str | None = None) -> web.Response:
    body = {"error": message, "code": code} if code else {"error": message}
    return web.Response(body=json.dumps(body).encode(), status=status, content_type="application/json", charset="utf-8")


def _language(request: web.Request) -> str:
    return (request.headers.get("X-Language") or request.query.get("lang")
            or (request.headers.get("Accept-Language") or "")[:2])


async def _too_large(request: web.Request, fooodie: Any) -> web.Response:
    """Too large – or Fooodie is locked: that comes first, the card takes its saved plans away when it hears it."""
    said = await request.app[KEY_HASS].async_add_executor_job(fooodie.locked, _language(request))
    return _error(said, 503, "locked") if said else await _refused(request, fooodie, "Request too large.", 413)


async def _refused(request: web.Request, fooodie: Any, message: str, status: int) -> web.Response:
    """Refused before Fooodie itself is asked – said in the language of the person all the same."""
    said = await request.app[KEY_HASS].async_add_executor_job(fooodie.said, message, _language(request))
    return _error(said, status)


async def _read(request: web.Request, limit: int) -> bytes | None:
    """The body in chunks (never more than limit + one chunk in memory) -> bytes, or None if it is too large."""
    parts, n = [], 0
    async for chunk in request.content.iter_chunked(256 * 1024):
        n += len(chunk)
        if n > limit:
            return None
        parts.append(chunk)
    return b"".join(parts)


def _loads(raw: bytes | str) -> Any:
    """JSON, refused unparsed when it holds more values than JSON_ITEMS (every value but the first follows a comma or
    opens a list or object)."""
    items = raw.count(",") + raw.count("[") + raw.count("{") if isinstance(raw, str) else \
        raw.count(b",") + raw.count(b"[") + raw.count(b"{")
    if items > JSON_ITEMS:
        raise ValueError("too many JSON values")
    try:
        return json.loads(raw)
    except RecursionError:                # "[[[[...]]]]" nested deeper than the parser goes: invalid JSON, not a 500
        raise ValueError("JSON nested too deep") from None


async def _parse(hass: Any, raw: bytes | str) -> Any:
    """JSON, parsed outside the event loop when it is large."""
    return (await hass.async_add_executor_job(_loads, raw)) if len(raw) > PARSE_IN_EXECUTOR else _loads(raw)


def _done(task: asyncio.Task, user_id: str) -> None:
    """A large upload is processed (or failed): free its slot; an error of an abandoned request is retrieved, not lost."""
    _LARGE.discard(user_id)
    if not task.cancelled():
        task.exception()


def _free(task: asyncio.Task, user_id: str, counts: tuple[dict[str, int], ...]) -> None:
    """A request is answered (or failed): its user's slots are free; an error of an abandoned request is retrieved."""
    for count in counts:
        count[user_id] -= 1
        if not count[user_id]:
            del count[user_id]
    task.cancelled() or task.exception()


class FooodieApiView(HomeAssistantView):
    """GET/POST /api/fooodie/… for logged-in Home Assistant users."""

    url = API_URL + "/{path:.*}"
    extra_urls = [API_URL]
    name = "api:fooodie"
    requires_auth = True

    async def get(self, request: web.Request, path: str = "") -> web.StreamResponse:
        return await self._go(request, "GET", path)

    async def post(self, request: web.Request, path: str = "") -> web.StreamResponse:
        return await self._go(request, "POST", path)

    async def _go(self, request: web.Request, method: str, path: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        fooodie = hass.data.get(DOMAIN)
        if fooodie is None:
            return _error("Fooodie is not set up.", 503)
        user = request.get(KEY_HASS_USER)
        user_id = getattr(user, "id", None) or ""
        posts = _POSTS.get(user_id, 0) if method == "POST" else 0
        if _BUSY.get(user_id, 0) >= MAX_PER_USER or (posts and sum(_POSTS.values()) >= SHARED):
            return await _refused(request, fooodie, "Too many requests at once – please try again in a moment.", 429)
        counts = (_BUSY, _POSTS) if method == "POST" else (_BUSY,)
        for count in counts:
            count[user_id] = count.get(user_id, 0) + 1
        # the slot stays taken until the work is done, also when the client goes away meanwhile: the work runs as its
        # own task, shielded from the request's cancellation, and frees the slot at its end (F10)
        task = hass.async_create_background_task(self._go_counted(request, hass, fooodie, method, path, user, user_id),
                                                 "fooodie request")
        task.add_done_callback(lambda t: _free(t, user_id, counts))
        return await asyncio.shield(task)

    async def _go_counted(self, request: web.Request, hass: Any, fooodie: Any, method: str, path: str, user: Any,
                          user_id: str) -> web.StreamResponse:
        p = "/" + path.strip("/")
        limit, large = MAX_BODY, False
        if method == "POST":
            # large uploads only for someone who may plan: read before the core checks the rights, a body of 64 MB
            # from any logged-in user (even one without Fooodie) took memory and the parser first (F9)
            may = UPLOAD_PATH.match(p) and await hass.async_add_executor_job(fooodie.may_plan, getattr(user, "name", None))
            limit = MAX_UPLOAD if may else MAX_BODY
            if (request.content_length or 0) > limit:
                return await _too_large(request, fooodie)
            # large by the declared size, not by the path: a small URL import never waits for a photo upload
            large = limit > MAX_BODY and (request.content_length is None or request.content_length > MAX_BODY)
            if large:
                if user_id in _LARGE or len(_LARGE) >= MAX_LARGE:
                    return await _refused(request, fooodie,
                                          "Large uploads are already running – please try again in a moment.", 503)
                _LARGE.add(user_id)
        if not large:
            return await self._answer(request, fooodie, method, p, limit)
        # The slot stays taken until the core is done with the upload, not only until it is read – also when the client
        # goes away: the work runs as its own task, shielded from the request's cancellation, and frees the slot at its end.
        task = hass.async_create_background_task(self._answer(request, fooodie, method, p, limit), "fooodie large upload")
        task.add_done_callback(lambda t: _done(t, user_id))
        return await asyncio.shield(task)

    async def _answer(self, request: web.Request, fooodie: Any, method: str, p: str, limit: int) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        data: Any = {}
        if method == "POST":
            try:
                raw = await asyncio.wait_for(_read(request, limit), READ_TIME)
            except asyncio.TimeoutError:
                return await _refused(request, fooodie, "The upload took too long.", 408)
            if raw is None:
                return await _too_large(request, fooodie)
            if raw:
                try:
                    data = await _parse(hass, raw)
                    if isinstance(data, str):            # rest_command sometimes sends JSON as text
                        data = await _parse(hass, data or "{}")     # outside the event loop too when large (F7)
                except ValueError:
                    return await _refused(request, fooodie, "Not valid JSON.", 400)
            if not isinstance(data, dict):
                return await _refused(request, fooodie, "JSON object expected.", 400)
        q = dict(request.query.items())
        code, body, kind = await fooodie.async_api(request[KEY_HASS_USER], method, p, q, data, _language(request))
        if kind == "image":          # bytes, read by the core without following links
            return web.Response(body=body, content_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})
        if kind == "file":
            return web.FileResponse(body, headers={"Cache-Control": "no-cache"})
        return web.Response(body=body, status=code, content_type="application/json", charset="utf-8",
                            headers={"Cache-Control": "no-cache"})
