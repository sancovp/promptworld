"""courses — a framework of the tome, read by a person beside the agent that has its skill.

SkillTome makes a framework's chapter, two posts and the steps a person follows, and its index skill carries the chapter along
(`resources/chapter/`). So the courses of an instance are the skills of its tome that carry one. Nothing is kept here and no
path is taken from a request: a course is known by its skill's name.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import tome

PARTS = {"story": "blog1.md", "how": "blog2.md", "steps": "steps.md"}


def _chapters() -> Dict[str, Dict[str, Any]]:
    """Each course's chapter by its skill's name. A skill found twice, where it is made and where it is shipped, is one course.
    NoTome says why there is no tome."""
    book = tome._book()
    from skilltome import bind

    file = tome.configuration()
    try:
        held = bind.load_config(file)
        bound = json.loads((bind.out_folder(held) / "tome.json").read_text(encoding="utf-8"))
        rows = [(volume.get("root", "."), row) for volume in bound["volumes"] for row in volume["rows"]]
        base, found = Path(held["_dir"]), {}
        for root, row in rows:
            chapter = (base / root / row["skill_path"]).resolve().parent / "resources" / "chapter"
            if row["name"] not in found and any((chapter / part).is_file() for part in PARTS.values()):
                found[row["name"]] = {"chapter": chapter, "what_for": row["what_for"]}
        return found
    except (OSError, ValueError, KeyError, TypeError, book.BookMissing) as err:
        raise tome.NoTome(f"the tome of {file} cannot be read; bind it (`skilltome bind {file}`): {err}") from None


def _text(chapter: Path, part: str) -> Optional[str]:
    file = chapter / PARTS[part]
    return file.read_text(encoding="utf-8", errors="replace") if file.is_file() else None


def _title(name: str, chapter: Path) -> str:
    """The framework's name, from the first heading of its chapter, else the skill's."""
    page = chapter / "chapter.md"
    first = re.search(r"^# (.+?)(?: — chapter)?\s*$", page.read_text(encoding="utf-8", errors="replace"), re.M) if page.is_file() else None
    return first[1] if first else name.removesuffix("-volume").replace("-", " ")


def list_courses() -> List[Dict[str, Any]]:
    return [{"name": name, "title": _title(name, c["chapter"]), "what_for": c["what_for"],
             "parts": [p for p, f in PARTS.items() if (c["chapter"] / f).is_file()]}
            for name, c in sorted(_chapters().items())]


def course(name: str) -> Optional[Dict[str, Any]]:
    """One course, its parts as their text; None when the tome has none of that name."""
    held = _chapters().get(name)
    if held is None:
        return None
    return {"name": name, "title": _title(name, held["chapter"]), "what_for": held["what_for"],
            "parts": {p: text for p in PARTS if (text := _text(held["chapter"], p)) is not None}}
