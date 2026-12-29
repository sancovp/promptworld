"""tome — the author's tome, as this instance's agents reach it.

A tome is its author's whole book of what they have made; SkillTome makes it, finds it and searches it. PromptWorld is the
base application over any tome: which one stands in the tome's own configuration, named by the instance's `tome` setting,
else by `SKILLTOME_CONFIG`, else found by SkillTome at or above the folder. Nothing here holds a path of its own.

    python3 server/tome.py "<the task>"     the nearest skills of the tome, each with the file to read

It exits 1 when nothing in the tome shares a word with the task and 2, saying why, when there is no tome to ask.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List

if __name__ == "__main__":   # run as a file by an agent, from whatever folder it stands in
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import settings


class NoTome(RuntimeError):
    """Why the tome cannot be asked."""


def _book():
    """SkillTome's own search: the package where it is installed, else the plugin the lead loads."""
    try:
        from skilltome import book
    except ImportError as missing:
        source = next((p / "src" for p in settings.plugins("ceo") if (p / "src" / "skilltome" / "book.py").is_file()), None)
        if source is None:
            raise NoTome(f"SkillTome is not here: install it, or name its plugin in the `plugins` setting ({missing})") from None
        sys.path.insert(0, str(source))
        try:
            from skilltome import book
        except ImportError as err:
            raise NoTome(f"SkillTome at {source} does not load: {err}") from None
    return book


def configuration() -> Path:
    """The configuration of the tome these agents wield."""
    named, book = settings.get("tome"), _book()
    if named and not Path(named).expanduser().is_absolute():
        named = str(settings.instance() / named)
    try:
        return book.config_path(named)
    except book.BookMissing as err:
        raise NoTome(str(err)) from None


def consult(task: str, limit: int = 5) -> List[Dict[str, Any]]:
    """The skills of the tome nearest to a task, nearest first; empty when none shares a word with it."""
    book = _book()
    try:
        return book.consult(task, limit=limit, config=configuration())
    except book.BookMissing as err:
        raise NoTome(str(err)) from None


def standing() -> Dict[str, Any]:
    """Which tome is wielded, or why none is."""
    try:
        return {"configuration": str(configuration())}
    except NoTome as err:
        return {"none": str(err)}


def name_it() -> None:
    """Leaves the tome's configuration in the environment, where SkillTome's own commands look for it, so an agent in
    any folder reaches the same tome."""
    try:
        os.environ["SKILLTOME_CONFIG"] = str(configuration())
    except NoTome:
        pass


def main(argv: List[str]) -> int:
    task = " ".join(argv).strip()
    if not task:
        print(__doc__)
        return 2
    try:
        found = consult(task)
    except NoTome as err:
        print(f"no tome to ask: {err}", file=sys.stderr)
        return 2
    for hit in found:
        print(f"{hit['name']}\t{hit['file']}\t{hit['what_for']}")
    if not found:
        print("nothing in the tome shares a word with this task", file=sys.stderr)
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
