"""The container's files, without Docker: what is laid out to build from, and what a container is started with, seen by a
stand-in for `docker` that writes down what it is asked."""
import json
import os
import subprocess
from pathlib import Path

import pytest

from conftest import APP

BUILD = APP / "deploy" / "build.sh"


@pytest.fixture
def sources(tmp_path):
    """A checkout that holds a small stand-in for each part, so nothing is cloned."""
    root = tmp_path / "checkout"
    for part in ("application/cave", "base/sdna", "application/cave-teams/plugin", "base/skilltree", "doc-mirror-system/plugin",
                 "base/chaincompiler/packages/chainaios", "base/skilltome/plugin", "base/paia-base-kit/plugin"):
        (root / part / ".git").mkdir(parents=True)
        (root / part / "it.txt").write_text(part)
        (root / part / ".env").write_text("SECRET=1")
    return root


def run(*args, **env):
    return subprocess.run(["bash", str(BUILD), *args], text=True, capture_output=True, env={**os.environ, **env})


def test_the_context_holds_every_part_and_nothing_of_a_running_instance(sources, tmp_path):
    (tmp_path / "ctx").mkdir()
    done = run("stage", str(tmp_path / "ctx"), PROMPTWORLD_SOURCES=str(sources))
    assert done.returncode == 0, done.stderr
    names = {str(p.relative_to(tmp_path / "ctx")) for p in (tmp_path / "ctx").rglob("*")}
    for wanted in ("packages/cave/it.txt", "packages/cave-teams/plugin/it.txt", "plugins/skilltome/it.txt", "app/server/__main__.py",
                   "app/promptgym/skill/CLAUDE.md", "app/promptgym/skill/.claude/rules/.gitkeep", "app/deploy/promptworld.json",
                   "app/skills/wield-the-tome/SKILL.md", "app/frontend/package-lock.json"):
        assert wanted in names, wanted
    assert not [n for n in names if Path(n).name in (".git", ".env", "node_modules", ".promptworld")]
    assert "app/promptworld.json" not in names
    assert run("stage", str(tmp_path / "ctx"), PROMPTWORLD_SOURCES=str(sources)).returncode == 1   # never into a full folder


@pytest.fixture
def docker(tmp_path):
    folder = tmp_path / "bin"
    folder.mkdir()
    (folder / "docker").write_text('#!/bin/sh\necho "$@" >> "$ASKED"\ncase "$1 $2 $3" in *printenv*) echo "$PROMPTWORLD_KEY";; "port "*) echo 127.0.0.1:3858;; esac\n')
    (folder / "docker").chmod(0o755)
    return {"PATH": f"{folder}:{os.environ['PATH']}", "ASKED": str(tmp_path / "asked"), "HOME": str(tmp_path)}


def test_a_container_answers_this_machine_alone_with_a_key_and_no_key_stands_in_a_command(docker, tmp_path):
    book = tmp_path / "books" / "ada"
    book.mkdir(parents=True)
    (book / "tome.config.json").write_text("{}")
    done = run("boot", **docker, MINIMAX_API_KEY="made-up-token", PROMPTWORLD_TOME_ROOT=str(tmp_path / "books"),
               SKILLTOME_CONFIG=str(book / "tome.config.json"))
    assert done.returncode == 0, done.stderr
    asked = (tmp_path / "asked").read_text()
    create = next(line for line in asked.splitlines() if line.startswith("create"))
    assert "-p 127.0.0.1:3858:3858" in create and "-e PROMPTWORLD_KEY -v" in create and "-e MINIMAX_API_KEY" in create
    assert "SKILLTOME_CONFIG=/tome/ada/tome.config.json" in create and f"{(tmp_path / 'books').resolve()}:/tome:ro" in create
    assert "made-up-token" not in asked and "/creds" not in asked
    key = done.stdout.strip().rsplit("key=", 1)[1]
    assert len(key) == 32 and key not in asked


def test_a_tome_outside_the_folder_shown_is_refused(docker, tmp_path):
    (tmp_path / "books").mkdir()
    (tmp_path / "tome.config.json").write_text("{}")
    done = run("boot", **docker, PROMPTWORLD_TOME_ROOT=str(tmp_path / "books"), SKILLTOME_CONFIG=str(tmp_path / "tome.config.json"))
    assert done.returncode == 1 and "is not in" in done.stderr


@pytest.mark.parametrize("found, built", [(0, True), (97, False)])
def test_nothing_is_built_before_what_goes_in_was_looked_at(docker, sources, tmp_path, found, built):
    look = sources / "deployment" / "scripts" / "what_stays" / "image.py"
    look.parent.mkdir(parents=True)
    look.write_text(f"import os, sys\nassert os.path.isfile(sys.argv[1] + '/app/deploy/goes-in.json') and '--leave-out' in sys.argv\nprint('what was found')\nsys.exit({found})\n")
    done = run("build", **docker, PROMPTWORLD_SOURCES=str(sources))
    asked = (tmp_path / "asked").read_text() if (tmp_path / "asked").exists() else ""
    assert ("build -t" in asked) is built and (done.returncode == 0) is built and "what was found" in done.stdout + done.stderr


def test_where_the_look_is_not_at_hand_a_checkout_builds_nothing_and_anyone_else_is_told(docker, sources, tmp_path):
    done = run("build", **docker, PROMPTWORLD_SOURCES=str(sources))
    assert done.returncode == 1 and "bring it in first" in done.stderr and not (tmp_path / "asked").exists()
    bare = tmp_path / "bare"
    bare.mkdir()
    (tmp_path / "bin" / "git").write_text("#!/bin/sh\nexit 1\n")                # nothing is cloned here
    (tmp_path / "bin" / "git").chmod(0o755)
    done = run("build", **docker, PROMPTWORLD_SOURCES=str(bare))
    assert done.returncode == 0 and "nobody has looked" in done.stderr


def test_what_goes_in_all_the_same_is_there_and_the_packages_tests_are_not(sources, tmp_path):
    (sources / "application/cave/tests").mkdir()
    (sources / "application/cave/tests/test_x.py").write_text("x")
    assert run("stage", str(tmp_path / "ctx"), PROMPTWORLD_SOURCES=str(sources)).returncode == 0
    assert not (tmp_path / "ctx/packages/cave/tests").exists() and (tmp_path / "ctx/app/tests").is_dir()
    for path in json.loads((APP / "deploy" / "goes-in.json").read_text()):
        assert not path.startswith("app/") or (tmp_path / "ctx" / path).exists(), path
