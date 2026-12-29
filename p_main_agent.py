#!/usr/bin/env python3
"""ClaudePMainAgent — one agent whose every turn is a headless Claude Code run, through the Python `claude_agent_sdk`.

It stands in the place CAVE gives a server's main agent and answers the same calls (`session_exists`, `create_session`,
`send_keys`, `capture_pane`, `send_and_wait`, `compact`), so the lead and every wizard run on one class.

THE DIRECTORY CODES THE AGENT. A turn runs with `cwd` its folder and `setting_sources=["project"]`, so Claude Code reads
that folder's `CLAUDE.md` and `.claude/` and nothing of the user's own `~/.claude`. What every agent is told besides is
`PROMPTWORLD_CONTEXT_BLOCK`; the lead adds its persona (`append_system_prompt`).

ONE TURN AT A TIME. An agent has one active conversation, and two turns resuming the same session would part it in two.
So a turn asked for while another runs waits for it, a schedule's and a person's alike: a message is taken up at the
next turn's start.

A TURN THAT FAILS SAYS SO. `last_turn_ok` is False, the events end with a `result` that carries the reason, and the text
given back is the reason, so whoever stores a reply can tell it from an answer.

A conversation is the registry's: its active session id is resumed, and the id Claude Code gives the first turn is kept.
The model, the provider and the plugins are `settings`'.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Callable, List, NamedTuple, Optional

from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    AssistantMessage,
    UserMessage,
    SystemMessage,
    ResultMessage,
    TextBlock,
    ThinkingBlock,
    ToolUseBlock,
    ToolResultBlock,
)

import settings
from convo_registry import ConvoRegistry

# A turn is billed to the provider's token or to the login Claude Code has. An `ANTHROPIC_API_KEY` in the environment
# would take the place of both, and the SDK gives its process this whole environment, so it is taken out here.
os.environ.pop("ANTHROPIC_API_KEY", None)


def transcript_from_jsonl(path: Path) -> List[dict]:
    """Parse a claude/SDK session .jsonl into assistant-ui ThreadMessageLike messages (for loading a
    PAST conversation into the chat window when the user resumes/browses it).

    Each jsonl line is an event: {type:"user"|"assistant", message:{role, content}, ...}. We build
    one bubble per user text message + one per assistant message, and MERGE a later tool_result (in a
    "user" event) back onto the matching assistant tool-call — the SAME reduction the frontend's
    eventMapping.ts does on the live /ws stream, so resumed history renders identically. Content parts
    use the frontend's AssistantPart shape: {type:"text",text} / {type:"reasoning",text} /
    {type:"tool-call",toolCallId,toolName,args,result?,isError?}."""
    messages: List[dict] = []
    tool_calls_by_id: dict = {}  # toolCallId -> the tool-call part (to merge results onto)

    def _norm_tool_result(content) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(
                b.get("text", "") if isinstance(b, dict) and b.get("type") == "text" else json.dumps(b)
                for b in content
            )
        return json.dumps(content) if content is not None else ""

    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        etype = ev.get("type")
        msg = ev.get("message") or {}
        content = msg.get("content")

        if etype == "user":
            # plain text user input -> a user bubble; tool_result-only user events merge onto a call
            if isinstance(content, str):
                if content.strip():
                    messages.append({"role": "user", "content": [{"type": "text", "text": content}]})
            elif isinstance(content, list):
                text_parts = []
                for b in content:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text" and isinstance(b.get("text"), str):
                        text_parts.append(b["text"])
                    elif b.get("type") == "tool_result":
                        tc = tool_calls_by_id.get(str(b.get("tool_use_id") or ""))
                        if tc is not None:
                            tc["result"] = _norm_tool_result(b.get("content"))
                            if b.get("is_error"):
                                tc["isError"] = True
                joined = "".join(text_parts).strip()
                if joined:
                    messages.append({"role": "user", "content": [{"type": "text", "text": joined}]})

        elif etype == "assistant":
            parts: List[dict] = []
            for b in (content if isinstance(content, list) else []):
                if not isinstance(b, dict):
                    continue
                bt = b.get("type")
                if bt == "text" and isinstance(b.get("text"), str):
                    parts.append({"type": "text", "text": b["text"]})
                elif bt == "thinking" and isinstance(b.get("thinking"), str):
                    parts.append({"type": "reasoning", "text": b["thinking"]})
                elif bt == "tool_use":
                    part = {
                        "type": "tool-call",
                        "toolCallId": str(b.get("id") or ""),
                        "toolName": str(b.get("name") or ""),
                        "args": b.get("input"),
                    }
                    tool_calls_by_id[part["toolCallId"]] = part
                    parts.append(part)
            if parts:
                messages.append({"role": "assistant", "content": parts})

    return messages


# What every agent of the instance is told, after Claude Code's own system prompt. Who an agent is stands in its folder.
PROMPTWORLD_CONTEXT_BLOCK = """\
# PromptWorld — shared agent context

You are an agent inside **PromptWorld**. THE DIRECTORY CODES THE AGENT: your identity, skills, and
rules come from the `CLAUDE.md` and `.claude/` of the directory you are running in — and you are
ISOLATED from any host/global configuration (you do NOT have the host machine's persona or skills).

Operate ONLY within your own working directory: every file you read, create, or write stays inside
it. You build real Claude-Code component artifacts (skills, MCPs, prompts, hooks, teams, …) on disk,
and you keep your OWN per-directory doc-mirror (`docs/`, `context/`) as you work. Be concrete and
produce the actual artifact, not chatter.
"""

_IMPORT = re.compile(r"^@(\S+)\s*$", re.M)


def with_imports(path: Path, seen: tuple = ()) -> str:
    """A prompt file's text with each `@<path>` line replaced by the file it names, read from that file's own folder.

    Claude Code follows such a line in a `CLAUDE.md` only, and there only to a file within the folder. A system prompt
    handed to the SDK and a subagent's definition are taken as they stand, so a prompt that goes there is written out
    whole first. A file that names itself again, or
    one that is not there, leaves its line as it is."""
    path = path.resolve()

    def named(match: re.Match) -> str:
        file = (path.parent / match.group(1)).resolve()
        if file in (*seen, path) or not file.is_file():
            return match.group(0)
        return with_imports(file, (*seen, path)).rstrip()

    return _IMPORT.sub(named, path.read_text(encoding="utf-8"))


SERVERS = "tool-servers"   # the folder among the records where a turn's servers are named while it is had
SERVERS_FILE = "a-turn-s-"   # how each file there begins, so that a start clears these and no other
SERVERS_OF_2_0_0 = re.compile(r"tmp[a-z0-9_]{8}\.json")   # and how 2.0.0 named them, whose start took the whole folder away
LEAVES_OUT = (2, 1, 78)   # the oldest Claude Code seen to do as `_not_above` asks; 2.1.69 takes the settings and does not
REACHES_DOWN = ("skills", "agents", "commands", "workflows")   # what it takes of the `.claude/` of every folder on the way up


def clear_servers(folder: Path) -> None:
    """Takes away what a server ended in the middle of a turn left in the folder, since a key may stand in it, and
    nothing else: a link and a person's own file stay. 2.0.0 gave its files no name of their own, so one of those is known
    by its form and by how it begins."""
    for file in folder.glob("*.json"):
        if file.is_symlink() or not file.is_file():
            continue
        if file.name.startswith(SERVERS_FILE) or (
                SERVERS_OF_2_0_0.fullmatch(file.name) and file.read_bytes().startswith(b'{"mcpServers": ')):
            file.unlink()


def from_above(folder: Path) -> str:
    """What a folder's `CLAUDE.md` imports from outside the folder, written out: the shared texts of the wizards. Claude
    Code leaves such a line as it is until a person allows it, and nobody sits at a headless turn, so the texts are
    given beside the folder's own."""
    folder = Path(folder).resolve()
    prompt = folder / "CLAUDE.md"
    if not prompt.is_file():
        return ""
    files = [(folder / named).resolve() for named in _IMPORT.findall(prompt.read_text(encoding="utf-8"))]
    return "\n\n".join(f"<{f.name}>\n{with_imports(f).strip()}\n</{f.name}>" for f in dict.fromkeys(files)
                       if f.is_file() and not f.is_relative_to(folder))


class ClaudePMainAgent:
    """One agent: a name, a folder and its conversations; each turn a Claude Code run in that folder."""

    def __init__(
        self,
        alias: str,
        *,
        registry: Optional[ConvoRegistry] = None,
        registry_path: Optional[str] = None,
        cwd: Optional[str] = None,
        model: Optional[str] = None,
        max_wait_seconds: Optional[float] = None,
        on_event: Optional[Callable[[dict], None]] = None,
        append_system_prompt: Optional[str] = None,
        setting_sources: Optional[List[str]] = ("project",),
        plugins: Optional[List[str]] = None,
        also: Optional[List[str]] = None,
    ):
        """`model`, `max_wait_seconds` and `plugins` are the instance's settings when not given; `also` are plugins of this
        agent alone, beside those. `setting_sources=None`
        is the SDK's default, which reads the user's own configuration too."""
        self.alias = alias
        self.registry = registry or ConvoRegistry(registry_path)
        self.cwd = cwd or os.getcwd()
        self.model = model
        self.max_wait_seconds = max_wait_seconds or settings.get("turn_seconds")
        self.setting_sources = list(setting_sources) if setting_sources else None
        self.append_system_prompt = append_system_prompt
        self.plugins = plugins
        self.also = list(also or [])
        self.on_event = on_event
        self._session: Optional[str] = None       # the session of the turn at work, once Claude Code has said it
        self.answered_by: Optional[str] = None    # the model that answered last, as Claude Code says it
        self.last_turn_ok: Optional[bool] = None   # how the last turn ended; None before the first

        self._servers: Optional[str] = None       # the file of the turn at work that names its tool servers
        self._turn = threading.RLock()       # held through a turn, so the next one waits
        self._pending: List[str] = []        # what `send_keys` was given since the last "Enter"
        self._transcript: List[str] = []     # what `capture_pane` shows
        self._created = False
        self._compacted = False              # whether the turn at work passed a compaction

    # ------------------------------------------------------------------ session
    @property
    def session_id(self) -> Optional[str]:
        """The active conversation's Claude Code session; None until its first turn."""
        return self.registry.resume(self.alias)

    def session_exists(self) -> bool:
        """Whether the agent may be talked to: CAVE asks it before it hands a message over."""
        return self._created or self.session_id is not None

    def create_session(self) -> bool:
        """Makes the agent one that may be talked to; Claude Code gives the session itself at the first turn."""
        self._created = True
        return True

    spawn_agent = create_session   # the name CAVE's own agents have for it

    @property
    def busy(self) -> bool:
        """Whether a turn is at work now."""
        if self._turn.acquire(blocking=False):
            self._turn.release()
            return False
        return True

    # --------------------------------------------------------------- key-driving
    def send_keys(self, *sequence) -> bool:
        """What CAVE does to a terminal, for an agent that has none: text is gathered, `"Enter"` runs what was gathered
        as one turn, and a number, a terminal's pause, is passed over."""
        for item in sequence:
            if item == "Enter":
                prompt, self._pending = "\n".join(self._pending).strip(), []
                if prompt:
                    self._run_turn(prompt)
            elif isinstance(item, str):
                self._pending.append(item)
        return True

    # --------------------------------------------------------------- options
    def _not_above(self) -> str:
        """Settings that leave out what Claude Code tells an agent of the folders above its own: their instruction files, which
        it reads on the way up, and the state of the repository they are in, its branch, last commits, changed files and
        its user's name. A Claude Code older than `LEAVES_OUT` does not know them: where there is something to leave out it
        is not run at all, since that would go to the provider with every turn."""
        above = Path(self.cwd).resolve().parents
        names = ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md", ".claude/rules/**")
        there = next((folder / name for folder in above for name in (*names[:3], ".claude/rules", ".git") if (folder / name).exists()), None)
        if there and settings.claude_version() < LEAVES_OUT:
            raise RuntimeError(f"the Claude Code at hand would send what {there} holds along, which is not this agent's: install one "
                               f"of {'.'.join(map(str, LEAVES_OUT))} or newer, or serve the instance from a folder with none above it")
        self._none_reaches_down()
        return json.dumps({"claudeMdExcludes": [str(folder / name) for folder in above for name in names],
                           "includeGitInstructions": False})

    def _none_reaches_down(self) -> None:
        """Refuses the turn where a folder above the instance would give this agent its skills, subagents, commands or workflows. Claude
        Code takes those of every folder on the way up, to the home folder or to the repository the agent stands in, and has
        nothing that leaves them out."""
        at, home, inst = Path(self.cwd).resolve(), Path.home().resolve(), settings.instance()
        while not (at / ".git").exists() and at.parent not in (at, home):
            at = at.parent
            if at == inst or at.is_relative_to(inst):   # the instance's own is for all its agents
                continue
            there = next((at / ".claude" / kind for kind in REACHES_DOWN
                          if (at / ".claude" / kind).is_dir() and any(not f.name.startswith(".") for f in (at / ".claude" / kind).iterdir())), None)
            if there:
                raise RuntimeError(f"Claude Code would give this agent what stands in {there}, which is not the instance's: serve an "
                                   f"instance that stands elsewhere (`python3 -m server --new --dir <a new folder>` lays one out)")

    def _servers_file(self, servers: dict):
        """The tool servers as Claude Code is handed them: in a file only this user can read, taken away when the turn ends. On
        its command line, where the SDK would put them, a key among them stands in the machine's list of processes."""
        if not servers:
            return {}
        home = settings.data_root() / SERVERS
        home.mkdir(mode=0o700, exist_ok=True)
        handle, self._servers = tempfile.mkstemp(dir=home, prefix=SERVERS_FILE, suffix=".json")   # made for this user alone
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump({"mcpServers": servers}, file)
        return self._servers

    def _system_append(self) -> str:
        parts = [PROMPTWORLD_CONTEXT_BLOCK, from_above(self.cwd), self.append_system_prompt]
        return "\n\n---\n\n".join(p for p in parts if p)

    def _build_options(self, resume_id: Optional[str]) -> ClaudeAgentOptions:
        provider = settings.provider()
        folders = settings.plugins(self.alias) if self.plugins is None else [Path(p) for p in self.plugins]
        folders = [p for p in (*map(Path, self.also), *folders) if p.is_dir()]
        kwargs = dict(
            cwd=self.cwd,
            system_prompt={"type": "preset", "preset": "claude_code", "append": self._system_append()},
            permission_mode="bypassPermissions",
            model=self.model or provider["model"],
            # whole messages only: the page adds texts up, so parts of one and then the whole would be shown twice
            include_partial_messages=False,
            env=provider["env"],
            settings=self._not_above(),
            cli_path=settings.claude(),
            plugins=[{"type": "local", "path": str(p)} for p in folders],
            # only the servers given here: left to itself Claude Code starts those of every folder above, asking nobody
            mcp_servers=self._servers_file({**settings.tool_servers([Path(self.cwd), *folders]), **settings.tools(self.alias)}),
            extra_args={"strict-mcp-config": None},
        )
        if self.setting_sources is not None:
            kwargs["setting_sources"] = self.setting_sources
        if resume_id:
            kwargs["resume"] = resume_id
        return ClaudeAgentOptions(**kwargs)

    # --------------------------------------------- SDK message -> /ws event dict
    @staticmethod
    def _event_from_message(msg) -> tuple[Optional[dict], str]:
        """One SDK message as the `{type, message, ...}` event the page folds (`eventMapping.ts`), with its kind;
        no event for a kind the page does not show."""
        if isinstance(msg, AssistantMessage):
            content = []
            for b in (msg.content or []):
                if isinstance(b, TextBlock):
                    content.append({"type": "text", "text": b.text})
                elif isinstance(b, ThinkingBlock):
                    content.append({"type": "thinking", "thinking": b.thinking})
                elif isinstance(b, ToolUseBlock):
                    content.append({"type": "tool_use", "id": b.id, "name": b.name, "input": b.input})
            return {"type": "assistant", "message": {"content": content}}, "assistant"
        if isinstance(msg, UserMessage):
            content = []
            for b in (msg.content or []):
                if isinstance(b, ToolResultBlock):
                    item = {"type": "tool_result", "tool_use_id": b.tool_use_id, "content": b.content}
                    if b.is_error:
                        item["is_error"] = True
                    content.append(item)
            return {"type": "user", "message": {"content": content}}, "user"
        if isinstance(msg, ResultMessage):
            return (
                {
                    "type": "result",
                    "subtype": msg.subtype,
                    "result": msg.result,
                    "session_id": msg.session_id,
                    "is_error": msg.is_error,
                },
                "result",
            )
        if isinstance(msg, SystemMessage):
            data = msg.data if isinstance(msg.data, dict) else {}
            return {"type": "system", "subtype": msg.subtype, **data}, "system"
        return None, "other"

    async def _aturn(self, prompt: str, resume_id: Optional[str], cb: Optional[Callable[[dict], None]]):
        """One turn: each message handed on as it comes; gives back the last words, the session id and whether it was
        an answer."""
        return await self._words(query(prompt=prompt, options=self._build_options(resume_id)), resume_id, cb)

    async def _words(self, messages, resume_id: Optional[str], cb: Optional[Callable[[dict], None]]):
        """What the messages of one turn come to."""
        final: Optional[str] = None
        said: Optional[str] = None
        ok = True
        session = resume_id
        async for msg in messages:
            if isinstance(msg, AssistantMessage):
                self.answered_by = msg.model or self.answered_by
            ev, kind = self._event_from_message(msg)
            if ev is None:
                continue
            session = self._session = ev.get("session_id") or session   # kept for a turn that is ended before its end
            self._tell(cb, ev)
            if kind == "result":
                final, ok = ev.get("result"), not ev.get("is_error")
            elif kind == "assistant":
                text = "".join(b.get("text", "") for b in ev["message"]["content"] if b.get("type") == "text").strip()
                said = text or said
            elif kind == "system" and ev.get("subtype") == "compact_boundary":
                self._compacted = True
        text = final or said or ""
        return text or "[the turn ended with no words]", session, ok and bool(text or self._compacted)

    @staticmethod
    def _tell(cb: Optional[Callable[[dict], None]], ev: dict) -> None:
        """Hands an event on; a listener that fails never ends the turn."""
        if cb is not None:
            try:
                cb(ev)
            except Exception:  # noqa: BLE001
                pass

    def _run_turn(self, prompt: str, on_event: Optional[Callable[[dict], None]] = None,
                  timeout: Optional[float] = None) -> tuple[str, bool]:
        """One turn, from any thread, after whatever turn is at work. Gives back what the agent said and True, or why it
        said nothing and False."""
        cb = on_event or self.on_event
        conversation = self.registry.begin_turn(self.alias)["id"]   # the one it was asked in, whichever is active when its turn comes
        with self._turn:
            self._compacted = False
            seconds = timeout or self.max_wait_seconds
            resume_id = self.registry.session_of(self.alias, conversation)
            if resume_id and not self._session_file(resume_id).exists():
                resume_id = None   # Claude Code no longer has that session, so the conversation begins one anew
            self._session = None
            try:
                text, _, ok = asyncio.run(asyncio.wait_for(self._aturn(prompt, resume_id, cb), seconds))
            except asyncio.TimeoutError:
                text, ok = f"[the turn was ended: it took longer than {seconds} seconds]", False
                self._tell(cb, {"type": "result", "subtype": "error", "result": text, "is_error": True})
            except Exception as err:  # noqa: BLE001 — whoever asked is told, whatever it was
                text, ok = f"[the turn failed: {err}]", False
                self._tell(cb, {"type": "result", "subtype": "error", "result": text, "is_error": True})
            finally:
                if self._servers:
                    Path(self._servers).unlink(missing_ok=True)
                    self._servers = None
            self.last_turn_ok = ok
            self.registry.end_turn(self.alias, conversation, session_id=self._session, title_hint=prompt)
            self._created = True
            self._transcript += [f"> {prompt}", text]
            return text, ok

    # ---------------------------------------------------------------- read pane
    def capture_pane(self, history_limit: int = 5000) -> str:
        """What was said since this program started, as a terminal would show it."""
        return "\n".join(self._transcript[-history_limit:] if history_limit else self._transcript)

    # ---------------------------------------------------- session store / transcript
    def _session_file(self, session_id: str) -> Path:
        """Where Claude Code keeps a session of this folder: `<its configuration>/projects/<the folder's path, each
        character that is no letter or digit a dash>/<session>.jsonl`."""
        home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        slug = "".join(c if c.isalnum() else "-" for c in str(Path(self.cwd).resolve()))
        return home / "projects" / slug / f"{Path(session_id).name}.jsonl"

    def get_transcript(self, session_id: str) -> List[dict]:
        """A past conversation as the page's messages; empty when it has had no turn."""
        path = self._session_file(session_id) if session_id else None
        return transcript_from_jsonl(path) if path and path.exists() else []

    # -------------------------------------------------------------- convenience
    def send_and_wait(
        self,
        prompt: str,
        timeout: Optional[float] = None,
        on_event: Optional[Callable[[dict], None]] = None,
    ) -> str:
        """Runs one turn on a prompt and gives back what the agent said. `on_event` and `timeout` hold for this turn."""
        return self.turn(prompt, timeout, on_event)[0]

    def turn(self, prompt: str, timeout: Optional[float] = None,
             on_event: Optional[Callable[[dict], None]] = None) -> tuple[str, bool]:
        """The same, with whether it was an answer: said with the reply, since another turn may begin the moment this ends."""
        return self._run_turn(prompt.strip(), on_event=on_event, timeout=timeout) if prompt.strip() else ("", False)

    def compact(self) -> bool:
        """Has Claude Code compact the conversation, which a turn that says `/compact` does; whether it did."""
        self._run_turn("/compact")
        return self._compacted



class Answer(NamedTuple):
    """What was said and True, or why nothing was and False; and the model that said it, as Claude Code names it."""
    text: str
    ok: bool
    model: str = ""


def one_answer(system: str, prompt: str) -> Answer:
    """One question to the model and its answer, by nobody of the instance: no tool, no plugin, no tool server, no text of the
    instance's or the user's, and no conversation. It runs in an empty folder of its own, and neither the folder nor what Claude
    Code writes down of it is left."""
    with tempfile.TemporaryDirectory(prefix="promptworld-one-answer-") as folder:
        nobody = ClaudePMainAgent("one-answer", cwd=folder, registry_path=str(Path(folder) / "none.json"))
        provider = settings.provider()

        async def asked() -> Answer:
            text, _, ok = await nobody._words(query(prompt=prompt, options=ClaudeAgentOptions(
                cwd=folder, system_prompt=system, tools=[], setting_sources=[], plugins=[], mcp_servers={}, max_turns=1,
                model=provider["model"], env=provider["env"], settings=nobody._not_above(), cli_path=settings.claude(),
                extra_args={"strict-mcp-config": None})), None, None)
            return Answer(text, ok, nobody.answered_by or "")
        try:
            return asyncio.run(asyncio.wait_for(asked(), nobody.max_wait_seconds))
        except asyncio.TimeoutError:
            return Answer(f"[the turn was ended: it took longer than {nobody.max_wait_seconds} seconds]", False)
        except Exception as err:  # noqa: BLE001 — whoever asked is told, whatever it was
            return Answer(f"[the turn failed: {err}]", False)
        finally:
            # Claude Code keeps a folder of sessions for each folder it runs in; that of this one is nobody else's
            written = nobody._session_file("any").parent
            if "promptworld-one-answer-" in written.name:
                shutil.rmtree(written, ignore_errors=True)


__all__ = ["ClaudePMainAgent", "Answer", "one_answer", "ConvoRegistry", "PROMPTWORLD_CONTEXT_BLOCK", "with_imports", "from_above", "transcript_from_jsonl"]
