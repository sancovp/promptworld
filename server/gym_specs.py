"""gym_specs — the Gym's records: what a person wants to exist, or to know why it cannot yet, and what was found.

One spec, under its id::

    {
      "id", "title", "body", "status": "<draft|active|measuring|done|abandoned>",
      "owner_alias", "assigned_agent", "created_at",
      "schedule": "<every:3600 | a cron expression>" or null,
      "published": false,
      "observations": [{"ts", "text", "metric"}],
      "runs": [{"ts", "alias", "request", "reply_excerpt"}],
      "papers": [{"id", "ts", "title", "body", "published"}]
    }

`published` is a mark the author sets; it sends nothing anywhere.
"""
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import settings
import store

ALLOWED_STATUSES = {"draft", "active", "measuring", "done", "abandoned"}

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def specs_path() -> Path:
    return settings.data_root() / "gym_specs.json"


def _new_id(title: str, taken) -> str:
    """The title's words and the time, with a count where that is taken."""
    base = f"{_slug(title)}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return next(i for i in (base, *(f"{base}-{n}" for n in range(2, 10_000))) if i not in taken)


def _change(path: Path, spec_id: str, change) -> Dict[str, Any]:
    """Changes one spec and gives it back; KeyError when there is none of that id."""
    with store.changing(path) as data:
        if spec_id not in data:
            raise KeyError(spec_id)
        change(data[spec_id])
        return data[spec_id]


def _slug(title: str) -> str:
    s = _SLUG_RE.sub("-", (title or "").lower()).strip("-")
    return s[:40] or "spec"


def list_specs(path: Path, status: Optional[str] = None, owner: Optional[str] = None) -> List[Dict[str, Any]]:
    """The specs in the order they were made, those of one status or owner when it is given."""
    specs = list(store.read(path).values())
    if status is not None:
        specs = [s for s in specs if s.get("status") == status]
    if owner is not None:
        specs = [s for s in specs if s.get("owner_alias") == owner]
    return specs


def get_spec(path: Path, spec_id: str) -> Optional[Dict[str, Any]]:
    return store.read(path).get(spec_id)


def create_spec(
    path: Path,
    title: str,
    body: str,
    owner_alias: str,
    assigned_agent: Optional[str] = None,
    schedule: Optional[str] = None,
) -> Dict[str, Any]:
    """A new spec, a draft; its owner researches it when no other agent is named."""
    title = (title or "").strip()
    if not title:
        raise ValueError("spec title is required")
    with store.changing(path) as data:
        spec = {
            "id": _new_id(title, data),
            "title": title,
            "body": body or "",
            "status": "draft",
            "owner_alias": owner_alias,
            "assigned_agent": assigned_agent or owner_alias,
            "created_at": datetime.now().isoformat(),
            "schedule": schedule or None,
            "published": False,
            "observations": [],
            "runs": [],
            "papers": [],
        }
        data[spec["id"]] = spec
    return spec


def update_spec(
    path: Path,
    spec_id: str,
    *,
    status: Optional[str] = None,
    body: Optional[str] = None,
    title: Optional[str] = None,
    assigned_agent: Optional[str] = None,
    schedule: Optional[str] = None,
) -> Dict[str, Any]:
    """Changes what is given and leaves the rest; an empty `schedule` clears it."""
    if status is not None and status not in ALLOWED_STATUSES:
        raise ValueError(f"invalid status: {status!r} (allowed: {sorted(ALLOWED_STATUSES)})")
    if title is not None and not title.strip():
        raise ValueError("spec title cannot be empty")
    given = {"status": status, "body": body, "title": title and title.strip(), "assigned_agent": assigned_agent}

    def change(spec):
        spec.update({k: v for k, v in given.items() if v is not None})
        if schedule is not None:
            spec["schedule"] = schedule.strip() or None

    return _change(path, spec_id, change)


def add_observation(path: Path, spec_id: str, text: str, metric: Optional[str] = None) -> Dict[str, Any]:
    text = (text or "").strip()
    if not text:
        raise ValueError("observation text is required")
    seen = {"ts": datetime.now().isoformat(), "text": text, "metric": metric}
    return _change(path, spec_id, lambda spec: spec.setdefault("observations", []).append(seen))


def add_run_record(path: Path, spec_id: str, alias: str, request: str, reply_excerpt: str) -> Dict[str, Any]:
    run = {"ts": datetime.now().isoformat(), "alias": alias, "request": request, "reply_excerpt": reply_excerpt}
    return _change(path, spec_id, lambda spec: spec.setdefault("runs", []).append(run))


def add_paper(path: Path, spec_id: str, title: str, body: str) -> Dict[str, Any]:
    title, body = (title or "").strip(), body or ""
    if not title and not body.strip():
        raise ValueError("paper requires a title or a body")

    def change(spec):
        papers = spec.setdefault("papers", [])
        papers.append({"id": _new_id(title or "paper", {p.get("id") for p in papers}),
                       "ts": datetime.now().isoformat(), "title": title, "body": body, "published": False})

    return _change(path, spec_id, change)


def update_paper(
    path: Path,
    spec_id: str,
    paper_id: str,
    *,
    title: Optional[str] = None,
    body: Optional[str] = None,
    published: Optional[bool] = None,
) -> Dict[str, Any]:
    """Changes what is given of one paper; KeyError when the spec or the paper is not there."""
    given = {"title": title, "body": body, "published": published if published is None else bool(published)}

    def change(spec):
        paper = next((p for p in spec.get("papers", []) if p.get("id") == paper_id), None)
        if paper is None:
            raise KeyError(paper_id)
        paper.update({k: v for k, v in given.items() if v is not None})

    return _change(path, spec_id, change)


def set_published(path: Path, spec_id: str, published: bool) -> Dict[str, Any]:
    return _change(path, spec_id, lambda spec: spec.update(published=bool(published)))


__all__ = [
    "ALLOWED_STATUSES",
    "specs_path",
    "list_specs",
    "get_spec",
    "create_spec",
    "update_spec",
    "add_observation",
    "add_run_record",
    "add_paper",
    "update_paper",
    "set_published",
]
