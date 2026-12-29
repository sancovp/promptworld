"""The server: who may use it, and what each family of routes does."""
import json
import socket
import threading
import time

import pytest

from server import access, cave_teams_bridge, promptworld_automations as jobs
from server.promptworld_server import PromptWorldHTTPServer

KEY = "a-made-up-key-0123456789"


def test_it_answers_this_machine_alone_unless_it_holds_a_key(agent):
    assert PromptWorldHTTPServer(cave=agent, port=39991).host == "127.0.0.1"
    with pytest.raises(ValueError, match="PROMPTWORLD_KEY"):
        PromptWorldHTTPServer(cave=agent, port=39991, host="0.0.0.0")
    with pytest.raises(ValueError, match="at least 16"):
        PromptWorldHTTPServer(cave=agent, port=39991, host="0.0.0.0", key="short")
    assert access.must_have_a_key("0.0.0.0", KEY) is None


def test_another_websites_page_is_refused_on_this_machine(client):
    theirs = {"Origin": "https://elsewhere.example"}
    assert client.post("/api/chat", json={"message": "x"}, headers=theirs).status_code == 403
    assert client.get("/api/files/tree", headers={"Host": "rebound.example"}).status_code == 403
    assert client.get("/api/health", headers={"Origin": "http://localhost:3858"}).status_code == 200


def test_opened_wider_every_route_asks_the_key_cave_s_own_among_them(agent):
    from fastapi.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect

    app = PromptWorldHTTPServer(cave=agent, port=39991, host="0.0.0.0", key=KEY).app
    with_none = TestClient(app, base_url="http://box.example")
    for method, path in (("GET", "/"), ("GET", "/api/health"), ("GET", "/api/files/tree"), ("POST", "/api/chat"),
                         ("POST", "/input"), ("POST", "/command"), ("POST", "/self/inject"), ("GET", "/assets/x.js")):
        assert with_none.request(method, path, json={} if method == "POST" else None).status_code == 401, path
    assert with_none.get("/api/health?key=another-key-0123456789").status_code == 401
    for path in ("/ws", "/ws/terminal"):
        with pytest.raises(WebSocketDisconnect):
            with with_none.websocket_connect(path):
                pass
    assert with_none.get("/api/health", headers={access.HEADER: KEY}).status_code == 200

    page = TestClient(app, base_url="http://box.example")
    opened = page.get(f"/?key={KEY}", follow_redirects=False)
    assert opened.status_code == 303 and opened.headers["location"] == "/" and "SameSite=Strict" in opened.headers["set-cookie"]
    assert page.get("/api/health").status_code == 200          # the cookie gives it from now on
    with page.websocket_connect("/ws", headers={"Cookie": opened.headers["set-cookie"].split(";")[0]}):
        pass


def test_the_key_is_out_of_the_address_before_it_can_be_logged():
    import asyncio

    seen = []

    async def app(scope, receive, send):
        seen.append(scope)

    async def none(*_):
        return None
    for query, right in ((f"a=1&key={KEY}&b=2", True), ("key=a-wrong-one-0123456789", False)):
        scope = {"type": "http", "path": "/api/health", "headers": [], "query_string": query.encode()}
        asyncio.run(access.AsksTheKey(app, KEY)(scope, none, none))
        assert b"key" not in scope["query_string"]     # the table the server's log reads, whoever asked
        assert bool(seen) is True
    assert len(seen) == 1 and seen[0]["query_string"] == b"a=1&b=2"


def test_a_message_reaches_the_agent_it_was_sent_to_and_the_page(client, model, instance):
    said = client.post("/api/chat", json={"message": "hello"}).json()
    assert said["reply"] == "heard: hello" and said["ok"] is True and model.turns[-1].options.cwd == str(instance.resolve())
    said = client.post("/api/gym/skill", json={"request": "a skill"}).json()
    assert said["ok"] and model.turns[-1].options.cwd.endswith("promptgym/skill")
    assert client.post("/api/gym/none", json={"request": "x"}).status_code == 404
    assert client.post("/api/chat", json={}).status_code == 400
    roster = client.get("/api/agents").json()["agents"]
    assert roster[0]["alias"] == "ceo" and roster[0]["lead"] and len(roster) == 9
    assert [a["alias"] for a in roster if not a["auto_research"]] == ["team"]
    assert all((instance / a["prompt"]).is_file() for a in roster)


def test_a_conversation_is_begun_left_and_taken_up_again(client, model, instance):
    client.post("/api/chat", json={"message": "the first"})
    first = client.get("/api/conversations/ceo").json()["conversations"][0]
    client.post("/api/conversations/ceo/new")
    client.post("/api/chat", json={"message": "the second"})
    assert [c["title"] for c in client.get("/api/conversations/ceo").json()["conversations"]] == ["the second", "the first"]
    assert client.post("/api/conversations/ceo/active", json={"id": first["id"]}).json()["active"]["title"] == "the first"
    client.post("/api/chat", json={"message": "more of the first"})
    assert model.turns[-1].options.resume == first["session_id"]
    assert client.get("/api/conversations/none").status_code == 404
    client.post("/api/gym/skill", json={"request": "a skill"})
    kept = json.loads((instance / ".promptworld" / "convos.json").read_text())   # every agent's, in the one data folder
    assert {"ceo", "skill"} <= set(json.dumps(kept).replace('"', " ").split())


def test_the_workbench_never_leaves_the_workspace(client, instance, tmp_path):
    (tmp_path / "secret").write_text("no")
    (instance / "out").symlink_to(tmp_path)
    for path in ("../secret", "/etc/passwd", "promptgym/../../secret", "out/secret"):
        assert client.get("/api/files/read", params={"path": path}).status_code == 403, path
        assert client.put("/api/files/write", json={"path": path, "content": "x"}).status_code == 403, path
    assert (tmp_path / "secret").read_text() == "no"
    assert client.put("/api/files/write", json={"path": "a/b.txt", "content": "yes"}).json()["bytes"] == 3
    assert client.post("/api/files/rename", json={"from": "a/b.txt", "to": "a/c.txt"}).status_code == 200
    assert client.get("/api/files/read", params={"path": "a/c.txt"}).json()["content"] == "yes"
    assert client.delete("/api/files/delete", params={"path": "."}).status_code == 403


def test_a_layout_is_kept_by_name_in_its_order(client):
    windows = [{"alias": "mcp", "label": "the server", "color": "#112233"}, {"alias": "ceo", "label": "", "color": "#445566"}]
    assert client.put("/api/group-templates", json={"name": "pair", "agents": windows}).status_code == 200
    kept = client.get("/api/group-templates").json()["templates"]
    assert [(t["name"], t["agents"]) for t in kept] == [("pair", windows)]
    assert client.put("/api/group-templates", json={"name": " ", "agents": windows}).status_code == 400
    client.delete("/api/group-templates", params={"name": "pair"})
    assert client.get("/api/group-templates").json()["templates"] == []


def test_a_new_file_never_takes_the_place_of_one_that_is_there(client, instance):
    before = (instance / "promptgym/skill/CLAUDE.md").read_text()
    new = lambda path: client.put("/api/files/write", json={"path": path, "content": "", "new": True}).status_code  # noqa: E731
    assert new("promptgym/skill/CLAUDE.md") == 409 and new("promptgym") in (400, 409)
    assert (instance / "promptgym/skill/CLAUDE.md").read_text() == before and before
    assert new("promptgym/skill/notes.md") == 200


def test_a_save_never_goes_over_what_another_wrote_meanwhile(client, instance):
    file = instance / "promptgym/skill/CLAUDE.md"
    was = client.get("/api/files/read", params={"path": "promptgym/skill/CLAUDE.md"}).json()["content"]
    save = lambda text, was: client.put("/api/files/write", json={"path": "promptgym/skill/CLAUDE.md", "content": text, "was": was}).status_code  # noqa: E731
    assert save("mine", was) == 200 and save("mine again", "mine") == 200
    file.write_bytes(b"one\r\ntwo\r\n")                      # a file with Windows line endings is nobody's change
    read = client.get("/api/files/read", params={"path": "promptgym/skill/CLAUDE.md"}).json()["content"]
    assert save(read + "three\r\n", read) == 200 and file.read_bytes() == b"one\r\ntwo\r\nthree\r\n"
    assert save("mine again", read + "three\r\n") == 200
    file.write_text("by the agent's own tools")
    assert save("over it", "mine again") == 409 and file.read_text() == "by the agent's own tools"


def test_a_link_is_moved_and_deleted_itself_and_never_what_it_leads_to(client, instance):
    (instance / "kept").mkdir()
    (instance / "kept" / "x").write_text("yes")
    (instance / "way").symlink_to(instance / "kept")
    assert client.post("/api/files/rename", json={"from": "way", "to": "road"}).status_code == 200
    assert (instance / "road").is_symlink() and (instance / "kept" / "x").read_text() == "yes"
    assert client.delete("/api/files/delete", params={"path": "road"}).status_code == 200
    assert not (instance / "road").is_symlink() and (instance / "kept" / "x").read_text() == "yes"


def test_a_name_and_a_picture_of_the_users_stand_over_the_rosters(client):
    assert client.get("/api/agents/skill/profile").json()["display_name"] == "Skillwizard"
    assert client.get("/api/agents/skill/avatar").status_code == 200
    dot = "data:image/png;base64,iVBORw0KGgo="
    mine = client.put("/api/agents/skill/profile", json={"display_name": "Ada", "avatar": dot}).json()
    assert mine["display_name"] == "Ada" and "?v=" in mine["avatar"]
    assert client.put("/api/agents/skill/profile", json={"display_name": None, "avatar": None}).json()["display_name"] == "Skillwizard"
    assert client.put("/api/agents/skill/profile", json={"avatar": "data:text/html;base64,eA=="}).status_code == 400


def test_a_schedule_the_clock_would_never_fire_or_never_stop_counting_is_refused(client):
    for schedule in ("every:x", "every:", "daily", "* * *", "99 3 * * *"):
        answer = client.post("/api/automations", json={"name": "a", "prompt": "p", "schedule": schedule})
        assert answer.status_code == 400, schedule
    assert jobs.normalize_schedule("every:0") == "every:10"
    assert jobs.normalize_schedule("0 3 * * *") == "0 3 * * *"


def test_a_job_asks_for_a_turn_with_the_key_and_keeps_neither_key_nor_address(client, agent, model, monkeypatch):
    made = client.post("/api/automations", json={"name": "daily", "prompt": "look round", "alias": "skill", "interval_seconds": 60})
    assert made.json()["automation"]["schedule"] == "every:60"
    kept = (agent.automation_registry._dir / "daily.json").read_text()
    assert "127.0.0.1" not in kept and '"route": "/api/gym/skill"' in kept
    asked = []

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b""

    monkeypatch.setenv("PROMPTWORLD_KEY", KEY)
    monkeypatch.setattr(jobs.urllib.request, "urlopen", lambda request, timeout: asked.append(request) or Answer())
    client.post("/api/automations/daily/fire")
    for _ in range(100):
        if asked:
            break
        time.sleep(0.01)
    assert asked[0].full_url == "http://127.0.0.1:39991/api/gym/skill" and asked[0].headers["X-promptworld-key"] == KEY
    assert json.loads(asked[0].data)["request"] == "look round"
    assert client.get("/api/automations/view", params={"days": 1}).json()["events"]
    assert client.delete("/api/automations/daily").json()["deleted"] and not (agent.automation_registry._dir / "daily.json").exists()


def test_a_job_whose_last_turn_has_not_ended_is_passed_over(monkeypatch):
    ends, asked = threading.Event(), []

    def slow(request, timeout):
        asked.append(request)
        ends.wait(5)
        raise OSError("over")
    monkeypatch.setenv("PROMPTWORLD_URL", "http://127.0.0.1:39991")
    monkeypatch.setattr(jobs.urllib.request, "urlopen", slow)
    fire = lambda name: jobs.fire_agent_turn(route="/api/chat", prompt="look", alias="ceo", name=name)["status"]  # noqa: E731
    assert [fire("a"), fire("a"), fire("b"), fire("a")] == ["dispatched", "passed over", "dispatched", "passed over"]
    ends.set()
    for _ in range(200):
        if not jobs._WAITING:
            break
        time.sleep(0.01)
    assert fire("a") == "dispatched" and len(asked) <= 3


def test_a_heartbeat_is_off_until_it_is_set(client):
    assert client.get("/api/heartbeat/ceo").json()["enabled"] is False
    client.put("/api/heartbeat/ceo", json={"enabled": True, "interval_seconds": 120, "prompt": "report"})
    beat = client.get("/api/heartbeat/ceo").json()
    assert (beat["enabled"], beat["interval_seconds"], beat["prompt"]) == (True, 120, "report")


def test_research_leaves_a_paper_and_a_failed_turn_leaves_none(client, model):
    spec = client.post("/api/gym-specs", json={"title": "Can it fly?", "body": "a skill", "owner_alias": "ceo", "assigned_agent": "skill"}).json()
    done = client.post(f"/api/gym-specs/{spec['id']}/research").json()
    assert done["paper_added"] and "Can it fly?" in done["spec"]["papers"][0]["body"]

    def down(prompt):
        raise RuntimeError("no provider")

    model.answer = down
    failed = client.post(f"/api/gym-specs/{spec['id']}/research").json()
    assert "no provider" in failed["failed"] and len(failed["spec"]["papers"]) == 1
    team = client.post("/api/gym-specs", json={"title": "t", "owner_alias": "ceo", "assigned_agent": "team"}).json()
    assert "skipped" in client.post(f"/api/gym-specs/{team['id']}/research").json()
    assert client.post(f"/api/gym-specs/{team['id']}/schedule", json={}).status_code == 400
    assert client.post(f"/api/gym-specs/{spec['id']}/schedule", json={"schedule": "every:3600"}).json()["automation"]["name"] == f"gym-{spec['id']}"
    assert client.post(f"/api/gym-specs/{spec['id']}/schedule/stop").json()["spec"]["schedule"] is None


def test_records_changed_at_once_are_all_kept_and_a_broken_file_is_not_written_over(instance):
    from server import gym_specs

    path = gym_specs.specs_path()
    spec = gym_specs.create_spec(path, "t", "", "ceo")
    threads = [threading.Thread(target=gym_specs.add_observation, args=(path, spec["id"], str(n))) for n in range(40)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(gym_specs.get_spec(path, spec["id"])["observations"]) == 40
    path.write_text("{broken")
    with pytest.raises(ValueError, match="cannot be read"):
        gym_specs.create_spec(path, "u", "", "ceo")
    assert path.read_text() == "{broken"


def test_a_team_s_run_is_shown_as_cave_teams_tells_it():
    run = [{"kind": "team", "team_id": "x-1", "data": {"leader": "lead", "members": ["a", "b"], "task": "do"}},
           {"kind": "dispatch", "data": {"to": "a", "prompt": "go"}}, {"kind": "response", "data": {"frm": "a", "text": "went"}},
           {"kind": "report", "data": {"text": "all done"}}]
    shown = [s for e in run for s in cave_teams_bridge.map_event(e)]
    text = "".join(ev["message"]["content"][0]["text"] for _, ev in shown if ev["type"] == "assistant")
    assert all(word in text for word in ("lead leads a, b", "a ◄ go", "a: went", "all done"))
    assert [ev["type"] for _, ev in shown].count("result") == 1 and {w for w, _ in shown} == {"cave_team"}
    assert cave_teams_bridge.map_event({"kind": "unheard-of"}) == []


def test_live_the_page_is_told_and_the_terminal_ends_with_its_page(agent, model):
    """On a real port, since a socket's events cross from a worker's thread to the server's loop."""
    import httpx
    import psutil
    import uvicorn
    from websockets.sync.client import connect

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    served = uvicorn.Server(uvicorn.Config(PromptWorldHTTPServer(cave=agent, port=port).app, port=port, log_level="error", lifespan="off"))
    thread = threading.Thread(target=served.run, daemon=True)
    thread.start()
    while not served.started:
        time.sleep(0.02)
    try:
        with connect(f"ws://127.0.0.1:{port}/ws") as page:
            httpx.post(f"http://127.0.0.1:{port}/api/gym/skill", json={"request": "hi"})
            told = [json.loads(page.recv(timeout=5)) for _ in range(3)]
            assert {m["alias"] for m in told} == {"skill"}
            assert [m["event"]["type"] for m in told] == ["asked", "assistant", "result"]
        before = {p.pid for p in psutil.Process().children()}
        with connect(f"ws://127.0.0.1:{port}/ws/terminal") as terminal:
            terminal.send('{"type":"resize","cols":90,"rows":30}')
            terminal.send("echo $((40+2))-ok; stty size; echo in-$(basename $(pwd -P))\n")
            text = ""
            while "42-ok" not in text or "30 90" not in text or "in-instance" not in text:
                text += terminal.recv(timeout=10)
            assert {p.pid for p in psutil.Process().children()} - before
        for _ in range(200):
            if not {p.pid for p in psutil.Process().children()} - before:
                break
            time.sleep(0.05)
        assert not {p.pid for p in psutil.Process().children()} - before
    finally:
        served.should_exit = True
        thread.join(timeout=5)
