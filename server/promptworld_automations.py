"""promptworld_automations — an instance's schedules, over CAVE's own engine.

CAVE keeps the jobs (`AutomationRegistry`), and its clock, one tick a minute, fires those that are due. This module makes a
job that asks for a turn of an agent, and lists, switches, fires and takes away jobs for the page. It does not go through
CAVE's `Calendar`, which takes cron expressions alone: an interval is the page's own first choice.

A schedule is `every:<seconds>`, or a cron expression of five fields, which needs `croniter`.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import urllib.request
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import settings

from .access import HEADER

logger = logging.getLogger(__name__)
SHORTEST = 10   # seconds; CAVE's clock looks once a minute, so a shorter one fires no sooner


# --------------------------------------------------------------------------- a job's own act
_WAITING: set = set()   # the jobs whose last turn has not ended
_ASKING = threading.Lock()


def fire_agent_turn(route: str = "", prompt: str = "", alias: str = "", name: str = "", **_: Any) -> Dict[str, Any]:
    """What CAVE's clock runs when a job is due: asks this server for a turn, at the job's route. It hands the asking to
    a thread, so the clock is not held by a turn. A job whose last turn has not ended is passed over: its turns would
    pile up, each holding a place of the server's. Where the server stands and its key are the environment's, never the
    job's file."""
    here = os.environ.get("PROMPTWORLD_URL")
    if not here or not route or not prompt:
        return {"status": "error", "error": "a job needs a route, a prompt and a server at work"}

    with _ASKING:
        if name in _WAITING:
            return {"status": "passed over", "name": name, "alias": alias, "error": "the turn before it has not ended"}
        _WAITING.add(name)

    def ask() -> None:
        # `/api/chat` reads `message`, a wizard's route `request`; a research route reads neither
        body = json.dumps({"message": prompt, "request": prompt}).encode("utf-8")
        headers = {"Content-Type": "application/json", **({HEADER: settings.get("key")} if settings.get("key") else {})}
        try:
            with urllib.request.urlopen(urllib.request.Request(here + route, data=body, headers=headers, method="POST"),
                                        timeout=4 * settings.get("turn_seconds")) as answer:
                answer.read()
            logger.info("the job '%s' had a turn of '%s'", name, alias)
        except Exception as err:  # noqa: BLE001
            logger.error("the job '%s' had no turn of '%s': %s", name, alias, err)
        finally:
            _WAITING.discard(name)

    threading.Thread(target=ask, daemon=True).start()
    return {"status": "dispatched", "name": name, "alias": alias, "route": route}


# --------------------------------------------------------------------------- the jobs
def _croniter():
    try:
        from croniter import croniter
        return croniter
    except ImportError:
        return None


def normalize_schedule(schedule: Optional[str], interval_seconds: Optional[int] = None) -> str:
    """A schedule CAVE's clock fires; every fifteen minutes when nothing is said. ValueError, saying why, for one it
    would never fire or could not count through."""
    text = str(schedule or "").strip()
    if not text:
        text = f"every:{900 if interval_seconds is None else interval_seconds}"
    if text.startswith("every:"):
        try:
            return f"every:{max(SHORTEST, int(text.split(':', 1)[1]))}"
        except ValueError:
            raise ValueError(f"{text!r} is no interval: write every:<seconds>") from None
    croniter = _croniter()
    if croniter is None:
        raise ValueError("cron expressions need the croniter package here; use every:<seconds>")
    if len(text.split()) != 5 or not croniter.is_valid(text):
        raise ValueError(f"{text!r} is no schedule: write every:<seconds>, or a cron expression of five fields")
    return text


def schema_dict(
    name: str,
    *,
    prompt: str,
    alias: str,
    route: str,
    schedule: str,
    description: str = "",
    enabled: bool = True,
) -> Dict[str, Any]:
    """A job in CAVE's own form: `prompt` asked of an agent at `route` whenever `schedule` is due."""
    return {
        "name": name,
        "description": description or f"Run a turn for '{alias}' on {schedule}",
        "schedule": schedule,
        "code_pointer": "server.promptworld_automations.fire_agent_turn",
        "code_args": {"route": route, "prompt": prompt, "alias": alias, "name": name},
        "enabled": enabled,
        "tags": ["promptworld", f"agent:{alias}"],
    }


def register_automation(registry: Any, schema_dict_: Dict[str, Any]) -> Dict[str, Any]:
    """Makes a job, puts it on CAVE's clock and keeps its file; one of the same name is replaced."""
    from cave.core.automation import Automation, AutomationSchema

    schema = AutomationSchema.from_dict(schema_dict_)
    auto = Automation.create(schema=schema)
    registry.register(auto)
    registry.save_schema(schema)
    return _describe(auto)


def _describe(auto: Any) -> Dict[str, Any]:
    s = auto.schema
    return {
        "name": s.name,
        "description": s.description,
        "schedule": s.schedule,
        "enabled": bool(s.enabled),
        "alias": (s.code_args or {}).get("alias"),
        "prompt": (s.code_args or {}).get("prompt"),
        "type": type(auto).__name__,
        "run_count": getattr(auto, "run_count", 0),
        "last_run": auto.last_run.isoformat() if getattr(auto, "last_run", None) else None,
    }


def list_automations(registry: Any) -> List[Dict[str, Any]]:
    """Every job, as the page shows it."""
    return [_describe(a) for a in registry.automations.values()]


def get_automation(registry: Any, name: str) -> Optional[Dict[str, Any]]:
    auto = registry.get(name)
    return _describe(auto) if auto else None


def set_enabled(registry: Any, name: str, enabled: bool) -> Optional[Dict[str, Any]]:
    """Switches a job on or off and keeps it so. The job is made anew, since what the clock reads was taken from its
    schema when it was made."""
    auto = registry.get(name)
    if not auto:
        return None
    auto.schema.enabled = bool(enabled)
    registry.save_schema(auto.schema)
    from cave.core.automation import Automation
    fresh = Automation.create(schema=auto.schema)
    registry.register(fresh)
    return _describe(fresh)


def remove_automation(registry: Any, name: str) -> bool:
    """Takes a job off the clock and its file away."""
    file = registry.schema_path(name)
    removed = registry.unregister(name)
    file.unlink(missing_ok=True)
    return bool(removed)


def view(registry: Any, days: int = 7, now: Optional[datetime] = None, most: int = 200) -> List[Dict[str, Any]]:
    """The next fires of every job that is on, soonest first, within `days` and at most `most` of them."""
    base = now or datetime.now()
    end = base + timedelta(days=max(1, int(days)))
    croniter, events = _croniter(), []
    for auto in list(registry.automations.values()):
        job = auto.schema
        if not job.enabled or not job.schedule:
            continue
        try:
            if job.schedule.startswith("every:"):
                step = timedelta(seconds=max(SHORTEST, int(job.schedule.split(":", 1)[1])))
                last = getattr(auto, "last_run", None)
                last = last.astimezone().replace(tzinfo=None) if last and last.tzinfo else last
                first = max(base, (last or base) + step)
                times = [first + step * n for n in range(most)]
            elif croniter is not None:
                following = croniter(job.schedule, base)
                times = [following.get_next(datetime) for _ in range(most)]
            else:
                continue
        except (ValueError, KeyError):   # a job file written by hand, with a schedule that is none
            continue
        events += [{"time": t.isoformat(), "name": job.name, "schedule": job.schedule} for t in times if t <= end]
    return sorted(events, key=lambda e: e["time"])[:most]


def fire_now(registry: Any, name: str) -> Optional[Dict[str, Any]]:
    """Runs a job's act now, due or not."""
    auto = registry.get(name)
    if not auto:
        return None
    return auto.fire()


__all__ = [
    "fire_agent_turn",
    "normalize_schedule",
    "schema_dict",
    "register_automation",
    "list_automations",
    "get_automation",
    "set_enabled",
    "remove_automation",
    "fire_now",
    "view",
]
