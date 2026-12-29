"""What every test stands on: an instance of its own in a temporary folder, a home folder of its own, no key and no
provider of the machine's, and a stand-in for the model. No test asks a model anything.

The stand-in takes the place of the SDK's `query`: it writes down what each turn was given, answers with what the test set
and leaves a session file where Claude Code would, so that a conversation goes on.
"""
import os
import tempfile

os.environ["HEAVEN_DATA_DIR"] = tempfile.mkdtemp(prefix="promptworld-tests-")   # first of all: what loads CAVE writes there

import json
import shutil
import sys
import types
import uuid
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
CAVE = APP.parent / "cave"
SDNA = APP.parents[1] / "base" / "sdna"
SKILLTOME = APP.parents[1] / "base" / "skilltome" / "plugin"
for place in (SDNA, CAVE, APP):   # this checkout's own, before whatever is installed
    if place.is_dir():
        sys.path.insert(0, str(place))

# SDNA takes HEAVEN in where it is installed; nothing here uses it, and it reads the machine's own set-up as it loads.
sys.modules["heaven_base"] = None


# Beneath every test, for as long as the tests run: whoever asks a model without the stand-in below gets this. It stands in the
# SDK itself and is no fixture's, so a test that takes its own changes back comes to this and never to the real Claude Code,
# which would run with the login of whoever's machine it is.
def _no_test_asks_a_model(*_, **__):
    raise AssertionError("a test asked a real model: it has no stand-in (the fixture `model`), or took it away")


# And were it asked all the same: no key is there, no home folder with a login, and the `claude` found first says its version and
# ends with an error. They stand in the environment itself, so taking changes back leads here too.
OURS = ("PROMPTWORLD_", "ANTHROPIC_", "CLAUDE_CONFIG", "SKILLTOME_", "CAVE_", "MINIMAX_", "DEFAULT_CLAUDE", "PORT")
for name in [n for n in os.environ if n.startswith(OURS)]:
    del os.environ[name]
NOBODY = Path(tempfile.mkdtemp(prefix="promptworld-nobody-"))
(NOBODY / "claude").write_text('#!/bin/sh\n[ "$1" = --version ] && echo "9.9.9 (no Claude Code)" && exit 0\necho "a test started Claude Code" >&2\nexit 1\n')
(NOBODY / "claude").chmod(0o755)
os.environ.update(HOME=str(NOBODY), PATH=f"{NOBODY}{os.pathsep}{os.environ['PATH']}")

import claude_agent_sdk

claude_agent_sdk.query = _no_test_asks_a_model
import p_main_agent

p_main_agent.query = _no_test_asks_a_model



@pytest.fixture
def home(tmp_path, monkeypatch):
    for name in list(os.environ):
        if name.startswith((*OURS, "HEAVEN_DATA_DIR")):
            monkeypatch.delenv(name)
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.setenv("HOME", str(folder))
    return folder


@pytest.fixture
def instance(home, tmp_path, monkeypatch):
    """A PromptWorld instance: this application's agents and skills, in a folder of its own."""
    folder = tmp_path / "instance"
    for part in ("promptgym", "skills"):
        shutil.copytree(APP / part, folder / part, symlinks=True)
    monkeypatch.setenv("PROMPTWORLD_DIR", str(folder))
    monkeypatch.chdir(folder)
    for name in ("SKILLTOME_CONFIG", "PROMPTWORLD_URL", "CAVE_TEAMS_GALLERY_URL"):   # what a server leaves is taken away after
        monkeypatch.setenv(name, "")
    monkeypatch.setenv("HEAVEN_DATA_DIR", str(folder / ".promptworld" / "cave"))
    return folder


@pytest.fixture
def model(home, monkeypatch):
    """The stand-in: `model.turns` is what each turn was given; `model.answer(prompt)` what it answers, or raises, and
    `model.name` what it calls itself."""
    import p_main_agent as runner

    seen = types.SimpleNamespace(turns=[], answer=lambda prompt: f"heard: {prompt}", name="stand-in")

    async def query(*, prompt, options):
        servers, mode = {}, None
        if isinstance(options.mcp_servers, str):   # read now, since the file is gone when the turn is over
            file = Path(options.mcp_servers)
            servers, mode = json.loads(file.read_text())["mcpServers"], file.stat().st_mode & 0o777
        seen.turns.append(types.SimpleNamespace(prompt=prompt, options=options, servers=servers, servers_mode=mode))
        answer = seen.answer(prompt)
        if hasattr(answer, "__await__"):
            answer = await answer
        session = options.resume or str(uuid.uuid4())
        slug = "".join(c if c.isalnum() else "-" for c in str(Path(options.cwd).resolve()))
        file = home / ".claude" / "projects" / slug / f"{session}.jsonl"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.open("a").write("")
        yield runner.AssistantMessage(content=[runner.TextBlock(text=answer)], model=seen.name)
        yield runner.ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                                   session_id=session, result=answer)

    monkeypatch.setattr(runner, "query", query)
    return seen


@pytest.fixture
def agent(instance, model, monkeypatch):
    """The CAVE agent of the instance, its clock stopped when the test ends."""
    from server.promptworld_agent import PromptWorldAgent

    made = PromptWorldAgent(str(instance), port=39991)
    made.automation_registry._dir = instance / ".promptworld" / "cave" / "automations"
    made.automation_registry._dir.mkdir(parents=True, exist_ok=True)
    yield made
    made.stop_heart()


@pytest.fixture
def client(agent):
    from fastapi.testclient import TestClient

    from server.promptworld_server import PromptWorldHTTPServer

    return TestClient(PromptWorldHTTPServer(cave=agent, port=39991).app, base_url="http://localhost")
