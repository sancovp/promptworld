#!/usr/bin/env python3
"""The conversations of each agent, by the agent's name: a list, one of them active, which the next turn goes on in.

    {"<alias>": {"active": "<id>", "conversations": [{"id", "session_id", "started_at", "last_active", "title"}]}}

`id` is a conversation's own and never changes. `session_id` is Claude Code's, given at the first turn, null before it;
the page may name a conversation by either. A file of the older form, `{"<alias>": "<session id>"}`, is read as one
conversation for each agent.
"""
from __future__ import annotations

import os
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import settings
import store


def _now() -> str:
    return datetime.now().isoformat()


class ConvoRegistry:
    """Persistent per-alias multi-conversation store (active pointer + conversation list)."""

    def __init__(self, path: Optional[os.PathLike | str] = None):
        self.path = Path(path) if path is not None else settings.data_root() / "convos.json"

    # ---- the records -----------------------------------------------------------
    def _read(self) -> Dict[str, Any]:
        return self._normalize(store.read(self.path))

    @contextmanager
    def _changing(self):
        """The records, to be changed inside the `with`, no other thread changing them meanwhile."""
        with store.changing(self.path) as raw:
            data = self._normalize(raw)
            yield data
            raw.clear()
            raw.update(data)

    @staticmethod
    def _normalize(raw: Dict[str, Any]) -> Dict[str, Any]:
        """Coerce any stored value into the {active, conversations:[...]} shape (migrates the old
        flat ``{alias: session_id}`` form, where the value is a bare string)."""
        out: Dict[str, Any] = {}
        for alias, v in (raw or {}).items():
            if isinstance(v, str):  # legacy flat shape: alias -> session_id
                cid = str(uuid.uuid4())
                out[alias] = {
                    "active": cid,
                    "conversations": [
                        {"id": cid, "session_id": v, "started_at": None, "last_active": None, "title": None}
                    ],
                }
            elif isinstance(v, dict) and isinstance(v.get("conversations"), list):
                out[alias] = v
            else:
                out[alias] = {"active": None, "conversations": []}
        return out

    @staticmethod
    def _fresh(title: Optional[str] = None) -> Dict[str, Any]:
        return {"id": str(uuid.uuid4()), "session_id": None, "started_at": _now(), "last_active": _now(), "title": title}

    @staticmethod
    def _active_conv(rec: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not rec:
            return None
        aid = rec.get("active")
        for c in rec.get("conversations", []):
            if c.get("id") == aid:
                return c
        return None

    def _ensure_active(self, data: Dict[str, Any], alias: str) -> Dict[str, Any]:
        rec = data.setdefault(alias, {"active": None, "conversations": []})
        conv = self._active_conv(rec)
        if conv is None:
            conv = self._fresh()
            rec["conversations"].append(conv)
            rec["active"] = conv["id"]
        return conv

    # ---- the active conversation -----------------------------------------------
    def resume(self, alias: str) -> Optional[str]:
        """The active conversation's session; None until its first turn."""
        conv = self.active_conversation(alias)
        return conv.get("session_id") if conv else None

    def active_conversation(self, alias: str) -> Optional[Dict[str, Any]]:
        return self._active_conv(self._read().get(alias))

    def begin_turn(self, alias: str) -> Dict[str, Any]:
        """The conversation a turn is asked for in, the active one; an agent with none is given its first."""
        with self._changing() as data:
            return dict(self._ensure_active(data, alias))

    def session_of(self, alias: str, conversation: str) -> Optional[str]:
        """The session a conversation is in now; None before its first turn's end."""
        convs = (self._read().get(alias) or {}).get("conversations", [])
        return next((c.get("session_id") for c in convs if c.get("id") == conversation), None)

    def end_turn(self, alias: str, conversation: str, session_id: Optional[str] = None, title_hint: Optional[str] = None) -> None:
        """What a turn leaves in the conversation it began in, whichever is active by now: the session it ran in, the time,
        and, of the first turn, its first words as the title."""
        with self._changing() as data:
            convs = (data.get(alias) or {}).get("conversations", [])
            conv = next((c for c in convs if c.get("id") == conversation), None)
            if conv is None:
                return
            if session_id:
                conv["session_id"] = session_id
            conv["last_active"] = _now()
            if title_hint and not conv.get("title"):
                conv["title"] = title_hint.strip()[:80] or None

    # ---- the list --------------------------------------------------------------
    def new_conversation(self, alias: str, title: Optional[str] = None) -> Dict[str, Any]:
        """A new conversation, made the active one; the others stay in the list."""
        with self._changing() as data:
            rec = data.setdefault(alias, {"active": None, "conversations": []})
            conv = self._fresh(title)
            rec["conversations"].append(conv)
            rec["active"] = conv["id"]
        return conv

    def list_conversations(self, alias: str) -> List[Dict[str, Any]]:
        """An agent's conversations, the latest first, each saying whether it is the active one."""
        rec = self._read().get(alias) or {}
        convs = sorted(rec.get("conversations", []), key=lambda c: c.get("last_active") or c.get("started_at") or "", reverse=True)
        return [{**c, "active": c.get("id") == rec.get("active")} for c in convs]

    def set_active(self, alias: str, handle: str) -> Optional[Dict[str, Any]]:
        """Makes a conversation the active one, by its id or its session's; None when there is no such one."""
        with self._changing() as data:
            rec = data.get(alias) or {}
            conv = next((c for c in rec.get("conversations", []) if handle in (c.get("id"), c.get("session_id"))), None)
            if conv is not None:
                rec["active"] = conv["id"]
        return {**conv, "active": True} if conv else None


__all__ = ["ConvoRegistry"]
