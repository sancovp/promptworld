---
name: run-the-team
description: "WHAT: start a team of your wizards that you lead, each at work in a session of its own. WHEN: a task needs the work of several crafts, each building on what another made."
---

# run-the-team — you lead your wizards on one task

One craft's piece of work you hand to that wizard's subagent (the Task tool): it is done inside your turn. A task that needs
several crafts, where one goes on with what another made, is a team's: a skill and the server it calls, a workflow and the
prompts of its agents.

## Start it

```bash
python3 "$PROMPTWORLD_APP/server/team_runs.py" "<the task, whole: what is to exist, and how it is seen to work>" --with skill,mcp
```

It answers at once with the run's id. Tell the person the id, who is at work on what, and that the page shows it on **Group**
under **Team**. Then end your turn: the team works by itself while you are free to be talked to, and at your next turn you are
told how it ended.

- It exits 1, saying why, when it cannot start: a run is at work already, or a name is no wizard of this instance.
- `--steps` is how many turns you may take in leading it, 30 when not given.

## Lead it

In the run you are asked, in a session apart from this conversation, whom to message next; each such message says in which form
to answer. Lead so:

1. Give a wizard one piece of work whole: what to make, where it is used, how it is shown to work. It sees nothing of the task
   but what you write.
2. Those whose work does not wait for another's start together.
3. A wizard's answer names the files it made. Pass such a file on to who builds on it by its full path; never retell it.
4. Have what was made tried where it is used, by who made it, before you end. What does not work goes back with what was seen.
5. A wizard whose answer begins with `ERROR` had no turn: ask it once more, then end and say so.
6. End with a report: what stands, where each file is, how it was seen to work, what does not.
