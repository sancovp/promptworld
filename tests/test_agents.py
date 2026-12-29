"""The agents: what a turn is given, that turns keep their order and their conversation, and who is on the roster."""
import asyncio
import json
import threading
import time
from pathlib import Path

import pytest

import p_main_agent as runner
from p_main_agent import ClaudePMainAgent, from_above, with_imports
from promptgym import PromptGym


def an_agent(folder: Path, **more) -> ClaudePMainAgent:
    folder.mkdir(exist_ok=True)
    return ClaudePMainAgent("t1", cwd=str(folder), registry_path=str(folder / "convos.json"), plugins=[], **more)


def test_a_new_agent_object_goes_on_in_the_same_conversation(model, tmp_path):
    first = an_agent(tmp_path / "a")
    first.send_and_wait("one")
    again = an_agent(tmp_path / "a")
    again.send_and_wait("two")
    assert model.turns[0].options.resume is None
    assert model.turns[1].options.resume == first.session_id == again.session_id


def test_a_session_claude_code_no_longer_has_begins_anew_and_nothing_else_does(model, home, tmp_path):
    agent = an_agent(tmp_path / "a")
    agent.send_and_wait("one")
    held = agent.session_id

    def down(prompt):
        raise RuntimeError("the network is down")

    model.answer = down
    assert "network is down" in agent.send_and_wait("two") and agent.last_turn_ok is False
    assert len(model.turns) == 2 and agent.session_id == held   # one failed turn is one turn, the conversation kept

    next((home / ".claude").rglob("*.jsonl")).unlink()
    model.answer = lambda prompt: "back"
    agent.send_and_wait("three")
    assert model.turns[-1].options.resume is None and agent.session_id != held


def test_a_turn_that_fails_or_takes_too_long_ends_with_a_result_that_says_why(model, tmp_path):
    agent, events = an_agent(tmp_path / "a", max_wait_seconds=0.2), []

    async def long():
        await asyncio.sleep(5)

    model.answer = lambda prompt: long()
    text = agent.send_and_wait("wait", on_event=events.append)
    assert events[-1]["type"] == "result" and events[-1]["is_error"] and events[-1]["result"] == text and "0.2" in text


def test_a_first_turn_that_runs_out_of_time_keeps_its_session(model, tmp_path, monkeypatch):
    import asyncio

    async def query(*, prompt, options):
        yield runner.SystemMessage(subtype="init", data={"session_id": "s-1"})
        await asyncio.sleep(5)
    monkeypatch.setattr(runner, "query", query)
    agent = an_agent(tmp_path / "a", max_wait_seconds=0.1)
    assert agent.turn("long")[1] is False
    assert agent.registry.active_conversation(agent.alias)["session_id"] == "s-1"


def test_two_turns_asked_for_at_once_are_had_one_after_the_other(model, tmp_path):
    agent, at_work, most = an_agent(tmp_path / "a"), [], []

    async def slowly(prompt):
        at_work.append(prompt)
        most.append(len(at_work))
        await asyncio.sleep(0.1)
        at_work.remove(prompt)
        return prompt

    model.answer = slowly
    said = {}
    threads = [threading.Thread(target=lambda p=p: said.update({p: agent.send_and_wait(p)})) for p in ("a", "b", "c")]
    [t.start() for t in threads]
    time.sleep(0.05)
    assert agent.busy
    [t.join() for t in threads]
    assert max(most) == 1 and said == {"a": "a", "b": "b", "c": "c"} and not agent.busy
    assert len({t.options.resume for t in model.turns}) == 2   # none for the first, the same for the others


def test_a_turn_ends_in_the_conversation_it_began_in(model, tmp_path):
    agent = an_agent(tmp_path / "a")
    agent.send_and_wait("the old one")
    old = agent.registry.active_conversation(agent.alias)
    model.answer = lambda prompt: agent.registry.new_conversation(agent.alias) and "answered"   # a new one begun meanwhile
    agent.send_and_wait("more of the old one")
    new = agent.registry.active_conversation(agent.alias)
    assert new["id"] != old["id"] and new["session_id"] is None and new["title"] is None
    model.answer = lambda prompt: "answered"
    agent.send_and_wait("the new one")
    assert model.turns[-1].options.resume is None


def test_a_turn_that_waited_goes_on_in_the_conversation_it_was_asked_in(model, tmp_path):
    agent = an_agent(tmp_path / "a")
    begun, ends = threading.Event(), threading.Event()

    async def slow(prompt):
        if prompt == "first":
            begun.set()
            while not ends.is_set():
                await asyncio.sleep(0.01)
        return "answered"
    model.answer = slow
    first = threading.Thread(target=agent.send_and_wait, args=("first",))
    first.start()
    begun.wait(5)
    second = threading.Thread(target=agent.send_and_wait, args=("second",))
    second.start()
    time.sleep(0.2)   # it has asked, and waits
    agent.registry.new_conversation(agent.alias)
    ends.set()
    first.join(5), second.join(5)
    old = next(c for c in agent.registry.list_conversations(agent.alias) if c["title"] == "first")
    assert model.turns[-1].prompt == "second" and model.turns[-1].options.resume == old["session_id"]
    assert agent.registry.active_conversation(agent.alias)["session_id"] is None


def test_what_a_turn_runs_on_is_the_settings_and_never_an_api_key(model, tmp_path, monkeypatch):
    agent = an_agent(tmp_path / "a")
    agent.send_and_wait("with no provider")
    assert model.turns[-1].options.env == {} and model.turns[-1].options.model is None
    monkeypatch.setenv("MINIMAX_API_KEY", "made-up")
    agent.send_and_wait("with one")
    options = model.turns[-1].options
    assert options.model.startswith("MiniMax-M4")
    assert options.env == {"ANTHROPIC_BASE_URL": "https://api.minimax.io/anthropic", "ANTHROPIC_AUTH_TOKEN": "made-up"}
    assert options.setting_sources == ["project"] and options.cwd == str(tmp_path / "a")
    assert json.loads(options.settings)["includeGitInstructions"] is False   # nor of the repository above
    left_out = json.loads(options.settings)["claudeMdExcludes"]   # what the folders above say is not the agent's
    above = tmp_path.resolve()
    assert str(above / "CLAUDE.md") in left_out and str(above / ".claude/rules/**") in left_out
    assert not [p for p in left_out if p.startswith(str(above / "a"))]


def test_the_roster_file_alone_says_who_the_wizards_are(instance, model):
    gym = PromptGym(instance / "promptgym")
    assert gym.types() == ["skill", "mcp", "harness", "operating_system", "prompt", "team", "cave_team", "workflow"]
    table = json.loads((gym.root / "agent_personas.json").read_text())
    table["baker"] = {"name": "Baker", "color": "#123456"}
    del table["mcp"]
    (gym.root / "agent_personas.json").write_text(json.dumps(table))
    assert "baker" not in gym.types()      # named, and no folder says who it is
    (gym.root / "baker").mkdir()
    (gym.root / "baker" / "CLAUDE.md").write_text("You bake.")
    assert "baker" in gym.types() and "mcp" not in gym.types()
    assert gym.run("baker", "bread")["reply"] == "heard: bread"
    assert model.turns[-1].options.cwd == str(gym.root / "baker")
    with pytest.raises(ValueError, match="no craft 'mcp'"):
        gym.agent("mcp")
    (gym.root / "agent_personas.json").write_text("[1")
    with pytest.raises(ValueError, match="not a roster"):
        gym.types()


def test_a_prompt_that_claude_code_does_not_expand_is_written_out_whole(instance, agent):
    lead = agent.main_agent.append_system_prompt
    subagent = (agent.lead_plugin / "agents" / "skill-specialist.md").read_text()
    worker = (instance / "promptgym" / "skill" / ".claude" / "agents" / "universal-worker.md")
    agent.gym.agent("skill")
    for text in (lead, subagent, worker.read_text()):
        assert "\n@" not in text and "doc-mirror" in text and "/home/" not in text
    assert "Wizards' Tower" in subagent and subagent.count("model: inherit") == 1
    assert {f.name for f in (agent.lead_plugin / "agents").glob("*.md")} == {f"{t}-specialist.md" for t in agent.gym.types()}
    assert (agent.lead_plugin / "skills" / "wield-the-tome" / "SKILL.md").is_file()


def test_the_base_prompt_says_what_holds_without_doc_mirror_s_plugin(instance):
    """It is loaded only where a person names it, so no part of the prompt may order an agent to its skills outright."""
    text = (instance / "promptgym" / "global-context.md").read_text()
    for part, without in (("core_loop", "Where it is not listed"), ("rules", "Where the plugin is loaded"),
                          ("pointers", "Where the plugin is not loaded"), ("reinforcement", "without the plugin")):
        said = text.split(f"<{part}>")[1].split(f"</{part}>")[0]
        assert "doc-mirror" in said and without in said, part
    for paragraph in text.split("<rules>")[1].split("</rules>")[0].split("\n\n"):
        assert "CLIs" not in paragraph or "Where the plugin is loaded" in paragraph


def test_a_start_clears_what_a_turn_left_and_no_file_of_a_person_s(tmp_path):
    from p_main_agent import clear_servers

    ours, theirs = '{"mcpServers": {"own": {"env": {"KEY": "x"}}}}', "a person's own"
    for name, text in (("a-turn-s-x1.json", ours), ("tmpab12_xyz.json", ours), ("tmpab12_xyz.txt", ours),
                       ("tmpqq12_xyz.json", theirs), ("tmp-notes.json", ours), ("my-servers.json", ours)):
        (tmp_path / name).write_text(text)
    (tmp_path / "a-turn-s-x2.json").symlink_to(tmp_path / "my-servers.json")
    (tmp_path / "a-turn-s-x3.json").mkdir()
    clear_servers(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "a-turn-s-x2.json", "a-turn-s-x3.json", "my-servers.json", "tmp-notes.json", "tmpab12_xyz.txt", "tmpqq12_xyz.json"]
    clear_servers(tmp_path / "not there")


def test_a_wizard_is_given_the_texts_it_shares_with_the_others(instance, model):
    """Claude Code follows no import that leads out of the folder, so what `CLAUDE.md` names above it is given beside it."""
    gym = PromptGym(instance / "promptgym")
    for craft in gym.types():
        gym.run(craft, "x")
        said = model.turns[-1].options.system_prompt["append"]
        for shared in ("global-context.md", "world-context.md"):
            assert with_imports(gym.root / shared).strip() in said, (craft, shared)
        assert (gym.agent_dir(craft) / "CLAUDE.md").read_text() not in said     # its own is Claude Code's to read
    assert not (gym.root / "CLAUDE.md").exists() and from_above(instance) == ""   # which would be given to every wizard


def test_an_old_claude_code_is_not_run_where_it_would_send_the_folders_above_along(model, tmp_path, monkeypatch):
    import settings

    old = tmp_path / "old"
    old.write_text("#!/bin/sh\necho 2.1.1\n")
    old.chmod(0o755)
    monkeypatch.setenv("PROMPTWORLD_CLAUDE", str(old))
    (tmp_path / "shop" / "inst").mkdir(parents=True)
    agent = an_agent(tmp_path / "shop" / "inst" / "wizard")
    assert agent.turn("nothing above") == ("heard: nothing above", True)
    (tmp_path / "shop" / "CLAUDE.md").write_text("the shop's own")     # two folders above
    said, ok = agent.turn("something above")
    assert not ok and "shop/CLAUDE.md" in said and len(model.turns) == 1    # Claude Code was not run at all
    (tmp_path / "shop" / "CLAUDE.md").unlink()
    (tmp_path / "shop" / ".git").mkdir()                                # whose commits and user's name it would send
    assert "shop/.git" in agent.turn("a repository above")[0] and len(model.turns) == 1
    old.write_text("#!/bin/sh\necho 2.1.78\n")
    settings._ANSWERED.clear()
    assert agent.turn("a newer one")[1]


def test_the_lead_s_skills_and_subagents_are_the_lead_s_alone(instance, model):
    from server.promptworld_agent import PromptWorldAgent

    old = instance / ".claude"                       # as an instance laid out before has it
    (old / "agents").mkdir(parents=True), (old / "skills").mkdir()
    (old / "agents" / "skill-specialist.md").write_text("## DIRECTORY CONSTRAINT (hard)\n")
    (old / "agents" / "my-specialist.md").write_text("a person's own")
    (old / "skills" / "wield-the-tome").symlink_to(instance / "skills" / "wield-the-tome")
    left = instance / ".promptworld" / "tool-servers" / "a-turn-s-x1.json"      # by a server ended in the middle of a turn
    left.parent.mkdir(parents=True)
    left.write_text("{}")
    mine = left.with_name("my-servers.json")
    mine.write_text("a person's own")
    pw = PromptWorldAgent(str(instance), port=39993)
    assert not left.exists() and mine.read_text() == "a person's own"
    try:
        assert [p.name for p in old.rglob("*") if not p.is_dir() or p.is_symlink()] == ["my-specialist.md"]
        for who in ("ceo", "skill"):
            pw.ask(who, "x")
            loaded = [p["path"] for p in model.turns[-1].options.plugins]
            assert (str(pw.lead_plugin) in loaded) is (who == "ceo")
    finally:
        pw.stop_heart()


@pytest.mark.parametrize("kind", ["skills", "agents", "commands", "workflows"])
def test_no_turn_is_had_where_a_folder_above_would_give_the_agent_its_own(kind, model, tmp_path, home, monkeypatch):
    shop = tmp_path / "shop"
    inst = shop / "deep" / "inst"
    (inst / ".claude" / kind).mkdir(parents=True)
    (inst / ".claude" / kind / "ours").write_text("the instance's own is for its agents")
    monkeypatch.setenv("PROMPTWORLD_DIR", str(inst))
    agent = an_agent(inst / "wizard")
    (shop / ".claude" / kind).mkdir(parents=True)
    (shop / ".claude" / kind / ".gitkeep").write_text("")
    assert agent.turn("an empty one is nothing")[1]
    (shop / ".claude" / kind / "theirs").write_text("")
    said, ok = agent.turn("theirs")
    assert not ok and f"shop/.claude/{kind}" in said and len(model.turns) == 1
    (inst / ".git").mkdir()                          # Claude Code looks no further than the repository
    assert agent.turn("a repository of its own")[1]
    (inst / ".git").rmdir()
    monkeypatch.setenv("HOME", str(shop))            # nor than the home folder, whose own is the user's
    assert agent.turn("under the home folder")[1]


def test_a_folder_that_is_not_the_program_s_is_never_taken_for_the_lead_s(instance, model):
    from server.promptworld_agent import PromptWorldAgent

    mine = instance / ".promptworld" / "lead"
    mine.mkdir(parents=True)
    (mine / "leads.csv").write_text("a person's own")
    with pytest.raises(RuntimeError, match="move it away"):
        PromptWorldAgent(str(instance), port=39994)
    assert (mine / "leads.csv").read_text() == "a person's own"


def test_only_the_tool_servers_of_the_agent_and_its_plugins_are_named(model, tmp_path, monkeypatch):
    monkeypatch.setenv("PROMPTWORLD_DIR", str(tmp_path / "inst"))
    plugin, folder = tmp_path / "plugin", tmp_path / "a"
    (plugin / ".claude-plugin").mkdir(parents=True), folder.mkdir()
    (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps(
        {"name": "p", "mcpServers": {"theirs": {"command": "${CLAUDE_PLUGIN_ROOT}/run"}, "both": {"command": "plugin"}}}))
    (folder / ".mcp.json").write_text(json.dumps({"mcpServers": {"own": {"command": "own"}, "both": {"command": "own"}}}))
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {"above": {"command": "above"}}}))
    agent = an_agent(folder, also=[str(plugin)])
    agent.turn("x")
    options = model.turns[-1].options
    assert "strict-mcp-config" in options.extra_args       # so that none is found besides
    # in a file for this user alone, never in the list of processes, and gone when the turn is over
    assert model.turns[-1].servers_mode == 0o600 and not Path(options.mcp_servers).exists()
    assert Path(options.mcp_servers).name.startswith("a-turn-s-")                 # by which a start knows it
    assert {n: s["command"] for n, s in model.turns[-1].servers.items()} == {"own": "own", "both": "own", "theirs": f"{plugin}/run"}
    (folder / ".mcp.json").write_text("{")
    said, ok = agent.turn("y")
    assert not ok and ".mcp.json cannot be read" in said


def test_a_claude_code_that_was_slow_once_is_asked_again(tmp_path, monkeypatch):
    import subprocess

    import settings

    def slow(*_, **__):
        raise subprocess.TimeoutExpired("claude", 20)
    with monkeypatch.context() as m:
        m.setattr(settings.subprocess, "run", slow)
        assert settings._version("/made/up/claude") == ()
    m = type("Said", (), {"returncode": 0, "stdout": "2.1.358 (Claude Code)"})
    monkeypatch.setattr(settings.subprocess, "run", lambda *_, **__: m)
    assert settings._version("/made/up/claude") == (2, 1, 358)


def test_the_newer_claude_code_is_run_and_one_that_does_not_answer_never(tmp_path, monkeypatch):
    import settings

    program = tmp_path / "claude"
    program.write_text("#!/bin/sh\necho 99.1.2\n")
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    settings._ANSWERED.clear()
    assert settings.claude() == str(program)
    program.write_text("#!/bin/sh\necho broken; exit 1\n")
    settings._ANSWERED.clear()
    assert settings.claude() is None
    monkeypatch.setenv("PROMPTWORLD_CLAUDE", str(program))
    assert settings.claude() == str(program)     # what a person names is run


def test_imports_that_go_round_or_lead_nowhere_are_left_as_they_are(tmp_path):
    (tmp_path / "a.md").write_text("A\n@b.md\n@gone.md\nmail a@b.md")
    (tmp_path / "b.md").write_text("B\n@a.md")
    assert with_imports(tmp_path / "a.md") == "A\nB\n@a.md\n@gone.md\nmail a@b.md"


def test_without_the_stand_in_no_model_is_asked(instance, monkeypatch):
    """What every test rests on: with nothing in its place, asking is an error, also once a test took its changes back."""
    import subprocess

    import settings
    from p_main_agent import one_answer

    for _ in range(2):
        run = subprocess.run([settings.claude(), "-p", "x"], capture_output=True, text=True)
        assert run.returncode == 1 and "a test started Claude Code" in run.stderr
        assert not (Path.home() / ".claude" / ".credentials.json").exists() and settings.provider() == {"env": {}, "model": None}
        said = one_answer("x", "y")
        assert not said.ok and "asked a real model" in said.text
        assert "asked a real model" in an_agent(instance / "a").turn("x")[0]
        monkeypatch.undo()
        monkeypatch.setenv("PROMPTWORLD_DIR", str(instance))
