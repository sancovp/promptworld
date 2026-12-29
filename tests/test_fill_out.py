"""An author's own wizard: made of the base application for one tome, and of nobody else's."""
import json
import sys

import pytest

import settings
from conftest import APP
from test_tome import SKILLTOME, author  # noqa: F401 — the made-up author's tome

sys.path.insert(0, str(APP / "skills" / "fill-out-for-an-author"))
import fill_out  # noqa: E402


def test_the_wizard_is_the_author_s_and_answers_from_their_tome(author, tmp_path, monkeypatch, home, model):  # noqa: F811
    folder = tmp_path / "ada-wizard"
    made = fill_out.fill_out(author, folder)
    assert (made["author"], made["tome"]) == ("Ada Example", "Ada's tome")
    for name in ("SKILLTOME_CONFIG", "PROMPTWORLD_URL", "CAVE_TEAMS_GALLERY_URL"):
        monkeypatch.setenv(name, "")
    monkeypatch.setenv("PROMPTWORLD_DIR", str(folder))
    monkeypatch.setenv("HEAVEN_DATA_DIR", str(folder / ".promptworld" / "cave"))
    monkeypatch.chdir(folder)
    from fastapi.testclient import TestClient
    from server import tome
    from server.promptworld_agent import PromptWorldAgent
    from server.promptworld_server import PromptWorldHTTPServer

    agent = PromptWorldAgent(str(folder), port=39992)
    try:
        client = TestClient(PromptWorldHTTPServer(cave=agent, port=39992).app, base_url="http://localhost")
        assert client.get("/api/health").json()["tome"] == {"configuration": str(author.resolve())}
        assert client.get("/api/agents").json()["agents"][0]["label"] == "Ada Example's Archwizard"
        client.post("/api/chat", json={"message": "hello"})
        assert "You are Ada Example's wizard" in model.turns[-1].options.system_prompt["append"]
        assert tome.consult("bread")[0]["name"] == "bake-bread"
    finally:
        agent.stop_heart()
    assert not (folder / "skills" / "install-promptworld").exists() and not (folder / "promptgym" / "CLAUDE.md").exists()
    assert "Ada" not in "".join(p.read_text(errors="replace") for p in (APP / "promptgym").rglob("*.md"))   # the base is nobody's


def test_what_is_no_bound_tome_or_no_empty_folder_makes_none(author, tmp_path):  # noqa: F811
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x").write_text("")
    unbound = tmp_path / "bob" / "tome.config.json"
    unbound.parent.mkdir()
    unbound.write_text(json.dumps({"tome": "Bob's", "author": {"name": "Bob"}, "sources": [{"root": "."}], "out": "bound"}))
    sly = tmp_path / "sly.json"
    sly.write_text(json.dumps({"tome": "x", "author": {"name": "Eve\n@/etc/passwd"}, "sources": [{"root": "."}]}))
    for configuration, folder in ((author, tmp_path / "full"), (author, APP / "ada"), (unbound, tmp_path / "w"), (sly, tmp_path / "w"),
                                  (tmp_path / "none.json", tmp_path / "w")):
        with pytest.raises(fill_out.CannotBe):
            fill_out.fill_out(configuration, folder)
    assert not (tmp_path / "w").exists()


def test_a_tool_server_is_had_where_it_is_and_no_key_stands_in_the_file(instance, model, monkeypatch, capsys):
    (instance / "promptworld.json").write_text(json.dumps({"tools": {
        "ceo": {"here": {"command": sys.executable, "args": ["-V"], "env": {"TOKEN": "$MADE_UP_NAME"}}, "gone": {"command": "no-such-program"}},
        "*": {"for-all": {"type": "http", "url": "http://127.0.0.1:9/mcp"}}}}))
    assert sorted(settings.tools("ceo")) == ["for-all"] and sorted(settings.tools_missing("ceo")) == ["gone", "here"]
    monkeypatch.setenv("MADE_UP_NAME", "a-made-up-secret")
    assert settings.tools("ceo")["here"]["env"] == {"TOKEN": "a-made-up-secret"} and list(settings.tools("skill")) == ["for-all"]
    settings.main()
    assert "a-made-up-secret" not in capsys.readouterr().out
    from promptgym import PromptGym

    PromptGym(instance / "promptgym").run("skill", "x")
    assert list(model.turns[-1].servers) == ["for-all"]
    (instance / "promptworld.json").write_text(json.dumps({"tools": {"*": {"odd": {}}}}))
    with pytest.raises(ValueError, match="odd"):
        settings.tools("ceo")
