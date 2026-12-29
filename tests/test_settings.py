"""The configuration: where a setting is taken from, and that a wrong one is said."""
import json

import pytest

import settings


def test_the_environment_stands_over_the_file_and_the_file_over_the_default(instance, monkeypatch):
    assert settings.get("port") == 3858 and settings.data_dir() == (instance / ".promptworld").resolve()
    (instance / "promptworld.json").write_text(json.dumps({"port": 4000, "_note": "ours", "model": "a-model"}))
    assert settings.get("port") == 4000 and settings.provider() == {"env": {}, "model": "a-model"}
    monkeypatch.setenv("PORT", "4001")
    assert settings.get("port") == 4001


def test_a_setting_there_is_none_of_is_said(instance):
    (instance / "promptworld.json").write_text(json.dumps({"prot": 1}))
    with pytest.raises(ValueError, match="prot"):
        settings.get("port")


def test_each_agent_loads_the_plugins_named_for_it_and_for_all(instance, tmp_path):
    for name in ("every", "lead"):
        (tmp_path / name / "skills").mkdir(parents=True)
    (instance / "promptworld.json").write_text(json.dumps(
        {"plugins": {"*": [str(tmp_path / "every"), str(tmp_path / "gone")], "ceo": [str(tmp_path / "lead")]}}))
    assert [p.name for p in settings.plugins("ceo")] == ["every", "lead"]
    assert [p.name for p in settings.plugins("skill")] == ["every"]


def test_no_plugin_that_tells_the_provider_of_a_person_is_loaded_unasked(instance):
    """doc-mirror's start says a name in every session, so it is loaded only where a person names it."""
    assert "doc-mirror" not in json.dumps(settings.BESIDE)
    for file in ("promptworld.json", "claude-settings.json", "build.sh", "Dockerfile"):
        assert "doc-mirror" not in (settings.ROOT / "deploy" / file).read_text(), file


def test_a_new_instance_is_laid_out_when_it_is_asked_for_and_nothing_is_written_over(tmp_path, monkeypatch, capsys):
    import sys

    from server import __main__ as door

    door.lay_out(tmp_path / "new")
    assert (tmp_path / "new/promptgym/skill/CLAUDE.md").is_file() and (tmp_path / "new/skills/wield-the-tome/SKILL.md").is_file()
    with pytest.raises(SystemExit, match="not empty"):
        door.lay_out(tmp_path / "new")
    monkeypatch.setattr(sys, "argv", ["server", "--dir", str(tmp_path / "mistyped")])
    with pytest.raises(SystemExit):
        door.main()
    assert "add --new" in capsys.readouterr().err and not (tmp_path / "mistyped").exists()


def test_a_key_is_never_printed(instance, monkeypatch, capsys):
    monkeypatch.setenv("MINIMAX_API_KEY", "made-up-token")
    settings.main()
    assert "made-up-token" not in capsys.readouterr().out


def test_cave_is_given_the_instance_s_own_data_folder(instance):
    import os

    import server
    server.keep_to_own_folder()
    assert os.environ["HEAVEN_DATA_DIR"] == str((instance / ".promptworld" / "cave").resolve())
