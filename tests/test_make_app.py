"""A directory made an app: on made-up directories, one of them hostile."""
import json
import sys

import pytest

from conftest import APP

sys.path.insert(0, str(APP / "skills" / "ingest-into-tome-app"))
import make_app  # noqa: E402

KEY = "sk-" + "ant-" + "a1b2" * 8   # made up, and put together here so that no file holds one


def an_aios(folder, title, **files):
    (folder / ".claude" / "skills").mkdir(parents=True)
    (folder / "CLAUDE.md").write_text(f"# {title} — what it does\n")
    for name, text in files.items():
        (folder / name).write_text(text)
    return folder


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "studio"
    baker = an_aios(root / "bakery" / "baker", "The Baker")
    skill = baker / ".claude" / "skills" / "bake"
    skill.mkdir()
    (skill / "SKILL.md").write_text("---\nname: bake\ndescription: \"bakes bread\"\n---\nBake.\n")
    an_aios(baker / "apprentice", "An apprentice, part of the baker")
    an_aios(root / "bookshop" / "baker", "Another Baker")
    an_aios(root / "keeper of books", "Keeper: of the books")
    (root / "skills" / "greet").mkdir(parents=True)
    (root / "skills" / "greet" / "SKILL.md").write_text("---\nname: greet\ndescription: greets\n---\n")
    return root


def everything(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file() and not p.is_symlink()}


def test_each_aios_is_a_wizard_and_the_source_is_as_it_was(source, tmp_path):
    before = everything(source)
    made = make_app.make(source, tmp_path / "app", "studio", "Ada Example")
    assert made["agents"] == {"baker": "bakery/baker", "bookshop-baker": "bookshop/baker", "keeper-of-books": "keeper of books"}
    app = tmp_path / "app"
    assert (app / "promptgym/baker/.claude/skills/bake/SKILL.md").is_file() and (app / "promptgym/baker/apprentice/CLAUDE.md").is_file()
    assert (app / "skills/greet/SKILL.md").is_file()
    assert json.loads((app / "promptgym/agent_personas.json").read_text())["baker"]["name"] == "The Baker"
    assert everything(source) == before
    lacks = make_app.check(app)
    assert len(lacks) == 3 and "archwizard.md" in lacks[0] and "no name" in lacks[1] and "never bound" in lacks[2]


def test_keys_records_and_links_that_lead_out_stay_behind_and_are_said(source, tmp_path):
    baker = source / "bakery" / "baker"
    (tmp_path / "private").write_text("not theirs")
    (baker / "out").symlink_to(tmp_path / "private")
    (baker / "gone").symlink_to(tmp_path / "nothing")
    (baker / "round").symlink_to(baker)
    (baker / "shared").symlink_to(source / "skills" / "greet")   # within the source: what it leads to is taken along
    (baker / ".env.local").write_text("A=1")
    (baker / "notes").symlink_to(baker / ".env.local")            # a harmless name for a file of keys
    (baker / "deploy.sh").write_text(f"export KEY={KEY}\n")
    (baker / ".claude" / "settings.local.json").write_text("{}")
    (baker / ".claude" / "a-session.jsonl").write_text("{}")
    (baker / "node_modules").mkdir()
    (baker / "node_modules" / "x.js").write_text("")
    made = make_app.make(source, tmp_path / "app", "studio", "Ada Example")
    said = "\n".join(made["left_out"])
    for name in ("out", "gone", "round", ".env.local", "notes", "deploy.sh", "settings.local.json", "a-session.jsonl"):
        assert f"{name} — " in said, name
        assert not list((tmp_path / "app").rglob(name)), name
    assert KEY not in said and not list((tmp_path / "app").rglob("node_modules"))
    assert (tmp_path / "app/promptgym/baker/shared/SKILL.md").is_file()
    assert not [p for p in (tmp_path / "app").rglob("*") if p.is_symlink()]


R = "a1B2c3D4e5F6g7H8"      # made up; every key below is put together here, so that no file holds one
KEYS = {"openai": "sk" + "-" + R * 3, "stripe-like": "sk" + "_" + "0f1e2d3c" * 5, "huggingface": "hf" + "_" + R * 2, "gitlab": "glpat" + "-" + R + "9z",
        "webhook": "whsec" + "_" + R * 2, "slack": "xapp" + "-1-" + R * 2, "fly": "fo1" + "_" + R * 2, "npm": "npm" + "_" + R * 2 + "abcd",
        "pypi": "pypi" + "-" + R * 3, "password": "pass" + 'word = "' + "correct horse"[:7] + '"', "login": "git clone https://me:" + "word" + "@host.example/x.git",
        "general": "ACME_SECRET=" + R * 2, "json": '{"apiToken": "' + R * 2 + '"}', "bearer": "-H 'Authorization: Bearer " + R * 2 + "'",
        "yaml": "db_password: " + "hunter" + "22", "two bytes a letter": ("token = " + R * 2).encode("utf-16")}
NONE = ['password = os.environ["PASSWORD"]', "export API_KEY=$MY_KEY", 'api_key: "<your key here>"', "the key is to read the file whole before you begin",
        "token: string", "https://user@example.com/a", "postgres://$USER:$PASSWORD@db/x", "a task-force-of-many-people-with-9-names", 'const password: string = ""',
        "key = settings.get('anthropic_key')", "PASSWORD=${PASSWORD}"]


@pytest.mark.parametrize("name", KEYS)
def test_a_key_of_any_common_form_stays_behind_and_is_told_when_brought_in_by_hand(name, source, tmp_path):
    text = KEYS[name] if isinstance(KEYS[name], bytes) else f"# notes\n{KEYS[name]}\n".encode()
    (source / "bookshop" / "baker" / "notes.md").write_bytes(text)
    made = make_app.make(source, tmp_path / "app", "studio", "Ada Example")
    kept = tmp_path / "app/promptgym/bookshop-baker/notes.md"
    assert not kept.exists() and any("notes.md — a key or a login" in line for line in made["left_out"])
    assert "a key" not in " ".join(make_app.check(tmp_path / "app"))
    kept.write_bytes(text)
    assert any("notes.md — a key or a login" in line for line in make_app.check(tmp_path / "app"))


def test_what_only_speaks_of_keys_comes_along():
    assert [line for line in NONE if make_app.holds_a_key(line.encode())] == []


def test_a_link_within_the_source_leads_past_nothing_that_is_left_out(source, tmp_path):
    (source / ".git").mkdir()
    (source / ".git" / "config").write_text("[remote]")
    (source / "bookshop" / "sessions").mkdir()
    (source / "bookshop" / "sessions" / "s.txt").write_text("what was said")
    (source / "bookshop" / "data.zip").write_bytes(b"PK")
    baker = source / "bakery" / "baker"
    (baker / "x").symlink_to(source / ".git")
    (baker / "one.txt").symlink_to(source / "bookshop" / "sessions" / "s.txt")
    (baker / "plain.txt").symlink_to(source / "bookshop" / "data.zip")
    said = "\n".join(make_app.make(source, tmp_path / "app", "studio", "Ada Example")["left_out"])
    for name in ("x — a link to what", "one.txt — a link to what", "plain.txt — it cannot be looked into"):
        assert name in said
    assert not [p for p in (tmp_path / "app").rglob("*") if p.name in ("x", "one.txt", "plain.txt", "config")]


def test_what_cannot_be_an_app_is_refused(source, tmp_path):
    (tmp_path / "bare").mkdir()
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x").write_text("")
    for frm, to, name in ((source, source / "app", "a"), (source, tmp_path, "a"), (source, tmp_path / "full", "a"),
                          (tmp_path / "bare", tmp_path / "app", "a"), (tmp_path / "none", tmp_path / "app", "a"),
                          (source, tmp_path / "app", "../a")):
        with pytest.raises(make_app.CannotBe):
            make_app.make(frm, to, name, "Ada Example")
    assert not (tmp_path / "app").exists() and not (source / "app").exists()


def test_the_application_goes_through_its_own_rung(tmp_path):
    crafts = [a for a in json.loads((APP / "promptgym/agent_personas.json").read_text()) if a != "ceo" and not a.startswith("_")]
    made = make_app.make(APP, tmp_path / "app", "promptworld", "Ada Example", [f"promptgym/{c}" for c in crafts])
    assert list(made["agents"]) == crafts and made["left_out"] == []
    for craft in crafts:
        assert (tmp_path / "app/promptgym" / craft / "CLAUDE.md").read_text() == (APP / "promptgym" / craft / "CLAUDE.md").read_text()
    assert (tmp_path / "app/skills/wield-the-tome/SKILL.md").is_file()
    for shared in ("world-context.md", "global-context.md"):   # what each of them imports from above its folder
        assert (tmp_path / "app/promptgym" / shared).is_file()
    with pytest.raises(make_app.CannotBe, match="no AIOS of the source"):
        make_app.make(APP, tmp_path / "other", "x", "Ada Example", ["../healthworld"])


def test_one_aios_alone_is_an_app_of_one_wizard(tmp_path):
    made = make_app.make(an_aios(tmp_path / "ceo", "Alone"), tmp_path / "app", "alone", "Ada Example")
    assert made["agents"] == {"ceo-2": "."}   # `ceo` is the leader's


def test_the_app_is_served_by_the_same_program(source, tmp_path, monkeypatch, home, model):
    app = tmp_path / "app"
    make_app.make(source, app, "studio", "Ada Example")
    (app / "promptgym" / "archwizard.md").write_text("You lead the studio.")
    roster = json.loads((app / "promptgym/agent_personas.json").read_text())
    roster["ceo"]["name"] = "The Head of the Studio"
    (app / "promptgym/agent_personas.json").write_text(json.dumps(roster))
    pytest.importorskip("skilltree")
    from server import tome

    book = tome._book()
    bind = sys.modules[book.__name__.replace("book", "bind")] if book.__name__.replace("book", "bind") in sys.modules else None
    if bind is None:
        from skilltome import bind
    cfg = bind.load_config(app / "tome" / "tome.config.json")
    bind.write(bind.bind(cfg), bind.out_folder(cfg))
    assert make_app.check(app) == []
    monkeypatch.setenv("PROMPTWORLD_DIR", str(app))
    for name in ("SKILLTOME_CONFIG", "PROMPTWORLD_URL", "CAVE_TEAMS_GALLERY_URL"):
        monkeypatch.setenv(name, "")
    monkeypatch.chdir(app)
    assert [hit["name"] for hit in tome.consult("bake some bread")][0] == "bake"
    from promptgym import PromptGym

    gym = PromptGym(app / "promptgym")
    assert gym.types() == ["baker", "bookshop-baker", "keeper-of-books"]
    assert gym.run("baker", "bread")["ok"] and model.turns[-1].options.cwd == str(app.resolve() / "promptgym/baker")
