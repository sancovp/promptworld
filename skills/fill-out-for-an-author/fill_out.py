#!/usr/bin/env python3
"""fill_out — an author's own wizard: this base application filled out for one tome, in a folder of its own.

    fill_out.py <the tome's tome.config.json> <an empty folder> [--tool-server <name>=<command> ...]

The folder is an instance: the same wizards and skills, a lead that says whose it is, and settings that name the tome. Whose
it is comes from the tome's configuration and from nowhere else. A tool server named, Crystal Ball's say, is the lead's.
The base application is never changed, so it stays nobody's.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional

BASE = Path(__file__).resolve().parents[2]
NOT_ITS = {"install-promptworld", "show-a-craft"}   # skills of the application itself, and not of one made from it
WHOSE = """

## WHOSE WIZARD YOU ARE

You are {author}'s wizard, and the tome you wield is "{tome}". What {author} has already made stands there: ask it before you
make anything (the `wield-the-tome` skill), use what fits, and say which it was. What you make for {author} climbs one stuff in
stages, each harder than the last and each only once the one before it is used: prompts and skills; then AI operating systems;
then an app over one; then a tome. You answer for no other author's tome and make up nothing that this one does not hold.
"""


class CannotBe(ValueError):
    """Why no wizard is made."""


def the_tome(configuration: Path) -> dict:
    """The tome's name and its author's, from its configuration; it was bound at least once."""
    try:
        held = json.loads(configuration.read_text(encoding="utf-8"))
        name, author = held["tome"], held["author"]["name"]
    except OSError as err:
        raise CannotBe(f"the tome's configuration cannot be read: {err}") from None
    except (ValueError, KeyError, TypeError):
        raise CannotBe(f"{configuration} is no tome's configuration: it names a `tome` and an `author` with a `name`") from None
    for text in (name, author):
        if not isinstance(text, str) or not text.strip() or len(text) > 120 or re.search(r"[\n\r{}<>@]", text):
            raise CannotBe(f"{text!r} cannot stand as a name in the wizard's prompt")
    out = held.get("out") if isinstance(held.get("out"), str) and held["out"] else "."
    if not (configuration.parent / out / "tome.json").is_file():
        raise CannotBe("the tome was never bound: bind it first, with SkillTome's skill `bind-a-tome`")
    return {"tome": name.strip(), "author": author.strip()}


def fill_out(configuration: Path, folder: Path, servers: Optional[Dict[str, List[str]]] = None, base: Path = BASE) -> dict:
    """Makes the instance; gives back whose it is and where."""
    configuration, folder = configuration.resolve(), folder.resolve()
    whose = the_tome(configuration)
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise CannotBe(f"{folder} is not empty")
    if folder.is_relative_to(base):
        raise CannotBe("it stands apart from the base application, which stays nobody's")
    roster = json.loads((base / "promptgym" / "agent_personas.json").read_text(encoding="utf-8"))
    leave = shutil.ignore_patterns("__pycache__", ".DS_Store", ".promptworld")
    for alias in [a for a in roster if (base / "promptgym" / a / "CLAUDE.md").is_file()]:
        shutil.copytree(base / "promptgym" / alias, folder / "promptgym" / alias, symlinks=True, ignore=leave)
    for shared in (base / "promptgym").glob("*.md"):
        if shared.name != "CLAUDE.md":   # which is for whoever develops the application
            shutil.copy2(shared, folder / "promptgym" / shared.name)
    for skill in (base / "skills").glob("*/SKILL.md"):
        if skill.parent.name not in NOT_ITS:
            shutil.copytree(skill.parent, folder / "skills" / skill.parent.name, symlinks=True, ignore=leave)
    lead = folder / "promptgym" / "archwizard.md"
    lead.write_text(lead.read_text(encoding="utf-8").rstrip() + WHOSE.format(**whose), encoding="utf-8")
    roster["ceo"] = {**roster["ceo"], "name": f"{whose['author']}'s Archwizard", "label": f"{whose['author']}'s Archwizard"}
    settings: dict = {"tome": str(configuration)}
    if servers:
        settings["tools"] = {"ceo": {name: {"command": command[0], "args": command[1:]} for name, command in servers.items()}}
    for path, held in (("promptgym/agent_personas.json", roster), ("promptworld.json", settings)):
        (folder / path).write_text(json.dumps(held, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {**whose, "folder": str(folder)}


def main(argv: List[str]) -> int:
    ask = argparse.ArgumentParser(prog="fill_out.py", description=__doc__.split("\n")[0])
    ask.add_argument("configuration", type=Path)
    ask.add_argument("folder", type=Path)
    ask.add_argument("--tool-server", action="append", default=[], metavar="NAME=COMMAND", help="a tool server the lead has besides")
    given = ask.parse_args(argv)
    servers = {}
    for one in given.tool_server:
        name, _, command = one.partition("=")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or not shlex.split(command):
            ask.error(f"{one!r} is no NAME=COMMAND")
        servers[name] = shlex.split(command)
    try:
        made = fill_out(given.configuration, given.folder, servers)
    except CannotBe as why:
        print(why, file=sys.stderr)
        return 1
    print(f"{made['author']}'s wizard over \"{made['tome']}\": {made['folder']}\n"
          f"start it: cd {shlex.quote(str(BASE))} && python3 -m server --dir {shlex.quote(made['folder'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
