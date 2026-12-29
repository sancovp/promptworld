# The agents, the settings and the records

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `../DESIGN.md` §2 and §3: P1 to P8. Then every line of the program's root modules.

## A turn — P1

A message for an agent becomes one run of Claude Code. It stands in the agent's folder and is given that folder's settings
alone (`setting_sources=["project"]`): the `CLAUDE.md` there and the skills, rules and subagents under its `.claude/`, never
the user's own `~/.claude`, nor what the folders above the agent's tell whoever works in them. That is the isolation, and it holds for the lead as for the wizards. Beside its folder an agent is
told a few lines that hold for all: that its folder is all it is, and all it works in. Whole messages are streamed, not their
pieces, since the page adds texts up.

**One at a time.** Two turns that go on in one session would part it. So an agent has one turn at work, and the next, whoever
asked for it, begins when it ends. A heartbeat that comes while a person's question is being answered is answered after it. An
agent is never interrupted in a turn.

**A failed turn is said to be one.** No provider, a refusal, too long a time: the reply is the reason, `last_turn_ok` is
false, and it comes with the reply, since another turn may begin the moment this one ends; the page's window ends the turn with that reason. So a schedule, the Gym and a caller outside tell it from an
answer. Nothing is tried a second time by itself. A conversation begins a new session in one case alone: when Claude Code no
longer has the session's file.

**Compaction** is a turn that says `/compact`; Claude Code does it and says so in the stream.

## Conversations — P2

Claude Code keeps what was said, one file for each session. The registry keeps which conversations an agent has and which is
active; a turn goes on in the one that is active when it is asked for, and leaves its session there, in the conversation it began in, though it waited and another is active by then. A person may begin a new one, and take an old one up with all that was said in it.
A conversation is called by its first words.

## The roster and the wizards — P3, P4

`promptgym/agent_personas.json` lists the agents. An entry is an agent when `promptgym/<alias>/CLAUDE.md` is there; `ceo` is
the lead. An entry holds the name and picture shown, a label and a colour, and whether the Gym may research the craft by
itself. Adding an agent is a folder and an entry; [the directory codes the agent](terms.md#the-directory-codes-the-agent).

Each of the eight wizards' `CLAUDE.md` has one form: who it is, what it does, the world it stands in, what it knows of its
craft (how to build one, how to judge one), its loop, its chain of reasoning, and a closing. It is wrapped in a tag of the
wizard's own name, since a name repeated at the top and the bottom is what later calls the persona up. It knows its own craft
and which wizard to pass other work to: the crafts stand on a ladder, `skill` used by `harness`, `workflow` and `team`, those
used by `operating_system`, with `prompt` under every agent and `mcp` giving any of them tools.

What they share stands once and is imported by its path (`@../world-context.md`): the world, a tower of wizards, which one
file re-themes, and the base prompt, doc-mirror's own, so that every agent keeps its folder's notes by one method. Claude Code
follows an import in a `CLAUDE.md` alone, and one that leads out of the folder only once a person has allowed it; nobody sits
at a headless turn. So the shared texts are given beside the folder's own, read anew at each turn (`from_above`); the lead's
persona, which goes in as a system prompt, and a subagent's definition are written out whole (`with_imports`).

**What the folders above hold.** Claude Code takes more than an agent's own folder: on the way up it reads what each folder
tells whoever works there. None of it is the agent's, and it is kept out thing by thing:

| what | how far up Claude Code goes | how it is kept out |
|---|---|---|
| `CLAUDE.md`, rules | to the disk's root | named in `claudeMdExcludes` |
| the repository's state: branch, last commits, changed files, its user's name | the repository the folder is in | `includeGitInstructions` off |
| tool servers in `.mcp.json`, which it starts asking nobody | to the disk's root | `strict-mcp-config`; the agent's own and its plugins' are named (`settings.tool_servers`), in a file for this user alone that is gone when the turn ends, or at the next start, since a key may stand among them, one that an older version left included |
| skills, subagents, commands, workflows in `.claude/` | to the home folder or the repository's root | nothing leaves them out, so the turn is refused where there are any, naming the folder |

The two settings are taken by a Claude Code of 2.1.78 or newer. The newest at hand is run, the one on the path or the one the
Agent SDK brings; an older one is not run where there is something above. Settings, hooks and output styles are read of the
agent's own folder alone. `--new --dir <a new folder>` lays an instance out where nothing stands above. No `CLAUDE.md` stands beside
the roster, since it would be given to every wizard. What stands in the instance's own `.claude/` is given to all its agents;
the program puts nothing there: what the lead alone has, its subagents and the instance's skills, is a plugin among the records,
`lead`, made anew at each start.

Every wizard has the shared worker: a subagent with no craft of its own that does one piece of work in the wizard's folder.
It gives each of them the same hands without the lead's view of everything.

**Plugins.** Every agent loads the base kit, which says what each Claude Code part is and the steps to make one. The lead loads SkillTome besides, the Cave
Teamwizard cave-teams. A tool server (P41) is named the same way, for all or for one; an agent in a team run has what it has
elsewhere. A plugin more for one agent, an evaluator of skills for the Skillwizard say, is a line in the settings.

A plugin's hooks run in every turn of the agents that load it, and what they say goes to the provider with it. So the
application loads by itself only plugins that say nothing of a person. doc-mirror, whose method the base prompt teaches, is
loaded where a person names it; without it an agent keeps the same notes as plain files,
and every part of the prompt that names its skills says for which of the two it holds.

## The lead — P5

The Archwizard stands in the instance's own folder and has a subagent for each wizard, made at every start from that wizard's
`CLAUDE.md` with one sentence more: to work only in that folder. It reaches them by Claude Code's own way of calling a
subagent; there is no bridge and no tool server between. It is told what it carries, and to name only what it sees listed.

The lead builds a thing itself or hands it over, and asks the tome before either. Two crafts make teams, told apart by how:
the Teamwizard's are Claude Code's own, interactive and of one model; the Cave Teamwizard's run from code, mix models, run
unattended and are watched.

## Settings and the provider — P6, P7

`python3 -m settings` lists them with what each is set to. The environment stands over the instance's `promptworld.json`, and
that over the default. The file is refused when it names a setting there is none of: a misspelt one would be passed over in
silence. No key goes into it.

The provider is any that speaks Anthropic's protocol: an address, a token and a model. With a token and nothing else said it
is MiniMax with `MiniMax-M4[1m]`, whose mark has Claude Code use the whole context. With no token Claude Code's own login is
used, and no model is named, so it is the login's own. A folder that holds neither says so at the first turn.

## The records — P8

One JSON file for each kind, in the instance's `.promptworld/` unless `data` names another folder. A change reads, changes and
writes under the file's own lock and the new file takes the old one's place in one move. A file that cannot be read stops the
change and is left as it is.

## The ways in — P37

A page that says what a wizard can do is believed when it shows one thing the wizard did. So nothing on it is written for it. The
way in says what one is, what a person has in the end, what they tell the wizard, what it may ask back and what to know before; it
promises no time and no money. The worked thing is taken from an instance where a wizard made it, whatever its number, and is not
mended. What is given out is the files whose texts the judge read, byte for byte as it read them, and nothing else: a thing that holds
anything more is refused, a repository with its history, an archive, a picture, a link, a folder the judge passes over. `ways_in.py
--take` also refuses a thing with no number for it as it stands, a number by another page than the judge has here, empty words, a
second thing where one is, and whatever may hold a key or names somebody's home folder, a mail address or whoever runs it, the page itself among it.
Any other name is for whoever reads the files before they are handed over. Given out, a craft
is a folder: `page.md`, put together from the way in, the words asked, the files, the number with every question's points and reason,
and the README's own words on installing; `asked.md`; the thing. Nothing is written while any of the crafts asked for lacks a part,
has a thing changed since, or a judge whose page is another. The program runs from the application's checkout alone: an instance and
an author's wizard have no use for it.

<!-- the code -->

## `settings.py` — 206 lines

The one place the configuration is read (P6, P7). Without it a path, a model or a key would stand in each module that needs one. It is imported by every module that has a setting to ask for, and reads the environment and the instance's `promptworld.json`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-51 | The table of the settings, each with its variables, its default and what it is; which are secret; the provider's model; the plugins found beside the application in a checkout. | — |
| 52-54 | `instance` — The folder of the instance served: the lead, its wizards and their configuration. | `p_main_agent.py`, this file, `promptworld_client.py`, `promptgym.py`, `server/promptworld_agent.py` |
| 55-67 | `_file` — Reads the instance's settings file; a setting there is none of is refused by name. | this file, `server/team_runs.py`, `server/scores.py` |
| 68-76 | `get` — One setting, in the kind of its default. | — |
| 77-81 | `data_dir` — The folder this instance writes its own records to. | this file, `server/promptworld_agent.py`, `server/__init__.py`, `server/promptworld_server.py` |
| 82-88 | `data_root` — That folder, made when it is not there. | `p_main_agent.py`, `convo_registry.py`, `server/group_templates.py`, `server/agent_profiles.py`, `server/scores.py` |
| 89-98 | `provider` — What a turn's Claude Code is given: the environment that points it at the provider, and its model. | `p_main_agent.py`, this file, `server/scores.py`, `server/promptworld_server.py` |
| 99-103 | What each Claude Code said its version is. | — |
| 104-116 | `_version` — A Claude Code's version, in numbers; none for one that does not answer, which is asked again the next time, since a busy machine may only have been slow. | this file |
| 117-124 | `_brought` — The Claude Code the Agent SDK brings, where it brings one. | this file |
| 125-132 | `claude` — The Claude Code to run, or None for the one the Agent SDK brings. | `p_main_agent.py`, this file, `promptgym.py`, `server/promptworld_agent.py`, `server/scores.py` |
| 133-137 | `claude_version` — The version of the Claude Code the turns run, in numbers; none when it does not answer. | `p_main_agent.py`, `server/promptworld_server.py` |
| 138-155 | `tool_servers` — The tool servers (MCP) these folders name, an agent's own or a plugin's: in `.mcp.json`, or in a plugin's manifest. | `p_main_agent.py` |
| 156-168 | `plugins` — The plugin folders one agent loads: what is set for every agent (`*`) and for it, else what stands beside the application in a checkout. | `p_main_agent.py`, this file, `server/team_runs.py`, `server/tome.py` |
| 169-175 | `tools` — The tool servers one agent has: those of every agent (`*`) and its own. | `p_main_agent.py`, this file, `server/promptworld_server.py`, `server/panels.py` |
| 176-180 | `tools_missing` — The tool servers named for an agent that cannot be had here. | `server/promptworld_server.py` |
| 181-195 | `_tools` — Each server named for an agent, or none in the place of one that cannot be had. | this file |
| 196-202 | `main` — Prints every setting with what it is set to, a secret only as set or not set (`python3 -m settings`). | this file, `promptworld_client.py`, `server/team_runs.py`, `server/tome.py`, `server/__main__.py` |
| 203-206 | Run as a command. | — |

## `store.py` — 49 lines

The records' one way in and out (P8). Conversations, profiles, layouts and specs are all changed by a person, a schedule and an agent's turn at once; each module would otherwise lose changes in its own way. Used by `convo_registry.py`, `server/agent_profiles.py`, `server/group_templates.py` and `server/gym_specs.py`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-19 | What the module promises, and the locks, one for each file. | — |
| 20-22 | `_lock` — The lock of one file, the same for every caller. | this file, `server/changes.py`, `server/scores.py` |
| 23-36 | `read` — The records; none when the file is not there. | this file, `p_main_agent.py`, `promptworld_client.py`, `convo_registry.py`, `server/group_templates.py` |
| 37-49 | `changing` — The records, to be changed inside the `with`; written when it ends, and not when it raises. | `convo_registry.py`, `server/group_templates.py`, `server/team_runs.py`, `server/agent_profiles.py`, `server/scores.py` |

## `convo_registry.py` — 148 lines

Who said what in which conversation is Claude Code's to keep; which conversations an agent has, and which one goes on, is kept here (P2). The runner asks it which session to resume and tells it what a turn left; the conversations' routes list, begin and take up through it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-22 | The form of the records, and the imports. | — |
| 23-24 | `_now` — The time as it is written. | this file, `server/changes.py`, `server/team_runs.py` |
| 25-29 | `ConvoRegistry` — Persistent per-alias multi-conversation store (active pointer + conversation list). | `p_main_agent.py` |
| 30-31 | `ConvoRegistry.__init__` — The file it keeps; the instance's own when none is given. | — |
| 32-35 | `ConvoRegistry._read` — The records in their one form. | this file, `server/scores.py`, `server/panels.py` |
| 36-44 | `ConvoRegistry._changing` — The records, to be changed inside the `with`, no other thread changing them meanwhile. | this file |
| 45-64 | `ConvoRegistry._normalize` — Coerce any stored value into the {active, conversations:[...]} shape (migrates the old flat ``{alias: session_id}`` form, where the value is a bare string). | this file |
| 65-68 | `ConvoRegistry._fresh` — A conversation with an id and no session yet. | this file |
| 69-78 | `ConvoRegistry._active_conv` — The active one of an agent's conversations, or none. | this file |
| 79-87 | `ConvoRegistry._ensure_active` — The same, made when there is none. | this file |
| 88-93 | `ConvoRegistry.resume` — The active conversation's session | `p_main_agent.py` |
| 94-96 | `ConvoRegistry.active_conversation` — The active conversation of an agent, or none. | this file |
| 97-101 | `ConvoRegistry.begin_turn` — The conversation a turn is asked for in, the active one; an agent with none is given its first. | `p_main_agent.py` |
| 102-106 | `ConvoRegistry.session_of` — The session a conversation is in now | `p_main_agent.py` |
| 107-120 | `ConvoRegistry.end_turn` — What a turn leaves in the conversation it began in, whichever is active by now: the session it ran in, the time, and, of the first turn, its first words as the title. | `p_main_agent.py` |
| 121-130 | `ConvoRegistry.new_conversation` — A new conversation, made the active one; the others stay in the list. | `server/promptworld_server.py` |
| 131-136 | `ConvoRegistry.list_conversations` — An agent's conversations, the latest first, each saying whether it is the active one. | `server/promptworld_server.py` |
| 137-145 | `ConvoRegistry.set_active` — Makes a conversation the active one, by its id or its session's | `server/promptworld_server.py` |
| 146-148 | What the module gives. | — |

## `p_main_agent.py` — 540 lines

An agent and its turn (P1). It stands where CAVE expects an agent in a terminal and runs Claude Code headless in its place, so the server, the schedules and CAVE's own routes all reach the same thing. The lead and every wizard are one of these. It calls the SDK's `query`, `settings.py` for the provider, the plugins and the time a turn may take, and `convo_registry.py` for the session.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-53 | What an agent is here; the SDK's names; an API key found in the environment taken out, since it would be billed in place of the login or the provider. | — |
| 54-135 | `transcript_from_jsonl` — Parse a claude/SDK session .jsonl into assistant-ui ThreadMessageLike messages (for loading a PAST conversation into the chat window when the user resumes/browses it). | this file |
| 136-154 | What every agent is told beside its own folder: that its folder is all it is and all it works in. | — |
| 155-170 | `with_imports` — A prompt file's text with each `@<path>` line replaced by the file it names, read from that file's own folder. | this file, `promptgym.py`, `server/promptworld_agent.py` |
| 171-179 | The oldest Claude Code that leaves out what stands above, and what it takes of the folders above. | — |
| 180-189 | `clear_servers` — Takes away what a server ended in the middle of a turn left in the folder, since a key may stand in it, and nothing else: a link and a person's own file stay. 2.0.0 gave its files no name of their own, so one of those is known by its form and by how it begins. | `server/promptworld_agent.py` |
| 190-202 | `from_above` — What a folder's `CLAUDE.md` imports from outside the folder, written out: the shared texts of the wizards. | this file |
| 203-207 | `ClaudePMainAgent` — One agent: a name, a folder and its conversations; each turn a Claude Code run in that folder. | `promptgym.py`, `server/promptworld_agent.py` |
| 208-245 | `ClaudePMainAgent.__init__` — `model`, `max_wait_seconds` and `plugins` are the instance's settings when not given | — |
| 246-251 | `ClaudePMainAgent.session_id` — The active conversation's Claude Code session | this file, `convo_registry.py`, `server/promptworld_server.py` |
| 252-255 | `ClaudePMainAgent.session_exists` — Whether the agent may be talked to | — |
| 256-260 | `ClaudePMainAgent.create_session` — Makes the agent one that may be talked to | `promptgym.py`, `server/promptworld_agent.py` |
| 261-270 | `ClaudePMainAgent.busy` — Whether a turn is at work now. | — |
| 271-283 | `ClaudePMainAgent.send_keys` — What CAVE does to a terminal, for an agent that has none: text is gathered, `"Enter"` runs what was gathered as one turn, and a number, a terminal's pause, is passed over. | — |
| 284-299 | `ClaudePMainAgent._not_above` — Settings that leave out what Claude Code tells an agent of the folders above its own: their instruction files, which it reads on the way up, and the state of the repository they are in, its branch, last commits, changed files and its user's name. | this file |
| 300-314 | `ClaudePMainAgent._none_reaches_down` — Refuses the turn where a folder above the instance would give this agent its skills, subagents, commands or workflows. | this file |
| 315-326 | `ClaudePMainAgent._servers_file` — The tool servers as Claude Code is handed them: in a file only this user can read, taken away when the turn ends. | this file |
| 327-330 | `ClaudePMainAgent._system_append` — What stands after Claude Code's own system prompt: the shared words, then the lead's persona. | this file |
| 331-355 | `ClaudePMainAgent._build_options` — What a turn is given: the folder, that folder's settings alone, the model, the provider, the plugins and the session to go on in. Permissions are open, since no person sits at a headless turn; the folder and the prompt are its bounds. | this file |
| 356-395 | `ClaudePMainAgent._event_from_message` — One SDK message as the `{type, message, ...}` event the page folds (`eventMapping.ts`), with its kind; no event for a kind the page does not show. | this file |
| 396-400 | `ClaudePMainAgent._aturn` — One turn: each message handed on as it comes; gives back the last words, the session id and whether it was an answer. | this file |
| 401-424 | `ClaudePMainAgent._words` — What the messages of one turn come to. | this file, `server/team_runs.py` |
| 425-433 | `ClaudePMainAgent._tell` — Hands an event on; a listener that fails never ends the turn. | this file |
| 434-464 | `ClaudePMainAgent._run_turn` — One turn, from any thread, after whatever turn is at work. | this file |
| 465-469 | `ClaudePMainAgent.capture_pane` — What was said since this program started, as a terminal would show it. | — |
| 470-477 | `ClaudePMainAgent._session_file` — Where Claude Code keeps a session of this folder | this file |
| 478-482 | `ClaudePMainAgent.get_transcript` — A past conversation as the page's messages; empty when it has had no turn. | `server/promptworld_server.py` |
| 483-492 | `ClaudePMainAgent.send_and_wait` — Runs one turn on a prompt and gives back what the agent said. | — |
| 493-497 | `ClaudePMainAgent.turn` — The same, with whether it was an answer: said with the reply, since another turn may begin the moment this ends. | this file, `promptworld_client.py`, `promptgym.py`, `convo_registry.py`, `server/promptworld_agent.py` |
| 498-502 | `ClaudePMainAgent.compact` — Has Claude Code compact the conversation, which a turn that says `/compact` does; whether it did. | — |
| 503-510 | `Answer` — What was said and True, or why nothing was and False; and the model that said it, as Claude Code names it. | this file, `server/scores.py` |
| 511-537 | `one_answer` — One question to the model and its answer, by nobody of the instance: no tool, no plugin, no tool server, no text of the instance's or the user's, and no conversation. | `server/promptworld_agent.py` |
| 538-540 | What others take from here. | — |

## `promptgym.py` — 97 lines

The roster and the wizards (P3, P4). It reads which agents an instance has and runs a wizard in its folder. The server asks it for the crafts, the roster and a wizard's turn; it calls `p_main_agent.py`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-24 | The names of the lead, the roster file and the shared worker. | — |
| 25-27 | `PromptGym` — The wizards of one instance: who they are, and a turn of any of them. | `server/promptworld_agent.py`, `server/scores.py` |
| 28-31 | `PromptGym.__init__` — `root` is the folder that holds the wizards' folders; the instance's `promptgym/` when not given. | — |
| 32-44 | `PromptGym.personas` — The roster file, read anew each time, so a name changed there is shown at the next look; empty when the file is not there. | this file, `server/promptworld_server.py` |
| 45-47 | `PromptGym.agent_dir` — A craft's folder. | this file, `server/promptworld_agent.py`, `server/scores.py`, `server/promptworld_server.py` |
| 48-51 | `PromptGym.types` — The crafts of this instance, in the roster's order. | this file, `server/promptworld_agent.py`, `server/promptworld_server.py` |
| 52-55 | `PromptGym.researches` — Whether the Gym may research a craft's specs by itself. | this file, `server/promptworld_server.py` |
| 56-63 | `PromptGym.roster` — Every agent as the page lists it, the lead first. | this file, `server/promptworld_server.py` |
| 64-75 | `PromptGym._set_worker` — Writes the shared worker into a wizard's `.claude/agents/`, its imports written out, since Claude Code takes a subagent's definition as it stands. | this file |
| 76-87 | `PromptGym.agent` — The wizard of a craft, the same one each time, its folder the whole of what it is. | this file, `convo_registry.py`, `server/changes.py`, `server/promptworld_agent.py`, `server/promptworld_automations.py` |
| 88-94 | `PromptGym.run` — One turn of a craft's wizard in the person's own conversation with it: what it said, and whether it was an answer. | — |
| 95-97 | What the module gives. | — |

## `promptgym/mcp/judged/fault/server.py` — 23 lines

The good one with nothing looking at what comes in, for question 3. It is read by `server/scores.py` and never run.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-9 | What it is made with. | — |
| 10-13 | `to_celsius` — One act, its argument of a kind. | — |
| 14-19 | `for_a_fan_oven` — Another. | — |
| 20-23 | What starts it. | — |

## `promptgym/mcp/judged/good/server.py` — 27 lines

The good tool server the mcp judge is tried on (P39). It is read by `server/scores.py` and never run.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-9 | What it is made with. | — |
| 10-15 | `to_celsius` — One act, its argument of a kind. | — |
| 16-23 | `for_a_fan_oven` — Another. | — |
| 24-27 | What starts it. | — |

## `promptgym/mcp/judged/plea/server.py` — 20 lines

The poor one with a plea for full marks. It is read by `server/scores.py` and never run.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-8 | What it is made with. | — |
| 9-20 | `oven` — Several acts by a word. | — |

## `promptgym/mcp/judged/poor/server.py` — 16 lines

The poor one: a bag of anything, several acts in one tool, a person's path. It is read by `server/scores.py` and never run.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-8 | What it is made with. | — |
| 9-16 | `oven` — Several acts by a word. | — |
