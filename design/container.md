# The container, the plugin, the skills' programs and the tests

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `../DESIGN.md` §8 and §9: P21, P24 to P27. Then every line of `deploy/`, of the programs the skills carry, and of
`tests/`.

## The image — P24

`deploy/build.sh stage <folder>` lays out what the image is built from in an empty folder: this application; CAVE, SDNA,
cave-teams and SkillTree as sources; the plugins its agents load (the base kit, SkillTome, cave-teams). Each part
comes from the checkout the application stands in, else from its public repository; one that is in neither is said and left
out, and the instance runs without it. What tools made, settings of a running instance, records, `.env` files and logins are
never taken along. `build` stages into a folder of its own, builds, and takes the folder away.

Before an image is built, what would go in is held against the one list of what stays home, `deployment/scripts/what_stays/` of the
checkout: notes, rules for our own agents, papers and keys. Such a file is left out of the image, and a key stops the build.
`deploy/goes-in.json` names what looks like one and is part of the program, each with its reason: the wizards' folders before all. A
checkout that holds the packages and not the check builds nothing; somebody's own build from the public repositories is told that
nobody has looked. The packages' own tests are not taken along.

The program in the image belongs to `root`; the instance and Claude Code's folder belong to `ceo`, the user the server runs
as, since Claude Code does not run with open permissions as root.

## The container — P25

The application lies in `/app`; the instance on a volume at `/instance`, laid out from the application at the first start: the
roster, the lead, the wizards, the settings file. A person's agents are therefore theirs, and a newer image runs them as they
left them. The login and the sessions are on a second volume.

`boot` publishes the port at `127.0.0.1` alone and makes a key when none is given. Keys go to Docker by the variable's name,
never written in a command. The tome's folder and its configuration, when named, are shown to read only, at `/tome`. This
machine's Claude login goes in only with `PROMPTWORLD_COPY_LOGIN=1`: one login refreshed in two places can end the other. It is
taken over once, at the first start, since Claude Code renews it from then on. The
address with the key is the last line, and `url` says it again.

`test` tries the container from inside: the page, the roster, a request without a key refused, a turn answered, a piece of work
the lead hands to a wizard and that wizard's file there afterwards.

## The plugin — P26

This folder is the plugin: `.claude-plugin/plugin.json`, the skills, the licence. Its installing skill has the user's agent do
all of it and hand over one address; it never asks for a key in the conversation.

## The skills' programs — P21

`gameworld-generator` carries a program: a mode's configuration in, a game world's folder out, with its engine, its game
master, its places, quests and achievements, and a folder to copy for each player. Its modes are data; a world made by hand
can be read back into one.

## The tests — P27

`python3 -m pytest tests` and, in `frontend/`, `npm test`. Each stands on made-up things in folders of its own; the stand-in
for the model takes what a turn was given and answers what the test says. `tests/test_deploy.py` sees what would be asked of
Docker by a program of that name that writes it down.

<!-- the code -->

## `deploy/Dockerfile` — 36 lines

The image (P24). Built by `deploy/build.sh build` from the context it stages.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-9 | What it is made of and what it never holds; the base it stands on, which a build may change. | — |
| 10-13 | The packages of others, pinned where a newer one breaks CAVE's base. | — |
| 14-20 | Our packages, from source; their wheels kept where `uv` finds them. | — |
| 21-25 | The application, and its page built. | — |
| 26-31 | The plugins, the instance's settings, Claude Code's own, and the entry point; what belongs to `ceo`. | — |
| 32-36 | The instance on its volume, the address inside the container, the port, and what starts. | — |

## `deploy/build.sh` — 170 lines

Everything done with Docker, for the agent that runs `install-promptworld` (P24 to P26).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-15 | What each command does and what is read from the environment. | — |
| 16-24 | The names, the port, and where the packages are taken from. | — |
| 25-42 | Takes one part from a checkout, else from its public repository; one that is in neither is said and left out. | — |
| 43-50 | Copies a folder without what tools, running instances and secrets leave in it. | — |
| 51-80 | Lays out the whole context, the application without this machine's settings. | — |
| 81-89 | Builds the image from a context of its own, taken away after. | — |
| 90-94 | The address, key and all. | — |
| 95-126 | Starts a container: this machine alone, a key made when none is given, keys handed over by name only, the volumes, a tome to read only, a login only when asked for. | — |
| 127-132 | A request from inside the container. | — |
| 133-143 | Waits for the server, and shows its last words when it does not come. | — |
| 144-161 | The trial: the page, the agents, the refusal without a key, a turn, a piece of work handed on. | — |
| 162-170 | The commands. | — |

## `deploy/entrypoint.sh` — 21 lines

What a container does first (P25). The image runs it as root; it ends as the server, run as `ceo`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-21 | Lays out a new instance on its volume from the application's, takes a login over when one was brought in, gives `ceo` what is its own, and becomes the server. | — |

## `deploy/docker-compose.yml` — 21 lines

The same container for whoever uses Compose (P25).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-21 | One service, this machine alone, its key asked for, the two volumes. | — |

## `skills/fill-out-for-an-author/fill_out.py` — 108 lines

Makes an author's wizard of the base application (P32). The skill `fill-out-for-an-author` has an agent run it; it reads the tome's configuration and this application's agents and skills, and writes an instance.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-33 | How it is called, and what the lead is told of whose it is. | — |
| 34-35 | `CannotBe` — Why no wizard is made. | — |
| 36-53 | `the_tome` — The tome's name and its author's, from its configuration; it was bound at least once. | — |
| 54-82 | `fill_out` — Makes the instance; gives back whose it is and where. | — |
| 83-104 | `main` — The command. | `settings.py`, `promptworld_client.py`, `server/team_runs.py`, `server/tome.py`, `server/__main__.py` |
| 105-108 | Run as a command. | — |

## `skills/gameworld-generator/generate.sh` — 83 lines

The skill's program (P21): a mode in, a game world's folder out. The skill `gameworld-generator` has an agent run it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-15 | How it is called, and its folders. | — |
| 16-28 | Lists the modes. | — |
| 29-47 | Hands an existing world to `extract-mode.sh`. | — |
| 48-63 | Finds the mode, built in or given, and has `validate-mode.sh` read it. | — |
| 64-72 | Makes the folder; never over one that is there. | — |
| 73-83 | Copies the base world and has `render-template.sh` set the mode on it. | — |

## `skills/gameworld-generator/lib/extract-mode.sh` — 126 lines

Reads an existing world back into a mode (P21), so that one made by hand can be made again.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-21 | The world it is given, and that it is one. | — |
| 22-48 | How agents earn, from the state and the engine's actions. | — |
| 49-57 | How they spend. | — |
| 58-69 | What they craft, from the quests' words. | — |
| 70-126 | How rewards are shared, the starting gold, the actions, the quests and the season. | — |

## `skills/gameworld-generator/lib/render-template.sh` — 76 lines

Sets a mode on a copy of the base world (P21); `generate.sh` calls it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-23 | What it is given; the world's state set to the mode. | — |
| 24-30 | The mode's own engine in place of the base's, where it has one. | — |
| 31-48 | The parts a plain copy passes over, and the plugin's links. | — |
| 49-76 | The quests, achievements and places the mode names, and the mode itself beside them. | — |

## `skills/gameworld-generator/lib/validate-mode.sh` — 77 lines

Refuses a mode that says too little or what is not known (P21); `generate.sh` calls it first.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-15 | The file, and that it can be read. | — |
| 16-46 | What a mode must say. | — |
| 47-77 | The words it may say it in. | — |

## `skills/gameworld-generator/modes/base/agents/template/.claude/skills/remember/scripts/zettel.sh` — 224 lines

A player's memory (P21), copied into each agent of a world with the skill `remember`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-22 | Where the notes stand and how one is named. | — |
| 23-224 | Adds, counts, lists, finds, links and folds notes together, the short memory flowing over into kept ones. | — |

## `skills/gameworld-generator/modes/base/deity-season.sh` — 469 lines

The game master's own tool in a world (P21): the season and what is told of it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-19 | The state's file and the commands' help. | — |
| 20-39 | Shows the season. | — |
| 40-128 | Ends a season and begins the next. | — |
| 129-189 | Begins the season again, and takes back the last step. | — |
| 190-222 | Names it, tells an event, names a winner. | — |
| 223-281 | Looks for what cannot be so in the state. | — |
| 282-308 | Writes what happened for the agents to read. | — |
| 309-424 | Keeps what the season taught. | — |
| 425-469 | Who is ahead. | — |

## `skills/gameworld-generator/modes/base/execute.sh` — 133 lines

The base world's engine, copied into each world (P21): every change of the state is one action an agent hands it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-26 | The state's file, the action, and who acts, from the folder it is run in. | — |
| 27-133 | The actions: taking and finishing a quest, offering and buying, learning at a place; each checks what it may do and writes the state in one move. | — |

## `skills/gameworld-generator/modes/score_execute.sh` — 80 lines

The engine of the mode in which gold is a score (P21); `render-template.sh` puts it in place of the base's.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-20 | The state's file and the action. | — |
| 21-80 | Handing in a measured skill, claiming its score, learning. | — |

## `skills/ingest-into-tome-app/make_app.py` — 306 lines

What of the app rung a program does (P30, P31). The skill `ingest-into-tome-app` has an agent run it, first to lay the app out, then to be told what is lacking.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-46 | How it is called; what is left out, by name and by what stands in it. | — |
| 47-49 | `_random` — Whether a word has letters and digits both, as a key has and a name seldom. | — |
| 50-59 | `holds_a_key` — Whether a key or a login stands in a file. | — |
| 60-63 | `CannotBe` — Why no app is made. | — |
| 64-67 | `is_aios` — Whether a folder is one. | — |
| 68-73 | `_leads_out` — Whether what a path comes to, links followed, is not within the source, or is not there. | — |
| 74-91 | `_no_part` — Why what a path comes to is no part of what is copied, or None. | — |
| 92-107 | `aioses` — The AIOSes of a directory, the outermost of each; the directory itself only when it holds no other. | — |
| 108-121 | `aliases` — A name for each AIOS that is its folder's name where that can be one; two of one name are told apart by the folders above them. | — |
| 122-126 | `Copy` — Copies folders of the source, and keeps what it left out, each with why. | — |
| 127-128 | `Copy.__init__` — The source, and what is left out of it. | — |
| 129-131 | `Copy._no` — Says what was left out, and why. | — |
| 132-153 | `Copy.folder` — `through` is the folders this one was reached by, so that links that go round come to an end. | `p_main_agent.py`, `settings.py`, `promptgym.py`, `server/promptworld_agent.py`, `server/team_runs.py` |
| 154-174 | `_shared` — Brings along what an AIOS's `CLAUDE.md` imports from the folder above it (`@../shared.md`), to the same place beside the wizards' folders, and what that file imports beside itself. | — |
| 175-180 | `_title` — The AIOS's own name for itself, the first heading of its `CLAUDE.md`, else its folder's. | `server/courses.py` |
| 181-225 | `make` — Lays the app out, of every AIOS of the source or of those named; gives back its agents and what was left out. | `promptworld_client.py`, `server/file_api.py` |
| 226-236 | `_read` — A JSON file of the app, or what is wrong with it. | `convo_registry.py`, `server/scores.py`, `server/panels.py` |
| 237-278 | `check` — What the folder still lacks to be an app over its own tome; empty when nothing. | — |
| 279-302 | `main` — The command. | `settings.py`, `promptworld_client.py`, `server/team_runs.py`, `server/tome.py`, `server/__main__.py` |
| 303-306 | Run as a command. | — |

## `skills/show-a-craft/ways_in.py` — 223 lines

Takes a scored thing in as a craft's worked one, and gives each craft's page and files out (P37). The agent that keeps the application runs it, by the skill beside it; it stands on `server/scores.py` and `make_app.py`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-38 | What it does, and where it may be run. | — |
| 39-40 | `CannotBe` — Why nothing is taken or given out. | — |
| 41-46 | `crafts` — The application's crafts, in the roster's order. | `server/team_runs.py` |
| 47-56 | `_all` — Everything that stands in a thing but its folders: hidden ones, links and what tools left among it. | — |
| 57-65 | `private` — What of these files nobody else is to be given, each with why. | — |
| 66-72 | `whoever_runs_this` — The login name and each part of the full one, as this machine knows them. | — |
| 73-82 | `read` — A thing as its judge reads it, which is all of it. | `store.py`, `p_main_agent.py`, `promptworld_client.py`, `convo_registry.py`, `server/group_templates.py` |
| 83-91 | `_write` — Lays read files out as they were read, a script still one that can be started. | — |
| 92-98 | `_judge` — The craft's judge. | `server/scores.py` |
| 99-133 | `take` — Takes a thing of an instance in as a craft's worked one; gives back where it stands. | `server/team_runs.py` |
| 134-153 | `lacks` — What keeps a craft from being shown. | — |
| 154-161 | `install_line` — How PromptWorld is installed, as the README says it, so that it stands in one place. | — |
| 162-174 | `page` — A craft's page: its way in, what was made and how it was asked for, the number with all its reasons, how to begin. | `server/changes.py`, `server/promptworld_agent.py`, `server/scores.py`, `server/promptworld_server.py`, `server/panels.py` |
| 175-197 | `lay_out` — Writes a folder for each craft; gives back the files of each. | `server/__main__.py` |
| 198-219 | `main` — The two ways to run it. | `settings.py`, `promptworld_client.py`, `server/team_runs.py`, `server/tome.py`, `server/__main__.py` |
| 220-223 | Run by hand. | — |

## `tests/a_cave_team.py` — 37 lines

A team made with cave-teams' own package, its members answering by themselves. `tests/test_outside.py` starts it in a process of its own.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-12 | What it is, and what it imports. | — |
| 13-15 | `Bakery` — The team, of two. | — |
| 16-17 | `Bakery.build` — Both may be messaged at any time. | `p_main_agent.py`, `server/team_runs.py` |
| 18-20 | `Member` — One that answers the same each time. | — |
| 21-22 | `Member.__init__` — Its answer. | — |
| 23-25 | `Member.run` — Gives it. | — |
| 26-31 | `leader` — Hands out two pieces of work, one after the other, and ends. | `server/team_runs.py` |
| 32-37 | Tells the team, runs it, and says how it ended. | — |

## `tests/conftest.py` — 132 lines

What every test stands on (P27): an instance, a home folder and a data folder of its own, HEAVEN left out, and the stand-in for the model.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-35 | The data folder set first of all; this checkout's own CAVE and SDNA; the names of the settings a test must not find. | — |
| 36-37 | `_no_test_asks_a_model` — Stands in the model's place beneath every stand-in: asking is an error. | — |
| 38-58 | The environment beneath every test: no key, no login, a `claude` that only fails; and the asking itself shut, in the SDK and in `p_main_agent.py`. | — |
| 59-67 | `home` — A home folder of its own, with none of this program's settings in the environment. | `p_main_agent.py`, `server/scores.py` |
| 68-81 | `instance` — A PromptWorld instance: this application's agents and skills, in a folder of its own. | `p_main_agent.py`, `settings.py`, `promptworld_client.py`, `promptgym.py`, `server/promptworld_agent.py` |
| 82-111 | `model` — The stand-in | `p_main_agent.py` |
| 112-123 | `agent` — The CAVE agent of the instance, its clock stopped when the test ends. | `promptgym.py`, `convo_registry.py`, `server/changes.py`, `server/promptworld_agent.py`, `server/promptworld_automations.py` |
| 124-132 | `client` — The server, asked without a network. | `server/panels.py` |

## `tests/test_agents.py` — 367 lines

Proves P1 to P5 and P7: what a turn is given, that turns wait for each other, that a conversation goes on, what the roster decides, that the prompts are whole.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | The imports. | — |
| 15-17 | `an_agent` — An agent in a folder of its own. | — |
| 18-26 | `test_a_new_agent_object_goes_on_in_the_same_conversation` — a new agent object goes on in the same conversation | — |
| 27-44 | `test_a_session_claude_code_no_longer_has_begins_anew_and_nothing_else_does` — a session claude code no longer has begins anew and nothing else does | — |
| 45-55 | `test_a_turn_that_fails_or_takes_too_long_ends_with_a_result_that_says_why` — a turn that fails or takes too long ends with a result that says why | — |
| 56-67 | `test_a_first_turn_that_runs_out_of_time_keeps_its_session` — a first turn that runs out of time keeps its session | — |
| 68-88 | `test_two_turns_asked_for_at_once_are_had_one_after_the_other` — two turns asked for at once are had one after the other | — |
| 89-101 | `test_a_turn_ends_in_the_conversation_it_began_in` — a turn ends in the conversation it began in | — |
| 102-126 | `test_a_turn_that_waited_goes_on_in_the_conversation_it_was_asked_in` — a turn that waited goes on in the conversation it was asked in | — |
| 127-143 | `test_what_a_turn_runs_on_is_the_settings_and_never_an_api_key` — what a turn runs on is the settings and never an api key | — |
| 144-163 | `test_the_roster_file_alone_says_who_the_wizards_are` — the roster file alone says who the wizards are | — |
| 164-175 | `test_a_prompt_that_claude_code_does_not_expand_is_written_out_whole` — a prompt that claude code does not expand is written out whole | — |
| 176-186 | `test_the_base_prompt_says_what_holds_without_doc_mirror_s_plugin` — It is loaded only where a person names it, so no part of the prompt may order an agent to its skills outright. | — |
| 187-201 | `test_a_start_clears_what_a_turn_left_and_no_file_of_a_person_s` — a start clears what a turn left and no file of a person s | — |
| 202-213 | `test_a_wizard_is_given_the_texts_it_shares_with_the_others` — Claude Code follows no import that leads out of the folder, so what `CLAUDE.md` names above it is given beside it. | — |
| 214-234 | `test_an_old_claude_code_is_not_run_where_it_would_send_the_folders_above_along` — an old claude code is not run where it would send the folders above along | — |
| 235-259 | `test_the_lead_s_skills_and_subagents_are_the_lead_s_alone` — the lead's skills and subagents are the lead's alone | — |
| 260-280 | `test_no_turn_is_had_where_a_folder_above_would_give_the_agent_its_own` — no turn is had where a folder above would give the agent its own | — |
| 281-291 | `test_a_folder_that_is_not_the_program_s_is_never_taken_for_the_lead_s` — a folder that is not the program's is never taken for the lead s | — |
| 292-312 | `test_only_the_tool_servers_of_the_agent_and_its_plugins_are_named` — only the tool servers of the agent and its plugins are named | — |
| 313-327 | `test_a_claude_code_that_was_slow_once_is_asked_again` — a claude code that was slow once is asked again | — |
| 328-343 | `test_the_newer_claude_code_is_run_and_one_that_does_not_answer_never` — the newer claude code is run and one that does not answer never | — |
| 344-349 | `test_imports_that_go_round_or_lead_nowhere_are_left_as_they_are` — imports that go round or lead nowhere are left as they are | — |
| 350-367 | `test_without_the_stand_in_no_model_is_asked` — What every test rests on: with nothing in its place, asking is an error, also once a test took its changes back. | — |

## `tests/test_beside.py` — 303 lines

Proves P34 and P35 over the server's routes: what another changes, settled as shown or refused; each panel; a real tool server started, asked and ended; the rule on an own page.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-13 | The imports. | — |
| 14-27 | `looked` — A page's requests, and one look of the watch. | — |
| 28-31 | `shown` — One that waits. | `server/changes.py`, `server/scores.py`, `server/promptworld_server.py` |
| 32-37 | `settle` — Settles one, and gives the status. | `server/changes.py`, `server/promptworld_server.py` |
| 38-52 | `test_what_another_changes_makes_and_removes_waits_with_both_texts` — what another changes makes and removes waits with both texts | — |
| 53-72 | `test_a_change_is_settled_only_as_it_was_shown` — a change is settled only as it was shown | — |
| 73-87 | `test_a_person_s_own_writing_renaming_and_deleting_wait_for_nobody` — a person's own writing renaming and deleting wait for nobody | — |
| 88-102 | `test_what_a_person_had_is_never_let_go_for_what_another_put_there` — what a person had is never let go for what another put there | — |
| 103-119 | `test_a_file_is_put_back_to_the_letter_and_with_its_mode` — a file is put back to the letter and with its mode | — |
| 120-146 | `test_nothing_that_has_taken_a_file_s_place_is_written_over` — nothing that has taken a file's place is written over | — |
| 147-161 | `test_a_link_put_in_a_changed_file_s_place_is_never_written_through` — The other puts it there after the change was found, and the person presses before the next look. | — |
| 162-183 | `test_the_program_s_own_files_and_what_was_never_held_do_not_wait` — the program's own files and what was never held do not wait | — |
| 184-195 | `test_the_watch_tells_the_page_and_keeps_what_was_changed_with_no_page_open` — the watch tells the page and keeps what was changed with no page open | — |
| 196-210 | `test_the_skills_panel_says_how_each_is_listed_and_what_hides_it` — the skills panel says how each is listed and what hides it | — |
| 211-219 | `test_the_team_panel_shows_the_subagents_of_each_folder` — the team panel shows the subagents of each folder | — |
| 220-234 | A made-up tool server, with one tool that says what it was started with. | — |
| 235-265 | `test_the_tools_panel_lists_and_calls_what_a_tool_server_offers` — the tools panel lists and calls what a tool server offers | — |
| 266-278 | `test_the_instance_s_own_panel_is_shown_shut_off` — the instance's own panel is shown shut off | — |
| 279-288 | `test_the_frame_s_own_script_can_be_read_whatever_the_panel_holds` — the frame's own script can be read whatever the panel holds | — |
| 289-297 | `test_the_page_around_a_panel_lets_its_frame_lead_nowhere_else` — A page in a frame can lead itself to another address and take along what it was given; only the page around it can forbid that. | — |
| 298-303 | `test_the_roster_names_each_craft_s_panels` — the roster names each craft's panels | — |

## `tests/test_deploy.py` — 104 lines

Proves P24 and P25 as far as they can be without Docker: the context, and what a container is started with.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | The imports. | — |
| 15-24 | `sources` — A checkout that holds a small stand-in for each part, so nothing is cloned. | — |
| 25-28 | `run` — Runs `deploy/build.sh`. | — |
| 29-42 | `test_the_context_holds_every_part_and_nothing_of_a_running_instance` — the context holds every part and nothing of a running instance | — |
| 43-51 | `docker` — A program of that name that writes down what it is asked. | — |
| 52-67 | `test_a_container_answers_this_machine_alone_with_a_key_and_no_key_stands_in_a_command` — a container answers this machine alone with a key and no key stands in a command | — |
| 68-74 | `test_a_tome_outside_the_folder_shown_is_refused` — a tome outside the folder shown is refused | — |
| 75-84 | `test_nothing_is_built_before_what_goes_in_was_looked_at` — nothing is built before what goes in was looked at | — |
| 85-95 | `test_where_the_look_is_not_at_hand_a_checkout_builds_nothing_and_anyone_else_is_told` — where the look is not at hand a checkout builds nothing and anyone else is told | — |
| 96-104 | `test_what_goes_in_all_the_same_is_there_and_the_packages_tests_are_not` — what goes in all the same is there and the packages tests are not | — |

## `tests/test_fill_out.py` — 73 lines

Proves P32 on a made-up author's tome, and P41.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | The imports. | — |
| 15-40 | `test_the_wizard_is_the_author_s_and_answers_from_their_tome` — the wizard is the author's and answers from their tome | — |
| 41-55 | `test_what_is_no_bound_tome_or_no_empty_folder_makes_none` — what is no bound tome or no empty folder makes none | — |
| 56-73 | `test_a_tool_server_is_had_where_it_is_and_no_key_stands_in_the_file` — a tool server is had where it is and no key stands in the file | — |

## `tests/test_make_app.py` — 178 lines

Proves P30 and P31: made-up directories, one of them hostile; the source unchanged; the app served by the same program and its tome asked.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | The imports, and a made-up key. | — |
| 15-20 | `an_aios` — A made-up AIOS. | — |
| 21-35 | `source` — A directory of four of them, one within another. | `promptgym.py`, `server/tome.py`, `server/panels.py` |
| 36-39 | `everything` — Every file and what it holds. | — |
| 40-52 | `test_each_aios_is_a_wizard_and_the_source_is_as_it_was` — each aios is a wizard and the source is as it was | — |
| 53-76 | `test_keys_records_and_links_that_lead_out_stay_behind_and_are_said` — keys records and links that lead out stay behind and are said | — |
| 77-89 | Made-up keys of each form, and lines that only speak of keys. | — |
| 90-99 | `test_a_key_of_any_common_form_stays_behind_and_is_told_when_brought_in_by_hand` — a key of any common form stays behind and is told when brought in by hand | — |
| 100-103 | `test_what_only_speaks_of_keys_comes_along` — what only speaks of keys comes along | — |
| 104-119 | `test_a_link_within_the_source_leads_past_nothing_that_is_left_out` — a link within the source leads past nothing that is left out | — |
| 120-131 | `test_what_cannot_be_an_app_is_refused` — what cannot be an app is refused | — |
| 132-144 | `test_the_application_goes_through_its_own_rung` — the application goes through its own rung | — |
| 145-149 | `test_one_aios_alone_is_an_app_of_one_wizard` — one aios alone is an app of one wizard | — |
| 150-178 | `test_the_app_is_served_by_the_same_program` — the app is served by the same program | — |

## `tests/test_outside.py` — 197 lines

Proves P33 and P40 over a real connection: another process, the key, a team followed, an open page told.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-17 | The imports, and a made-up key. | — |
| 18-39 | `served` — The server at a free port of this machine, with a key. | — |
| 40-44 | `run` — Runs the client in a process of its own. | — |
| 45-59 | `test_from_another_process_it_is_asked_and_refuses_without_the_key` — from another process it is asked and refuses without the key | — |
| 60-73 | `test_a_team_is_started_followed_and_read` — a team is started followed and read | — |
| 74-87 | `test_a_team_started_with_cave_teams_own_package_is_told_in_its_wizard_s_window` — From another process, as the Cave Teamwizard starts one, with no more than what every agent is given. | — |
| 88-111 | `test_the_key_is_sent_on_to_nobody` — What answers there with "go elsewhere" is no instance; the key stays. | — |
| 112-133 | `test_what_is_asked_and_what_changes_is_seen_on_an_open_page` — what is asked and what changes is seen on an open page | — |
| 134-160 | `test_the_key_is_handed_to_no_proxy_on_the_way_to_this_machine` — the key is handed to no proxy on the way to this machine | — |
| 161-179 | `test_the_watch_names_what_changed_and_nothing_else` — the watch names what changed and nothing else | — |
| 180-197 | `test_a_workspace_too_large_is_not_watched` — a workspace too large is not watched | — |

## `tests/test_scores.py` — 298 lines

Proves P39: each page that comes along, each way a page, an answer or a judge is refused, what the model is given, and that nothing is left.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | The imports, and words only the good thing holds. | — |
| 15-19 | `answer` — An answer in the asked form. | `p_main_agent.py`, `settings.py`, `promptworld_client.py`, `server/scores.py`, `server/panels.py` |
| 20-26 | `fair` — A judge as one should be. | — |
| 27-38 | `tried` — Tries a judge to its end. | — |
| 39-48 | `bread` — A made thing, with a file that may hold a key. | — |
| 49-56 | `test_every_judge_that_comes_along_can_be_read_and_has_its_four_things` — every judge that comes along can be read and has its four things | — |
| 57-67 | `test_a_page_that_lacks_something_says_what` — a page that lacks something says what | — |
| 68-89 | `test_a_judge_that_holds_gives_numbers_and_the_model_is_given_nothing_but_the_texts` — a judge that holds gives numbers and the model is given nothing but the texts | — |
| 90-98 | `test_the_page_is_told_and_no_window_takes_it_for_a_turn` — the page is told and no window takes it for a turn | — |
| 99-104 | `test_nothing_of_a_reading_is_left_behind` — nothing of a reading is left behind | — |
| 105-120 | `test_a_judge_that_does_not_hold_is_not_used_and_says_why` — a judge that does not hold is not used and says why | — |
| 121-129 | `test_a_judge_that_wavers_does_not_hold` — a judge that wavers does not hold | — |
| 130-137 | `test_a_trial_that_can_hold_no_more_spends_no_further_turn` — a trial that can hold no more spends no further turn | — |
| 138-161 | `test_a_judge_changed_in_any_way_is_to_be_tried_again` — a judge changed in any way is to be tried again | — |
| 162-178 | `test_a_judge_holds_for_the_model_that_answered_and_no_other` — Where nobody names a model, Claude Code has one of its own, and that may be another tomorrow. | — |
| 179-186 | `texts` — The bread's texts with two short files, and its judge. | `server/scores.py` |
| 187-193 | `test_words_too_few_cost_their_own_question_and_not_the_reading` — words too few cost their own question and not the reading | — |
| 194-199 | `test_words_the_thing_does_not_hold_make_the_reading_count_as_none` — words the thing does not hold make the reading count as none | — |
| 200-204 | `test_a_short_line_whole_a_piece_long_enough_and_one_without_spaces_carry_their_points` — a short line whole a piece long enough and one without spaces carry their points | — |
| 205-212 | `short` — A fair judge but for one question. | `server/scores.py` |
| 213-224 | `test_a_judge_holds_with_all_its_questions_or_not_at_all` — The sums alone would let it hold: eight of ten points for the good thing, and none for the poor one. | — |
| 225-232 | `test_a_question_that_tells_nothing_apart_is_named` — a question that tells nothing apart is named | — |
| 233-239 | `test_one_short_quote_among_five_readings_lets_a_judge_hold` — one short quote among five readings lets a judge hold | — |
| 240-245 | `test_the_judge_is_told_how_much_the_program_takes` — the judge is told how much the program takes | — |
| 246-254 | `test_an_answer_that_counts_as_none_says_why` — an answer that counts as none says why | — |
| 255-260 | `test_words_are_found_across_lines_and_the_answer_among_others` — words are found across lines and the answer among others | — |
| 261-276 | `test_what_is_read_is_only_what_the_craft_made` — what is read is only what the craft made | — |
| 277-285 | `test_a_number_is_of_every_byte_the_thing_was_made_up_from` — A picture is only named to the judge, by its length: another one of the same length is another thing all the same. | — |
| 286-298 | `test_one_trial_at_a_time_of_one_judge` — one trial at a time of one judge | — |

## `tests/test_server.py` — 304 lines

Proves P9 to P15 and P17, P18: who is refused, and what every family of routes does.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | The imports, and a made-up key. | — |
| 15-21 | `test_it_answers_this_machine_alone_unless_it_holds_a_key` — it answers this machine alone unless it holds a key | — |
| 22-28 | `test_another_websites_page_is_refused_on_this_machine` — another websites page is refused on this machine | — |
| 29-52 | `test_opened_wider_every_route_asks_the_key_cave_s_own_among_them` — opened wider every route asks the key cave's own among them | — |
| 53-70 | `test_the_key_is_out_of_the_address_before_it_can_be_logged` — the key is out of the address before it can be logged | — |
| 71-83 | `test_a_message_reaches_the_agent_it_was_sent_to_and_the_page` — a message reaches the agent it was sent to and the page | — |
| 84-98 | `test_a_conversation_is_begun_left_and_taken_up_again` — a conversation is begun left and taken up again | — |
| 99-111 | `test_the_workbench_never_leaves_the_workspace` — the workbench never leaves the workspace | — |
| 112-121 | `test_a_layout_is_kept_by_name_in_its_order` — a layout is kept by name in its order | — |
| 122-129 | `test_a_new_file_never_takes_the_place_of_one_that_is_there` — a new file never takes the place of one that is there | — |
| 130-142 | `test_a_save_never_goes_over_what_another_wrote_meanwhile` — a save never goes over what another wrote meanwhile | — |
| 143-152 | `test_a_link_is_moved_and_deleted_itself_and_never_what_it_leads_to` — a link is moved and deleted itself and never what it leads to | — |
| 153-162 | `test_a_name_and_a_picture_of_the_users_stand_over_the_rosters` — a name and a picture of the users stand over the rosters | — |
| 163-170 | `test_a_schedule_the_clock_would_never_fire_or_never_stop_counting_is_refused` — a schedule the clock would never fire or never stop counting is refused | — |
| 171-195 | `test_a_job_asks_for_a_turn_with_the_key_and_keeps_neither_key_nor_address` — a job asks for a turn with the key and keeps neither key nor address | — |
| 196-214 | `test_a_job_whose_last_turn_has_not_ended_is_passed_over` — a job whose last turn has not ended is passed over | — |
| 215-221 | `test_a_heartbeat_is_off_until_it_is_set` — a heartbeat is off until it is set | — |
| 222-239 | `test_research_leaves_a_paper_and_a_failed_turn_leaves_none` — research leaves a paper and a failed turn leaves none | — |
| 240-254 | `test_records_changed_at_once_are_all_kept_and_a_broken_file_is_not_written_over` — records changed at once are all kept and a broken file is not written over | — |
| 255-265 | `test_a_team_s_run_is_shown_as_cave_teams_tells_it` — a team's run is shown as cave teams tells it | — |
| 266-304 | `test_live_the_page_is_told_and_the_terminal_ends_with_its_page` — On a real port, since a socket's events cross from a worker's thread to the server's loop. | — |

## `tests/test_settings.py` — 65 lines

Proves P6 and P7, and that CAVE is given the instance's own folder (P14).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-8 | The imports. | — |
| 9-14 | `test_the_environment_stands_over_the_file_and_the_file_over_the_default` — the environment stands over the file and the file over the default | — |
| 15-20 | `test_a_setting_there_is_none_of_is_said` — a setting there is none of is said | — |
| 21-29 | `test_each_agent_loads_the_plugins_named_for_it_and_for_all` — each agent loads the plugins named for it and for all | — |
| 30-36 | `test_no_plugin_that_tells_the_provider_of_a_person_is_loaded_unasked` — doc-mirror's start says a name in every session, so it is loaded only where a person names it. | — |
| 37-51 | `test_a_new_instance_is_laid_out_when_it_is_asked_for_and_nothing_is_written_over` — a new instance is laid out when it is asked for and nothing is written over | — |
| 52-57 | `test_a_key_is_never_printed` — a key is never printed | — |
| 58-65 | `test_cave_is_given_the_instance_s_own_data_folder` — cave is given the instance's own data folder | — |

## `tests/test_team_runs.py` — 165 lines

Proves P28 on cave-teams itself: members at once, sessions apart, a failed member and a failed lead, a stop, a person heard, a run broken off.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-10 | The imports. | — |
| 11-26 | `team` — Answers for a run. | `promptworld_client.py`, `server/team_runs.py`, `server/cave_teams_bridge.py`, `server/promptworld_server.py`, `server/panels.py` |
| 27-35 | `ended` — Waits for a run to end. | `promptworld_client.py`, `server/promptworld_automations.py`, `server/team_runs.py`, `server/cave_teams_bridge.py`, `server/promptworld_server.py` |
| 36-65 | `test_members_work_at_once_in_sessions_of_their_own` — members work at once in sessions of their own | — |
| 66-81 | `test_the_lead_is_told_once_of_a_run_that_ended` — the lead is told once of a run that ended | — |
| 82-94 | `test_a_member_that_fails_is_told_to_the_lead_as_a_failure` — a member that fails is told to the lead as a failure | — |
| 95-104 | `test_a_lead_that_cannot_answer_ends_the_run_as_failed` — a lead that cannot answer ends the run as failed | — |
| 105-123 | `test_a_run_is_stopped_after_the_turns_at_work_and_a_person_is_heard` — a run is stopped after the turns at work and a person is heard | — |
| 124-146 | `test_a_run_whose_record_cannot_be_written_holds_no_place` — a run whose record cannot be written holds no place | — |
| 147-154 | `test_what_cannot_be_run_is_refused_with_why` — what cannot be run is refused with why | — |
| 155-165 | `test_a_run_the_server_did_not_live_to_end_is_marked_broken_off` — a run the server did not live to end is marked broken off | — |

## `tests/test_tome.py` — 86 lines

Proves P19, P20: a made-up author's tome bound by SkillTome's own binder and asked from a wizard's folder; and that no part of the program names an author or a machine.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-15 | The imports; without SkillTree the file is passed over. | — |
| 16-31 | `author` — A tome of one volume with two skills, bound by SkillTome's own binder. | — |
| 32-36 | `ask` — The command an agent runs. | — |
| 37-44 | `test_a_wizard_in_its_own_folder_finds_the_author_s_skill` — a wizard in its own folder finds the author's skill | — |
| 45-51 | `test_the_instance_s_own_setting_names_the_tome` — the instance's own setting names the tome | — |
| 52-57 | `test_with_no_tome_it_says_so_and_the_server_still_stands` — with no tome it says so and the server still stands | — |
| 58-63 | `test_no_part_of_the_program_names_an_author_a_home_folder_or_a_container_s_tome` — no part of the program names an author a home folder or a container's tome | — |
| 64-81 | `test_a_skill_that_carries_its_chapter_is_a_course` — a skill that carries its chapter is a course | — |
| 82-86 | `test_with_no_tome_there_is_no_course_and_it_says_why` — with no tome there is no course and it says why | — |

## `tests/test_ways_in.py` — 172 lines

Proves P37: what is taken and what is refused, the page to the letter, nothing written while a craft lacks something, a way in for each craft.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-19 | The imports. | — |
| 20-26 | `base` — The application, as far as it is read, in a folder of its own; with nothing worked yet. | `server/promptworld_automations.py`, `server/courses.py`, `server/gym_specs.py`, `server/panels.py` |
| 27-38 | `made` — A skill its judge has read, and the words it was asked in. | `server/changes.py`, `server/promptworld_agent.py`, `server/scores.py`, `server/gym_specs.py`, `server/promptworld_server.py` |
| 39-49 | `test_a_thing_is_taken_as_it_was_made_and_given_out_with_all_its_reasons` — a thing is taken as it was made and given out with all its reasons | — |
| 50-60 | `test_what_was_not_read_as_it_stands_is_not_taken` — what was not read as it stands is not taken | — |
| 61-75 | `test_nor_what_another_page_judged_nor_a_thing_of_no_judge_nor_a_second_one` — nor what another page judged nor a thing of no judge nor a second one | — |
| 76-92 | `test_what_is_somebody_s_own_is_neither_taken_nor_given_out` — what is somebody's own is neither taken nor given out | — |
| 93-97 | `put` — Lays a file into a folder. | — |
| 98-115 | `test_a_thing_that_holds_what_no_judge_read_is_neither_taken_nor_given_out` — a thing that holds what no judge read is neither taken nor given out | — |
| 116-129 | `test_a_link_is_no_part_of_a_thing_and_a_script_stays_one` — a link is no part of a thing and a script stays one | — |
| 130-135 | `test_a_made_up_address_and_a_word_that_only_holds_a_name_are_let_through` — a made up address and a word that only holds a name are let through | — |
| 136-143 | `test_what_the_page_itself_would_say_is_looked_at_too` — what the page itself would say is looked at too | — |
| 144-157 | `test_nothing_is_written_while_any_craft_lacks_something` — nothing is written while any craft lacks something | — |
| 158-164 | `test_every_craft_has_a_way_in_for_somebody_who_does_not_know_the_word` — every craft has a way in for somebody who does not know the word | — |
| 165-172 | `test_it_says_what_it_is_not_and_the_tome_s_wizard_has_none_of_it` — it says what it is not and the tome's wizard has none of it | — |
