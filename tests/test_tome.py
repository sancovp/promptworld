"""The tome: a made-up author's, found through SkillTome's own configuration and searched by an agent from its own folder."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import APP, SKILLTOME
from server import tome

pytest.importorskip("skilltree", reason="SkillTome's search stands on SkillTree")


@pytest.fixture
def author(tmp_path, monkeypatch):
    """A tome of one volume with two skills, bound by SkillTome's own binder."""
    monkeypatch.setenv("PROMPTWORLD_PLUGINS", str(SKILLTOME))
    monkeypatch.syspath_prepend(str(SKILLTOME / "src"))
    bind = pytest.importorskip("skilltome.bind")
    book = tmp_path / "ada"
    for name, what in (("bake-bread", "bake a loaf of sourdough bread"), ("tune-a-piano", "tune the strings of a piano")):
        skill = book / "kitchen" / ".claude" / "skills" / name
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {what}\n---\n\n# {name}\n")
    config = book / "tome.config.json"
    config.write_text(json.dumps({"tome": "Ada's tome", "author": {"name": "Ada Example"}, "sources": [{"name": "home", "root": "."}], "out": "bound"}))
    cfg = bind.load_config(config)
    bind.write(bind.bind(cfg), bind.out_folder(cfg))
    return config


def ask(task: str, folder: Path, **env):
    return subprocess.run([sys.executable, str(APP / "server" / "tome.py"), task], cwd=folder, text=True, capture_output=True,
                          env={**os.environ, "PROMPTWORLD_PLUGINS": str(SKILLTOME), **env})


def test_a_wizard_in_its_own_folder_finds_the_author_s_skill(author, instance, monkeypatch):
    monkeypatch.setenv("SKILLTOME_CONFIG", str(author))
    found = ask("bread for tomorrow", instance / "promptgym" / "skill")
    name, file, _ = found.stdout.splitlines()[0].split("\t")
    assert found.returncode == 0 and name == "bake-bread" and Path(file).is_file()
    assert ask("quantum chromodynamics", instance).returncode == 1


def test_the_instance_s_own_setting_names_the_tome(author, instance):
    (instance / "promptworld.json").write_text(json.dumps({"tome": str(author), "plugins": {"ceo": [str(SKILLTOME)]}}))
    assert tome.standing() == {"configuration": str(author.resolve())}
    tome.name_it()
    assert os.environ["SKILLTOME_CONFIG"] == str(author.resolve())


def test_with_no_tome_it_says_so_and_the_server_still_stands(instance, client):
    said = ask("anything", instance)
    assert said.returncode == 2 and "no tome" in said.stderr
    assert "none" in client.get("/api/health").json()["tome"]


def test_no_part_of_the_program_names_an_author_a_home_folder_or_a_container_s_tome():
    for file in [*APP.glob("*.py"), *(APP / "server").glob("*.py"), *(APP / "skills").rglob("*.md"), *(APP / "promptgym").rglob("*.md")]:
        text = file.read_text(encoding="utf-8")
        assert not [w for w in ("/opt/tome", "/home/" + "GOD", "/Us" + "ers/", "Isaac", "sancovp", "nomicon") if w in text], file


def test_a_skill_that_carries_its_chapter_is_a_course(author, instance, client, monkeypatch):
    from skilltome import bind

    monkeypatch.setenv("SKILLTOME_CONFIG", str(author))
    chapter = author.parent / "kitchen/.claude/skills/bake-bread/resources/chapter"
    chapter.mkdir(parents=True)
    (chapter / "chapter.md").write_text("# Bread every day — chapter\n")
    (chapter / "blog1.md").write_text("# How I came to bread\n")
    (chapter / "steps.md").write_text("# the steps\n\n### Step 1\n\nMix.\n")
    [found] = client.get("/api/courses").json()["courses"]
    assert (found["name"], found["title"], found["parts"]) == ("bake-bread", "Bread every day", ["story", "steps"])
    whole = client.get("/api/courses/bake-bread").json()
    assert whole["parts"] == {"story": "# How I came to bread\n", "steps": "# the steps\n\n### Step 1\n\nMix.\n"}
    assert client.get("/api/courses/tune-a-piano").status_code == 404 and client.get("/api/courses/..%2Fx").status_code == 404
    (bind.out_folder(bind.load_config(author)) / "tome.json").unlink()
    assert "bind it" in client.get("/api/courses").json()["none"]


def test_with_no_tome_there_is_no_course_and_it_says_why(client):
    said = client.get("/api/courses").json()
    assert said["courses"] == [] and said["none"]
