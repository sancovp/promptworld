#!/usr/bin/env python3
"""promptworld_client — a PromptWorld instance worked from outside: by an agent of another program, or by a person's command.

    promptworld_client.py agents                              who is there, and what each can make
    promptworld_client.py ask "<what you want>" [--of skill]  one turn of the lead, or of a wizard; prints the reply
    promptworld_client.py team "<the task>" --with skill,mcp  starts the lead's team, and prints the run's id
    promptworld_client.py how <run> [--wait]                  how a run stands, and its report once it ended
    promptworld_client.py stop <run>

Where the instance stands comes from `--url` or `PROMPTWORLD_URL`, its key from `PROMPTWORLD_KEY` alone, so that no key stands
in a command. It exits 1 when the agent had no answer, the run failed or the instance refused, and 2 when nothing answers there.

It stands on Python alone, so any program may take this one file: `PromptWorld(url, key)` gives the same as calls.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

LEAD = "ceo"


class Refused(RuntimeError):
    """The instance answered, and not with what was asked for: `status` is its answer's, the text its reason."""

    def __init__(self, status: int, why: str):
        super().__init__(why)
        self.status = status


class NotThere(RuntimeError):
    """Nothing answers at the instance's address."""


class _NoWayOn(urllib.request.HTTPRedirectHandler):
    """An instance never sends its caller elsewhere, so an answer that does is no instance's, and the key is not sent on."""

    def redirect_request(self, *_: Any) -> None:
        return None


def _this_machine(host: Optional[str]) -> bool:
    if host == "localhost" or (host or "").endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False


class PromptWorld:
    """One instance, by its address and its key."""

    def __init__(self, url: str, key: Optional[str] = None, seconds: float = 2400):
        """`seconds` is how long an answer is waited for: an agent's turn, and those that stand before it."""
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            raise ValueError(f"no address of an instance: {url!r}")
        self.url, self._key, self.seconds = url.rstrip("/"), key, seconds
        # a proxy named in the environment would be handed the key; to this machine itself none is asked
        no_proxy = [urllib.request.ProxyHandler({})] if _this_machine(urllib.parse.urlsplit(url).hostname) else []
        self._open = urllib.request.build_opener(_NoWayOn, *no_proxy).open

    def _call(self, path: str, body: Optional[dict] = None, seconds: Optional[float] = None) -> Any:
        headers = {"Content-Type": "application/json", **({"X-PromptWorld-Key": self._key} if self._key else {})}
        request = urllib.request.Request(self.url + path, headers=headers,
                                         data=None if body is None else json.dumps(body).encode())
        try:
            with self._open(request, timeout=seconds or 30) as answer:
                return json.loads(answer.read())
        except urllib.error.HTTPError as err:
            try:
                why = json.loads(err.read())["detail"]
            except (ValueError, KeyError, TypeError):
                why = "it asks for the instance's key" if err.code == 401 else f"it answered {err.code}"
            raise Refused(err.code, why if isinstance(why, str) else json.dumps(why)) from None
        except ValueError:
            raise Refused(200, "what answers there is no PromptWorld") from None
        except OSError as err:
            raise NotThere(f"nothing answers at {self.url}: {getattr(err, 'reason', err)}") from None

    def health(self) -> Dict[str, Any]:
        """What runs there: its agents, what they run on, the tome they wield."""
        return self._call("/api/health")

    def agents(self) -> List[Dict[str, Any]]:
        """The lead first, then each wizard, by its `alias`, the craft it makes."""
        return self._call("/api/agents")["agents"]

    def ask(self, message: str, of: str = LEAD) -> Dict[str, Any]:
        """One turn of an agent in the conversation it is in, which the page shows as it goes: `reply`, and `ok`, whether it
        is an answer or why there was none."""
        path, name = ("/api/chat", "message") if of == LEAD else (f"/api/gym/{urllib.parse.quote(of, safe='')}", "request")
        return self._call(path, {name: message}, self.seconds)

    def start_team(self, task: str, members: List[str], steps: int = 30) -> Dict[str, Any]:
        """Has the lead start a team of wizards on a task; gives back the run at once, with its `id`."""
        return self._call("/api/team-runs", {"task": task, "members": members, "max_steps": steps})

    def run(self, run_id: str) -> Dict[str, Any]:
        """How a run stands: its `state`, what was handed over, and its `report` once it ended."""
        return self._call(f"/api/team-runs/{urllib.parse.quote(run_id, safe='')}")

    def wait(self, run_id: str, every: float = 5) -> Dict[str, Any]:
        """The run once it has ended."""
        while (run := self.run(run_id))["state"] == "working":
            time.sleep(every)
        return run

    def stop(self, run_id: str) -> None:
        """Has a run end once the turns at work in it have ended."""
        self._call(f"/api/team-runs/{urllib.parse.quote(run_id, safe='')}/stop", {})


def main(argv: List[str]) -> int:
    ask = argparse.ArgumentParser(prog="promptworld_client.py", description=__doc__.split("\n")[0])
    ask.add_argument("--url", default=os.environ.get("PROMPTWORLD_URL") or "http://127.0.0.1:3858")
    does = ask.add_subparsers(dest="does", required=True)
    does.add_parser("agents")
    one = does.add_parser("ask")
    one.add_argument("message")
    one.add_argument("--of", default=LEAD, metavar="CRAFT")
    team = does.add_parser("team")
    team.add_argument("task")
    team.add_argument("--with", dest="members", required=True, metavar="CRAFT,CRAFT")
    how = does.add_parser("how")
    how.add_argument("run")
    how.add_argument("--wait", action="store_true")
    does.add_parser("stop").add_argument("run")
    given = ask.parse_args(argv)
    try:
        there = PromptWorld(given.url, os.environ.get("PROMPTWORLD_KEY"))
        if given.does == "agents":
            for agent in there.agents():
                print(f"{agent['alias']}\t{agent['label']}")
        elif given.does == "ask":
            said = there.ask(given.message, given.of)
            print(said["reply"])
            return 0 if said["ok"] else 1
        elif given.does == "team":
            print(there.start_team(given.task, [m.strip() for m in given.members.split(",") if m.strip()])["id"])
        elif given.does == "how":
            run = there.wait(given.run) if given.wait else there.run(given.run)
            print(run["state"] + (f"\n{run['report']}" if run["report"] else ""))
            return 0 if run["state"] in ("working", "done", "stopped") else 1
        else:
            there.stop(given.run)
    except (Refused, ValueError) as why:
        print(why, file=sys.stderr)
        return 1
    except NotThere as why:
        print(why, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
