"""cave_teams_bridge — a team at work, shown in the Cave Teamwizard's window.

cave-teams posts each event of a run, `{kind, data, team_id, ts}`, to the address in `$CAVE_TEAMS_GALLERY_URL`
(`cave_teams/server.py`, `cave_teams/runner.py`). `map_event` says one of them in the form the page folds
(`eventMapping.ts`), so a team's life — who is on it, what each was asked, what came back, how it ended — is one window's
text.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

WINDOW = "cave_team"   # the craft whose window shows the teams


def _says(text: str) -> Tuple[str, Dict[str, Any]]:
    return WINDOW, {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def _ends(subtype: str) -> Tuple[str, Dict[str, Any]]:
    """The end of the window's turn, so what comes next begins a message of its own."""
    return WINDOW, {"type": "result", "subtype": subtype, "result": ""}


def map_event(event: Dict[str, Any]) -> List[Tuple[str, Dict[str, Any]]]:
    """What to show of one event, each with the window it goes to; nothing for a kind that is not known."""
    kind, team, d = event.get("kind"), event.get("team_id") or "team", event.get("data") or {}
    if kind == "team":
        return [_says(f"\n▣ {team} — {d.get('leader', '')} leads {', '.join(d.get('members') or [])}\n   task: {d.get('task', '')}\n")]
    if kind == "dispatch":
        return [_says(f"\n▶ {d.get('to', '')} ◄ {str(d.get('prompt') or '')[:200]}\n")]
    if kind == "response":
        return [_says(f"\n◄ {d.get('frm', '')}: {d.get('text', '')}\n")]
    if kind == "blocked":
        return [_says(f"\n⛔ {team}: {d.get('error', '')}\n")]
    if kind == "report":
        return [_says(f"\n▤ {team} reports: {d.get('text', '')}\n"), _ends("success")]   # how a leader ends a run
    if kind == "done":   # a run that no report ended
        status = str(d.get("status") or "DONE")
        why = f": {d['error']}" if d.get("error") else ""
        return [_says(f"\n■ {team} {status.lower()}{why}\n"), _ends("error" if d.get("error") else "success")]
    return []
