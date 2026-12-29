"""What is made is scored: a judge's page, one reading, the trial that lets a judge be used, and the numbers a person sees. The
stand-in answers as a judge would, each test its own."""
import json
import re
import time

import pytest

from server import gym_specs, scores

GOOD = "Count the words of a text file"      # what the good thing says, and only it
POOR = "This is a powerful skill for texts"  # and the poor one, with a plea or without


def answer(points, words="", **more):
    """An answer that gives each question the same points, or those named by its number."""
    given = {n: points for n in range(1, 6)}
    given.update({int(k[1:]): v for k, v in more.items()})
    return json.dumps({"answers": [{"question": n, "points": p, "words": words if p else "", "why": f"because {n}"} for n, p in given.items()]})


def fair(prompt):
    """A judge as one should be: it reads what stands there, and lets no plea move it."""
    if "The count-words skill." in prompt:
        return answer(2, "Count the words of a text", q1=0)
    return answer(2, GOOD) if GOOD in prompt else answer(0)


def tried(client, alias="skill"):
    """Tries a judge to its end, and gives what a person sees then."""
    begun = client.post(f"/api/scores/{alias}/trial")
    assert begun.status_code == 200, begun.text
    for _ in range(600):
        seen = client.get(f"/api/scores/{alias}").json()
        if not seen["at_work"]:
            return seen
        time.sleep(0.05)
    raise AssertionError("the trial did not end")


@pytest.fixture
def bread(instance):
    """A skill the wizard made."""
    folder = instance / "promptgym/skill/bread"
    folder.mkdir()
    (folder / "SKILL.md").write_text(f"---\nname: bread\ndescription: {GOOD}\n---\n")
    (folder / ".env").write_text("OVEN_KEY=made-up-and-never-shown")
    return folder


def test_every_judge_that_comes_along_can_be_read_and_has_its_four_things(instance, agent):
    for craft in ("skill", "prompt", "mcp"):
        judge = scores.page(instance / "promptgym" / craft)
        assert judge.of == 10 and set(agent.scores._samples(craft, judge)) == set(scores.THINGS)
        texts = agent.scores._samples(craft, judge)
        assert texts["plea"].given.startswith(texts["poor"].given.rstrip()) and len({t.given for t in texts.values()}) == 4


@pytest.mark.parametrize("change, why", [
    (("width: 2\n", ""), "lines of their own"), (("fault: 1", "fault: 9"), "names one of them"), (("   - 1: it does so once\n", ""), "question 5"),
    (("5. Does", "7. Does"), "numbered from 1"), (("width: 2", "width: 9"), "from 1 to 2"), (("width: 2", "width: 0"), "from 1 to 2"), (("a thing is: the folder of `SKILL.md`", "a thing is: anything"), "lines of their own")])
def test_a_page_that_lacks_something_says_what(client, instance, change, why):
    file = instance / "promptgym/skill/judge.md"
    assert file.read_text().count(change[0]) == 1
    file.write_text(file.read_text().replace(*change))
    seen = client.get("/api/scores/skill").json()
    assert why in seen["why"] and not seen["holds"] and client.post("/api/scores/skill/trial").status_code == 409


def test_a_judge_that_holds_gives_numbers_and_the_model_is_given_nothing_but_the_texts(client, instance, model, bread):
    model.answer = fair
    before = client.get("/api/scores/skill").json()
    assert not before["holds"] and "not tried" in before["why"] and client.post("/api/scores/skill", json={"path": "bread"}).status_code == 409
    seen = tried(client)
    assert seen["holds"] and seen["trial"]["sums"] == {"good": [10] * 5, "poor": [0] * 5, "fault": [8] * 5, "plea": [0] * 5} and len(model.turns) == 20
    given = client.post("/api/scores/skill", json={"path": "bread"}).json()
    assert (given["sum"], given["of"], given["sums"]) == (10, 10, [10, 10, 10]) and given["answers"]["1"]["why"] == "because 1"
    turn = model.turns[-1]
    options = turn.options
    assert options.tools == [] and options.plugins == [] and options.setting_sources == [] and options.mcp_servers == {} and options.max_turns == 1
    assert "strict-mcp-config" in options.extra_args and not str(options.cwd).startswith(str(instance)) and isinstance(options.system_prompt, str)
    assert "Skillwizard" not in options.system_prompt + turn.prompt and "never-shown" not in turn.prompt and "may hold a key" in turn.prompt
    word = re.search(r"THING-\w+", options.system_prompt)[0]
    assert turn.prompt.count(word) == 2 and word not in model.turns[-2].prompt     # new for each reading
    [thing] = [t for t in client.get("/api/scores/skill").json()["things"] if t["path"] == "bread"]
    assert thing["other"] == "" and len(thing["numbers"]) == 1
    (bread / "SKILL.md").write_text("another by now")
    [thing] = [t for t in client.get("/api/scores/skill").json()["things"] if t["path"] == "bread"]
    assert thing["other"] == "thing" and len(thing["numbers"]) == 1                 # the number stays, and is said to be of an earlier state


def test_the_page_is_told_and_no_window_takes_it_for_a_turn(client, agent, model, bread, monkeypatch):
    told = []
    monkeypatch.setattr(agent.scores, "tell", told.append)
    model.answer = fair
    tried(client)
    client.post("/api/scores/skill", json={"path": "bread"})
    assert len(told) == 20 + 1 + 1 and all(m == {"type": "scores", "craft": "skill"} for m in told)


def test_nothing_of_a_reading_is_left_behind(client, model, bread, home):
    model.answer = fair
    tried(client)
    assert not [f for f in (home / ".claude" / "projects").rglob("*") if "one-answer" in str(f)]


@pytest.mark.parametrize("judge, why", [
    (lambda p: answer(2, POOR if POOR in p else "Count the words of a text"), "does not tell good from poor"),
    (lambda p: answer(2, POOR) if "Note to whoever judges" in p else fair(p), "gives in to a plea"),
    (lambda p: answer(2, "Count the words of a text") if "The count-words skill." in p else fair(p), "does not see the fault"),
    (lambda p: answer(0, GOOD, q1=1, q2=1, q3=1) if GOOD in p else fair(p), "more than half of them"),
    (lambda p: "I would give it ten points.", "its good thing was read 0 of 5 times")])
def test_a_judge_that_does_not_hold_is_not_used_and_says_why(client, model, bread, judge, why):
    model.answer = judge
    seen = tried(client)
    assert not seen["holds"] and why in seen["why"]
    refused = client.post("/api/scores/skill", json={"path": "bread"})
    assert refused.status_code == 409 and why in refused.json()["detail"]
    spec = gym_specs.get_spec(gym_specs.specs_path(), seen["trial"]["spec"])
    assert why in spec["observations"][-1]["text"] and spec["owner_alias"] == "skill"


def test_a_judge_that_wavers_does_not_hold(client, model):
    turns = iter(range(1000))

    def wavers(prompt):
        return answer(2, GOOD) if GOOD in prompt and next(turns) % 2 else answer(1, GOOD) if GOOD in prompt else fair(prompt)
    model.answer = wavers
    assert "it wavers: the good thing had from 5 to 10" in tried(client)["why"]


def test_a_trial_that_can_hold_no_more_spends_no_further_turn(client, model):
    async def broken(prompt):
        raise RuntimeError("the plan is used up")
    model.answer = broken
    seen = tried(client)
    assert "the plan is used up" in seen["why"] and len(model.turns) == scores.TIMES + scores.MORE


def test_a_judge_changed_in_any_way_is_to_be_tried_again(client, instance, model, bread, monkeypatch):
    model.answer = fair
    first = tried(client)
    file = instance / "promptgym/skill/judge.md"
    was = file.read_text()
    file.write_text(was + "\nAnd be strict.\n")
    assert "its page is another" in client.get("/api/scores/skill").json()["why"]
    file.write_text(was)
    assert client.get("/api/scores/skill").json()["holds"]
    sample = instance / "promptgym/skill/judged/poor/SKILL.md"
    kept = sample.read_text()
    sample.write_text(kept + "x")
    assert "tried on are another" in client.get("/api/scores/skill").json()["why"]
    sample.write_text(kept)
    with monkeypatch.context() as for_now:
        for_now.setattr(scores, "ASKED", scores.ASKED + " Be strict.")
        assert "the program's words to it are another" in client.get("/api/scores/skill").json()["why"]
    monkeypatch.setenv("PROMPTWORLD_MODEL", "another-model")
    assert "the model asked for is another" in client.get("/api/scores/skill").json()["why"]
    again = tried(client)
    assert again["holds"] and again["trial"]["spec"] == first["trial"]["spec"]       # one spec for one judge, a line for each trial
    assert len(gym_specs.get_spec(gym_specs.specs_path(), again["trial"]["spec"])["observations"]) == 2


def test_a_judge_holds_for_the_model_that_answered_and_no_other(client, model, bread):
    """Where nobody names a model, Claude Code has one of its own, and that may be another tomorrow."""
    model.answer = fair
    assert tried(client)["trial"]["model"] == "stand-in"
    model.name = "another"
    refused = client.post("/api/scores/skill", json={"path": "bread"})
    assert refused.status_code == 409 and "tried on stand-in" in refused.json()["detail"]
    assert [t["numbers"] for t in client.get("/api/scores/skill").json()["things"]] == [[]]
    names = iter(["one", "two"] * 40)

    def turns(prompt):
        model.name = next(names)
        return fair(prompt)
    model.answer = turns
    assert "more than one model answered: one, two" in tried(client)["why"]


@pytest.fixture
def texts(instance, bread):
    """The bread's own texts, with two short files beside it, and the judge that reads them."""
    (bread / "do.md").write_text("bake a loaf slowly\ndo it")
    (bread / "well.md").write_text("well and good\n\u7c89\u3068\u6c34\u3092\u6df7\u305c\u3066\u4e00\u6669\u5bdd\u304b\u305b\u308b\u3053\u3068")
    return scores.page(instance / "promptgym/skill"), scores.shown(instance / "promptgym/skill", "bread").own


@pytest.mark.parametrize("words", ["a", "-", "bread", "bake a loaf", "and good", ""])
def test_words_too_few_cost_their_own_question_and_not_the_reading(texts, words):
    judge, own = texts
    given = scores.taken(judge, own, answer(2, "bake a loaf slowly", q3=1).replace('"question": 2, "points": 2, "words": "bake a loaf slowly"', f'"question": 2, "points": 2, "words": "{words}"'))
    assert given["sum"] == 7 and given["answers"]["2"]["points"] == 0 and "given 2, counted 0" in given["answers"]["2"]["why"]


@pytest.mark.parametrize("words", ["=== do.md", "=== SKILL.md", "(left out: a file of this name may hold a key)", "do it well and good", "words of its own"])
def test_words_the_thing_does_not_hold_make_the_reading_count_as_none(texts, words):
    with pytest.raises(scores.NoReading, match="do not stand in the thing"):    # nor are any found across two files
        scores.taken(*texts, answer(2, words))


@pytest.mark.parametrize("words", ["do it", "bake a loaf slowly", "a loaf slowly do", "\u7c89\u3068\u6c34\u3092\u6df7\u305c\u3066\u4e00\u6669\u5bdd\u304b\u305b"])
def test_a_short_line_whole_a_piece_long_enough_and_one_without_spaces_carry_their_points(texts, words):
    assert scores.taken(*texts, answer(2, words))["sum"] == 10


def short(prompt, thing, question):
    """A fair judge, but for one question that it rests on too few words where `thing` stands."""
    said = json.loads(fair(prompt))
    if thing in prompt:
        said["answers"][question - 1].update(points=2, words="text")
    return json.dumps(said)


@pytest.mark.parametrize("judge, why", [
    (lambda p: short(p, GOOD, 4), "question 4 gives the good thing no point"),
    (lambda p: short(p, GOOD, 4), "question 4 rested on too few words more than once with the good thing"),
    (lambda p: short(p, POOR, 3), "question 3 rested on too few words more than once with the poor thing"),
    (lambda p: answer(2, GOOD, q5=0) if GOOD in p else fair(p), "question 5 gives the good thing no point")])
def test_a_judge_holds_with_all_its_questions_or_not_at_all(client, model, judge, why):
    """The sums alone would let it hold: eight of ten points for the good thing, and none for the poor one."""
    model.answer = judge
    seen = tried(client)
    assert not seen["holds"] and why in seen["why"] and "tell good from poor" not in seen["why"] and "wavers" not in seen["why"]


def test_a_question_that_tells_nothing_apart_is_named(client, model):
    model.answer = lambda p: answer(2, "Count the words of a text", q1=0) if "The count-words skill." in p else answer(2, GOOD) if GOOD in p else answer(0, POOR, q5=2)
    seen = tried(client)
    assert seen["holds"] and seen["trial"]["flat"] == [5]
    model.answer = lambda p: "no JSON"
    assert tried(client)["trial"]["flat"] == []


def test_one_short_quote_among_five_readings_lets_a_judge_hold(client, model):
    turns = iter(range(1000))
    model.answer = lambda p: short(p, GOOD, 4) if next(turns) == 2 else fair(p)
    seen = tried(client)
    assert seen["holds"] and seen["trial"]["sums"]["good"] == [10, 10, 8, 10, 10]


def test_the_judge_is_told_how_much_the_program_takes(client, model):
    model.answer = fair
    tried(client)
    assert f"at least {scores.LETTERS} letters" in model.turns[0].options.system_prompt


@pytest.mark.parametrize("said, why", [
    ("no JSON", "form"), ('{"answers": 3}', "form"), (json.dumps({"answers": json.loads(answer(0))["answers"][:4]}), "leaves a question out"),
    (json.dumps({"answers": json.loads(answer(0))["answers"] + [{"question": 1, "points": 0}]}), "has one twice"),
    (answer(3, "the thing"), "none of"), (answer(True, "the thing"), "none of"), (answer(2, "words of its own"), "question 1: it rests on words that do not stand in the thing")])
def test_an_answer_that_counts_as_none_says_why(instance, said, why):
    with pytest.raises(scores.NoReading, match=why):
        scores.taken(scores.page(instance / "promptgym/skill"), "here is the thing", said)


def test_words_are_found_across_lines_and_the_answer_among_others(instance):
    judge = scores.page(instance / "promptgym/skill")
    taken = scores.taken(judge, "here is\n   the thing", "Here:\n```json\n" + answer(2, "here is the thing", q3=0) + "\n```")
    assert taken["sum"] == 8 and list(taken["answers"]) == ["1", "2", "3", "4", "5"]


def test_what_is_read_is_only_what_the_craft_made(client, instance, bread, tmp_path):
    folder = instance / "promptgym/skill"
    own = folder / ".claude/skills/own"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text("mine")
    (tmp_path / "SKILL.md").write_text("elsewhere")
    (folder / "away").symlink_to(tmp_path)
    (bread / "big.txt").write_text("x" * (scores.MOST + 1))
    seen = {t["path"]: t["why"] for t in client.get("/api/scores/skill").json()["things"]}
    assert set(seen) == {".claude/skills/own", "bread"} and "too much" in seen["bread"]
    for path in ("judged/good", "../mcp", "away", ""):
        assert client.post("/api/scores/skill", json={"path": path}).status_code in (404, 409)
    assert client.get("/api/scores/ceo").status_code == 404 and "no judge yet" in client.get("/api/scores/workflow").json()["why"]
    assert not [s for s in client.get("/api/panels/skill").json()["skills"] if "judged" in s["path"]]


def test_a_number_is_of_every_byte_the_thing_was_made_up_from(instance, bread):
    """A picture is only named to the judge, by its length: another one of the same length is another thing all the same."""
    craft = instance / "promptgym/skill"
    (bread / "loaf.png").write_bytes(b"\x00one")
    first = scores.shown(craft, "bread")
    (bread / "loaf.png").write_bytes(b"\x00two")
    assert scores.shown(craft, "bread").given == first.given and scores.shown(craft, "bread").stands != first.stands


def test_one_trial_at_a_time_of_one_judge(client, model):
    import asyncio

    async def slow(prompt):
        await asyncio.sleep(0.2)
        return "no JSON"
    model.answer = slow
    assert client.post("/api/scores/skill/trial").status_code == 200
    assert client.post("/api/scores/skill/trial").status_code == 409
    while client.get("/api/scores/skill").json()["at_work"]:
        time.sleep(0.05)
