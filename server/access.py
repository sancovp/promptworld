"""Who may use a PromptWorld server. It gives whoever reaches it an agent that runs commands, a terminal and the
instance's files, so it answers this machine alone unless it is told otherwise, and then only who holds its key.

CAVE refuses the pages of other websites on a server that answers this machine alone (`cave.server.who_may_call`). Opened
to other machines, that check no longer stands, so every request here gives the instance's key: in the `X-PromptWorld-Key`
header, as `?key=` in the address, or in the cookie the page is given when it is opened once with `/?key=<the key>`. The
cookie goes to this server's own pages only, so another website's page cannot use it.
"""
from __future__ import annotations

import hmac
import re
from http.cookies import CookieError, SimpleCookie
from typing import Optional
from urllib.parse import parse_qs

HEADER = "X-PromptWorld-Key"
COOKIE = "promptworld_key"
ASKED = (b"<!doctype html><title>PromptWorld</title><p style='font:16px system-ui;margin:3em'>This PromptWorld opens with "
         b"its key: use the link it was started with, the one that ends in <code>/?key=\xe2\x80\xa6</code>.</p>")


def must_have_a_key(host: str, key: Optional[str]) -> Optional[str]:
    """Why a server may not start on `host` with this key, or with none; None when it may."""
    from cave.server.who_may_call import this_machine

    if key and not re.fullmatch(r"[A-Za-z0-9_-]{16,}", key):
        return "PROMPTWORLD_KEY is to be at least 16 letters, digits, - or _, so that it stands in an address and is not guessed"
    if key or this_machine(host):
        return None
    return (f"on {host} other machines reach this server, and through it an agent that runs commands and a terminal: "
            "set PROMPTWORLD_KEY to a key of your own first, or leave the address as it is")


def _given(scope) -> list:
    headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
    given = [headers.get(HEADER.lower()), *parse_qs(scope.get("query_string", b"").decode("latin-1")).get("key", [])]
    try:
        cookie = SimpleCookie(headers.get("cookie", "")).get(COOKIE)
        given.append(cookie.value if cookie else None)
    except CookieError:
        pass
    return [g for g in given if g]


class AsksTheKey:
    """Lets a request or a web socket through only with the instance's key."""

    def __init__(self, app, key: str):
        self.app, self.key = app, key

    def _is_it(self, given: str) -> bool:
        return hmac.compare_digest(given.encode("utf-8", "replace"), self.key.encode())

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        given, opened = _given(scope), b"key=" in scope.get("query_string", b"")
        # the server writes each address in its log, from this same table, so the key leaves it here
        scope["query_string"] = b"&".join(p for p in scope.get("query_string", b"").split(b"&") if not p.startswith(b"key="))
        if not any(self._is_it(g) for g in given):
            if scope["type"] == "websocket":
                await receive()   # its opening, which the refusal answers
                return await send({"type": "websocket.close", "code": 1008})
            return await _answer(send, 401, ASKED, [(b"content-type", b"text/html; charset=utf-8")])
        if scope["type"] == "http" and scope["path"] == "/" and opened:
            # the page is opened with the key once; from then on its cookie gives it and the address does not show it
            cookie = f"{COOKIE}={self.key}; Path=/; HttpOnly; SameSite=Strict".encode()
            return await _answer(send, 303, b"", [(b"location", b"/"), (b"set-cookie", cookie)])
        await self.app(scope, receive, send)


async def _answer(send, status: int, body: bytes, headers: list) -> None:
    await send({"type": "http.response.start", "status": status,
                "headers": [*headers, (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})
