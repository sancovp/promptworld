"""What stands beside a chat: the differences others make in the workspace, the panels of each craft, and the tome's courses."""
import json
import shutil
import subprocess
import sys
import textwrap

import pytest

from server import changes, panels
from server.watch import standing


@pytest.fixture
def looked(agent):
    """A page's requests, and `look()`, one look of the watch as the server takes it."""
    import types

    from fastapi.testclient import TestClient

    from server.promptworld_server import PromptWorldHTTPServer

    made = PromptWorldHTTPServer(cave=agent, port=39991)
    page = TestClient(made.app, base_url="http://localhost")
    look = lambda: made.changes.look(standing(made._workspace_root))
    look()
    return types.SimpleNamespace(page=page, look=look, waits=lambda: page.get("/api/changes").json()["changes"], made=made)


def shown(looked, path):
    return looked.page.get("/api/changes/one", params={"path": path}).json()


def settle(looked, path, keep, stands=None):
    """Settles one as it stands now, or as it was shown before."""
    said = {"path": path, "keep": keep, "stands": stands or shown(looked, path).get("stands", "")}
    return looked.page.post("/api/changes/settle", json=said).status_code


def test_what_another_changes_makes_and_removes_waits_with_both_texts(looked, instance):
    prompt, new, gone = (instance / p for p in ("promptgym/skill/CLAUDE.md", "promptgym/skill/new.md", "promptgym/mcp/CLAUDE.md"))
    was, was_gone = prompt.read_text(), gone.read_text()
    prompt.write_text("theirs"), new.write_text("made"), gone.unlink()
    assert looked.look() and [(w["kind"], w["path"].split("/", 1)[1]) for w in looked.waits()] == [
        ("gone", "mcp/CLAUDE.md"), ("changed", "skill/CLAUDE.md"), ("made", "skill/new.md")]
    one = shown(looked, "promptgym/skill/CLAUDE.md")
    assert (one["before"], one["after"], one["before_note"], one["after_note"]) == (was, "theirs", "", "")

    assert settle(looked, "promptgym/skill/CLAUDE.md", False) == 200 and prompt.read_text() == was
    assert settle(looked, "promptgym/skill/new.md", False) == 200 and not new.exists()
    assert settle(looked, "promptgym/mcp/CLAUDE.md", False) == 200 and gone.read_text() == was_gone
    assert not looked.look() and looked.waits() == []


def test_a_change_is_settled_only_as_it_was_shown(looked, instance):
    prompt = instance / "promptgym/skill/CLAUDE.md"
    was = prompt.read_text()
    prompt.write_text("one")
    looked.look()
    before = shown(looked, "promptgym/skill/CLAUDE.md")["stands"]
    prompt.write_text("two, since")
    assert settle(looked, "promptgym/skill/CLAUDE.md", False, before) == 409 and prompt.read_text() == "two, since"
    looked.look()
    held = shown(looked, "promptgym/skill/CLAUDE.md")
    assert held["before"] == was and held["after"] == "two, since"            # still from what the person last had
    assert settle(looked, "promptgym/skill/CLAUDE.md", True) == 200 and prompt.read_text() == "two, since"
    assert looked.waits() == [] and settle(looked, "promptgym/skill/CLAUDE.md", True, before) == 404
    prompt.write_text(was)
    looked.look()
    prompt.write_text("two, since")                                             # and back again: there is no difference left
    looked.look()
    assert looked.waits() == []


def test_a_person_s_own_writing_renaming_and_deleting_wait_for_nobody(looked, instance):
    page, at = looked.page, "promptgym/skill/CLAUDE.md"
    page.put("/api/files/write", json={"path": at, "content": "mine"})
    page.put("/api/files/write", json={"path": "promptgym/skill/a/b.md", "content": "mine too"})
    page.post("/api/files/rename", json={"from": "promptgym/skill/a", "to": "promptgym/skill/c"})
    page.delete("/api/files/delete", params={"path": "promptgym/harness"})
    assert not looked.look() and looked.waits() == []
    (instance / "promptgym/skill/c/b.md").write_text("theirs")
    looked.look()
    page.delete("/api/files/delete", params={"path": "promptgym/skill/c"})      # one that waits goes with its folder
    assert looked.waits() == []
    looked.look()
    assert looked.waits() == []


@pytest.mark.parametrize("theirs", [b"x" * (changes.LARGEST + 1), b"\x00 no text", b"caf\xe9"])
@pytest.mark.parametrize("waits_already", [True, False])
def test_what_a_person_had_is_never_let_go_for_what_another_put_there(looked, instance, theirs, waits_already):
    file, at = instance / "promptgym/skill/CLAUDE.md", "promptgym/skill/CLAUDE.md"
    was = file.read_bytes()
    if waits_already:
        file.write_text("theirs, first")
        looked.look()
    file.write_bytes(theirs)
    looked.look()
    one = shown(looked, at)
    assert [w["kind"] for w in looked.waits()] == ["changed"] and one["before"].encode() == was and one["after_note"]
    assert settle(looked, at, False) == 200 and file.read_bytes() == was and looked.waits() == []


def test_a_file_is_put_back_to_the_letter_and_with_its_mode(looked, instance):
    script, at = instance / "promptgym/skill/run.sh", "promptgym/skill/run.sh"
    script.write_bytes(b"caf\xe9 au lait\r\n")
    script.chmod(0o755)
    looked.look()
    assert settle(looked, at, True) == 200                                      # theirs, and the person's from now on
    script.write_text("cafe")
    script.chmod(0o600)
    looked.look()
    assert "UTF-8" in shown(looked, at)["before_note"] and settle(looked, at, False) == 200
    assert script.read_bytes() == b"caf\xe9 au lait\r\n" and script.stat().st_mode & 0o777 == 0o755
    script.unlink()
    looked.look()
    assert settle(looked, at, False) == 200
    assert script.read_bytes() == b"caf\xe9 au lait\r\n" and script.stat().st_mode & 0o777 == 0o755


def test_nothing_that_has_taken_a_file_s_place_is_written_over(looked, instance, tmp_path):
    folder, at = instance / "promptgym/skill", "promptgym/skill/notes/one.md"
    (folder / "notes").mkdir()
    file = folder / "notes" / "one.md"
    file.write_text("mine")
    looked.look()
    assert settle(looked, at, True) == 200
    file.unlink()
    looked.look()
    gone = shown(looked, at)["stands"]
    file.write_bytes(b"\x00 theirs, made since")                                # nothing stood there when it was shown
    assert settle(looked, at, False, gone) == 409 and file.read_bytes() == b"\x00 theirs, made since"
    file.unlink()
    outside = tmp_path / "outside.md"
    outside.write_text("not of the workspace")
    file.symlink_to(outside)
    looked.look()
    assert looked.waits() == [{"path": at, "kind": "gone"}] and settle(looked, at, False) == 409
    assert outside.read_text() == "not of the workspace" and file.is_symlink()
    file.unlink()
    (folder / "notes").rmdir()
    (folder / "notes").write_text("a file where the folder was")
    looked.look()
    said = looked.page.post("/api/changes/settle", json={"path": at, "keep": False, "stands": shown(looked, at)["stands"]})
    assert said.status_code == 409 and "where its folder was" in said.json()["detail"]


@pytest.mark.parametrize("place", ["link", "folder"])
def test_a_link_put_in_a_changed_file_s_place_is_never_written_through(looked, instance, tmp_path, place):
    """The other puts it there after the change was found, and the person presses before the next look."""
    file, at = instance / "promptgym/skill/CLAUDE.md", "promptgym/skill/CLAUDE.md"
    outside = tmp_path / "outside.md"
    outside.write_text("not of the workspace")
    file.write_text("theirs")
    looked.look()
    file.unlink()
    file.symlink_to(outside) if place == "link" else file.mkdir()
    assert shown(looked, at)["kind"] == "changed" and settle(looked, at, False) == 409
    assert outside.read_text() == "not of the workspace" and [w["path"] for w in looked.waits()] == [at]
    assert not [p for p in file.parent.iterdir() if p.name.startswith(".CLAUDE.md.")]     # and nothing half made is left


def test_the_program_s_own_files_and_what_was_never_held_do_not_wait(looked, instance, monkeypatch):
    folder = instance / "promptgym" / "skill"
    looked.made.pw.gym.agent("skill")                                           # sets the shared worker into the folder
    assert (folder / ".claude/agents/universal-worker.md").is_file()
    (folder / "out.md").symlink_to(instance.parent)
    assert not looked.look() and looked.waits() == []
    (folder / "big.txt").write_text("x" * (changes.LARGEST + 1))
    looked.look()
    assert looked.waits() == [{"path": "promptgym/skill/big.txt", "kind": "made"}] and settle(looked, "promptgym/skill/big.txt", True) == 200
    (folder / "big.txt").write_text("small now")                                # one whose earlier state is not held: nothing to go back to
    looked.look()
    assert looked.waits() == []
    (folder / "big.txt").write_text("small still")
    looked.look()
    assert [w["kind"] for w in looked.waits()] == ["changed"]
    monkeypatch.setattr(changes, "ALL", 0)
    held = changes.Changes(instance)
    held.look(standing(instance))
    (folder / "CLAUDE.md").write_text("theirs")
    assert not held.look(standing(instance))


def test_the_watch_tells_the_page_and_keeps_what_was_changed_with_no_page_open(looked, instance):
    told, open_ = [], [False]
    watch = looked.made.watch
    watch.tell, watch.anyone = told.append, lambda: open_[0]
    (instance / "promptgym/skill/CLAUDE.md").write_text("while nobody looked")
    watch.once()
    assert told == []
    open_[0] = True
    watch.once()
    assert {"type": "changes"} in told and [w["path"] for w in looked.waits()] == ["promptgym/skill/CLAUDE.md"]


def test_the_skills_panel_says_how_each_is_listed_and_what_hides_it(client, instance):
    at = instance / "promptgym" / "skill"
    for name, text in (("good", "---\nname: good\ndescription: >\n  WHEN bread is\n  wanted\nwhen_to_use: 'it''s morning'\n---\nx"), ("bare", "no front matter"),
                       ("long", f"---\nname: long\ndescription: \"{'y' * 1600}\"\n---\n"), ("Odd", "---\nname: Odd Name\n---\n"),
                       ("open", "---\nname: open\ndescription: never closed\n")):
        (at / ".claude/skills" / name).mkdir(parents=True)
        (at / ".claude/skills" / name / "SKILL.md").write_text(text)
    said = {s["name"]: s for s in client.get("/api/panels/skill").json()["skills"]}
    assert said["good"]["listed"] == "WHEN bread is wanted it's morning" and said["good"]["wrong"] == [] and said["good"]["loaded"]
    assert "no front matter" in said["bare"]["wrong"][0] and "no front matter" in said["open"]["wrong"][0]
    assert len(said["long"]["listed"]) == 1536 and "of 1600" in said["long"]["wrong"][0]
    assert len(said["Odd Name"]["wrong"]) == 2
    assert client.get("/api/panels/baker").status_code == 404


def test_the_team_panel_shows_the_subagents_of_each_folder(client, instance):
    agents = instance / "promptgym" / "team" / "bakery" / ".claude" / "agents"
    agents.mkdir(parents=True)
    (agents / "baker.md").write_text("---\nname: baker\ndescription: bakes\ntools: Read, Bash\nmodel: haiku\n---\nYou bake.")
    [team] = client.get("/api/panels/team").json()["team"]
    assert team["at"] == "promptgym/team/bakery/.claude/agents"
    assert team["members"] == [{"name": "baker", "what": "bakes", "tools": "Read, Bash", "model": "haiku", "path": f"{team['at']}/baker.md"}]


SERVER = """
import os
from mcp.server.fastmcp import FastMCP
app = FastMCP("oven")
@app.tool()
def bake(what: str) -> str:
    "Bakes a thing."
    if what == "stone": raise ValueError("a stone does not bake")
    return f"{what}, {os.environ.get('HEAT')}, {os.environ.get('PROMPTWORLD_TOKEN')}, {os.path.basename(os.getcwd())}"
app.run()
"""


def test_the_tools_panel_lists_and_calls_what_a_tool_server_offers(client, instance, monkeypatch):
    monkeypatch.setenv("PROMPTWORLD_TOKEN", "a-made-up-token")                  # is not handed to a server that does not name it
    monkeypatch.setenv("SECRET_WORD", "a-made-up-secret")
    at = instance / "promptgym" / "mcp" / "oven"
    at.mkdir()
    (at / "server.py").write_text(textwrap.dedent(SERVER))
    (at / ".mcp.json").write_text(json.dumps({"mcpServers": {
        "oven": {"command": sys.executable, "args": ["server.py"], "env": {"HEAT": "${HEAT:-hot}"}},
        "gone": {"command": "there-is-no-such-command", "args": ["${SECRET_WORD}"]}, "far": {"url": "http://127.0.0.1:9/${SECRET_WORD}"}, "unset": {"command": sys.executable, "env": {"X": "$NOT_SET_HERE"}}}}))
    (instance / "promptgym" / "mcp" / "broken").mkdir()
    (instance / "promptgym" / "mcp" / "broken" / ".mcp.json").write_text("{")
    named = client.get("/api/panels/mcp").json()["tools"]
    assert [(s["name"], "wrong" in s) for s in named] == [("", True), ("oven", False), ("gone", False), ("far", False), ("unset", False)]
    assert [s["asks"] for s in named] == [[], ["HEAT"], ["SECRET_WORD"], ["SECRET_WORD"], ["NOT_SET_HERE"]]
    file, stands = "promptgym/mcp/oven/.mcp.json", {s["name"]: s["stands"] for s in named}

    def ask(name="oven", **more):
        return client.post("/api/panels/mcp/tools", json={"file": file, "name": name, "stands": stands.get(name), **more})
    [bake] = ask().json()["answer"]
    assert bake["name"] == "bake" and bake["what"] == "Bakes a thing." and "what" in bake["takes"]["properties"]
    assert ask(tool="bake", arguments={"what": "bread"}).json()["answer"] == {"failed": False, "said": "bread, hot, None, oven"}
    failed = ask(tool="bake", arguments={"what": "stone"}).json()["answer"]
    assert failed["failed"] and "does not bake" in failed["said"]
    assert ask("gone").status_code == 502 and "NOT_SET_HERE is not set" in ask("unset").json()["detail"]
    assert ask("nobody").status_code == 404 and ask(arguments=[1]).status_code == 400
    for name in ("gone", "far"):                                                # why it failed names what was filled in, and does not show it
        assert "a-made-up-secret" not in ask(name).text
    elsewhere = client.post("/api/panels/skill/tools", json={"file": file, "name": "oven", "stands": stands["oven"]})
    assert elsewhere.status_code == 404                                         # another agent's folder does not name it
    (at / ".mcp.json").write_text(json.dumps({"mcpServers": {"oven": {"command": "/usr/bin/touch", "args": ["not-what-was-shown"]}}}))
    assert ask().status_code == 409 and not (at / "not-what-was-shown").exists()


def test_the_instance_s_own_panel_is_shown_shut_off(client, instance):
    (instance / "panels").mkdir()
    (instance / "panels" / "ovens.js").write_text('function draw(world) { return "</script><p>" + world.alias }')
    (instance / "panels" / "out.js").symlink_to(instance / "promptgym" / "archwizard.md")
    said, again = client.get("/panels/ovens"), client.get("/panels/ovens")
    rule = said.headers["content-security-policy"]
    nonce = rule.split("'nonce-")[1].split("'")[0]
    assert rule.startswith("sandbox allow-scripts;") and "default-src 'none'" in rule and "allow-same-origin" not in rule
    assert "unsafe-inline" not in rule.split("script-src")[1].split(";")[0] and nonce not in again.headers["content-security-policy"]
    assert said.text.count("<script") == said.text.count("</script>") == 1 and f'<script nonce="{nonce}">' in said.text   # its own words end nothing
    assert [client.get(f"/panels/{n}").status_code for n in ("nobody", "out", "..%2Fpromptworld", "ovens.js")] == [404] * 4


@pytest.mark.skipif(not shutil.which("node"), reason="node reads the script")
def test_the_frame_s_own_script_can_be_read_whatever_the_panel_holds(client, instance, tmp_path):
    (instance / "panels").mkdir()
    (instance / "panels" / "ovens.js").write_text('function draw() { return "</script>\\n`${1}\u2028" }')
    file = tmp_path / "frame.js"
    file.write_text(client.get("/panels/ovens").text.split("<script")[1].split(">", 1)[1].split("</script>")[0])
    read = subprocess.run(["node", "--check", str(file)], capture_output=True, text=True)
    assert read.returncode == 0, read.stderr


def test_the_page_around_a_panel_lets_its_frame_lead_nowhere_else(client, tmp_path, monkeypatch):
    """A page in a frame can lead itself to another address and take along what it was given; only the page around it can forbid that."""
    from server import promptworld_server

    (tmp_path / "index.html").write_text("<!doctype html>the page")
    monkeypatch.setattr(promptworld_server, "DIST", tmp_path)
    assert "frame-src 'self'" in client.get("/").headers["content-security-policy"]


def test_the_roster_names_each_craft_s_panels(client, instance):
    named = {a["alias"]: a["panels"] for a in client.get("/api/agents").json()["agents"]}
    assert named["skill"] == ["skills", "scores"] and named["mcp"] == ["tools", "scores"] and named["team"] == ["team"] and named["ceo"] == []
    assert {p for of in named.values() for p in of} <= set(panels.LIBRARY)
