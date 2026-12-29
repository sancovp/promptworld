---
name: ingest-into-tome-app
description: "WHAT: turn a Claude Code directory into a tome and a standalone PromptWorld app over it. WHEN: the user hands you a directory to ingest, or asks for an app made of a system they have."
---

# ingest-into-tome-app — a Claude Code directory in, an app of its own out

The app rung of the tome ladder (`info → prompt → skill → rules → AIOS → framework → fold-into-tome → APP`). It takes a
directory that holds one or more AIOSes (a folder with a `CLAUDE.md` and a `.claude/` is one), makes each a framework of a
tome, and sets the directory's AIOSes up as the specialists of an instance of its own, whose leader wields that tome.

## What you are given

- `SOURCE` — the directory. Read it; never change it.
- `NAME` — the app's name, letters, digits and dashes.
- `AUTHOR` — whose tome it is.
- `APP` — where the app goes; inside your workspace, and empty.

## 1 — Ingest: the program lays the app out

`MAKE` is `make_app.py`, beside this file.

```bash
python3 "$MAKE" SOURCE APP --name NAME --author "AUTHOR"
```

It copies each AIOS to `APP/promptgym/<alias>/` and the whole directory's skills to `APP/skills/`, and writes the roster, the
settings and the tome's configuration. It prints which folder became which agent and what it left out, with why. Read both:

- a folder that is no agent of the system (its scripts, its documents) became one: empty `APP` and run it again with
  `--only <folder>,<folder>`, those that are;
- a file that only looks as if it held a key was left out: read it, and bring it by hand when it holds none;
- a part an agent needs was left out: bring it by hand without the key that kept it, and say so. Never copy a key.

A text an AIOS imports from the folder right above it (`@../shared.md`) comes along; one from further off is said, and is
yours to bring in and to name anew.

## 2 — Convert: a framework for each AIOS, in the app's own tome

1. For each AIOS run SkillTome's `skill2framework` skill, which writes it up and folds it into the tome that
   `APP/tome/tome.config.json` names. Check each file it made yourself before the next: its report is a claim.
2. Bind the tome with SkillTome's `bind-a-tome`.

Without SkillTome's plugin this stage cannot be done: say so, take `tome` out of `APP/promptworld.json`, and go on. The app
stands without one.

## 3 — Agentify: who they are

1. `APP/promptgym/archwizard.md` — who the leader is: what this system does, which specialist does what, that it tells a
   specialist to work only in its folder, and that it consults the tome first. Write it for this domain; do not copy the
   Archwizard's.
2. `APP/promptgym/agent_personas.json` — the leader's `name` and `label` under `ceo`; the others' names, where the program's
   guess from their first heading is not what a person would call them.
3. `python3 "$MAKE" --check APP` — until it says that nothing is lacking.
4. Start it: `python3 -m server --dir APP --port <a free one>`, from the program's folder, `$PROMPTWORLD_APP`.

## Done when

- `GET /api/health` lists the leader and every ingested alias, and names the tome's configuration;
- the leader, asked which of its frameworks fits a task, answers from the tome;
- a specialist, asked for something small, leaves the file in its own folder;
- `SOURCE` is as it was.

Say which of these you saw and which you could not try, and why.
