"""group_templates — the Group page's saved layouts: agents side by side, in order, each window with its colour and name.

One template is `{"name", "agents": [{"alias", "label", "color"}, ...]}`; the agents' order is the windows' order.
"""
from pathlib import Path
from typing import Any, Dict, List

import settings
import store


def templates_path() -> Path:
    return settings.data_root() / "group_templates.json"


def _normalize_agents(agents: Any) -> List[Dict[str, str]]:
    """Coerce the incoming agents list into [{alias,label,color}] of strings, dropping
    anything without an alias. Order is preserved (= window order)."""
    out: List[Dict[str, str]] = []
    for a in agents if isinstance(agents, list) else []:
        if not isinstance(a, dict):
            continue
        alias = str(a.get("alias", "")).strip()
        if not alias:
            continue
        out.append(
            {
                "alias": alias,
                "label": str(a.get("label", "") or ""),   # none: the window has the agent's own name
                "color": str(a.get("color", "") or ""),
            }
        )
    return out


def list_templates(path: Path) -> List[Dict[str, Any]]:
    """All saved templates as a list (insertion order of the underlying dict)."""
    return list(store.read(path).values())


def save_template(path: Path, name: str, agents: Any) -> Dict[str, Any]:
    """Keeps a layout under its name, in place of one of that name, and gives back what was kept."""
    name = (name or "").strip()
    if not name:
        raise ValueError("template name is required")
    template = {"name": name, "agents": _normalize_agents(agents)}
    with store.changing(path) as data:
        data[name] = template
    return template


def delete_template(path: Path, name: str) -> bool:
    """Takes a layout away; whether there was one."""
    with store.changing(path) as data:
        return data.pop(name, None) is not None
