"""The lead's team: members at work at once in sessions of their own, on cave-teams itself, with a stand-in for the model."""
import asyncio
import json
import time

import pytest

import settings


@pytest.fixture
def team(client, model, agent):
    """Answers for a run. The lead messages both members at once, waits for each, and ends; a member says what it made."""
    model.asked = []

    async def answer(prompt):
        model.asked.append(prompt)
        if "TEAM LEADER" not in prompt:
            return "made by a member" if "make" in prompt.lower() else f"heard: {prompt}"
        if "STILL RUNNING" in prompt:
            return '{"wait": true}'
        if "UPDATE" in prompt:
            return '{"end": true, "report": "both are made"}'
        return '{"to": ["skill", "mcp"], "prompt": "make your part"}'
    model.answer = answer
    return client


def ended(client, run_id, within=20):
    for _ in range(int(within / 0.05)):
        run = client.get(f"/api/team-runs/{run_id}").json()
        if run["state"] != "working":
            return run
        time.sleep(0.05)
    raise AssertionError(f"still at work: {run}")


def test_members_work_at_once_in_sessions_of_their_own(team, model, agent):
    team.post("/api/gym/skill", json={"request": "hello from a person"})
    before = team.get("/api/conversations/skill").json()
    at_work, most = [0], [0]
    plain = model.answer

    async def slow(prompt):
        if "TEAM LEADER" in prompt:
            return await plain(prompt)
        at_work[0] += 1
        most[0] = max(most[0], at_work[0])
        await asyncio.sleep(0.3)
        at_work[0] -= 1
        return await plain(prompt)
    model.answer = slow
    run = team.post("/api/team-runs", json={"task": "a skill and its server", "members": ["skill", "mcp"]}).json()
    assert run["state"] == "working"
    assert team.post("/api/team-runs", json={"task": "another", "members": ["skill"]}).status_code == 409   # one at a time
    done = ended(team, run["id"])
    assert (done["state"], done["report"]) == ("done", "both are made") and most[0] == 2
    assert {e["kind"] for e in done["events"]} >= {"dispatch", "response", "report"}
    assert team.get("/api/conversations/skill").json() == before      # the person's conversation is as it was
    turns = [t for t in model.turns if "make your part" in t.prompt]
    assert {t.options.cwd for t in turns} == {str(agent.gym.agent_dir(c)) for c in ("skill", "mcp")}
    lead = next(t for t in model.turns if "TEAM LEADER" in t.prompt)
    assert str(agent.lead_plugin) in [p["path"] for p in lead.options.plugins]     # it has in a run what it has elsewhere
    assert not [t for t in turns if str(agent.lead_plugin) in [p["path"] for p in t.options.plugins]]
    assert "Archwizard" in lead.options.system_prompt["append"] and "You lead a team now" in lead.options.system_prompt["append"]


def test_the_lead_is_told_once_of_a_run_that_ended(team, model):
    run = team.post("/api/team-runs", json={"task": "a skill", "members": ["skill", "mcp"]}).json()
    ended(team, run["id"])
    plain = model.answer

    async def broken(prompt):
        raise RuntimeError("no network")
    model.answer = broken
    team.post("/api/chat", json={"message": "are you there?"})   # a turn it did not have tells it nothing
    model.answer = plain
    team.post("/api/chat", json={"message": "well?"})
    assert model.turns[-1].prompt.startswith("well?") and "both are made" in model.turns[-1].prompt
    team.post("/api/chat", json={"message": "and now?"})
    assert model.turns[-1].prompt == "and now?"


def test_a_member_that_fails_is_told_to_the_lead_as_a_failure(team, model):
    plain = model.answer

    async def broken(prompt):
        if "TEAM LEADER" not in prompt:
            raise RuntimeError("no network")
        return await plain(prompt)
    model.answer = broken
    run = ended(team, team.post("/api/team-runs", json={"task": "a skill", "members": ["skill", "mcp"]}).json()["id"])
    said = [e["data"]["text"] for e in run["events"] if e["kind"] == "response"]
    assert said and all("ERROR" in text and "no network" in text for text in said)


def test_a_lead_that_cannot_answer_ends_the_run_as_failed(team, model):
    async def none(prompt):
        raise RuntimeError("no network")
    model.answer = none
    run = ended(team, team.post("/api/team-runs", json={"task": "a skill", "members": ["skill"]}).json()["id"])
    assert run["state"] == "failed" and "no network" in run["report"]
    model.answer = lambda prompt: '{"end": true, "report": "fine"}'
    assert team.post("/api/team-runs", json={"task": "again", "members": ["skill"]}).status_code == 200   # the place is free


def test_a_run_is_stopped_after_the_turns_at_work_and_a_person_is_heard(team, model):
    said, plain = [], model.answer

    async def slow(prompt):
        said.append(prompt)
        if "TEAM LEADER" in prompt:
            return '{"wait": true}' if "STILL RUNNING" in prompt else '{"to": "skill", "prompt": "make it"}'
        await asyncio.sleep(0.2)
        return await plain(prompt)
    model.answer = slow
    run = team.post("/api/team-runs", json={"task": "a skill", "members": ["skill"]}).json()
    assert team.post(f"/api/team-runs/{run['id']}/say", json={"message": "a short one"}).status_code == 200
    while not any("a short one" in p for p in said):
        time.sleep(0.02)
    assert team.post(f"/api/team-runs/{run['id']}/stop").status_code == 200
    assert ended(team, run["id"])["state"] == "stopped"
    assert team.post(f"/api/team-runs/{run['id']}/stop").status_code == 409


@pytest.mark.parametrize("when", ["beginning", "end"])
def test_a_run_whose_record_cannot_be_written_holds_no_place(when, team, agent, monkeypatch):
    runs, plain = agent.runs, agent.runs._change

    def full(run_id, event=None, **changes):
        if (when == "beginning" and changes.get("state") == "working") or (when == "end" and "ended" in changes and changes["ended"]):
            raise OSError("no space left on device")
        return plain(run_id, event, **changes)
    monkeypatch.setattr(runs, "_change", full)
    if when == "beginning":
        with pytest.raises(OSError):
            runs.start("a skill", ["skill", "mcp"])
    else:
        runs.start("a skill", ["skill", "mcp"])
        for _ in range(400):
            if runs._at_work is None:
                break
            time.sleep(0.05)
    assert runs._at_work is None
    monkeypatch.setattr(runs, "_change", plain)
    assert ended(team, team.post("/api/team-runs", json={"task": "again", "members": ["skill", "mcp"]}).json()["id"])["state"] == "done"


def test_what_cannot_be_run_is_refused_with_why(team):
    for body in ({"task": "", "members": ["skill"]}, {"task": "x", "members": []}, {"task": "x", "members": ["baker"]},
                 {"task": "x", "members": "skill"}, {"task": "x", "members": ["../skill"]}):
        assert team.post("/api/team-runs", json=body).status_code == 400, body
    for run_id in ("none", "..", "%2e%2e"):
        assert team.get(f"/api/team-runs/{run_id}").status_code == 404


def test_a_run_the_server_did_not_live_to_end_is_marked_broken_off(team, model, agent):
    from server.team_runs import TeamRuns

    root = settings.data_dir() / "teams"
    (root / "abc").mkdir(parents=True)
    (root / "abc" / "run.json").write_text(json.dumps({"id": "abc", "task": "x", "members": ["skill"], "state": "working",
                                                       "started": "2026-01-01", "report": "", "told": False}))
    again = TeamRuns(agent.apart, lambda *_: None, lambda _: None, agent.gym.types, "ceo", root)
    assert again.get("abc")["state"] == "broken off" and "broken off" in again.news()[0]
