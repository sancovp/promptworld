#!/usr/bin/env python3
"""ways_in — what a craft's page outside is made of: what the craft makes, in plain words, and one thing it really made.

    ways_in.py --take <craft> <the thing's path in the craft's folder> --asked <file> --from <instance>
        takes a thing a wizard made in, as the craft's worked one: the thing as it stands, the words it was asked in, and its number
    ways_in.py <an empty folder> [--only <craft>,<craft>]
        lays out a folder for each craft: page.md, asked.md, and the thing's files

A thing is taken only with a number its judge gave it as it stands, by the judge that this application has, and what is given out is
those files whose texts the judge read, byte for byte: a thing that holds anything else, a repository, an archive, a picture, a folder the
judge passes over, is refused. So is a craft that lacks a part, and whatever holds a key's form or somebody's home folder. Nothing is sent
anywhere: a site takes the folder.
"""
from __future__ import annotations

import argparse
import json
import os
import pwd
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

BASE = Path(__file__).resolve().parents[2]
if not (BASE / "server" / "scores.py").is_file():
    sys.exit(f"nothing was done: {BASE} is an instance; run this from the application's own checkout")
for place in (BASE, BASE / "skills" / "ingest-into-tome-app"):
    sys.path.insert(0, str(place))

from make_app import KEYS, holds_a_key   # noqa: E402
from server import scores                # noqa: E402

WAY, WORKED, ASKED, GIVEN = "way-in.md", "worked", "asked.md", "given.json"
HOMES = re.compile(rb"(?:/Users|/home)/(?!<)[A-Za-z0-9._-]+|/var/folders/")
POST = re.compile(rb"[A-Za-z0-9._%+-]+@(?![A-Za-z0-9.-]*example\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


class CannotBe(ValueError):
    """Why nothing is taken or given out."""


def crafts(base: Path) -> List[str]:
    """The application's crafts, in the roster's order."""
    table = json.loads((base / "promptgym" / "agent_personas.json").read_text(encoding="utf-8"))
    return [a for a in table if not a.startswith("_") and (base / "promptgym" / a / "CLAUDE.md").is_file()]


def _all(thing: Path) -> List[str]:
    """Everything that stands in a thing but its folders: hidden ones, links and what tools left among it."""
    if not thing.is_dir():
        return [thing.name]
    found = []
    for at, folders, names in os.walk(thing):
        found += [os.path.relpath(os.path.join(at, n), thing) for n in names + [d for d in folders if os.path.islink(os.path.join(at, d))]]
    return sorted(found)


def private(texts: Dict[str, bytes]) -> List[str]:
    """What of these files nobody else is to be given, each with why."""
    found = [f"{name}: it may hold a key or a login" for name, held in texts.items() if KEYS.fullmatch(Path(name).name) or holds_a_key(held)]
    found += [f"{name}: somebody's home folder stands in it" for name, held in texts.items() if HOMES.search(held)]
    found += [f"{name}: a mail address stands in it" for name, held in texts.items() if POST.search(held)]
    names = whoever_runs_this()
    return found + [f"{name}: the name of whoever runs this stands in it" for name, held in texts.items() if names and names.search(held)]


def whoever_runs_this() -> Optional[re.Pattern]:
    """The login name and each part of the full one, as this machine knows them. Anybody else's name is for a reader to see."""
    here = pwd.getpwuid(os.getuid())
    names = {n for n in (here.pw_name, *re.split(r"[\s,]+", here.pw_gecos)) if len(n) > 2}
    return re.compile(rb"\b(?:" + b"|".join(re.escape(n.encode()) for n in sorted(names)) + rb")\b", re.I) if names else None


def read(craft: Path, path: str) -> scores.Thing:
    """A thing as its judge reads it, which is all of it. CannotBe names what stands in it that no judge has read."""
    thing = scores.shown(craft, path)
    unread = [name for name in _all(craft / path) if name not in thing.texts]
    if unread:
        raise CannotBe(f"{path} holds what its judge has not read: {', '.join(unread[:5])}{' and more' if len(unread) > 5 else ''}. "
                       "Only what was read is shown: take it out in a copy, and have that read")
    return thing


def _write(texts: Dict[str, bytes], frm: Path, to: Path) -> None:
    """Lays read files out as they were read, a script still one that can be started."""
    for name, held in texts.items():
        file = to / name if frm.is_dir() else to
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(held)
        file.chmod(0o755 if os.access(frm / name if frm.is_dir() else frm, os.X_OK) else 0o644)


def _judge(craft: Path) -> scores.Page:
    try:
        return scores.page(craft)
    except scores.NoJudge as why:
        raise CannotBe(str(why)) from None


def take(craft: str, path: str, asked: Path, instance: Path, base: Path = BASE) -> Path:
    """Takes a thing of an instance in as a craft's worked one; gives back where it stands."""
    if craft not in crafts(base):
        raise CannotBe(f"there is no craft {craft!r}; there are: {', '.join(crafts(base))}")
    made, home = instance / "promptgym" / craft, base / "promptgym" / craft
    judge = _judge(home)
    if path not in scores.things(made, judge):
        raise CannotBe(f"{path} is no thing the judge of {craft} reads; there are: {', '.join(scores.things(made, judge)) or 'none'}")
    set_to = instance / "promptworld.json"
    data = (json.loads(set_to.read_text(encoding="utf-8")) if set_to.is_file() else {}).get("data")
    records = Path(data or instance / ".promptworld").expanduser() / "scores.json"
    held = json.loads(records.read_text(encoding="utf-8")).get(craft, {}) if records.is_file() else {}
    number = next(iter(held.get("things", {}).get(path, [])), None)
    thing = read(made, path)
    if number is None or number["stands"] != thing.stands:
        raise CannotBe(f"{path} has no number as it stands now: have its judge read it first, in the panel Scores")
    if number["page"] != scores._mark(judge.text):
        raise CannotBe(f"the number of {path} is by another page than the judge of {craft} has here")
    words = asked.read_text(encoding="utf-8").strip()
    if not words:
        raise CannotBe("the words it was asked in are empty")
    wrong = private(thing.texts) + private({ASKED: words.encode()})
    if wrong:
        raise CannotBe("it cannot be shown: " + "; ".join(wrong))
    worked = home / WORKED
    if worked.exists():
        raise CannotBe(f"{worked} is there already: move it away first")
    into = worked / Path(path).name
    worked.mkdir()
    _write(thing.texts, made / path, into)
    (worked / ASKED).write_text(words + "\n", encoding="utf-8")
    (worked / GIVEN).write_text(json.dumps({"thing": into.name, **number}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return worked


def lacks(craft: str, base: Path = BASE) -> List[str]:
    """What keeps a craft from being shown."""
    home = base / "promptgym" / craft
    found = [f"{part} is not there" for part in (WAY, f"{WORKED}/{ASKED}", f"{WORKED}/{GIVEN}") if not (home / part).is_file()]
    if found:
        return found
    given = json.loads((home / WORKED / GIVEN).read_text(encoding="utf-8"))
    if not (home / WORKED / given["thing"]).exists():
        return [f"{WORKED}/{given['thing']} is not there"]
    try:
        thing = read(home / WORKED, given["thing"])
    except (CannotBe, ValueError) as why:
        return [str(why)]
    if thing.stands != given["stands"]:
        found.append(f"{WORKED}/{given['thing']} is not as its judge read it")
    if scores._mark(_judge(home).text) != given["page"]:
        found.append("its judge's page is another since: have the thing read again and take it in anew")
    return found + private(thing.texts) + private({ASKED: (home / WORKED / ASKED).read_bytes()}) + private({"page.md": page(craft, base).encode()})


def install_line(base: Path = BASE) -> str:
    """How PromptWorld is installed, as the README says it, so that it stands in one place."""
    found = re.search(r"^## Install\n\n(.+?)(?: By hand:)?\n\n", (base / "README.md").read_text(encoding="utf-8"), re.S | re.M)
    if not found:
        raise CannotBe("the README has no `## Install` to take the words from")
    return " ".join(found[1].split())


def page(craft: str, base: Path = BASE) -> str:
    """A craft's page: its way in, what was made and how it was asked for, the number with all its reasons, how to begin."""
    home = base / "promptgym" / craft
    given, judge = json.loads((home / WORKED / GIVEN).read_text(encoding="utf-8")), _judge(home)
    quoted = "\n".join(f"> {line}".rstrip() for line in (home / WORKED / ASKED).read_text(encoding="utf-8").strip().splitlines())
    whole = (home / WORKED / given["thing"]).is_dir()
    files = "\n".join(f"- `{given['thing'] + '/' if whole else ''}{name}`" for name in read(home / WORKED, given["thing"]).texts)
    reasons = "\n".join(f"- **{a['points']} of 2** — {judge.questions[int(n)].splitlines()[0].strip()} {a['why'].strip()}" for n, a in given["answers"].items())
    return (f"{(home / WAY).read_text(encoding='utf-8').strip()}\n\n## One that was made\n\nA wizard of PromptWorld made it from these words:\n\n{quoted}\n\n"
            f"What it left, as it left it:\n\n{files}\n\nThe judge of this craft, a model asked {judge.of // 2} questions, read it {len(given['sums'])} times and "
            f"gave it {given['sum']} of {given['of']} points:\n\n{reasons}\n\n## Make yours\n\n{install_line(base)}\n")


def lay_out(folder: Path, only: Optional[List[str]] = None, base: Path = BASE) -> Dict[str, List[str]]:
    """Writes a folder for each craft; gives back the files of each. Nothing is written when any of them lacks something."""
    chosen = only or crafts(base)
    unknown = [c for c in chosen if c not in crafts(base)]
    if unknown:
        raise CannotBe(f"there is no craft {unknown[0]!r}; there are: {', '.join(crafts(base))}")
    wrong = {c: lacks(c, base) for c in chosen}
    if any(wrong.values()):
        raise CannotBe("\n".join(f"{c}: {'; '.join(w)}" for c, w in wrong.items() if w))
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise CannotBe(f"{folder} is not an empty folder")
    out = {}
    for craft in chosen:
        worked, to = base / "promptgym" / craft / WORKED, folder / craft
        thing = worked / json.loads((worked / GIVEN).read_text(encoding="utf-8"))["thing"]
        to.mkdir(parents=True)
        (to / "page.md").write_text(page(craft, base), encoding="utf-8")
        (to / ASKED).write_bytes((worked / ASKED).read_bytes())
        _write(read(worked, thing.name).texts, thing, to / thing.name)
        out[craft] = _all(to)
    return out


def main(argv: List[str]) -> int:
    ask = argparse.ArgumentParser(prog="ways_in.py", description=__doc__.split("\n", 1)[0])
    ask.add_argument("folder", nargs="?", type=Path)
    ask.add_argument("--only", default="")
    ask.add_argument("--take", nargs=2, metavar=("CRAFT", "PATH"))
    ask.add_argument("--asked", type=Path)
    ask.add_argument("--from", dest="instance", type=Path)
    said = ask.parse_args(argv)
    try:
        if said.take and said.asked and said.instance and not said.folder:
            print(f"taken in: {take(*said.take, said.asked, said.instance.resolve())}")
        elif said.folder and not said.take:
            for craft, files in lay_out(said.folder.resolve(), [c for c in said.only.split(",") if c] or None).items():
                print(f"{craft}: {', '.join(files)}")
        else:
            ask.error("give a folder, or --take with --asked and --from")
    except (CannotBe, OSError, ValueError) as err:
        print(f"nothing was done: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
