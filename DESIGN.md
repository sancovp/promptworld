# DESIGN — PromptWorld

## READ ORDER

PromptWorld is an application: agents that make the parts of Claude Code systems, over an author's tome, behind one web page.
This file is the head of its design; each section is a bridge to the page of `design/` that holds the detail and accounts for
every line of the code. It has no child design.

- before any term of the project is used → [design/terms.md](design/terms.md): World, Gym, SkillWizard, the four patterns
- for what it is, what it ends as, and where it stands among SkillTome, ChainCompiler, CAVE and SANCREV → What it is · §1
- for an agent: its folder, its turn, its conversations, the roster, the lead and its wizards → §2 · [design/agents.md](design/agents.md)
- for a setting, or before a path, a name or a model is written into the program → §3 · [design/agents.md](design/agents.md)
- for who may use the server, a route, a schedule, the terminal, the workbench → §4 · [design/server.md](design/server.md)
- for the page, before any change of how it looks → §5 · [design/page.md](design/page.md) · its rules in `.claude/rules/`
- for specs, research and papers → §6 · for the tome → §7 · for making a World or an app → §8
- for the image, the container, the plugin, the tests → §9 · [design/container.md](design/container.md)
- for what comes after this version, each stage written out → The versions · [design/stages.md](design/stages.md)
- for changing any of it → [the dev flow of a part](.claude/rules/22-seq-a-part.md) · of [a fault](.claude/rules/22-seq-the-faults.md) · of [the agents](.claude/rules/22-seq-the-agents.md),
  [the server and the page](.claude/rules/22-seq-the-server-and-the-page.md), [a version](.claude/rules/22-seq-a-version.md)
- ARCHIVE AND PROGRAM FOLDERS: `promptgym/` · `skills/`
- COPIES, GENERATED OUTPUT AND RUN EVIDENCE: `frontend/dist/`
- OUTPUTS OF USE: `workspace/`
- PROGRAM TEXT: `promptgym/` · `skills/` · `README.md`

## What it is

You talk to one agent, the Archwizard. It makes a component itself or hands it to one of its wizards, each the master of one
craft: skill, mcp, prompt, harness, team, cave_team, workflow, operating_system. It asks the author's tome before it makes
anything new, and a finished thing may go back into the tome. You may also talk to each wizard yourself, see several side by
side, put any of them on a schedule, and have the one whose craft it is research whether a thing you want can exist.

It ends as an APPLICATION: one container, its page and its agents. Its install shape is a Claude Code plugin whose
`install-promptworld` skill has the user's own agent build the image, start the container and hand over one address. The user
runs no command. It is free to run, change and share for oneself, under the GNOSYS Personal Builder License.

It names no person, no machine and no author's tome. Everything particular to one use is an **instance**: a folder with a
roster of agents, a lead, its wizards and a settings file. The program serves any such folder, and the one it ships with, its
own, is the worked example: the application can look at its own folders and show how an app over a tome is made.

## §1 Its place

**Over a tome.** SkillTome makes an author's tome, searches it and folds into it; PromptWorld is the base application whose
agents wield one ([the base application](design/terms.md#the-base-application-and-an-authors-wizard)). PromptWorld holds no
second search, fold or chapter chain: it loads SkillTome's plugin and calls SkillTome's own functions (§7). It sits at both
ends of the ladder `component → AIOS → framework → fold-into-tome → app`: at its bottom it makes the parts, at its top it is
the app. An app over a tome is itself something another agent may call: a skill that starts a distant AIOS with agents in it,
led by whoever started it (V2.0.0).

**A World.** It is what a wizard becomes when each component of its agent is made an agent of its own ([what a World is
after](design/terms.md#what-a-world-is-after)). The lead stays a full wielder, so there are two grains at once: it makes the
whole itself, or has each part made by the one who knows that craft.

**On CAVE.** The server is a CAVE application. CAVE gives the web server, the schedules' clock and the place an agent stands
in; PromptWorld gives the agent. CAVE's own check of who may call stands under PromptWorld's (§4). A fault of CAVE is mended
in CAVE.

**On Claude Code.** A turn is Claude Code, run headless through the Claude Agent SDK. PromptWorld writes no agent loop, no
tool and no skill mechanism: what an agent can do is what Claude Code finds in its folder and in the plugins it loads.

**Beside cave-teams.** The Cave Teamwizard makes teams with cave-teams' plugin and package. The lead's own team runs on it too.

**Beneath SANCREV.** The Conductor reaches an author's PromptWorld through its treeshell, as it reaches every World, over the
client (P33). PromptWorld stands alone: it is wired to no other World, and nothing of it knows of them but the patterns its
`compile-a-world` skill teaches.

## §2 The agents

Changed by [the flow of the agents](.claude/rules/22-seq-the-agents.md).

[design/agents.md](design/agents.md) holds each part and the code.

- **P1 · a turn.** Claude Code in the agent's folder, with that folder's settings alone. One at a time for each agent; one
  that fails says so and is never taken for an answer.
- **P2 · conversations.** Each agent has many, one of them active; a person begins, leaves and takes up any.
- **P3 · the roster.** One file names an instance's agents. An entry with a folder is an agent; no line of the program does.
- **P4 · the wizards.** Eight folders, one for each craft, each the whole of what its wizard is; a shared world, a shared
  base prompt and a shared worker beside them.
- **P5 · the lead.** The Archwizard, with a subagent for every wizard, made from that wizard's own folder. The two halves,
  what the lead hands over and what a person asks a wizard, share the folders and nothing else.
- **P28 · the lead's team.** For a task that needs several crafts the lead starts them as a team, each at work in a session of
  its own, at once, and leads it by cave-teams from a session of its own; it stays free to be talked to, and is told how the run
  ended ([design/server.md](design/server.md)).

## §3 The settings and the records

Changed by [the flow of the agents](.claude/rules/22-seq-the-agents.md).

- **P6 · the settings.** One table, one module, one file in the instance; the environment stands over the file. A setting
  there is none of is refused.
- **P41 · tool servers.** The settings name the tool servers an agent has, for all of them or for one. A key is named there as
  `$NAME` and read from the environment. A server that cannot be had on this machine is left out, and the health names it, so an
  instance made where it is still stands where it is not.
- **P7 · the provider.** With a provider's key the turns run on the provider, MiniMax-M4 by default; with none they use the
  login Claude Code has. Never an `ANTHROPIC_API_KEY` found lying in the environment.
- **P8 · the records.** Conversations, profiles, layouts, specs: JSON files changed whole, one change at a time, and never
  written over when they cannot be read.

## §4 The server

Changed by [the flow of the server and the page](.claude/rules/22-seq-the-server-and-the-page.md).

[design/server.md](design/server.md) holds each part and the code.

- **P9 · who may use it.** Whoever reaches the server has an agent that runs commands, a terminal and the files. So it
  answers this machine alone, and refuses other websites' pages; opened wider it asks every request for the instance's key,
  CAVE's own routes among them, and with no key it does not start.
- **P10 · the live stream.** Every event of every turn, under its agent's name, on one socket.
- **P11 · the workbench's files.** The instance's folder, and no path outside it.
- **P12 · the terminal.** A shell of the server's user, for signing in and for work by hand; it ends with its page.
- **P13 · names and pictures.** A user's own stand over the roster's.
- **P14 · schedules and heartbeats.** CAVE's clock asks for a turn when a job is due. A job's file holds no address and no
  key. The instance's CAVE has a data folder of its own, so it never runs what another program scheduled.
- **P40 · what changes is seen.** A file changed by an agent's own tools, by the terminal or by another program is shown on every
  open page within seconds, as the workbench's own changes are; and what an agent is asked, by a schedule, by a caller outside or
  on another page, stands in its window with the answer.
- **P33 · worked from outside.** `promptworld_client.py` is one file that needs nothing but Python: with an instance's address and
  key it lists the agents, asks one, starts the lead's team, says how the run stands and stops it. It is what the Conductor's
  button stands on: a family of nodes in the treeshell, made in the treeshell's own project, over this file. A person at the page
  and a caller outside talk to the Archwizard in one conversation, each seeing what the other said. The Conductor calls an
  author's instance, never the base one.
- **P15 · a team's window.** What a cave-teams run tells is shown in the Cave Teamwizard's window.
- **P34 · panels of each agent's own.** Beside an agent's window stand the workspace and the panels the roster names for its
  craft: its skills as Claude Code would list each, its tool servers with every tool to be called by hand, its team drawn; and
  panels of the instance's own, `panels/<name>.js`, a function the lead or a person writes, whose drawing the page shows while the
  function itself reaches nothing
  ([design/server.md](design/server.md)).

## §5 The page

Changed by [the flow of the server and the page](.claude/rules/22-seq-the-server-and-the-page.md).

- **P16 · the page.** Six pages behind one rail: Main, Specialist, Group, Crons, Gym, Courses; the terminal under all. Its windows are
  the roster's. [design/page.md](design/page.md) holds its parts and the code; `.claude/rules/` holds how it is made: the
  libraries at their full strength, and every change looked at in the rendered page.
- **P39 · what is made is scored.** A craft's judge, a page of questions its wizard writes, reads a thing the craft made and gives a
  number with the words it rests on; the program adds up. It is used only once its trial held: the same thing the same number, the
  good above the poor, a fault seen, a plea that brings nothing. The panel `scores` shows it; nothing is read unasked
  ([design/server.md](design/server.md)).
- **P35 · the editor extended from within.** The agent beside the editor is asked about the lines selected, from the editor's own
  menu; any other agent from its command palette. What others change in the workspace, an agent, the terminal or a program, open or
  not, stands above it as a difference until a person keeps it or puts it back.
- **P36 · courses.** A framework of the tome read and followed: its two posts and its steps, beside the lead, who wields the same
  tome, so that what is taught is done at once. SkillTome makes them; a skill of the tome that carries its chapter is a course.
- **P17 · layouts of several agents.** On Group: which stand side by side, in which order, colour and name, kept by name.
- **P29 · the team's run on the page.** On Group: the task and how it stands, and a window for the lead and for each member as they
  work.

## §6 The Gym

Changed by [the flow of the server and the page](.claude/rules/22-seq-the-server-and-the-page.md).

- **P18 · specs and research.** A [Gym](design/terms.md#gym) is a layer over the wizards, no agent and no World of its own. A
  person writes what they want to exist, or to know why it cannot yet, and gives it to the wizard whose craft it is. The
  wizard researches it, once or on a schedule until it is stopped: it sends a subagent to test whether the thing works, finds
  what is proven and what is not and why, and writes a paper. Observations, runs and papers stand under the spec. A craft
  whose work must be run by whoever researches it, a native team, is marked so in the roster and is never researched by
  itself. A turn that failed is noted and makes no paper. Marking a paper published is the author's mark and sends nothing.

## §7 The tome

Changed by [the flow of the agents](.claude/rules/22-seq-the-agents.md).

- **P19 · the tome, by its configuration.** The one thing the program reads of a tome is its configuration, SkillTome's
  `tome.config.json`: named by the instance's setting, else by `SKILLTOME_CONFIG`, else the nearest to the instance's folder.
  An agent asks it with one command from any folder and gets the nearest skills, each with the file to read. With no tome,
  or none bound, it says which and goes on. It reads the tome's files, with CartON and without it. The container shows a tome
  to its agents to read only.
- **P20 · the tome's skills.** `wield-the-tome` is the way in; the full procedure, the chapter chain and the fold are
  SkillTome's plugin, which the lead loads.

## §8 Worlds and apps

Changed by [the flow of the agents](.claude/rules/22-seq-the-agents.md).

- **P21 · the patterns.** `compile-a-world` treats every World as a pattern, `{leader, specialists, domain, driver}`, on two
  axes: whether a leader hands out work or peers trade, and whether the outside or a loop within drives a turn. It reuses one
  or combines them; the aim is something new. There is no button that makes any World from a sentence. `gameworld-generator`
  makes a [GameWorld](design/terms.md#gameworld) from a mode's configuration.
- **P22 · an instance is an app.** Another roster, lead, wizards and settings file, served by the same program with `--dir`,
  is another World. No domain is written in Python.
- **P23 · a directory made an app.** `ingest-into-tome-app` turns a Claude Code directory into such a folder: each AIOS in it
  a wizard and a framework of a tome of the app's own, and a lead that wields that tome.
- **P30 · what of it a program does.** `make_app.py`, beside the skill, reads the source and never changes it. It finds the
  AIOSes, or takes those named, and copies each to a wizard's folder with what it imports from right above it; it leaves behind,
  and says each, keys and logins by a file's name and by what stands in it, session records, archives nobody can look into and
  links that lead out or to any of these; the folders tools make are passed over by their names; it writes the roster, the settings and
  the tome's configuration; and it says what a folder still lacks to be an app. Who the leader is, what each AIOS is for and the
  frameworks' writing are the agent's, by the skill.
- **P31 · the application through its own rung.** The same done to this application's own wizards gives an app with every one of
  them whole. So an instance holds all that an agent is, and what an agent is stands nowhere but in its folder and in the texts
  it imports.

- **P32 · an author's own wizard.** [The base application is never one author's
  wizard](design/terms.md#the-base-application-and-an-authors-wizard). `fill-out-for-an-author` makes one: the author's tome is
  bound first; `fill_out.py` then lays an instance out in a folder of its own, the same wizards and skills, a lead that says
  whose it is, and settings that name the tome. Whose it is comes from the tome's configuration alone. Where Crystal Ball is, its
  wizard is a tool server of the lead's, so it reaches every made thing by its address; where it is not, the instance runs from
  its tome. What it makes climbs in stages of one stuff, each harder than the last: prompts, then AIOSes, then their apps, then
  whole tomes.

- **P37 · the ways in.** Each craft has a page outside, "build one", that shows one made and leads to installing. The pages are the
  business's site; what they are made of stands here, so that a page never says of a craft what it does not do. `way-in.md` in the
  craft's folder says what one is to somebody who does not know the word. `worked/` holds one thing the wizard really made, as it
  left it, with the words it was asked in and the number its judge gave it (P39). `show-a-craft` takes such a thing in, only with a
  number for it as it stands, and gives each craft's page and files out into a folder; it sends nothing
  ([design/agents.md](design/agents.md)).

## §9 The container, the plugin and the tests

Changed by [the flow of a version](.claude/rules/22-seq-a-version.md).

[design/container.md](design/container.md) holds each part and the code.

- **P24 · the image.** Built from this folder and the packages it stands on, from a checkout or their public repositories; it
  holds no key, no login and no tome.
- **P25 · the container.** It answers this machine alone, with a key made when it is started. The agents, their conversations
  and the login stand on volumes, so a newer image serves the same agents. This machine's Claude login is copied in only when
  it is asked for.
- **P26 · the plugin.** The manifest, the licence and `install-promptworld`, the skill by which the user's agent does the
  whole deploy.
- **P27 · the tests.** On an instance and a home of their own, with a stand-in for the model: no test asks a model anything,
  and none reads the machine's own set-up. The container's own trial asks for two real turns.

## The versions

Each goes by [the flow of a version](.claude/rules/22-seq-a-version.md).

- **V1.0.0 · the workshop.** The Archwizard, the wizards, the page and the Gym, in one container.
- **V1.1.0 · the base application.** Everything above but the lead's team, the maker of apps, the client, tool servers and the author's wizard: one configuration, one roster, an instance that is a folder, the server
  closed by default, the tome by its own configuration, turns in order, every text true, tests.
- **V1.2.0 · the lead runs its team.** The Archwizard starts a team of the wizards, each in a session of its own, and the
  person watches it: P28, P29, above.
- **V1.3.0 · an app over a tome, made by program.** A directory of AIOSes made an app that wields its own tome; the
  application's own wizards through the same rung: P30, P31, above.
- **V1.4.0 · worked from outside.** Another program gives it work and reads what came of it, and an open page shows all that is
  asked and all that changes: P33, P40, above.
- **V2.0.0 · an author's wizard.** PromptWorld filled out for one author, over Crystal Ball where that is, reached by the Conductor: P32,
  P41, above.
- **V2.1.0 · a craft's own things beside its window.** Panels, the editor extended from within, courses: P34, P35, P36, above.
- **V2.2.0 · what is made is scored.** Each craft's judge, used once it holds: P39, above.
- **V2.3.0 · what is made is shown.** What a craft's way in from outside is made of: P37, above.
- **V3.0.0 · it makes its next version.** A copy at work in a container of its own, a gate it cannot change, a person's yes, and the
  way back: P38.

[design/stages.md](design/stages.md) writes each of them out.
