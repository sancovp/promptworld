#!/usr/bin/env python3
"""make_app — the parts of ingesting a directory that need no judgment: what is copied, and the files an app over a tome is.

    make_app.py <source> <app> --name <name> --author <author>     lays the app out in an empty folder; the source is only read
        --only <folder>,<folder>     those AIOSes of the source and no others, by their paths in it
    make_app.py --check <app>                                      says what the app still lacks; exits 1 when anything

An AIOS is a folder with a `CLAUDE.md` and a `.claude/`; one inside another is part of it. Each becomes a wizard's folder,
`promptgym/<alias>/`. Left out, and said: keys and logins, session records, archives, links that lead out of the source or to
what is left out. The folders that tools and sessions make, `MADE`, are passed over by their names and not said.
Who the leader is and what each AIOS is for are not a program's to say: `--check` names what is still to be written.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional

LEAD = "ceo"
ALIAS = re.compile(r"[A-Za-z0-9_-]{1,64}")
COLORS = ("#1d4ed8", "#2a9c68", "#b45309", "#7c3aed", "#be185d", "#0e7490", "#4d7c0f", "#b91c1c")
# what tools and sessions leave in a folder, never a part of what the folder is
MADE = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", ".pytest_cache", ".mypy_cache", ".DS_Store", ".cache",
        ".promptworld", ".promptgym", "sessions", "session-env", "shell-snapshots", "statsig", "todos", "telemetry", "backups"}
# files that hold a key or a login, by their name
KEYS = re.compile(r"(\.env(\..*)?|\.?credentials(\..*)?|\.netrc|\.npmrc|\.pypirc|id_(rsa|dsa|ecdsa|ed25519)|.*\.(pem|p12|pfx|key|keystore)"
                  r"|\.claude\.json|settings\.local\.json|service[-_]account.*\.json)", re.I)
# files that cannot be looked into for one
SHUT = {".zip", ".gz", ".tgz", ".tar", ".bz2", ".xz", ".7z", ".rar", ".db", ".sqlite", ".sqlite3"}
# and by what stands in them: a key's own form, a login in an address, a value given to a name that says what it is
FORMS = re.compile(rb"""\b(?:sk|pk|rk)[-_][A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}|\bglpat-[A-Za-z0-9_-]{16,}
    |\bhf_[A-Za-z0-9]{20,}|\bwhsec_[A-Za-z0-9+/=]{16,}|\bx(?:ox[a-z]|app)-[A-Za-z0-9-]{16,}|\bf(?:o1|m1[a-z]?|m2)_[A-Za-z0-9+/=_-]{20,}
    |\bnpm_[A-Za-z0-9]{20,}|\bpypi-[A-Za-z0-9_-]{20,}|\bA[KS]IA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{30,}|\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}
    |\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|\b[Bb]earer\s+[A-Za-z0-9._~+/=-]{20,}""", re.X)
PRIVATE = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY")
LOGIN = re.compile(rb"\b[a-z][a-z0-9+.-]*://[^\s/:@\"'<>{}$]*:([^\s/@\"'<>{}$]{2,})@", re.I)
NAMED = re.compile(rb"(?:key|secret|token|passw(?:or)?d|passphrase|pwd|credential)[\w.-]*[\"'`]?\s*(?::|=>?|,)\s*[\"'`]?([A-Za-z0-9_+/=.~-]{16,})", re.I)
PASSWORD = re.compile(rb"(?:passw(?:or)?d|passphrase|pwd)[\w-]*[\"'`]?\s*(?::|=)\s*(?:[\"'`]([^\"'`\s<{$]{4,})[\"'`]|([^\"'`\s<{$(,;]{6,})[ \t\r]*$)", re.I | re.M)
NO_WORD = {b"string", b"password", b"passwd", b"pass", b"text", b"none", b"null", b"true", b"false", b"required", b"optional"}


def _random(word: bytes) -> bool:
    """Whether a word has letters and digits both, as a key has and a name seldom."""
    return bool(re.search(rb"[0-9]", word) and re.search(rb"[A-Za-z]", word))


def holds_a_key(held: bytes) -> bool:
    """Whether a key or a login stands in a file. It rather says so once too often: what is left out is named, and a person
    brings it in; a key that goes along unsaid is given away with the app."""
    held = held.replace(b"\0", b"")   # a text in two bytes a letter reads like any other
    return bool(PRIVATE.search(held) or any(_random(m.group(0)) for m in FORMS.finditer(held))
                or any(m.group(1).lower() not in NO_WORD for m in LOGIN.finditer(held))
                or any(_random(m.group(1)) for m in NAMED.finditer(held))
                or any((m.group(1) or b"").lower() not in NO_WORD | {b""} or _random(m.group(2) or b"") for m in PASSWORD.finditer(held)))


class CannotBe(ValueError):
    """Why no app is made."""


def is_aios(folder: Path) -> bool:
    return (folder / "CLAUDE.md").is_file() and (folder / ".claude").is_dir()


def _leads_out(path: Path, source: Path) -> bool:
    """Whether what a path comes to, links followed, is not within the source, or is not there."""
    real = path.resolve()
    return not real.exists() or not real.is_relative_to(source)


def _no_part(path: Path, source: Path) -> Optional[str]:
    """Why what a path comes to is no part of what is copied, or None. A link is judged by every folder it leads through,
    since a harmless name may lead to anything."""
    if _leads_out(path, source):
        return "a link that leads out of the source, or to nothing"
    parts = path.resolve().relative_to(source).parts
    if any(part in MADE for part in parts):
        return "a link to what a tool or a session made"
    if KEYS.fullmatch(path.name) or any(KEYS.fullmatch(part) for part in parts):
        return "by its name it holds a key or a login"
    if path.resolve().is_file():
        if {path.suffix.lower(), path.resolve().suffix.lower()} & SHUT:
            return "it cannot be looked into for keys"
        if holds_a_key(path.read_bytes()):
            return "a key or a login stands in it: take it out and copy the file by hand"
    return None


def aioses(source: Path) -> List[Path]:
    """The AIOSes of a directory, the outermost of each; the directory itself only when it holds no other."""
    found: List[Path] = []

    def look(folder: Path) -> None:
        for sub in sorted(folder.iterdir()):
            if not sub.is_dir() or sub.is_symlink() or sub.name in MADE or sub.name == ".claude":
                continue
            if is_aios(sub):
                found.append(sub)
            else:
                look(sub)
    look(source)
    return found or ([source] if is_aios(source) else [])


def aliases(folders: List[Path], source: Path) -> Dict[str, Path]:
    """A name for each AIOS that is its folder's name where that can be one; two of one name are told apart by the folders
    above them."""
    named: Dict[str, Path] = {}
    for folder in folders:
        parts = [re.sub(r"[^A-Za-z0-9_-]+", "-", p).strip("-") for p in folder.relative_to(source).parts or (source.name,)]
        parts = [p for p in parts if p] or ["aios"]
        tries = ["-".join(parts[-n:])[:64] for n in range(1, len(parts) + 1)]
        tries += [f"{tries[-1][:60]}-{n}" for n in range(2, len(folders) + 2)]
        taken = {a.lower() for a in named} | {LEAD}   # a disk may not tell large letters from small
        named[next(t for t in tries if t.lower() not in taken)] = folder
    return named


class Copy:
    """Copies folders of the source, and keeps what it left out, each with why."""

    def __init__(self, source: Path):
        self.source, self.left_out = source, []

    def _no(self, path: Path, why: str) -> None:
        self.left_out.append(f"{path.relative_to(self.source)} — {why}")

    def folder(self, frm: Path, to: Path, through: tuple = ()) -> None:
        """`through` is the folders this one was reached by, so that links that go round come to an end."""
        to.mkdir(parents=True, exist_ok=True)
        for item in sorted(frm.iterdir()):
            if item.name in MADE:
                continue
            why = _no_part(item, self.source)
            if why:
                self._no(item, why)
            elif item.is_dir():
                if item.resolve() in (*through, frm.resolve()):
                    self._no(item, "a link that goes round")
                else:
                    self.folder(item, to / item.name, (*through, frm.resolve()))
            elif not item.is_file():
                self._no(item, "neither a file nor a folder")
            elif item.parent.name != "resources" and item.suffix == ".jsonl" and ".claude" in item.parts:
                self._no(item, "a session's record")
            else:
                (to / item.name).write_bytes(item.read_bytes())
                shutil.copymode(item, to / item.name)


def _shared(copy: Copy, folder: Path, gym: Path, seen: Optional[set] = None) -> None:
    """Brings along what an AIOS's `CLAUDE.md` imports from the folder above it (`@../shared.md`), to the same place beside
    the wizards' folders, and what that file imports beside itself. Anything further off is said, since the line that names
    it would find nothing there."""
    for file in [folder / "CLAUDE.md"] if seen is None else seen:
        for line in re.findall(r"^@(\S+)$", file.read_text(encoding="utf-8", errors="replace"), re.M):
            named, there = file.parent / line, gym / Path(line).name
            real = named.resolve()
            if real.is_relative_to(folder.resolve()):
                continue
            if real.parent != folder.resolve().parent or _leads_out(named, copy.source) or not real.is_file():
                copy.left_out.append(f"{line}, which {file.relative_to(copy.source)} imports — it does not stand right above the AIOS")
            elif why := _no_part(named, copy.source):
                copy._no(real, f"imported; {why}")
            elif there.exists() and there.read_bytes() != real.read_bytes():
                copy._no(real, f"imported, and another {there.name} stands there already")
            elif not there.exists():
                there.write_bytes(real.read_bytes())
                _shared(copy, folder, gym, {real})


def _title(folder: Path, alias: str) -> str:
    """The AIOS's own name for itself, the first heading of its `CLAUDE.md`, else its folder's."""
    head = re.search(r"^#\s+(.+)$", (folder / "CLAUDE.md").read_text(encoding="utf-8", errors="replace"), re.M)
    return re.split(r"\s+[—–:-]\s+", head.group(1).strip())[0][:60] if head else alias.replace("-", " ").replace("_", " ")


def make(source: Path, app: Path, name: str, author: str, only: Optional[List[str]] = None) -> Dict[str, object]:
    """Lays the app out, of every AIOS of the source or of those named; gives back its agents and what was left out."""
    source, app = source.resolve(), app.resolve()
    if not source.is_dir():
        raise CannotBe(f"there is no folder {source}")
    if not ALIAS.fullmatch(name):
        raise CannotBe("a name is letters, digits, - and _")
    if not author.strip():
        raise CannotBe("a tome has an author")
    if app.is_relative_to(source) or source.is_relative_to(app):
        raise CannotBe("the app stands apart from the source, neither inside the other")
    if app.exists() and (not app.is_dir() or any(app.iterdir())):
        raise CannotBe(f"{app} is not empty")
    folders = [(source / one).resolve() for one in only] if only else aioses(source)
    for one in folders if only else []:
        if not one.is_relative_to(source) or not is_aios(one):
            raise CannotBe(f"{one} is no AIOS of the source")
    if not folders:
        raise CannotBe(f"{source} holds no AIOS: no folder with a CLAUDE.md and a .claude/")
    agents, copy = aliases(folders, source), Copy(source)
    roster = {LEAD: {"name": "", "label": "", "color": COLORS[0]}}
    for n, (alias, folder) in enumerate(agents.items(), 1):
        copy.folder(folder, app / "promptgym" / alias)
        _shared(copy, folder, app / "promptgym")
        title = _title(folder, alias)
        roster[alias] = {"name": title, "label": title, "color": COLORS[n % len(COLORS)]}
    skills = [] if folders == [source] else [s for home in (source / "skills", source / ".claude" / "skills") if home.is_dir()
                                             for s in sorted(home.iterdir()) if (s / "SKILL.md").is_file()]
    for skill in skills:   # those of the whole directory, which the leader finds
        if why := _no_part(skill, source):
            copy._no(skill, why)
        elif not (app / "skills" / skill.name).exists():
            copy.folder(skill, app / "skills" / skill.name)
    files = {
        "promptgym/agent_personas.json": roster,
        "promptworld.json": {"tome": "tome/tome.config.json"},
        "tome/tome.config.json": {"tome": name, "author": {"name": author.strip()},
                                  "sources": [{"name": name, "root": "..", "exclude": [".promptworld/*", ".claude/*"]}], "out": "bound"},
    }
    for path, held in files.items():
        (app / path).parent.mkdir(parents=True, exist_ok=True)
        (app / path).write_text(json.dumps(held, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"agents": {a: str(f.relative_to(source)) for a, f in agents.items()}, "left_out": copy.left_out}


def _read(path: Path, lacks: List[str]) -> Optional[dict]:
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(held, dict):
            return held
        lacks.append(f"{path.name} is not an object")
    except (OSError, ValueError) as err:
        lacks.append(f"{path.name} cannot be read: {err}")
    return None


def check(app: Path) -> List[str]:
    """What the folder still lacks to be an app over its own tome; empty when nothing."""
    app, lacks = app.resolve(), []
    gym = app / "promptgym"
    roster = _read(gym / "agent_personas.json", lacks) or {}
    lead = gym / "archwizard.md"
    if not lead.is_file() or not lead.read_text(encoding="utf-8").strip():
        lacks.append("promptgym/archwizard.md — who the leader is — is not written")
    if not isinstance(roster.get(LEAD), dict) or not roster[LEAD].get("name"):
        lacks.append(f"the leader has no name in the roster, under `{LEAD}`")
    crafts = [a for a in roster if a != LEAD and not a.startswith("_")]
    if not crafts:
        lacks.append("the roster names no agent but the leader")
    for alias in crafts:
        if not ALIAS.fullmatch(alias):
            lacks.append(f"{alias!r} is no name for an agent: letters, digits, - and _")
        elif not (gym / alias / "CLAUDE.md").is_file():
            lacks.append(f"promptgym/{alias}/CLAUDE.md is not there, and the roster names it")
    for folder in sorted(gym.iterdir()) if gym.is_dir() else []:
        if (folder / "CLAUDE.md").is_file() and folder.name not in roster:
            lacks.append(f"promptgym/{folder.name}/ is an agent the roster does not name")
    settings = _read(app / "promptworld.json", lacks) or {}
    for name in ("token", "key"):
        if settings.get(name):
            lacks.append(f"promptworld.json holds `{name}`: a key belongs in the environment")
    tome = settings.get("tome")
    if not tome:
        lacks.append("promptworld.json names no tome")
    elif not (app / tome).is_file():
        lacks.append(f"the tome's configuration {tome} is not there")
    elif (held := _read(app / tome, lacks)) is not None and not (app / tome).parent.joinpath(held.get("out") or "tome", "tome.json").is_file():
        lacks.append("the tome was never bound (SkillTome's skill `bind-a-tome`)")
    for base, folders, files in os.walk(app):
        folders[:] = [f for f in folders if f not in MADE]
        for item in (Path(base) / f for f in [*folders, *files]):
            if item.is_symlink() and _leads_out(item, app):
                lacks.append(f"{item.relative_to(app)} is a link that leads out of the app, or to nothing")
            elif item.name in files and (why := _no_part(item, app)):   # what was brought in by hand is looked at too
                lacks.append(f"{item.relative_to(app)} — {why}")
    return lacks


def main(argv: List[str]) -> int:
    ask = argparse.ArgumentParser(prog="make_app.py", description=__doc__.split("\n")[0])
    ask.add_argument("--check", metavar="APP", type=Path)
    ask.add_argument("source", nargs="?", type=Path)
    ask.add_argument("app", nargs="?", type=Path)
    ask.add_argument("--name")
    ask.add_argument("--author")
    ask.add_argument("--only", metavar="FOLDER,FOLDER")
    given = ask.parse_args(argv)
    if given.check:
        lacks = check(given.check)
        print("\n".join(lacks) or "nothing is lacking: start it with `python3 -m server --dir <app>`")
        return 1 if lacks else 0
    if not (given.source and given.app and given.name and given.author):
        ask.error("a source, an app, --name and --author are needed")
    try:
        made = make(given.source, given.app, given.name, given.author, [o.strip() for o in given.only.split(",") if o.strip()] if given.only else None)
    except CannotBe as why:
        print(why, file=sys.stderr)
        return 1
    print(json.dumps(made, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
