"""panels — what stands beside an agent's window, made for its craft.

The roster names an agent's panels. One of the library shows what the agent's folder holds, read here: `skills`, each as Claude
Code would list it; `team`, its subagents; `tools`, its tool servers, each tool to be called by hand; `scores`, what its judge gave (`scores.py`). Any other name is one of the
instance's own, `panels/<name>.js`, which the lead or a person writes: `function draw(world)`, given what the library reads, returns
the HTML to show. An agent may have written it, so it is never run in a page: it runs in a worker, which has no document, no line to
anyone and no WebRTC, and what it returns is drawn by the program's own frame (`FRAME`), without what acts, loads or leads away.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import settings
from promptgym import WORKER

LIBRARY = ("skills", "team", "tools", "scores")
SHOWN = 1536            # letters of a skill's description that Claude Code lists, unless its settings say otherwise
DEEPEST, MOST = 8, 2000
PASSED = {"node_modules", ".git", "dist", "__pycache__", ".venv", "venv", "judged", "worked"}   # the last two: what a judge is tried on, and what is shown outside
SECONDS = 60            # a tool server's time to answer
# the rule of the frame: its own script alone, a worker made of a text, styles and pictures that stand in the page itself
SHUT = ("sandbox allow-scripts; default-src 'none'; script-src 'nonce-{nonce}'; worker-src blob:; style-src 'unsafe-inline'; img-src data:; "
        "frame-ancestors 'self'")
AROUND = "frame-src 'self'; object-src 'none'"   # and of the page around it, which alone says where a frame may lead itself
FRAME = r"""<!doctype html><meta charset="utf-8"><title>a panel</title><body><script nonce="{nonce}">
const code = {code}, SECONDS = 5;
const GONE = "script,link,meta,base,title,iframe,frame,frameset,object,embed,form,template,noscript,portal,fencedframe,audio,video,source,track,animate,set,animateMotion,animateTransform";
let worker = null;
function show(html) {
  const page = new DOMParser().parseFromString(html, "text/html");
  for (const e of page.querySelectorAll(GONE)) e.remove();
  for (const e of page.querySelectorAll("*")) for (const a of [...e.attributes]) {
    const name = a.name.toLowerCase(), picture = name === "src" && e.localName === "img" && a.value.startsWith("data:");
    if (name.startsWith("on") || (/(href|src|srcset|srcdoc|ping|action|data|poster|background|cite|manifest)$/.test(name) && !picture)) e.removeAttribute(a.name);
  }
  document.body.replaceChildren(...page.head.querySelectorAll("style"), ...page.body.childNodes);
}
function say(words) { const p = document.createElement("p"); p.textContent = words; document.body.replaceChildren(p); }
function draw(world) {
  worker?.terminate();
  const mine = worker = new Worker(URL.createObjectURL(new Blob([code, "\n;onmessage = async (e) => { try { postMessage({ html: String(await draw(e.data)) }); } catch (err) { postMessage({ wrong: String(err) }); } };"])));
  const late = setTimeout(() => { mine.terminate(); say("This panel did not draw itself within " + SECONDS + " seconds."); }, SECONDS * 1000);
  mine.onmessage = (e) => { clearTimeout(late); mine.terminate(); typeof e.data?.html === "string" ? show(e.data.html) : say("This panel failed: " + e.data?.wrong); };
  mine.onerror = (e) => { clearTimeout(late); mine.terminate(); say("This panel failed: " + e.message); };
  mine.postMessage(world);
}
addEventListener("message", (e) => { if (e.source === parent && e.data?.promptworld) draw(e.data.promptworld); });
parent.postMessage({ ready: true }, "*");
</script>"""


def files_named(folder: Path, wanted) -> Iterator[Path]:
    """The files beneath an agent's folder that `wanted` takes, by their path from it; links are passed over."""
    seen = 0
    for at, folders, names in os.walk(folder):
        here = Path(at)
        folders[:] = sorted(d for d in folders if d not in PASSED and not (here / d).is_symlink()
                            and len(here.relative_to(folder).parts) < DEEPEST)
        for name in sorted(names):
            seen += 1
            if seen > MOST:
                return
            file = here / name
            if wanted(file.relative_to(folder)) and not file.is_symlink():
                yield file


def head(text: str) -> Optional[Dict[str, str]]:
    """The front matter of a skill or a subagent: each line's name and value, a value over several lines joined as YAML joins
    it. None when there is none, or it is never closed."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---" or "---" not in [l.rstrip() for l in lines[1:]]:
        return None
    found: Dict[str, str] = {}
    name = None
    for line in lines[1:[l.rstrip() for l in lines].index("---", 1)]:
        entry = re.match(r"([A-Za-z_][\w-]*):(?:\s+(.*))?$", line)
        if entry:
            name, value = entry[1], (entry[2] or "").strip()
            found[name] = "" if re.fullmatch(r"[|>][+-]?\d?", value) else value
        elif name and line.strip():
            found[name] = f"{found[name]} {line.strip()}".strip()
    for name, value in found.items():
        if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"":
            found[name] = value[1:-1].replace("''", "'") if value[0] == "'" else value[1:-1].replace('\\"', '"')
    return found


def _read(file: Path) -> str:
    return file.read_text(encoding="utf-8", errors="replace")


def skills(folder: Path, root: Path) -> List[Dict[str, Any]]:
    """Each skill beneath the folder: its name, the line Claude Code lists it by, and what keeps an agent from finding it."""
    found = []
    for file in files_named(folder, lambda p: p.name == "SKILL.md"):
        said, wrong = head(_read(file)), []
        what = " ".join(x for x in ((said or {}).get("description"), (said or {}).get("when_to_use")) if x)
        name = (said or {}).get("name") or file.parent.name
        if said is None:
            wrong.append("it has no front matter (`---`), so nothing says when it is used")
        elif not said.get("description"):
            wrong.append("it has no description, so an agent cannot know when to take it")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
            wrong.append("its name is to be small letters, digits and single hyphens, at most 64")
        if len(what) > SHOWN:
            wrong.append(f"its description is cut after {SHOWN} letters of {len(what)}")
        found.append({"name": name, "listed": what[:SHOWN], "letters": len(what), "wrong": wrong,
                      "path": os.path.relpath(file, root), "loaded": file.parent.parent == folder / ".claude" / "skills"})
    return found


def team(folder: Path, root: Path) -> List[Dict[str, Any]]:
    """The subagents defined beneath the folder, by the `.claude/agents` they stand in: those of one are one team. The worker
    every wizard is given is no part of a team it makes."""
    teams: Dict[str, List[Dict[str, Any]]] = {}
    for file in files_named(folder, lambda p: p.suffix == ".md" and p.name != WORKER and p.parent.parts[-2:] == (".claude", "agents")):
        said = head(_read(file)) or {}
        teams.setdefault(os.path.relpath(file.parent, root), []).append(
            {"name": said.get("name") or file.stem, "what": said.get("description", ""), "tools": said.get("tools", ""),
             "model": said.get("model", ""), "path": os.path.relpath(file, root)})
    return [{"at": at, "members": members} for at, members in teams.items()]


NAMED = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}|^\$(\w+)$")   # `${NAME}`, `${NAME:-other}` and `$NAME`, as Claude Code fills them in


def servers(folder: Path, root: Path) -> List[Dict[str, Any]]:
    """The tool servers named in each `.mcp.json` beneath the folder: what each runs, the names it is given from this server's
    environment, and how its entry `stands`. A file that cannot be read says why."""
    found = []
    for file in files_named(folder, lambda p: p.name == ".mcp.json"):
        path = os.path.relpath(file, root)
        try:
            found += [{"file": path, "name": name, "stands": _mark(s), "asks": _asks(s),
                       "runs": " ".join([s.get("command") or s.get("url") or "", *map(str, s.get("args", []))])}
                      for name, s in _servers(file).items()]
        except (ValueError, AttributeError, TypeError) as err:
            found.append({"file": path, "name": "", "runs": "", "stands": "", "asks": [], "wrong": f"it cannot be read: {err}"})
    return found


def _servers(file: Path) -> Dict[str, Dict[str, Any]]:
    held = json.loads(_read(file))
    return held.get("mcpServers", held)


def _mark(server: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(server, sort_keys=True).encode()).hexdigest()


def _asks(server: Dict[str, Any]) -> List[str]:
    """The names of the environment that an entry has filled in."""
    values = [server.get("command"), server.get("url"), *server.get("args", []), *server.get("env", {}).values(), *server.get("headers", {}).values()]
    return sorted({m[1] or m[3] for v in values for m in NAMED.finditer(str(v or ""))})


def server_as_shown(folder: Path, root: Path, file: str, name: str, stands: str) -> Optional[Dict[str, Any]]:
    """The entry of a tool server this folder names, as it was shown; None when there is none, Changed when it is another now."""
    for at in files_named(folder, lambda p: p.name == ".mcp.json"):
        if os.path.relpath(at, root) != file:
            continue
        try:
            entry = _servers(at).get(name)
        except (ValueError, AttributeError):
            return None
        if not isinstance(entry, dict):
            return None
        if _mark(entry) != stands:
            raise Changed(f"{name} is another server in {file} than the one shown: look at it anew")
        return {**entry, "in": str(at.parent)}
    return None


class Changed(Exception):
    """A tool server's entry is no longer what a person was shown."""


async def ask_server(name: str, entry: Dict[str, Any], tool: Optional[str] = None, arguments: Optional[Dict[str, Any]] = None) -> Any:
    """Starts a tool server in its file's folder, asks it for its tools, or calls one, and ends it. It is given the environment
    Claude Code gives one and no key of this server's, unless its entry names it. ValueError says why it cannot be had, with
    whatever was filled in named and never shown."""
    import asyncio

    given: Dict[str, str] = {}

    def filled(value: Any) -> str:
        def of(m: re.Match) -> str:
            known = m[1] or m[3]
            there = os.environ.get(known)
            if there is None and m[2] is None:
                raise ValueError(f"{known} is not set where this server runs")
            if there:
                given[there] = f"${{{known}}}"
            return there if there is not None else m[2]
        return NAMED.sub(of, str(value))

    def said(err: BaseException) -> str:
        words = str(err)
        for value in sorted(given, key=len, reverse=True):
            words = words.replace(value, given[value])
        return words

    async def asked() -> Any:
        from mcp import ClientSession

        async with _reached(entry, filled) as (read, write, *_):
            async with ClientSession(read, write) as session:
                await session.initialize()
                if tool is None:
                    return [{"name": t.name, "what": t.description or "", "takes": t.inputSchema} for t in (await session.list_tools()).tools]
                got = await session.call_tool(tool, arguments or {})
                return {"failed": bool(got.isError),
                        "said": "\n".join(getattr(c, "text", None) or f"[{c.type}]" for c in got.content)}
    try:
        return await asyncio.wait_for(asked(), SECONDS)
    except asyncio.TimeoutError:
        raise ValueError(f"{name} did not answer within {SECONDS} seconds") from None
    except Exception as err:
        while getattr(err, "exceptions", None):   # what went wrong in one of several tasks comes wrapped
            err = err.exceptions[0]
        raise ValueError(f"{name} cannot be asked: {said(err)}") from None


def _reached(entry: Dict[str, Any], filled: Any) -> Any:
    """The line to a tool server: at its address, or to its command, started for it."""
    if entry.get("url"):
        from mcp.client.streamable_http import streamablehttp_client

        return streamablehttp_client(filled(entry["url"]), headers={k: filled(v) for k, v in entry.get("headers", {}).items()})
    if not entry.get("command"):
        raise ValueError("it has neither a command nor an address")
    from mcp import StdioServerParameters
    from mcp.client.stdio import get_default_environment, stdio_client

    return stdio_client(StdioServerParameters(
        command=filled(entry["command"]), args=[filled(a) for a in entry.get("args", [])], cwd=entry["in"],
        env={**get_default_environment(), **{k: filled(v) for k, v in entry.get("env", {}).items()}}))


def own(name: str) -> Optional[Tuple[str, str]]:
    """The frame that draws a panel of the instance's own, and the rule it is answered with; None when there is none of that
    name."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]{0,63}", name):
        return None
    file = settings.instance() / "panels" / f"{name}.js"
    if not file.is_file() or file.is_symlink():
        return None
    nonce, code = secrets.token_urlsafe(18), json.dumps(_read(file)).replace("<", "\\u003c")   # so that no text of it ends the script
    return FRAME.replace("{nonce}", nonce).replace("{code}", code), SHUT.replace("{nonce}", nonce)
