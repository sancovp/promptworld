#!/usr/bin/env python3
"""PromptGym — the wizards of an instance: one agent for each craft, each of them a folder.

THE DIRECTORY CODES THE AGENT. A wizard is `promptgym/<craft>/`: its `CLAUDE.md` says who it is, its `.claude/` holds its
skills, rules and subagents. This module finds the folders, sets the shared worker into each and runs the agent in it;
it says nothing of what a wizard does.

THE ROSTER IS ONE FILE, `promptgym/agent_personas.json`: an entry whose folder holds a `CLAUDE.md` is an agent. So an
instance of another domain is another roster and other folders, and no change to the program.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import settings
from p_main_agent import ClaudePMainAgent, with_imports

LEAD = "ceo"                      # the lead's alias: its conversations, its routes and its entry in the roster
PERSONAS = "agent_personas.json"
WORKER = "universal-worker.md"    # the subagent every wizard may hand a piece of work to


class PromptGym:
    """The wizards of one instance: who they are, and a turn of any of them."""

    def __init__(self, root: Optional[Path | str] = None):
        """`root` is the folder that holds the wizards' folders; the instance's `promptgym/` when not given."""
        self.root = Path(root or settings.instance() / "promptgym").resolve()
        self._agents: Dict[str, ClaudePMainAgent] = {}

    # ---- the roster --------------------------------------------------------------
    def personas(self) -> Dict[str, Dict[str, Any]]:
        """The roster file, read anew each time, so a name changed there is shown at the next look; empty when the file
        is not there. What cannot be read as a roster is said, since an instance with no agents is no instance."""
        path = self.root / PERSONAS
        if not path.exists():
            return {}
        try:
            table = json.loads(path.read_text(encoding="utf-8"))
            return {a: dict(e) for a, e in table.items() if not a.startswith("_")}
        except (ValueError, TypeError, AttributeError) as err:
            raise ValueError(f"{path} is not a roster of agents: {err}") from None

    def agent_dir(self, ctype: str) -> Path:
        return self.root / ctype

    def types(self) -> List[str]:
        """The crafts of this instance, in the roster's order."""
        return [a for a in self.personas() if a != LEAD and (self.agent_dir(a) / "CLAUDE.md").is_file()]

    def researches(self, ctype: str) -> bool:
        """Whether the Gym may research a craft's specs by itself."""
        return self.personas().get(ctype, {}).get("auto_research", True) is not False

    def roster(self) -> List[Dict[str, Any]]:
        """Every agent as the page lists it, the lead first."""
        table, crafts = self.personas(), self.types()
        return [{"alias": a, "lead": a == LEAD, "label": e.get("label") or e.get("name") or a, "color": e.get("color") or "#232a32",
                 "auto_research": self.researches(a), "panels": [p for p in e.get("panels") or [] if isinstance(p, str)],
                 "prompt": "promptgym/archwizard.md" if a == LEAD else f"promptgym/{a}/CLAUDE.md"}
                for a, e in sorted(table.items(), key=lambda item: item[0] != LEAD) if a == LEAD or a in crafts]

    # ---- the agents --------------------------------------------------------------
    def _set_worker(self, folder: Path) -> None:
        """Writes the shared worker into a wizard's `.claude/agents/`, its imports written out, since Claude Code takes a
        subagent's definition as it stands."""
        source = self.root / WORKER
        if source.is_file():
            home = folder / ".claude" / "agents"
            home.mkdir(parents=True, exist_ok=True)
            target = home / WORKER
            target.unlink(missing_ok=True)   # a link left there would have the write change what it points at
            target.write_text(with_imports(source), encoding="utf-8")

    def agent(self, ctype: str) -> ClaudePMainAgent:
        """The wizard of a craft, the same one each time, its folder the whole of what it is."""
        if ctype not in self._agents:
            if ctype not in self.types():
                raise ValueError(f"there is no craft {ctype!r} here; there are: {', '.join(self.types())}")
            folder = self.agent_dir(ctype)
            self._set_worker(folder)
            wizard = ClaudePMainAgent(alias=ctype, cwd=str(folder))
            wizard.create_session()
            self._agents.setdefault(ctype, wizard)
        return self._agents[ctype]

    def run(self, ctype: str, request: str, on_event: Optional[Callable[[dict], None]] = None) -> Dict[str, Any]:
        """One turn of a craft's wizard in the person's own conversation with it: what it said, and whether it was an
        answer."""
        agent = self.agent(ctype)
        reply, ok = agent.turn(request, on_event=on_event)
        return {"reply": reply, "ok": ok, "type": ctype, "dir": str(self.agent_dir(ctype))}


__all__ = ["PromptGym", "LEAD", "PERSONAS"]
