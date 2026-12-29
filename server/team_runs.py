"""team_runs — the lead starts a team of the wizards, each member at work in a session of its own.

A member is its wizard's own agent, the same folder and plugins, in a conversation kept with the run: nothing of a run enters
what a person says to that wizard, and nothing of that enters a run. Members work at once. cave-teams leads the run: the
lead proposes whom to message, cave-teams checks it, hands it over and tells the lead as each one ends.

A run is `<data>/teams/<id>/`: `run.json`, what is known of it, and what cave-teams keeps of its messages. One run is at work
at a time, since each member's turn is a program of its own.

    python3 "$PROMPTWORLD_APP/server/team_runs.py" "<the task>" --with skill,mcp     starts one, and gives back its id
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import threading
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

if __name__ == "__main__":   # run as a file by the lead, from the instance's folder
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import settings
import store

MAX_STEPS = 60         # the most a run may be given; each step is a turn of the lead
KEPT = 200             # the events kept of a run, the newest
MEMBER = ("You are at work in a team that the lead of this instance runs. Do what its message asks, in your own folder, and "
          "answer with what you made and the full path of each file, since the lead passes a file on by its path.")
LEADS = "You lead a team now; each message says who is in it and in which form you answer."
STOPPED = "Stopped before it was done."


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _short(run: Dict[str, Any]) -> Dict[str, Any]:
    """A run without what was said in it."""
    return {k: v for k, v in run.items() if k != "events"}


class Busy(RuntimeError):
    """A run is at work already."""


class _Seat:
    """A member, or the lead, as cave-teams asks one: `run(prompt)` is one turn of its agent. A failed turn is raised, so
    the lead is told of it as a failure and never as an answer."""

    def __init__(self, agent, show: Callable[[dict], None]):
        self.agent, self.show = agent, show

    async def run(self, prompt: str) -> str:
        self.show({"type": "asked", "text": prompt})
        reply, ok = await asyncio.to_thread(self.agent.turn, prompt, on_event=self.show)
        if not ok:
            raise RuntimeError(reply)
        return reply


class TeamRuns:
    """The runs of one instance."""

    def __init__(self, make_agent: Callable[..., Any], show: Callable[[str, dict], None], tell: Callable[[dict], None],
                 crafts: Callable[[], List[str]], lead: str, root: Path):
        """`make_agent(alias, name, registry, words)` gives an agent with conversations of its own; `show(name, event)` shows
        an event of its turn; `tell(run)` says that a run changed; `root` is where the runs are kept."""
        self.make_agent, self.show, self.tell, self.crafts, self.lead = make_agent, show, tell, crafts, lead
        self.root = Path(root)
        self._starting = threading.Lock()
        self._at_work: Optional[str] = None
        self._stop: set = set()
        self._words: Dict[str, List[str]] = {}
        for run in self.list():   # a run ends with the server that ran it
            if run["state"] == "working":
                self._change(run["id"], state="broken off", ended=_now(), report="The server ended while the team was at work.")

    # ---- the records
    def _file(self, run_id: str) -> Path:
        return self.root / run_id / "run.json"

    def list(self) -> List[Dict[str, Any]]:
        """Every run, the newest first, without what was said in it."""
        runs = [store.read(file) for file in self.root.glob("*/run.json")]
        return [_short(run) for run in sorted(runs, key=lambda r: r["started"], reverse=True)]

    def get(self, run_id: str) -> Optional[Dict[str, Any]]:
        """One run with what was said in it, or none. An id is a folder's name, so it is looked for among those there."""
        known = {file.parent.name for file in self.root.glob("*/run.json")}
        return store.read(self._file(run_id)) if run_id in known else None

    def _change(self, run_id: str, event: Optional[dict] = None, **changes: Any) -> None:
        """Writes what changed of a run and tells every open page."""
        with store.changing(self._file(run_id)) as run:
            run.update(changes)
            if event:
                run["events"] = (run.get("events") or [])[-(KEPT - 1):] + [event]
            seen = _short(run)
        self.tell(seen)

    # ---- a run
    def start(self, task: str, members: List[str], max_steps: int = 30) -> Dict[str, Any]:
        """Starts a team on a task and gives back the run at once; it goes on by itself."""
        crafts, members = self.crafts(), list(dict.fromkeys(members))
        if not task.strip():
            raise ValueError("a run needs a task")
        unknown = [m for m in members if m not in crafts]
        if not members or unknown:
            raise ValueError(f"a run needs wizards of this instance{', and there is no ' + ', '.join(unknown) if unknown else ''}; "
                             f"there are: {', '.join(crafts)}")
        run_id = uuid.uuid4().hex[:8]
        with self._starting:
            if self._at_work:
                raise Busy(f"the run {self._at_work} is at work; it is ended first, or waited for")
            self._at_work = run_id
        try:
            self._change(run_id, id=run_id, task=task.strip(), members=members, state="working", started=_now(), ended=None,
                         report="", told=False, max_steps=max(1, min(int(max_steps), MAX_STEPS)))
            run = _short(self.get(run_id))
            threading.Thread(target=self._run, args=(run_id,), daemon=True).start()
        except BaseException:   # a full disk, say: what never began holds no place
            self._at_work = None
            raise
        return run

    def _seat(self, run_id: str, alias: str, words: str) -> _Seat:
        """An agent of the instance in a session of this run's, shown in a window of its own, `<alias>@<run>`."""
        name = f"{alias}@{run_id}"
        agent = self.make_agent(alias, name, self.root / run_id / "convos.json", words)
        return _Seat(agent, lambda event: self.show(name, event))

    def _led(self, run_id: str, propose: Callable) -> Callable:
        """The lead's next message as cave-teams asks for it: with what the person who follows the run said, and an end once
        the run was stopped and no turn is at work, since one that is cannot be unasked."""
        from cave_teams.runner import Proposal

        async def leader(ctx: Dict[str, Any]):
            words = self._words.pop(run_id, [])
            if words:
                ctx = {**ctx, "task": ctx["task"] + "\n\nThe person who follows this run says now: " + "\n".join(words)}
            proposal = None if run_id in self._stop else await propose(ctx)
            if run_id in self._stop:
                return Proposal(wait=True) if ctx["in_flight"] else Proposal(end=True, report=STOPPED)
            return proposal
        return leader

    def _run(self, run_id: str) -> None:
        """Runs the team to its end, and tells how it ended, whatever breaks."""
        try:
            run = self.get(run_id)
            from cave_teams.algebra import par
            from cave_teams.runner import llm_leader, run_team
            from cave_teams.team import Team
            from cave_teams.wiring import AgentRef

            class Together(Team):
                """Every member may be messaged at any time: the order is the lead's to judge."""

                def build(self):
                    return par(*[AgentRef(m) for m in self.agents["members"]])

            seats = {m: self._seat(run_id, m, MEMBER) for m in run["members"]}
            lead = self._seat(run_id, self.lead, LEADS)
            ended = run_team(Together({"members": run["members"]}), run["task"], self._led(run_id, llm_leader(lead)), seats,
                             self.root / run_id, on_event=lambda ev: self._change(run_id, event=ev), max_steps=run["max_steps"])
            state = "stopped" if run_id in self._stop else "done" if ended["ok"] else "failed"
            self._end(run_id, state, ended.get("report") or ended.get("error") or "")
        except Exception as err:  # noqa: BLE001
            self._end(run_id, "failed", f"{type(err).__name__}: {err}")

    def _end(self, run_id: str, state: str, report: str) -> None:
        try:
            self._change(run_id, state=state, ended=_now(), report=report)
        finally:   # whatever keeps the record from being written, the next run may begin
            self._stop.discard(run_id)
            self._words.pop(run_id, None)
            self._at_work = None

    def stop(self, run_id: str) -> bool:
        """Has a run end once the turns at work in it have ended; false when it is not at work."""
        if self._at_work != run_id:
            return False
        self._stop.add(run_id)
        return True

    def say(self, run_id: str, words: str) -> bool:
        """Hands the lead a person's words at its next step in the run; false when it is not at work."""
        if self._at_work != run_id or not words.strip():
            return False
        self._words.setdefault(run_id, []).append(words.strip())
        return True

    def news(self) -> tuple[str, List[str]]:
        """What the lead has not been told yet of runs that ended, for its next turn with the person, and which runs."""
        ended = [run for run in reversed(self.list()) if run["state"] != "working" and not run["told"]]
        return "\n".join(f"The team run {run['id']} ({', '.join(run['members'])}) on \"{run['task']}\" is {run['state']}. "
                         f"Its report: {run['report'] or 'none'}" for run in ended), [run["id"] for run in ended]

    def told(self, run_ids: List[str]) -> None:
        """Marks runs the lead has been told of, once the turn it was told in was had."""
        for run_id in run_ids:
            self._change(run_id, told=True)


def main(argv: List[str]) -> int:
    ask = argparse.ArgumentParser(prog="team_runs.py", description="Start a team of this instance's wizards on a task.")
    ask.add_argument("task")
    ask.add_argument("--with", dest="members", required=True, metavar="CRAFT,CRAFT", help="the wizards, by their craft")
    ask.add_argument("--steps", type=int, default=30, help=f"how many turns the lead may take, at most {MAX_STEPS}")
    given = ask.parse_args(argv)
    here, key = os.environ.get("PROMPTWORLD_URL"), settings.get("key")
    if not here:
        print("no server of this instance is at work", file=sys.stderr)
        return 2
    body = json.dumps({"task": given.task, "members": [m.strip() for m in given.members.split(",") if m.strip()],
                       "max_steps": given.steps}).encode()
    headers = {"Content-Type": "application/json", **({"X-PromptWorld-Key": key} if key else {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{here}/api/team-runs", data=body, headers=headers), timeout=30) as answer:
            run = json.loads(answer.read())
    except urllib.error.HTTPError as err:
        print(json.loads(err.read() or b"{}").get("detail", err), file=sys.stderr)
        return 1
    except OSError as err:
        print(f"the server does not answer: {err}", file=sys.stderr)
        return 2
    print(f"{run['id']}\tat work: {', '.join(run['members'])}; you are told of its end at your next turn")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
