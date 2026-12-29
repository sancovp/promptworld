"""An instance worked from outside, over a real connection, and what changes in it seen on the page."""
import json
import os
import socket
import subprocess
import sys
import threading
import time

import pytest

import promptworld_client as outside
from conftest import APP

KEY = "a-made-up-key-0123456789"


@pytest.fixture
def served(agent):
    """The server at a free port of this machine, with a key."""
    import uvicorn

    from server.promptworld_server import PromptWorldHTTPServer

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    made = PromptWorldHTTPServer(cave=agent, port=port, key=KEY)
    # without the start of CAVE's own daemon, which works on whatever a machine has; the watch is started by itself
    server = uvicorn.Server(uvicorn.Config(made.app, port=port, log_level="error", lifespan="off"))
    made.watch.start()
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.02)
    yield f"http://127.0.0.1:{port}"
    made.watch.stop()
    server.should_exit = True
    thread.join(10)


def run(url, *args, key=KEY):
    return subprocess.run([sys.executable, str(APP / "promptworld_client.py"), "--url", url, *args], text=True, capture_output=True,
                          env={"PATH": os.environ["PATH"], **({"PROMPTWORLD_KEY": key} if key else {})}, timeout=60)


def test_from_another_process_it_is_asked_and_refuses_without_the_key(served, model):
    assert "ceo\t" in run(served, "agents").stdout and "skill\t" in run(served, "agents").stdout
    assert run(served, "ask", "a skill", "--of", "skill").stdout == "heard: a skill\n"
    refused = run(served, "ask", "a skill", key=None)
    assert refused.returncode == 1 and "key" in refused.stderr and KEY not in refused.stderr
    assert run(served, "ask", "x", "--of", "baker").returncode == 1

    async def broken(prompt):
        raise RuntimeError("no network")
    model.answer = broken
    failed = run(served, "ask", "a skill")
    assert failed.returncode == 1 and "no network" in failed.stdout
    assert run("http://127.0.0.1:9", "agents").returncode == 2


def test_a_team_is_started_followed_and_read(served, model):
    def answer(prompt):
        if "TEAM LEADER" not in prompt:
            return "made"
        return '{"end": true, "report": "it stands"}' if "UPDATE" in prompt else '{"to": "skill", "prompt": "make it"}'
    model.answer = answer
    there = outside.PromptWorld(served, KEY)
    started = there.start_team("a skill", ["skill"])
    assert there.wait(started["id"], every=0.05)["report"] == "it stands"
    assert run(served, "how", started["id"]).stdout == "done\nit stands\n"
    with pytest.raises(outside.Refused):
        there.run("../agents")


def test_a_team_started_with_cave_teams_own_package_is_told_in_its_wizard_s_window(served, agent, monkeypatch):
    """From another process, as the Cave Teamwizard starts one, with no more than what every agent is given."""
    shown = []
    monkeypatch.setattr(agent, "broadcast_event", lambda alias, event: shown.append((alias, event)))
    team = APP / "tests" / "a_cave_team.py"
    ran = subprocess.run([sys.executable, str(team)], text=True, capture_output=True, timeout=60,
                         env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    assert ran.stdout == "ok\n", ran.stderr[-800:]
    said = "".join(b["text"] for _, e in shown if e["type"] == "assistant" for b in e["message"]["content"])
    assert {alias for alias, _ in shown} == {"cave_team"} and shown[-1][1]["type"] == "result"
    in_order = ["leader leads baker, taster", "▶ baker ◄", "◄ baker: a loaf stands here", "▶ taster ◄", "reports: The loaf is good."]
    assert [w for w in in_order if w in said] == in_order and sorted(map(said.index, in_order)) == [said.index(w) for w in in_order]


def test_the_key_is_sent_on_to_nobody():
    """What answers there with "go elsewhere" is no instance; the key stays."""
    from http.server import BaseHTTPRequestHandler, HTTPServer

    elsewhere = []

    class Sends(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/elsewhere":
                elsewhere.append(self.headers.get("X-PromptWorld-Key"))
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.end_headers()

        def log_message(self, *_):
            pass
    server = HTTPServer(("127.0.0.1", 0), Sends)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with pytest.raises(outside.Refused):
        outside.PromptWorld(f"http://127.0.0.1:{server.server_port}", KEY).agents()
    server.shutdown()
    assert elsewhere == []


def test_what_is_asked_and_what_changes_is_seen_on_an_open_page(served, agent, model, instance, monkeypatch):
    from starlette.websockets import WebSocketState  # noqa: F401 — the server's own
    from websockets.sync.client import connect

    def answer(prompt):
        (instance / "promptgym" / "skill" / "made.md").write_text("by the agent's own tools")
        return "made"
    model.answer = answer
    seen = []
    with connect(f"ws{served[4:]}/ws", additional_headers={"X-PromptWorld-Key": KEY}) as page:
        time.sleep(2.5)   # the watch has looked once
        outside.PromptWorld(served, KEY).ask("make it", of="skill")
        until = time.time() + 8
        while time.time() < until and not any(m.get("type") == "file_changed" for m in seen):
            try:
                seen.append(json.loads(page.recv(timeout=1)))
            except TimeoutError:
                pass
    assert {"alias": "skill", "event": {"type": "asked", "text": "make it", "by": ""}} in seen
    assert any("promptgym/skill/made.md" in m.get("paths", []) for m in seen)


def test_the_key_is_handed_to_no_proxy_on_the_way_to_this_machine(monkeypatch):
    from http.server import BaseHTTPRequestHandler, HTTPServer

    asked = []

    class Proxy(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.headers.get("X-PromptWorld-Key"))
            self.send_error(502)

        def log_message(self, *_):
            pass
    proxy = HTTPServer(("127.0.0.1", 0), Proxy)
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    for name in ("no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("http_proxy", f"http://127.0.0.1:{proxy.server_port}")
    for host in ("127.0.0.1", "localhost"):
        with pytest.raises(outside.NotThere):
            outside.PromptWorld(f"http://{host}:9", KEY).agents()
    assert asked == []
    with pytest.raises(outside.Refused):
        outside.PromptWorld("http://elsewhere.example", KEY).agents()    # which a person's proxy may be the only way to
    proxy.shutdown()
    assert asked == [KEY]


def test_the_watch_names_what_changed_and_nothing_else(tmp_path):
    from server import watch

    (tmp_path / "a").write_text("1")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "out").symlink_to("/")
    look = watch.Watch(tmp_path, lambda _: None, lambda: True, tmp_path / ".promptworld")
    assert look.look() == [] and look.look() == []
    (tmp_path / "a").write_text("22")
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "b").write_text("")
    (tmp_path / "node_modules" / "x").write_text("")
    (tmp_path / ".promptworld").mkdir()
    (tmp_path / ".promptworld" / "convos.json").write_text("{}")
    assert look.look() == ["a", "d/b"]
    (tmp_path / "a").unlink()
    assert look.look() == ["a"]


def test_a_workspace_too_large_is_not_watched(tmp_path, monkeypatch):
    from server import watch

    monkeypatch.setattr(watch, "MOST", 2)
    for name in "abc":
        (tmp_path / name).write_text("")
    with pytest.raises(watch.TooMany):
        watch.standing(tmp_path)
    told = []
    look = watch.Watch(tmp_path, told.append, lambda: True, tmp_path / ".promptworld")
    assert look.once() > watch.EVERY            # it is looked at again, and later
    (tmp_path / "a").unlink()
    assert look.once() == watch.EVERY and told == []
    (tmp_path / "b").write_text("changed")
    look.once()
    assert told == [{"type": "file_changed", "paths": ["b"]}]
