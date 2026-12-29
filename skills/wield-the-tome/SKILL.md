---
name: wield-the-tome
description: "WHAT: consult the author's skill tome and fold finished frameworks into it. WHEN: a task might fit something the author already made, or a build is finished."
---

# wield-the-tome — the tome this instance's agents wield

A tome is its author's whole book of what they have made: volumes of frameworks, each pointing at its skills, its plugin
and its posts. Whose tome it is, the instance's configuration says, and this skill names no place of its own. SkillTome
makes the tome, searches it and folds into it; its plugin carries the full procedure, `skilltome:wield-the-tome`. Where you
see that skill listed, follow it. This one is the shortest way in, from any folder of the instance.

## 1 — Before making anything: consult

```bash
python3 "$PROMPTWORLD_APP/server/tome.py" "<the task, in plain words>"
```

Each line is a skill's name, the full path of its `SKILL.md` and what it is for, the nearest first. Read the best match with
the Read tool and use it; make something new only when nothing fits, and say that nothing fit.

- It exits 1 when nothing in the tome shares a word with the task.
- It exits 2, saying why, when there is no tome to ask: none is configured, it was never bound, or SkillTome is not here.
  Tell the user in one line, then build without it. Never make up what a tome holds.

`$PROMPTWORLD_APP` is the program's own folder; every agent of an instance has it in its environment.

## 2 — After a build is finished: chapter it, then fold it in

With SkillTome's plugin loaded, its `skill2framework` skill writes the thing up (two posts, the steps a person follows, the
chapter, the framework's index skill, the plugin) and folds it into a volume. Never write a `## Frameworks` table by hand:
the fold is its only writer.

## 3 — An app you make may carry a tome of its own

An app over a tome is what you are, and what your outputs can become: bind a tome for it (`skilltome:bind-a-tome`) and name
its configuration in the app's own settings (`promptworld.json`, `"tome"`).

## Check

After a fold, `skilltree validate <the tome's tree>` reports no error, and the volume's table lists the framework.
