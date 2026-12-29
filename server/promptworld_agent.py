"""PromptWorldAgent — the CAVE agent of an instance: its lead, the Archwizard, and the wizards beside it.

THE TWO HALVES. The lead hands work to the wizards as Claude Code's own subagents, each defined from its wizard's
`CLAUDE.md` and told to stay in that wizard's folder; those run inside the lead's turn. A person also talks to each wizard
itself, in conversations of its own (`promptgym.py`). The halves share the folders and nothing else, so what the lead
hands over never appears in a wizard's own conversation.

CAVE gives a server's agent a terminal session of its own making; here the lead (`p_main_agent.ClaudePMainAgent`) stands in
its place, so that CAVE's schedules and routes reach the lead.
"""
import asyncio
import json
import logging
import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from cave.core.cave_agent import CAVEAgent
from cave.core.config import CAVEConfig
from cave.core.models import MainAgentConfig

import settings
from p_main_agent import SERVERS, ClaudePMainAgent, clear_servers, one_answer, with_imports
from promptgym import LEAD, PromptGym

from .scores import Scores
from .team_runs import TeamRuns

logger = logging.getLogger(__name__)


class PromptWorldAgent(CAVEAgent):
    """An instance at work: the lead, the wizards and the sockets their turns are shown on."""

    def __init__(self, promptworld_dir: Optional[str] = None, port: int = 3858):
        self.promptworld_dir = Path(promptworld_dir or settings.instance()).resolve()
        self._ws_clients: set = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self.gym = PromptGym(self.promptworld_dir / "promptgym")

        super().__init__(config=CAVEConfig(
            port=port,
            main_agent_config=MainAgentConfig(agent_id=LEAD, tmux_session=f"promptworld-{port}",
                                              working_dir=str(self.promptworld_dir), command="claude"),
        ))
        self.lead_plugin = settings.data_dir() / "lead"
        persona = self.gym.root / "archwizard.md"
        self.main_agent = ClaudePMainAgent(
            alias=LEAD,
            cwd=str(self.promptworld_dir),
            append_system_prompt=with_imports(persona) if persona.is_file() else None,
            also=[str(self.lead_plugin)],
        )
        self.runs = TeamRuns(self.apart, self.broadcast_event, lambda run: self.broadcast({"type": "team_run", "run": run}),
                             self.gym.types, LEAD, settings.data_dir() / "teams")
        self.scores = Scores(self.gym, self.broadcast, one_answer)
        self.main_agent.create_session()   # CAVE hands messages over only to an agent that says its session is there
        clear_servers(settings.data_dir() / SERVERS)
        self.set_out_the_lead()

    def set_out_the_lead(self) -> None:
        """Lays out what the lead alone has, as a plugin among the records: a subagent for each wizard, made from that
        wizard's `CLAUDE.md`, and a link to each skill of the instance. In the instance's own `.claude/` every wizard beneath
        would be given it too. Made anew at every start, so a changed wizard is the changed subagent."""
        manifest = {"name": "lead", "version": "1.0.0", "description": "What the lead of this instance has."}
        file = self.lead_plugin / ".claude-plugin" / "plugin.json"
        if self.lead_plugin.is_symlink() or (self.lead_plugin.exists() and (not file.is_file() or file.read_text(encoding="utf-8") != json.dumps(manifest))):
            raise RuntimeError(f"{self.lead_plugin} is no folder of this program's, which makes one of that name anew at each start: "
                               "move it away, or name another folder in the `data` setting")
        shutil.rmtree(self.lead_plugin, ignore_errors=True)
        agents, skills = self.lead_plugin / "agents", self.lead_plugin / "skills"
        for folder in (agents, skills, self.lead_plugin / ".claude-plugin"):
            folder.mkdir(parents=True)
        file.write_text(json.dumps(manifest), encoding="utf-8")
        for craft in self.gym.types():
            (agents / f"{craft}-specialist.md").write_text(self._subagent(craft), encoding="utf-8")
        for skill in sorted((self.promptworld_dir / "skills").glob("*/SKILL.md")):
            (skills / skill.parent.name).symlink_to(skill.parent.resolve())
        self._take_back_what_every_agent_had()

    def _take_back_what_every_agent_had(self) -> None:
        """Takes the same things out of the instance's `.claude/`, where the program laid them out before 1.1.0: its own
        subagents and its own links, and nothing a person put there."""
        home = self.promptworld_dir / ".claude"
        for file in home.glob("agents/*-specialist.md"):
            if not file.is_symlink() and "## DIRECTORY CONSTRAINT (hard)" in file.read_text(encoding="utf-8", errors="replace"):
                file.unlink()
        for link in home.glob("skills/*"):
            if link.is_symlink() and link.resolve().parent == (self.promptworld_dir / "skills").resolve():
                link.unlink()

    def _subagent(self, craft: str) -> str:
        folder = f"promptgym/{craft}/"
        return (
            f"---\nname: {craft}-specialist\n"
            f"description: Builds and critiques {craft} components for Claude Code. Delegate {craft}-component work to it; "
            f"it works ONLY in {folder}.\n"
            "tools: Bash, Read, Write, Edit, Glob, Grep\nmodel: inherit\n---\n"
            f"(You are the {craft}-specialist subagent. Below, \"this directory\" means `{folder}` — your ONLY workspace, "
            "relative to your working directory.)\n\n"
            f"{with_imports(self.gym.agent_dir(craft) / 'CLAUDE.md').rstrip()}\n\n"
            "## DIRECTORY CONSTRAINT (hard)\n"
            f"You MUST work ONLY inside `{folder}`. Never read, write, create, or reference anything outside it. Every "
            "artifact you produce goes there.\n"
        )

    # ---------------------------------------------------------------- the live stream
    def broadcast_event(self, alias: str, ev: dict) -> None:
        """Shows one event of an agent's turn, under the agent's name, so the page puts it in that agent's window."""
        self.broadcast({"alias": alias, "event": ev})

    def broadcast(self, message: dict) -> None:
        """Sends a message to every page open now, from any thread. A turn and a plain route run in a worker thread, where
        no loop runs, so the sends are put on the server's own loop, which `/ws` leaves here when a page connects. A page
        that no longer answers is dropped."""
        if not self._ws_clients or self._loop is None or not self._loop.is_running():
            return
        text = json.dumps(message, default=str)

        async def send_all():
            for ws in list(self._ws_clients):
                try:
                    await ws.send_text(text)
                except Exception:  # noqa: BLE001
                    self._ws_clients.discard(ws)

        asyncio.run_coroutine_threadsafe(send_all(), self._loop)

    def apart(self, alias: str, name: str, registry: Path, words: str) -> ClaudePMainAgent:
        """The agent `alias` once more, the same in all it is, under a name and with conversations of its own: a member of a
        team run, or the lead leading it."""
        lead, persona = alias == LEAD, self.gym.root / "archwizard.md"
        if not lead:
            self.gym.agent(alias)   # which lays out what the wizard finds in its folder
        who = [with_imports(persona)] if lead and persona.is_file() else []
        made = ClaudePMainAgent(alias=name, cwd=str(self.promptworld_dir if lead else self.gym.agent_dir(alias)),
                                registry_path=str(registry), append_system_prompt="\n\n---\n\n".join([*who, words]),
                                also=[str(self.lead_plugin)] if lead else [])
        made.create_session()
        return made

    # ---------------------------------------------------------------- turns
    def _asked(self, alias: str, text: str, by: str) -> None:
        """Shows in an agent's window what it was asked, whoever asked: a schedule, a caller outside, another page. `by` is the
        page that asked, which shows its own words itself."""
        self.broadcast_event(alias, {"type": "asked", "text": text, "by": by})

    def chat(self, message: str, by: str = "") -> tuple[str, bool]:
        """One turn of the lead, shown as it goes; gives back what it said, and whether it was an answer. With it the lead is
        told of a team run that ended since its last."""
        self._asked(LEAD, message, by)
        news, runs = self.runs.news()
        reply, ok = self.main_agent.turn(message + (f"\n\n({news})" if news else ""), on_event=lambda ev: self.broadcast_event(LEAD, ev))
        if ok:
            self.runs.told(runs)
        return reply, ok

    def run_gym(self, craft: str, request: str, by: str = "") -> Dict[str, Any]:
        """One turn of a wizard in the person's own conversation with it, shown as it goes in that wizard's window."""
        self._asked(craft, request, by)
        return self.gym.run(craft, request, on_event=lambda ev: self.broadcast_event(craft, ev))

    def ask(self, alias: str, request: str, by: str = "") -> Dict[str, Any]:
        """One turn of whichever agent is named: what it said, and whether it was an answer."""
        if alias == LEAD:
            reply, ok = self.chat(request, by)
            return {"reply": reply, "ok": ok}
        return self.run_gym(alias, request, by)
