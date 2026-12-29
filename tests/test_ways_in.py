"""What a craft's page outside is made of (P37): a thing taken in only as it was made and read, and given out only whole."""
import json
import os
import pwd
import re
import shutil
import subprocess
import sys

import pytest

from conftest import APP
from server import scores
from test_scores import GOOD, bread, fair, tried  # noqa: F401 — `bread` is a fixture

sys.path.insert(0, str(APP / "skills" / "show-a-craft"))
import ways_in  # noqa: E402


@pytest.fixture
def base(tmp_path):
    """The application, as far as it is read, in a folder of its own; with nothing worked yet."""
    folder = tmp_path / "application"
    shutil.copytree(APP / "promptgym", folder / "promptgym", symlinks=True, ignore=shutil.ignore_patterns("worked"))
    shutil.copy2(APP / "README.md", folder / "README.md")
    return folder


@pytest.fixture
def made(client, model, bread, instance, tmp_path):  # noqa: F811
    """A skill its judge has read, and the words it was asked in."""
    (bread / ".env").unlink()
    (bread / "steps.md").write_text("Mix, wait, bake.")
    model.answer = fair
    assert tried(client)["holds"] and client.post("/api/scores/skill", json={"path": "bread"}).status_code == 200
    asked = tmp_path / "asked.txt"
    asked.write_text("Make me a skill for bread.\n\nKeep it short.\n")
    return asked


def test_a_thing_is_taken_as_it_was_made_and_given_out_with_all_its_reasons(base, made, instance, tmp_path):
    worked = ways_in.take("skill", "bread", made, instance, base)
    assert (worked / "bread" / "steps.md").read_text() == "Mix, wait, bake." and ways_in.lacks("skill", base) == []
    assert ways_in.lay_out(tmp_path / "out", ["skill"], base) == {"skill": ["asked.md", "bread/SKILL.md", "bread/steps.md", "page.md"]}
    page = (tmp_path / "out/skill/page.md").read_text()
    assert page.startswith("# Build a skill\n") and "> Make me a skill for bread.\n>\n> Keep it short." in page and "- `bread/steps.md`" in page
    assert "read it 3 times and gave it 10 of 10 points" in page and page.count(" of 2** — ") == 5 and "because 1" in page
    said = " ".join((APP / "README.md").read_text().split())
    assert page.rstrip().split("## Make yours\n\n")[1] in said and "By hand" not in page


@pytest.mark.parametrize("break_it, why", [
    (lambda f, made: (f / "steps.md").write_text("mended since"), "no number as it stands now"),
    (lambda f, made: (f.parents[2] / ".promptworld/scores.json").unlink(), "no number as it stands now"),
    (lambda f, made: made.write_text(" \n"), "are empty")])
def test_what_was_not_read_as_it_stands_is_not_taken(base, made, instance, break_it, why):
    break_it(instance / "promptgym/skill/bread", made)
    with pytest.raises(ways_in.CannotBe, match=why):
        ways_in.take("skill", "bread", made, instance, base)
    assert not (base / "promptgym/skill/worked").exists()


def test_nor_what_another_page_judged_nor_a_thing_of_no_judge_nor_a_second_one(base, made, instance):
    for craft, path, why in (("skill", "judged/good", "is no thing"), ("workflow", "x", "no judge yet"), ("baker", "x", "no craft")):
        with pytest.raises(ways_in.CannotBe, match=why):
            ways_in.take(craft, path, made, instance, base)
    judge = base / "promptgym/skill/judge.md"
    was = judge.read_text()
    judge.write_text(was + "\nAnd be kind.\n")
    with pytest.raises(ways_in.CannotBe, match="another page"):
        ways_in.take("skill", "bread", made, instance, base)
    judge.write_text(was)
    ways_in.take("skill", "bread", made, instance, base)
    with pytest.raises(ways_in.CannotBe, match="there already"):
        ways_in.take("skill", "bread", made, instance, base)


@pytest.mark.parametrize("name, text, why", [
    ("run.sh", "cd /Us" + "ers/ada/bread", "home folder"), ("run.sh", "cd /ho" + "me/ada/bread", "home folder"), ("settings.local.json", "{}", "may hold a key"),
    ("run.sh", "cd /var/fol" + "ders/ab/cd", "home folder"), ("who.md", "ask ada@bakery.org", "mail address"), ("who.md", "made by " + pwd.getpwuid(os.getuid()).pw_name.upper(), "whoever runs this"),
    ("run.sh", "API_KEY=" + "a1B2c3D4e5F6g7H8" * 2, "may hold a key")])
def test_what_is_somebody_s_own_is_neither_taken_nor_given_out(base, made, instance, client, tmp_path, name, text, why):
    folder = instance / "promptgym/skill/bread"
    (folder / name).write_text(text)
    assert client.post("/api/scores/skill", json={"path": "bread"}).status_code == 200      # read as it stands, so only this keeps it back
    with pytest.raises(ways_in.CannotBe, match=why):
        ways_in.take("skill", "bread", made, instance, base)
    (folder / name).unlink()
    assert client.post("/api/scores/skill", json={"path": "bread"}).status_code == 200
    worked = ways_in.take("skill", "bread", made, instance, base)
    (worked / "bread" / name).write_text(text)
    assert why in "; ".join(ways_in.lacks("skill", base))


def put(folder, name, held):
    (folder / name).parent.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(held)


@pytest.mark.parametrize("name, held", [
    (".git/config", b"[user]\n\temail = ada@example.com\n"), ("old.zip", b"PK\x03\x04\x00\x00"), ("docs/plan.md", b"not for others"), ("loaf.png", b"\x89PNG\x00\x01"),
    ("__pycache__/x.pyc", b"\x00"), (".claude/settings.json", b"{}"), ("credentials.txt", b"x"), ("context/a/b.md", b"x")])
def test_a_thing_that_holds_what_no_judge_read_is_neither_taken_nor_given_out(base, made, instance, client, tmp_path, name, held):
    folder = instance / "promptgym/skill/bread"
    put(folder, name, held)
    assert client.post("/api/scores/skill", json={"path": "bread"}).status_code == 200
    with pytest.raises(ways_in.CannotBe, match="has not read: " + re.escape(name)):
        ways_in.take("skill", "bread", made, instance, base)
    (folder / name).unlink()
    assert client.post("/api/scores/skill", json={"path": "bread"}).status_code == 200
    worked = ways_in.take("skill", "bread", made, instance, base)
    put(worked / "bread", name, held)
    with pytest.raises(ways_in.CannotBe, match="has not read"):
        ways_in.lay_out(tmp_path / "out", ["skill"], base)
    assert not (tmp_path / "out").exists()


def test_a_link_is_no_part_of_a_thing_and_a_script_stays_one(base, made, instance, client, tmp_path):
    folder = instance / "promptgym/skill/bread"
    (folder / "elsewhere").symlink_to(tmp_path)
    with pytest.raises(ways_in.CannotBe, match="has not read: elsewhere"):
        ways_in.take("skill", "bread", made, instance, base)
    (folder / "elsewhere").unlink()
    (folder / "run.sh").write_text("echo bread")
    (folder / "run.sh").chmod(0o700)
    assert client.post("/api/scores/skill", json={"path": "bread"}).status_code == 200
    ways_in.take("skill", "bread", made, instance, base)
    ways_in.lay_out(tmp_path / "out", ["skill"], base)
    assert (tmp_path / "out/skill/bread/run.sh").stat().st_mode & 0o777 == 0o755


def test_a_made_up_address_and_a_word_that_only_holds_a_name_are_let_through(monkeypatch):
    monkeypatch.setattr(ways_in.pwd, "getpwuid", lambda uid: pwd.struct_passwd(("ada", "x", 1, 1, "Ada Loaf", "/", "/")))
    assert ways_in.private({"a.md": b"write to ada-shop@example.com, or metadata, Canada"}) == ["a.md: the name of whoever runs this stands in it"]
    assert ways_in.private({"a.md": b"write to shop@example.com, or metadata, Canada"}) == []


def test_what_the_page_itself_would_say_is_looked_at_too(base, made, instance):
    worked = ways_in.take("skill", "bread", made, instance, base)
    given = json.loads((worked / "given.json").read_text())
    given["answers"]["1"]["why"] = "it is run from /Us" + "ers/ada/bread"
    (worked / "given.json").write_text(json.dumps(given))
    assert "page.md: somebody's home folder" in "; ".join(ways_in.lacks("skill", base))


def test_nothing_is_written_while_any_craft_lacks_something(base, made, instance, tmp_path):
    ways_in.take("skill", "bread", made, instance, base)
    with pytest.raises(ways_in.CannotBe) as said:
        ways_in.lay_out(tmp_path / "out", None, base)
    assert not (tmp_path / "out").exists() and str(said.value).count("worked/asked.md is not there") == 7 and "skill:" not in str(said.value)
    (base / "promptgym/skill/worked/bread/steps.md").write_text("mended here")
    assert "not as its judge read it" in ways_in.lacks("skill", base)[0]
    (tmp_path / "full").mkdir()
    (tmp_path / "full/x").write_text("x")
    (base / "promptgym/skill/worked/bread/steps.md").write_text("Mix, wait, bake.")
    with pytest.raises(ways_in.CannotBe, match="not an empty folder"):
        ways_in.lay_out(tmp_path / "full", ["skill"], base)


def test_every_craft_has_a_way_in_for_somebody_who_does_not_know_the_word():
    for craft in ways_in.crafts(APP):
        text = (APP / "promptgym" / craft / "way-in.md").read_text()
        assert text.startswith("# Build a") and "**What you tell the wizard:**" in text and "**What it may ask back:**" in text, craft
        assert len(text.split()) < 260 and not re.search(r"[$€£]|\b\d+ (minutes|hours|days)\b", text), craft    # no promise of time or money


def test_it_says_what_it_is_not_and_the_tome_s_wizard_has_none_of_it(base, tmp_path, instance):
    program = instance / "skills/show-a-craft/ways_in.py"
    ran = subprocess.run([sys.executable, str(program), str(tmp_path / "out")], capture_output=True, text=True)
    assert ran.returncode == 1 and "is an instance" in ran.stderr and "Traceback" not in ran.stderr
    ran = subprocess.run([sys.executable, str(APP / "skills/show-a-craft/ways_in.py"), str(tmp_path / "out"), "--only", "baker"], capture_output=True, text=True)
    assert ran.returncode == 1 and "there is no craft 'baker'" in ran.stderr
