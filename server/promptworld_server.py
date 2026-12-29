"""PromptWorldHTTPServer — the web server of an instance, over CAVE's own (`CAVEHTTPServer`), whose routes stand beside
these: the page, the chats and their conversations, the file workbench, the terminal, the profiles, the groups' layouts,
the schedules and the Gym. Each family of routes is one method; what it stores is a module of its own beside this one.
"""
import asyncio
import codecs
import fcntl
import json
import logging
import os
import pty
import signal
import struct
import subprocess
import termios
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Body, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from cave.server.cave_http_server import CAVEHTTPServer

import settings
from promptgym import LEAD, WORKER

from .access import AsksTheKey, must_have_a_key
from .promptworld_agent import PromptWorldAgent
from .team_runs import Busy
from .watch import Watch
from .changes import Changes, InTheWay, Moved
from . import courses
from . import file_api
from . import group_templates
from . import gym_specs
from . import agent_profiles
from . import panels
from . import promptworld_automations
from . import tome
from .scores import AtWork, NoJudge, NoReading

logger = logging.getLogger(__name__)

DIST = settings.ROOT / "frontend" / "dist"   # the built page: the program's, whatever instance it serves

# What a wizard is asked on a research turn; the spec's title and body follow it.
GYM_RESEARCH_COR = (
    "You are running a GYM RESEARCH turn on a spec. The spec describes something the user wants to "
    "exist, or to know why it can't yet. Your job:\n"
    "(1) make and fire a REVIEW SUBAGENT (use your Task tool / your universal-worker subagent) that "
    "EMPIRICALLY TESTS whether the approach actually works — do not just reason about it, run it;\n"
    "(2) from what the subagent finds, determine what was empirically PROVEN or NOT, and WHY;\n"
    "(3) write your findings as a concise RESEARCH PAPER in markdown — a title line, then findings, "
    "evidence, what's proven/disproven, and the next step.\n"
    "Return ONLY the markdown paper as your reply."
)


def _write_all(fd: int, data: bytes) -> None:
    while data:
        data = data[os.write(fd, data):]


def _wait_for(shell: subprocess.Popen) -> None:
    try:
        shell.wait(timeout=5)
    except subprocess.TimeoutExpired:
        shell.kill()
        shell.wait()


NOT_BY_ITSELF = "this craft is not researched by itself: a team is run by whoever researches it"


class PromptWorldHTTPServer(CAVEHTTPServer):
    """The server of one instance."""

    def __init__(self, cave: PromptWorldAgent, port: int = 3858, host: Optional[str] = None, key: Optional[str] = None):
        """`host` is this machine alone when not given; one that other machines reach needs `key` (`access.py`)."""
        tome.name_it()
        super().__init__(cave=cave, port=port, host=host)
        refusal = must_have_a_key(self.host, key)
        if refusal:
            raise ValueError(refusal)
        self.pw = cave
        if key:
            self.app.add_middleware(AsksTheKey, key=key)

        self._register_promptworld_routes()
        self._register_file_routes()
        self._register_group_template_routes()
        self._register_gym_routes()
        self._register_agent_profile_routes()
        self._register_automation_routes()
        self._register_conversation_routes()
        self._register_team_run_routes()
        self._register_panel_routes()
        self._register_course_routes()
        self._register_score_routes()
        self._register_cave_teams_bridge()
        self._register_websocket()
        self.watch = Watch(self._workspace_root, cave.broadcast, lambda: bool(cave._ws_clients), settings.data_dir(), self.changes)
        self.app.on_event("startup")(self.watch.start)
        self.app.on_event("shutdown")(self.watch.stop)
        self._register_terminal_ws()
        self._mount_frontend()

        # What a schedule and a team's events reach this server by, from this process and from the agents' own: they
        # take it from the environment, so nothing stored holds an address or a key.
        here = f"http://127.0.0.1:{port}"
        os.environ["PROMPTWORLD_URL"] = here
        os.environ["CAVE_TEAMS_GALLERY_URL"] = f"{here}/api/cave-teams/emit" + (f"?key={key}" if key else "")

    def _register_cave_teams_bridge(self):
        """What a team started with cave-teams does, shown in the Cave Teamwizard's window: cave-teams posts each event
        to `$CAVE_TEAMS_GALLERY_URL`, `cave_teams_bridge.map_event` says it as that window shows it."""
        from . import cave_teams_bridge as ctb

        @self.app.post("/api/cave-teams/emit")
        async def cave_teams_emit(ev: Dict[str, Any] = Body(...)):
            for alias, shown in ctb.map_event(ev):
                self.pw.broadcast_event(alias, shown)
            return {"ok": True}

    def _register_team_run_routes(self):
        """A team of the wizards that the lead runs, each member in a session of its own (`team_runs.py`)."""
        runs = self.pw.runs

        def known(run_id: str) -> Dict[str, Any]:
            run = runs.get(run_id)
            if run is None:
                raise HTTPException(status_code=404, detail=f"no team run {run_id!r}")
            return run

        @self.app.get("/api/team-runs")
        def team_runs_list():
            return {"runs": runs.list()}

        @self.app.post("/api/team-runs")
        def team_runs_start(data: Dict[str, Any]):
            members = data.get("members")
            if not isinstance(members, list) or not all(isinstance(m, str) for m in members):
                raise HTTPException(status_code=400, detail="'members' is a list of crafts")
            try:
                return runs.start(str(data.get("task") or ""), members, int(data.get("max_steps") or 30))
            except Busy as err:
                raise HTTPException(status_code=409, detail=str(err)) from None
            except (ValueError, TypeError) as err:
                raise HTTPException(status_code=400, detail=str(err)) from None

        @self.app.get("/api/team-runs/{run_id}")
        def team_runs_get(run_id: str):
            return known(run_id)

        @self.app.post("/api/team-runs/{run_id}/stop")
        def team_runs_stop(run_id: str):
            known(run_id)
            if not runs.stop(run_id):
                raise HTTPException(status_code=409, detail="this run is not at work")
            return {"stopping": run_id}

        @self.app.post("/api/team-runs/{run_id}/say")
        def team_runs_say(run_id: str, data: Dict[str, Any]):
            known(run_id)
            if not runs.say(run_id, str(data.get("message") or "")):
                raise HTTPException(status_code=409, detail="nothing was said, or this run is not at work")
            return {"said": run_id}

    def _agent_for_alias(self, alias: str):
        """The agent a name stands for; a name that stands for none is answered 404."""
        if alias == LEAD:
            return self.pw.main_agent
        if alias not in self.pw.gym.types():
            raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
        return self.pw.gym.agent(alias)

    def _register_conversation_routes(self):
        """The conversations a person has had with each agent. One of them is active, and the next turn goes on in it."""

        @self.app.get("/api/conversations/{alias}")
        def conversations_list(alias: str):
            ag = self._agent_for_alias(alias)
            return {"alias": alias, "conversations": ag.registry.list_conversations(alias)}

        @self.app.post("/api/conversations/{alias}/new")
        def conversations_new(alias: str):
            ag = self._agent_for_alias(alias)
            conv = ag.registry.new_conversation(alias)
            return {"alias": alias, "conversation": {**conv, "active": True}}

        @self.app.post("/api/conversations/{alias}/active")
        def conversations_set_active(alias: str, data: Dict[str, Any]):
            handle = data.get("session_id") or data.get("id")
            if not handle:
                raise HTTPException(status_code=400, detail="'session_id' (or 'id') is required")
            ag = self._agent_for_alias(alias)
            conv = ag.registry.set_active(alias, handle)
            if conv is None:
                raise HTTPException(status_code=404, detail=f"no conversation {handle!r} for {alias}")
            return {"alias": alias, "active": conv}

        @self.app.get("/api/conversations/{alias}/{session_id}")
        def conversations_transcript(alias: str, session_id: str):
            ag = self._agent_for_alias(alias)
            return {"alias": alias, "session_id": session_id, "messages": ag.get_transcript(session_id)}

    def _register_file_routes(self):
        """The workbench's files: `file_api` keeps every path inside the workspace, and every open page is told of a
        change with `{"type": "file_changed", "path": ...}`."""
        pw = self.pw
        self._workspace_root = file_api.resolve_workspace_root(pw.promptworld_dir)
        self.changes = Changes(self._workspace_root, lambda path: path.endswith(f"/.claude/agents/{WORKER}"))

        def changed_here(path: str, *more: str):
            """A person did this at the page: it waits for nobody, and every open page is told."""
            for each in (path, *more):
                self.changes.done_by_a_person(each)
            pw.broadcast({"type": "file_changed", "path": path})
            pw.broadcast({"type": "changes"})

        @self.app.get("/api/files/tree")
        def files_tree():
            return file_api.build_tree(self._workspace_root)

        @self.app.get("/api/files/read")
        def files_read(path: str = Query(...)):
            try:
                return file_api.read_file(self._workspace_root, path)
            except file_api.PathJailError as e:
                raise HTTPException(status_code=403, detail=str(e))
            except FileNotFoundError:
                raise HTTPException(status_code=404, detail=f"not found: {path}")
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        @self.app.put("/api/files/write")
        def files_write(data: Dict[str, Any]):
            path = data.get("path")
            content = data.get("content", "")
            if not path:
                raise HTTPException(status_code=400, detail="'path' is required")
            try:
                result = file_api.write_file(self._workspace_root, path, content, new=data.get("new") is True, was=data.get("was"))
            except file_api.PathJailError as e:
                raise HTTPException(status_code=403, detail=str(e))
            except FileExistsError:
                raise HTTPException(status_code=409, detail=f"{path} is there already")
            except file_api.Changed:
                raise HTTPException(status_code=409, detail=f"{path} was changed by someone else since it was read")
            except (OSError, ValueError) as e:
                raise HTTPException(status_code=400, detail=str(e))
            changed_here(result["path"])
            return result

        @self.app.post("/api/files/mkdir")
        def files_mkdir(data: Dict[str, Any]):
            path = data.get("path")
            if not path:
                raise HTTPException(status_code=400, detail="'path' is required")
            try:
                result = file_api.make_dir(self._workspace_root, path)
            except file_api.PathJailError as e:
                raise HTTPException(status_code=403, detail=str(e))
            except OSError as e:
                raise HTTPException(status_code=400, detail=str(e))
            changed_here(result["path"])
            return result

        @self.app.post("/api/files/rename")
        def files_rename(data: Dict[str, Any]):
            src = data.get("from")
            dst = data.get("to")
            if not src or not dst:
                raise HTTPException(status_code=400, detail="'from' and 'to' are required")
            try:
                result = file_api.rename_path(self._workspace_root, src, dst)
            except file_api.PathJailError as e:
                raise HTTPException(status_code=403, detail=str(e))
            except FileNotFoundError:
                raise HTTPException(status_code=404, detail=f"not found: {src}")
            except FileExistsError:
                raise HTTPException(status_code=409, detail=f"already exists: {dst}")
            except OSError as e:
                raise HTTPException(status_code=400, detail=str(e))
            changed_here(result["to"], result["from"])
            return result

        @self.app.delete("/api/files/delete")
        def files_delete(path: str = Query(...)):
            try:
                result = file_api.delete_path(self._workspace_root, path)
            except file_api.PathJailError as e:
                raise HTTPException(status_code=403, detail=str(e))
            except FileNotFoundError:
                raise HTTPException(status_code=404, detail=f"not found: {path}")
            except OSError as e:
                raise HTTPException(status_code=400, detail=str(e))
            changed_here(result["path"])
            return result

        @self.app.get("/api/changes")
        def changes_list():
            return {"changes": self.changes.list()}

        @self.app.get("/api/changes/one")
        def changes_one(path: str = Query(...)):
            held = self.changes.one(path)
            if held is None:
                raise HTTPException(status_code=404, detail=f"nothing waits at {path}")
            return held

        @self.app.post("/api/changes/settle")
        def changes_settle(data: Dict[str, Any]):
            """Keeps what another changed, or puts it back; refused when it is no longer as it was shown."""
            path = data.get("path")
            if not isinstance(path, str) or not isinstance(data.get("keep"), bool) or not isinstance(data.get("stands"), str):
                raise HTTPException(status_code=400, detail="'path', 'keep' and 'stands', as the difference was shown, are required")
            try:
                if not self.changes.settle(path, data["keep"], data["stands"]):
                    raise HTTPException(status_code=404, detail=f"nothing waits at {path}")
            except Moved:
                raise HTTPException(status_code=409, detail=f"{path} was changed again since it was shown: look at it anew") from None
            except InTheWay as why:
                raise HTTPException(status_code=409, detail=str(why)) from None
            except (OSError, file_api.PathJailError) as err:
                raise HTTPException(status_code=400, detail=str(err)) from None
            changed_here(path)
            return {"path": path, "kept": data["keep"]}

    def _register_panel_routes(self):
        """What stands beside an agent's window (`panels.py`): what its folder holds, its tool servers asked, and the
        instance's own pages, each answered with the rule that shuts it off."""
        def folder(alias: str) -> Path:
            """An agent's folder; the lead's is the instance."""
            self._agent_for_alias(alias)
            return Path(self.pw.promptworld_dir) if alias == LEAD else self.pw.gym.agent_dir(alias)

        @self.app.get("/api/panels/{alias}")
        def panels_of(alias: str):
            at, root = folder(alias), self._workspace_root
            return {"alias": alias, "skills": panels.skills(at, root), "team": panels.team(at, root), "tools": panels.servers(at, root)}

        @self.app.post("/api/panels/{alias}/tools")
        async def panels_tools(alias: str, data: Dict[str, Any]):
            """Starts one of the agent's tool servers and gives its tools, or calls the one named."""
            try:
                entry = panels.server_as_shown(folder(alias), self._workspace_root, data.get("file"), data.get("name"), data.get("stands"))
            except panels.Changed as why:
                raise HTTPException(status_code=409, detail=str(why)) from None
            if entry is None:
                raise HTTPException(status_code=404, detail="this agent's folder names no such tool server")
            if not isinstance(data.get("arguments") or {}, dict):
                raise HTTPException(status_code=400, detail="'arguments' is a table")
            try:
                return {"answer": await panels.ask_server(data["name"], entry, data.get("tool"), data.get("arguments"))}
            except ValueError as err:
                raise HTTPException(status_code=502, detail=str(err)) from None

        @self.app.get("/panels/{name}")
        def panels_own(name: str):
            found = panels.own(name)
            if found is None:
                raise HTTPException(status_code=404, detail=f"there is no panel {name!r}: it is panels/{name}.js of the instance")
            page, rule = found
            return HTMLResponse(page, headers={"Content-Security-Policy": rule, "Cache-Control": "no-store"})

    def _register_score_routes(self):
        """What a craft's judge gave the things the craft made, and the judge's own trial (`scores.py`). Nothing is read by itself:
        each number and each trial is asked for here."""
        scores = self.pw.scores

        def craft(alias: str) -> str:
            if alias not in self.pw.gym.types():
                raise HTTPException(status_code=404, detail=f"there is no craft {alias!r} here")
            return alias

        @self.app.get("/api/scores/{alias}")
        def scores_of(alias: str):
            return scores.view(craft(alias))

        @self.app.post("/api/scores/{alias}")
        def scores_ask(alias: str, data: Dict[str, Any]):
            try:
                return scores.score(craft(alias), str(data.get("path") or ""))
            except KeyError:
                raise HTTPException(status_code=404, detail="this craft made nothing of that name that its judge can read") from None
            except NoJudge as why:
                raise HTTPException(status_code=409, detail=str(why)) from None
            except NoReading as why:
                raise HTTPException(status_code=502, detail=str(why)) from None
            except ValueError as why:
                raise HTTPException(status_code=400, detail=str(why)) from None

        @self.app.post("/api/scores/{alias}/trial")
        def scores_trial(alias: str):
            try:
                return {"turns": scores.try_judge(craft(alias))}
            except (AtWork, NoJudge) as why:
                raise HTTPException(status_code=409, detail=str(why)) from None
            except ValueError as why:
                raise HTTPException(status_code=400, detail=str(why)) from None

    def _register_course_routes(self):
        """The tome's frameworks that a person can read and follow (`courses.py`)."""

        @self.app.get("/api/courses")
        def courses_list():
            try:
                return {"courses": courses.list_courses()}
            except tome.NoTome as why:
                return {"courses": [], "none": str(why)}

        @self.app.get("/api/courses/{name}")
        def courses_one(name: str):
            try:
                found = courses.course(name)
            except tome.NoTome as why:
                raise HTTPException(status_code=404, detail=str(why)) from None
            if found is None:
                raise HTTPException(status_code=404, detail=f"the tome holds no course {name!r}")
            return found

    def _register_group_template_routes(self):
        """The Group page's saved layouts: which agents stand side by side, in which order, colour and name."""

        @self.app.get("/api/group-templates")
        def group_templates_list():
            return {"templates": group_templates.list_templates(group_templates.templates_path())}

        @self.app.put("/api/group-templates")
        def group_templates_save(data: Dict[str, Any]):
            name = (data.get("name") or "").strip()
            if not name:
                raise HTTPException(status_code=400, detail="'name' is required")
            try:
                return group_templates.save_template(
                    group_templates.templates_path(), name, data.get("agents", [])
                )
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        @self.app.delete("/api/group-templates")
        def group_templates_delete(name: str = Query(...)):
            ok = group_templates.delete_template(group_templates.templates_path(), name)
            return {"deleted": ok, "name": name}

    def _register_gym_routes(self):
        """The Gym: a person writes what they want to exist, or to know why it cannot yet; the wizard whose craft it is
        researches it, once or on a schedule, and writes papers of what was proven. `gym_specs` keeps the records."""

        @self.app.get("/api/gym-specs")
        def gym_specs_list(status: str = Query(None), owner: str = Query(None)):
            return {"specs": gym_specs.list_specs(gym_specs.specs_path(), status=status, owner=owner)}

        @self.app.post("/api/gym-specs")
        def gym_specs_create(data: Dict[str, Any]):
            owner_alias = (data.get("owner_alias") or "").strip()
            if owner_alias not in self._known_aliases():
                raise HTTPException(status_code=400, detail=f"unknown owner alias: {owner_alias}")
            assigned_agent = (data.get("assigned_agent") or "").strip() or None
            if assigned_agent is not None and assigned_agent not in self._known_aliases():
                raise HTTPException(status_code=400, detail=f"unknown assigned agent: {assigned_agent}")
            try:
                return gym_specs.create_spec(
                    gym_specs.specs_path(),
                    data.get("title", ""),
                    data.get("body", ""),
                    owner_alias,
                    assigned_agent=assigned_agent,
                    schedule=data.get("schedule"),
                )
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        @self.app.get("/api/gym-specs/{spec_id}")
        def gym_specs_get(spec_id: str):
            spec = gym_specs.get_spec(gym_specs.specs_path(), spec_id)
            if spec is None:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            return spec

        @self.app.put("/api/gym-specs/{spec_id}")
        def gym_specs_update(spec_id: str, data: Dict[str, Any]):
            assigned_agent = data.get("assigned_agent")
            if assigned_agent is not None:
                assigned_agent = assigned_agent.strip()
                if assigned_agent not in self._known_aliases():
                    raise HTTPException(status_code=400, detail=f"unknown assigned agent: {assigned_agent}")
            try:
                return gym_specs.update_spec(
                    gym_specs.specs_path(),
                    spec_id,
                    status=data.get("status"),
                    body=data.get("body"),
                    title=data.get("title"),
                    assigned_agent=assigned_agent,
                    schedule=data.get("schedule"),
                )
            except KeyError:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        @self.app.post("/api/gym-specs/{spec_id}/observe")
        def gym_specs_observe(spec_id: str, data: Dict[str, Any]):
            try:
                return gym_specs.add_observation(
                    gym_specs.specs_path(), spec_id, data.get("text", ""), metric=data.get("metric")
                )
            except KeyError:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        @self.app.post("/api/gym-specs/{spec_id}/run")
        def gym_specs_run(spec_id: str, data: Dict[str, Any]):
            spec = gym_specs.get_spec(gym_specs.specs_path(), spec_id)
            if spec is None:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            alias = (data.get("alias") or "").strip()
            if alias not in self._known_aliases():
                raise HTTPException(status_code=400, detail=f"unknown agent alias: {alias}")
            request = (data.get("request") or "").strip()
            if not request:
                raise HTTPException(status_code=400, detail="'request' is required")
            answer = self.pw.ask(alias, request)
            reply = answer["reply"]
            updated = gym_specs.add_run_record(gym_specs.specs_path(), spec_id, alias, request, reply[:500])
            return {"spec": updated, "reply": reply}

        @self.app.post("/api/gym-specs/{spec_id}/research")
        def gym_specs_research(spec_id: str, data: Dict[str, Any] = Body(default={})):
            """One research turn on a spec, which a schedule asks for and a person may: its wizard's reply is kept as a
            paper. What the request holds is not read, since the spec says what is researched. A turn that failed is
            noted as failed and makes no paper."""
            path = gym_specs.specs_path()
            spec = gym_specs.get_spec(path, spec_id)
            if spec is None:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            agent = spec.get("assigned_agent") or spec.get("owner_alias")
            if not self.pw.gym.researches(agent):
                return {"spec": gym_specs.add_observation(path, spec_id, text=f"research skipped: {NOT_BY_ITSELF}"),
                        "skipped": NOT_BY_ITSELF}
            answer = self.pw.ask(agent, GYM_RESEARCH_COR + "\n\n## SPEC: " + spec["title"] + "\n\n" + spec.get("body", ""))
            if not answer["ok"]:
                noted = gym_specs.add_observation(path, spec_id, text=f"research by {agent} failed: {answer['reply']}")
                return {"spec": noted, "paper_added": False, "failed": answer["reply"]}
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            gym_specs.add_paper(path, spec_id, title=f"{spec['title']} — research {stamp}", body=answer["reply"])
            updated = gym_specs.add_observation(path, spec_id, text=f"research run by {agent} (paper added)")
            return {"spec": updated, "paper_added": True}

        @self.app.post("/api/gym-specs/{spec_id}/schedule")
        def gym_specs_schedule(spec_id: str, data: Dict[str, Any] = Body(default={})):
            """Starts a spec's research loop: its schedule kept, the spec active, and a job of CAVE's that asks for a
            research turn each time it is due."""
            path = gym_specs.specs_path()
            spec = gym_specs.get_spec(path, spec_id)
            if spec is None:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            agent = spec.get("assigned_agent") or spec.get("owner_alias")
            if not self.pw.gym.researches(agent):
                raise HTTPException(status_code=400, detail=NOT_BY_ITSELF)
            schedule = self._schedule(data.get("schedule") or "every:3600")
            spec = gym_specs.update_spec(path, spec_id, status="active", schedule=schedule)
            sd = promptworld_automations.schema_dict(
                name=f"gym-{spec_id}",
                prompt=spec["title"],
                alias=agent,
                route=f"/api/gym-specs/{spec_id}/research",
                schedule=schedule,
                description=f"Gym research loop for {spec['title']}",
            )
            automation = promptworld_automations.register_automation(self.pw.automation_registry, sd)
            return {"spec": spec, "automation": automation}

        @self.app.post("/api/gym-specs/{spec_id}/schedule/stop")
        def gym_specs_schedule_stop(spec_id: str):
            """Ends a spec's research loop: its job taken away and its schedule cleared."""
            path = gym_specs.specs_path()
            if gym_specs.get_spec(path, spec_id) is None:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            promptworld_automations.remove_automation(self.pw.automation_registry, f"gym-{spec_id}")
            spec = gym_specs.update_spec(path, spec_id, schedule="")
            return {"spec": spec, "stopped": True}

        @self.app.post("/api/gym-specs/{spec_id}/papers")
        def gym_specs_add_paper(spec_id: str, data: Dict[str, Any]):
            try:
                return gym_specs.add_paper(
                    gym_specs.specs_path(), spec_id, data.get("title", ""), data.get("body", "")
                )
            except KeyError:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        @self.app.put("/api/gym-specs/{spec_id}/papers/{paper_id}")
        def gym_specs_update_paper(spec_id: str, paper_id: str, data: Dict[str, Any]):
            try:
                return gym_specs.update_paper(
                    gym_specs.specs_path(),
                    spec_id,
                    paper_id,
                    title=data.get("title"),
                    body=data.get("body"),
                    published=data.get("published"),
                )
            except KeyError:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}' or paper '{paper_id}'")

        @self.app.post("/api/gym-specs/{spec_id}/publish")
        def gym_specs_publish(spec_id: str, data: Dict[str, Any] = Body(default={})):
            try:
                return gym_specs.set_published(
                    gym_specs.specs_path(), spec_id, bool(data.get("published", True))
                )
            except KeyError:
                raise HTTPException(status_code=404, detail=f"no spec '{spec_id}'")

    def _route(self, alias: str) -> str:
        """Where a turn of an agent is asked for."""
        return "/api/chat" if alias == LEAD else f"/api/gym/{alias}"

    def _schedule(self, schedule=None, interval_seconds=None) -> str:
        """A schedule as CAVE's clock reads it; one it would never fire, or never stop firing, is answered 400."""
        try:
            return promptworld_automations.normalize_schedule(schedule, interval_seconds)
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err))

    def _register_automation_routes(self):
        """The schedules, each a job of CAVE's that asks for a turn of an agent when it is due; CAVE's own clock, one tick
        a minute, fires them. An agent's heartbeat is the job named `heartbeat_<alias>`; there is none until it is set."""
        pw = self.pw
        registry = getattr(pw, "automation_registry", None)

        def _reg():
            if registry is None:
                raise HTTPException(status_code=503, detail="automation engine not available")
            return registry

        @self.app.get("/api/automations")
        def automations_list():
            return {"automations": promptworld_automations.list_automations(_reg())}

        @self.app.get("/api/automations/view")
        def automations_view(days: int = 7):
            return {"days": days, "events": promptworld_automations.view(_reg(), days)}

        @self.app.post("/api/automations")
        def automations_create(data: Dict[str, Any]):
            name = (data.get("name") or "").strip()
            if not name or not name.replace("_", "").replace("-", "").isalnum():
                raise HTTPException(status_code=400, detail="'name' required (alnum/_/- only)")
            alias = (data.get("alias") or LEAD).strip()
            if alias not in self._known_aliases():
                raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
            prompt = (data.get("prompt") or "").strip()
            if not prompt:
                raise HTTPException(status_code=400, detail="'prompt' required")
            sd = promptworld_automations.schema_dict(
                name,
                prompt=prompt,
                alias=alias,
                route=self._route(alias),
                schedule=self._schedule(data.get("schedule"), data.get("interval_seconds")),
                description=data.get("description", ""),
                enabled=bool(data.get("enabled", True)),
            )
            return {"automation": promptworld_automations.register_automation(_reg(), sd)}

        @self.app.post("/api/automations/{name}/enable")
        def automations_enable(name: str):
            r = promptworld_automations.set_enabled(_reg(), name, True)
            if r is None:
                raise HTTPException(status_code=404, detail=f"no automation '{name}'")
            return {"automation": r}

        @self.app.post("/api/automations/{name}/disable")
        def automations_disable(name: str):
            r = promptworld_automations.set_enabled(_reg(), name, False)
            if r is None:
                raise HTTPException(status_code=404, detail=f"no automation '{name}'")
            return {"automation": r}

        @self.app.post("/api/automations/{name}/fire")
        def automations_fire(name: str):
            r = promptworld_automations.fire_now(_reg(), name)
            if r is None:
                raise HTTPException(status_code=404, detail=f"no automation '{name}'")
            return {"fired": r}

        @self.app.delete("/api/automations/{name}")
        def automations_delete(name: str):
            ok = promptworld_automations.remove_automation(_reg(), name)
            return {"deleted": ok, "name": name}

        def _hb_name(alias: str) -> str:
            return f"heartbeat_{alias}"

        @self.app.get("/api/heartbeat/{alias}")
        def heartbeat_get(alias: str):
            if alias not in self._known_aliases():
                raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
            auto = promptworld_automations.get_automation(_reg(), _hb_name(alias))
            if auto is None:
                return {"alias": alias, "enabled": False, "interval_seconds": 300,
                        "prompt": "Heartbeat: review your workspace and report status."}
            sched = auto.get("schedule") or "every:300"
            interval = int(sched.split(":", 1)[1]) if sched.startswith("every:") else 300
            return {"alias": alias, "enabled": auto["enabled"], "interval_seconds": interval,
                    "prompt": auto.get("prompt") or ""}

        @self.app.put("/api/heartbeat/{alias}")
        def heartbeat_put(alias: str, data: Dict[str, Any]):
            if alias not in self._known_aliases():
                raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
            enabled = bool(data.get("enabled", False))
            interval = data.get("interval_seconds", 300)
            prompt = (data.get("prompt") or "Heartbeat: review your workspace and report status.").strip()
            sd = promptworld_automations.schema_dict(
                _hb_name(alias),
                prompt=prompt,
                alias=alias,
                route=self._route(alias),
                schedule=self._schedule(None, interval),
                description=f"Heartbeat of '{alias}'",
                enabled=enabled,
            )
            promptworld_automations.register_automation(_reg(), sd)
            return heartbeat_get(alias)

    def _known_aliases(self) -> set:
        """The names that stand for an agent here."""
        return {LEAD, *self.pw.gym.types()}

    def _register_agent_profile_routes(self):
        """How each agent is shown: the name and picture its user gave it, else the roster's (`agent_personas.json`), read
        anew at each request. A picture comes as a data URL and is kept as a file."""
        ppath = agent_profiles.profiles_path()
        adir = agent_profiles.avatars_dir()
        bundled_avatars = self.pw.gym.root / "avatars"

        def _persona(alias: str) -> Dict[str, Any]:
            return self.pw.gym.personas().get(alias, {})

        def _bundled_avatar(alias: str):
            """The roster's picture of an agent, or None."""
            fname = _persona(alias).get("avatar")
            if not fname:
                return None
            p = bundled_avatars / Path(fname).name   # its name alone, so never a file elsewhere
            return p if p.exists() else None

        def _public(alias: str) -> Dict[str, Any]:
            """An agent as the page shows it."""
            prof = agent_profiles.get_profile(ppath, alias)
            name = prof["display_name"] or (_persona(alias).get("name") or None)
            af = agent_profiles.avatar_file(adir, alias)
            avatar = None
            if af is not None:
                try:
                    mtime = int(af.stat().st_mtime)
                except OSError:
                    mtime = 0
                avatar = f"/api/agents/{alias}/avatar?v={mtime}"
            elif _bundled_avatar(alias) is not None:
                avatar = f"/api/agents/{alias}/avatar"
            return {"alias": alias, "display_name": name, "avatar": avatar}

        @self.app.get("/api/agents/{alias}/profile")
        def agent_profile_get(alias: str):
            if alias not in self._known_aliases():
                raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
            return _public(alias)

        @self.app.put("/api/agents/{alias}/profile")
        def agent_profile_put(alias: str, data: Dict[str, Any]):
            if alias not in self._known_aliases():
                raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
            try:
                if "display_name" in data:
                    agent_profiles.set_profile(ppath, alias, display_name=data.get("display_name"))
                if "avatar" in data:
                    av = data.get("avatar")
                    if av:
                        agent_profiles.save_avatar(adir, ppath, alias, av)
                    else:
                        agent_profiles.clear_avatar(adir, ppath, alias)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            return _public(alias)

        @self.app.get("/api/agents/{alias}/avatar")
        def agent_avatar_get(alias: str):
            if alias not in self._known_aliases():
                raise HTTPException(status_code=404, detail=f"unknown agent alias: {alias}")
            af = agent_profiles.avatar_file(adir, alias)
            if af is None:
                af = _bundled_avatar(alias)
            if af is None:
                raise HTTPException(status_code=404, detail="no avatar")
            return FileResponse(str(af))

    def _mount_frontend(self):
        """The built page's files, the editor's among them, so nothing is loaded from another site. An address the page
        names is relative, so `./assets/x` is `/assets/x` here."""
        for name in ("assets", "monaco"):
            if (DIST / name).is_dir():
                self.app.mount(f"/{name}", StaticFiles(directory=str(DIST / name)), name=name)

    def _register_websocket(self):
        pw = self.pw

        @self.app.websocket("/ws")
        async def websocket_endpoint(ws: WebSocket):
            await ws.accept()
            pw._loop = asyncio.get_running_loop()   # the loop the turns' events are sent on
            pw._ws_clients.add(ws)
            try:
                while True:
                    await ws.receive_text()  # keep alive
            except WebSocketDisconnect:
                pw._ws_clients.discard(ws)
            except Exception:
                pw._ws_clients.discard(ws)

    def _register_terminal_ws(self):
        """`/ws/terminal`: a shell of the server's own user on a terminal of its own, where a person signs Claude Code in
        (`claude auth login`) and works by hand. What the shell writes is read as it comes and sent in order; what the
        person types is written to it; `{"type": "resize", "cols", "rows"}` sets its size."""

        @self.app.websocket("/ws/terminal")
        async def terminal_ws(ws: WebSocket):
            await ws.accept()
            master, slave = pty.openpty()
            try:
                shell = subprocess.Popen(
                    ["/bin/bash", "-il"], stdin=slave, stdout=slave, stderr=slave, close_fds=True,
                    start_new_session=True, env={**os.environ, "TERM": "xterm-256color"}, cwd=str(self.pw.promptworld_dir),
                )
            except OSError as err:
                os.close(master)
                await ws.send_text(f"[no shell could be started: {err}]\r\n")
                return await ws.close()
            finally:
                os.close(slave)
            loop, written = asyncio.get_running_loop(), asyncio.Queue()

            def shell_wrote():
                try:
                    written.put_nowait(os.read(master, 65536))
                except OSError:            # the shell has ended
                    written.put_nowait(b"")

            async def send():
                decode = codecs.getincrementaldecoder("utf-8")("replace").decode   # a letter may come in two reads
                while data := await written.get():
                    await ws.send_text(decode(data))
                loop.remove_reader(master)
                await ws.close()

            loop.add_reader(master, shell_wrote)
            sending = asyncio.create_task(send())
            try:
                while True:
                    typed = await ws.receive_text()
                    if typed.startswith('{"type":"resize"'):
                        size = json.loads(typed)
                        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", int(size["rows"]), int(size["cols"]), 0, 0))
                    else:
                        await loop.run_in_executor(None, _write_all, master, typed.encode("utf-8"))
            except (WebSocketDisconnect, RuntimeError, OSError):   # the page or the shell is gone
                pass
            finally:
                sending.cancel()
                loop.remove_reader(master)
                os.close(master)           # an interactive shell ends when its terminal does
                try:
                    os.killpg(shell.pid, signal.SIGHUP)
                except ProcessLookupError:
                    pass
                await loop.run_in_executor(None, _wait_for, shell)

    def _register_promptworld_routes(self):
        pw = self.pw

        @self.app.get("/")
        def serve_dashboard():
            page = DIST / "index.html"
            if page.exists():
                return FileResponse(str(page), headers={"Content-Security-Policy": panels.AROUND})
            return HTMLResponse("<!doctype html><title>PromptWorld</title><p>The page is not built. In <code>frontend/</code> "
                                "run <code>npm ci && npm run build</code>, then load this address again.</p>")

        @self.app.get("/api/health")
        def api_health():
            """What runs here, what its agents run on, and which tome they wield."""
            provider = settings.provider()
            return {
                "status": "ok",
                "type": "promptworld",
                "dir": str(pw.promptworld_dir),
                "agents": [a["alias"] for a in pw.gym.roster()],
                "ceo_session": pw.main_agent.session_id,
                "model": provider["model"],
                "provider": provider["env"].get("ANTHROPIC_BASE_URL") or "the login Claude Code has",
                "claude_code": ".".join(map(str, settings.claude_version())) or "does not answer",
                "tome": tome.standing(),
                "tools_missing": sorted({name for a in pw.gym.roster() for name in settings.tools_missing(a["alias"])}),
            }

        @self.app.get("/api/agents")
        def api_agents():
            """The agents of this instance, the lead first."""
            return {"agents": pw.gym.roster()}

        @self.app.get("/api/config")
        def api_config():
            return {"promptworldDir": str(pw.promptworld_dir), "serverPort": self.port}

        @self.app.post("/api/chat")
        def ceo_chat(data: Dict[str, Any]):
            message = (data.get("message") or "").strip()
            if not message:
                raise HTTPException(status_code=400, detail="'message' is required")
            return {**pw.ask(LEAD, message, str(data.get("by") or "")), "alias": LEAD, "session_id": pw.main_agent.session_id}

        @self.app.post("/api/gym/{ctype}")
        def run_gym(ctype: str, data: Dict[str, Any]):
            request = (data.get("request") or "").strip()
            if not request:
                raise HTTPException(status_code=400, detail="'request' is required")
            self._agent_for_alias(ctype)
            return pw.run_gym(ctype, request, str(data.get("by") or ""))
