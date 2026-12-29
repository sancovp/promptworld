# PromptWorld — the term registry

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `../DESIGN.md`, every section. Each term is defined here once, by its defining sentence; every other page names the
term and links here. The terms of others stand in their registries: **tome**, **framework**, **manual**, the orders of a
SkillTome → [SkillTome's design](../../../base/skilltome/DESIGN.md) §3 and [its terms](../../../base/skilltome/design/terms.md).

## The directory codes the agent
The directory is what codes the agent.

## SkillWizard
A SkillWizard is specifically an agent that is in a program that SkillTome makes: the agent that the program launches, and
that agent has the AIOS.

## World
In a World, there is an agent like the top-level agent, the CEO-level agent of that World. The user talking to it can have it
start an agent team that can use all the other ones together. The app also has windows for chatting with or configuring any
of these agents. Each time the user talks to one is a different session than the one the CEO-level agent is using them all
in in a team.

## JobWorld
A sim where the team leader is a CEO of departments, receiving heartbeats and events from automations about the real world.

## GameWorld
A sim where you can set up an economic or trading game around something the agents can craft, and the team leader is a game
master.

## HealthWorld
Like a JobWorld but for your body, like Osmosis Jones, so the agents work together to make holistic analyses from your
records and stats.

## PromptWorld, as a pattern
A reactor where the CEO is able to call all the individual Wizards to work on a tome together. PromptWorld can even make all
these things as AIOS and Teams variants for itself and use them, or compose them into apps and publish them.

## What a World is after
A World is what happens after a Wizard: you turn each component in the main agent into its own specialized agent, and then
you have two levels of manufacturing granularity.

## The meta of all patterns
Some of them have their own specialized meta-compilers; PromptWorld is the one that treats them all as patterns, and is
really the meta for all of the patterns.

## Gym
A system where you talk to any agent, and what you talk about is files describing things you want them to use their
specialization to achieve.

## The base application, and an author's wizard
PromptWorld can't both be the PromptWorld base application of SkillTome and also be one author's SkillWizard: so we take
PromptWorld, make a Crystal Ball enabled Archwizard that knows that author's SkillTome, by running PromptWorld to make the
tome of their things, and the Conductor hits that PromptWorld, not the base one; it is like the Conductor's button to make
something with the parts that already exist, and it starts with prompts and moves in stages.

---

Beside **the directory codes the agent**: in programming, a *program and its interpreter* — the folder is the program, Claude
Code the interpreter, and no line of the server says who an agent is. It keeps that changing the text changes the behaviour;
it does not keep that the same text gives the same run: G6.

Beside **World**: in distributed systems, an *orchestrator with workers, each with a session of its own*. It keeps who calls
whom and that the sessions are apart; it says nothing of the domain and what drives a turn: G4. Each of the four patterns is a
World filled out, `{leader, specialists, domain, driver}`.

Beside **Gym**: a *laboratory notebook* — question, runs, observations, papers. It keeps the record and its order; the
notebook's keeper is here also who runs the experiment: G4.
