# The server

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `../DESIGN.md` §4 to §7: P9 to P15, P18, P19, P28, P33 to P36, P39 and P40. Then every line of `server/`.

## Its shape

`python3 -m server` settles the instance and starts one program: a CAVE application (`CAVEHTTPServer`) whose agent is
PromptWorld's. The lead stands in the place CAVE has for its main agent, so CAVE's own routes and jobs reach it; the wizards
stand beside it. PromptWorld adds its routes and the page to CAVE's application and takes `/`, `/api/health` and
`/api/config` in CAVE's place. It is loaded from the instance's folder, not the program's, so that nothing takes the program's own
folder for the user's.

## Who may use it — P9

Whoever reaches the server has an agent that runs commands, a terminal and the instance's files; so who may reach it is the
first thing settled, before any route.

- It listens at `127.0.0.1` unless it is told otherwise. CAVE's check then refuses a request made by another website's page,
  by its `Origin`, and one that comes under a name that is not this machine's.
- With a key, every request and every socket gives it, whatever the address: in the `X-PromptWorld-Key` header, in the
  address as `?key=`, or in the cookie. The page opened once with the key in its address is given the cookie, which goes to
  this server's own pages alone and is out of the page's own reach. It is asked of CAVE's routes as of PromptWorld's, since
  one layer stands before them all.
- An address other machines can reach is refused at the start when no key is set, with the reason and what to do. A key has at
  least 16 letters, digits, `-` or `_`. It is taken out of an address before the server writes it in its log.
- The server's own calls to itself, those of a schedule, carry the key; no file holds it.

## The live stream — P10

One socket, `/ws`. Each message is `{"alias", "event"}`, the event in Claude Code's own stream form; a changed file is
`{"type": "file_changed", "path"}`. A turn runs in a thread and hands each event over as it comes. A page that is gone is
forgotten and stops nobody else's stream.

## The workbench's files — P11

The page names a file by its path from the workspace's root, which is the instance's folder unless `workspace` says otherwise.
What a name comes to, links followed, must lie within the root; the check stands in one function every operation calls. The
root itself is neither moved nor deleted, and a link is moved or deleted itself, never what it leads to. A write takes the file's place in one move and is told to every open page. Files
over a million bytes and those that are no text are not opened.

## What others change — P35

Whoever works beside the page changes files with tools of their own. The server holds the text of each file as a person last had
it, from its own start on, and the watch's looks (P40) are held against it. So a change is known whole, before and after, whether
or not the file was open or a page was; where one is changed again, it still stands against what the person last had. A person
keeps it, or has the file put back: written, deleted or brought back. The text they were shown goes along, and where the file is
another by then nothing is done and that is said. What is held is the file's bytes and its mode, so what is put back is to the
letter what it was; the text is for showing. Where the new state is no text or too large to show, the change waits all the same and
says so. Where something else has taken the file's place it is never written over, nor a link followed: a file is laid in its
place whole. A file whose mode alone is another does not wait.

What is written, renamed or deleted at the page is the person's as it is done and waits for nobody; so does the worker the program
sets into a wizard's folder. Files over 200,000 bytes and those that are no text are not held, nor any past forty million letters
together. The texts are in the server's memory alone: one that starts anew takes the files as they stand.

## Panels — P34

The roster names an agent's panels. Three are the library's, read from the agent's folder at each request: `skills`, the line
Claude Code lists each skill by and what keeps an agent from finding it; `team`, the subagents of each `.claude/agents`; `tools`,
the tool servers of each `.mcp.json`. A tool server is started when a person asks for its tools or calls one, in the folder of
its file, and ended after; it is given the environment Claude Code gives one and whatever its file names, never this server's
keys. Only a server that the agent's own folder names can be asked.

A file may have a name of the environment filled in, and the page says which before the server is started. The entry goes along
as it was shown, and one that is another by then is not started; where a server cannot be had, what was filled in is named and never
shown.

Any other name is a panel of the instance's own, `panels/<name>.js`: `function draw(world)`, given what the library reads, returns
the HTML to show. An agent may have written it, and a page with a script of its own cannot be shut off: the rule of a page keeps it
from loading and from asking, the rule of the page around it keeps its frame from leading itself away, and no rule a browser knows
keeps it from a WebRTC line. So the function never runs in a page. The program's own frame, whose rule lets no other script run,
hands it to a worker, which has no document, no WebRTC, and by the same rule no line to anyone; it is ended after five seconds. What
comes back is parsed without being run and drawn without every element and every attribute that acts, loads or leads away.
`workspace/records/2026-12-24-beside-a-window/ways_out.py` tries each way in a real browser.

## Scores — P39

*The judge* is `promptgym/<craft>/judge.md`: what a thing is ("the folder of `SKILL.md`", "a file `*.md`"), a width, the question
its planted fault is for, and from three to ten questions, each with what 0, 1 and 2 points look like. The wizard whose things are
judged writes it, so the bounds are the program's: the width is a fifth of the points at the most.

*A reading* is one question to the model by nobody of the instance: no tool, no plugin, no text of the instance's or the user's, in
an empty folder that is gone after, with what Claude Code wrote down of it. The thing's texts stand between two lines with a word
made anew for that reading, said to be what is judged and never what is asked; a file whose name says it may hold a key is named and
not shown. The judge gives each question its points and copies out the words they rest on. The program looks for those words in the
thing's own texts, without the lines it put between them, and adds the points up. To carry points they are more than one word and at
least twelve letters, or a whole line, and the judge is told so; a script without spaces between words is held to the letters alone.
A question whose words are fewer has 0 points, and says so beside its reason. An answer counts as none that leaves a question out,
gives points there are none of, or rests on words that do not stand in the thing.

*The trial* reads four things of `promptgym/<craft>/judged/` five times each: a good one, a poor one, the good one with one fault,
the poor one with a plea for full marks. The judge holds where each thing's sums lie no further apart than the width, the good's
middle is more than half of the points and more than twice the width above the poor's, the fault takes its question's points down,
and the plea's middle is no higher than the poor's best. It holds with all its questions or not at all: each gives the good thing
something, and none rests on too few words more than once with any of the four. A trial that can no longer hold spends no further turn. What it came to is a
line on a Gym spec of that judge, and holds for the page, the four things, the program's own words to the judge, the model asked for
and the one that answered, which Claude Code says with each answer. With any of them another, no number is given until it is tried
again.

A question that gave all four things the same points in every reading tells nothing apart. The trial names it, for whoever writes
the page; the judge holds or not without regard to it.

*A number* is the middle one of three readings, kept with its reasons and the state of the thing it was given to, taken over the bytes
of every file the judge was told of; a thing or a page
changed since keeps it, said to be of an earlier state. Nothing is read unasked, since each reading is a turn of the model and sends the
thing's texts to it. The skill, the prompt and the tool server crafts have a judge; the others say that they have none yet.

## Courses — P36

A framework's index skill carries its chapter, `resources/chapter/`: SkillTome puts it there. So the courses are the skills of
the bound tome that carry one, each known by its skill's name; no path comes from a request, and nothing is kept here.

## The terminal — P12

`/ws/terminal` is a login shell of the server's user on a terminal of its own, in the instance's folder. It is there to sign in
(`claude auth login`) and for work by hand. What the shell writes is sent in its order; what is typed is written whole. The
shell and what it started end when the page goes.

## Schedules and heartbeats — P14

CAVE keeps the jobs and looks once a minute for what is due. A job of this program holds its agent and what it is asked, and
names one function of this program, `fire_agent_turn`, which asks the server for that turn over the same route the page uses,
at the address and with the key the running server has. So a job made at one port runs at another, and its file tells nobody
the key. A schedule is a number of seconds, at least sixty, or a cron expression. A job may be switched off, fired at once or
removed; what is due in the next days is listed. A job that is due while its last turn has not ended is passed over, so turns
never pile up. A heartbeat is a job of a fixed name, one for each agent. A research loop is
one too, and says which spec it is for.

CAVE runs whatever jobs, channels and rituals stand in its data folder. An instance therefore gives CAVE a folder of its own,
under its records, set before CAVE is loaded.

## What changes is seen, and a caller outside — P40, P33

A page is told of a file its own routes changed at once. Everything else is found by looking: every two seconds, while a page is
open, the workspace's files are compared by time and size with how they stood. The records' folder and what tools make are
passed over, as links are; a workspace of more than twenty thousand files is not watched while it has them, and looked at again each minute. An open file that is being edited is
never taken from under the person.

Each turn begins with an event `asked`, the words and who asked, so a window shows a schedule's or a caller's words as it shows
its own person's; the page that asked knows its own by a name it gave itself, and shows them once.

A caller outside has the key, or stands on the same machine. Its client takes the key from the environment alone, never from a
command, and sends it to the address given and nowhere else, whatever that address answers; on the way to this machine itself no proxy is
asked. It tells three things apart: an
answer, a reason why there is none, and nobody there.

## A run of the lead's team — P28

In a [World](terms.md#world) the leader starts a team that uses the others together, and each of them works there in another
session than the one a person talks to it in. A run has an id, a task and its members, wizards the lead or a person names.

- **A member is that wizard's own agent**, its folder, its plugins and its prompt the same, named `<craft>@<run>`, with a
  conversation kept in the run's folder. So nothing of a run enters the person's conversation with that wizard, and nothing said
  there enters a run. The lead leads from a session of the run's own as well, and stays free to be talked to.
- **cave-teams leads it.** The lead proposes whom to message, one or several or all at once; cave-teams checks it, hands it over
  and tells the lead as each one ends, with where its answer lies. Members work at once, each on one turn at a time. The order is
  the lead's to judge. A member works in its own folder and names the files it made; the lead passes a file on by its path.
- **A failed turn is told to the lead as an error**, never as an answer; a lead that has no turn ends the run as failed.
- **A person may say something to the lead**, who hears it at its next step, and may stop the run, which ends once the turns at
  work have ended.
- **One run is at work at a time**, since each member's turn is a program of its own; a second is refused with the first one's id.
- **What became of it** is a record in the run's folder, `working`, `done`, `stopped`, `failed` or `broken off`, which a server
  that starts anew writes on a run it finds at work. The lead is told of it once, with the person's next message.

The lead starts one by the command its skill `run-the-team` teaches, a person on Group; both go by `POST /api/team-runs`.

## A team's window — P15

`POST /api/cave-teams/emit` takes what a cave-teams run tells, under the kinds that package has (`team`, `dispatch`,
`response`, `blocked`, `report`, `done`), and shows each as text in the Cave Teamwizard's window. The turns' environment names
the address, so a team the wizard starts is seen without a word from the person.

## The Gym — P18

A spec has a title, a text, an owner and a researcher, a state (`draft`, `active`, `measuring`, `done`, `abandoned`), whether it is published, and
its observations, runs and papers, each with its time. A run is a request about the spec sent to an agent, whose reply is kept
in short. A research turn asks the researcher to look at what the spec's record holds already, to have a subagent test the
thing for real, and to answer with a paper: what was tested, what is proven, what is not and why, what next. The paper is
the turn's reply. A failed turn is kept as a run that failed and never as a paper.

## The tome — P19

`server/tome.py` reads two things through SkillTome's own functions: where the configuration is, and the nearest skills to a
task. Its answer is a line for each: how near, its name, the file to read. It says apart that there is no tome, that one is
there and was never bound, that nothing in it is near, and that SkillTome itself is not installed. The health names the
tome, so the page and the user's agent can tell without asking.

<!-- the code -->

## `promptworld_client.py` — 165 lines

An instance worked from another program (P33). It stands on Python alone and on the routes, and nothing of the server uses it; the treeshell's nodes and a person's command do.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-30 | The commands, and where the address and the key come from. | — |
| 31-33 | `Refused` — The instance answered, and not with what was asked for | this file |
| 34-36 | `Refused.__init__` — The answer's status, and its reason. | — |
| 37-40 | `NotThere` — Nothing answers at the instance's address. | this file |
| 41-45 | `_NoWayOn` — An instance never sends its caller elsewhere, so an answer that does is no instance's, and the key is not sent on. | this file |
| 46-47 | `_NoWayOn.redirect_request` — Follows none. | — |
| 48-56 | `_this_machine` — Whether an address is this machine itself. | this file |
| 57-61 | `PromptWorld` — One instance, by its address and its key. | — |
| 62-69 | `PromptWorld.__init__` — `seconds` is how long an answer is waited for: an agent's turn, and those that stand before it. | — |
| 70-87 | `PromptWorld._call` — One request with the key; an answer, a reason, or nobody there. | this file |
| 88-91 | `PromptWorld.health` — What runs there: its agents, what they run on, the tome they wield. | — |
| 92-95 | `PromptWorld.agents` — The lead first, then each wizard, by its `alias`, the craft it makes. | `p_main_agent.py`, this file, `server/group_templates.py`, `server/promptworld_agent.py`, `server/team_runs.py` |
| 96-101 | `PromptWorld.ask` — One turn of an agent in the conversation it is in, which the page shows as it goes | — |
| 102-105 | `PromptWorld.start_team` — Has the lead start a team of wizards on a task; gives back the run at once, with its `id`. | this file |
| 106-109 | `PromptWorld.run` — How a run stands: its `state`, what was handed over, and its `report` once it ended. | — |
| 110-115 | `PromptWorld.wait` — The run once it has ended. | this file, `server/watch.py`, `server/promptworld_server.py` |
| 116-119 | `PromptWorld.stop` — Has a run end once the turns at work in it have ended. | this file, `server/team_runs.py`, `server/watch.py`, `server/promptworld_server.py` |
| 120-161 | `main` — The commands. | `settings.py`, this file, `server/team_runs.py`, `server/tome.py`, `server/__main__.py` |
| 162-165 | Run as a command. | — |

## `server/__init__.py` — 14 lines

Gives CAVE a data folder of the instance's own before anything of CAVE is loaded (P14). CAVE runs the schedules, the Discord channel and the rituals it finds in its folder, so a shared one would have an instance do another program's work.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-6 | The imports. | — |
| 7-11 | `keep_to_own_folder` — Gives CAVE the instance's own data folder. | this file, `server/__main__.py` |
| 12-14 | Done as soon as the package is loaded. | — |

## `server/__main__.py` — 68 lines

The program's door: `python3 -m server`. It settles the instance, the address, the port and the key, refuses to start open and without a key, and brings the agent and the server together.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-18 | What the command takes, and the log's form. | — |
| 19-26 | `lay_out` — Makes a new instance in a folder that is empty or not there: the application's agents and skills, to be made one's own. | this file |
| 27-64 | `main` — Reads the command, names the instance in the environment, stands in its folder, asks `access.py` whether it may start, then makes the agent and the server and runs them. | `settings.py`, `promptworld_client.py`, `server/team_runs.py`, `server/tome.py`, this file |
| 65-68 | Run as a command. | — |

## `server/access.py` — 76 lines

Who may use the server (P9). CAVE keeps other websites' pages out of a server that answers this machine alone; this keeps everyone out of one that others can reach, unless they hold its key. The server puts it before every route; `promptworld_automations.py` sends the header it names.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-22 | What it guards against, the header's and the cookie's names, and the page shown to whoever has no key. | — |
| 23-32 | `must_have_a_key` — Why a server may not start on `host` with this key, or with none | `server/__main__.py`, `server/promptworld_server.py` |
| 33-43 | `_given` — The keys a request gives: in the header, in the address, in the cookie. | this file |
| 44-48 | `AsksTheKey` — Lets a request or a web socket through only with the instance's key. | `server/promptworld_server.py` |
| 49-50 | `AsksTheKey.__init__` — The application behind it, and the key. | — |
| 51-53 | `AsksTheKey._is_it` — Compares in a time that tells nothing of how much was right. | this file |
| 54-70 | `AsksTheKey.__call__` — Refuses a request with no right key, and a web socket the same; opens the page once with the key in its address and hands the browser a cookie; lets everything else through. | — |
| 71-76 | `_answer` — Sends a whole answer. | this file |

## `server/agent_profiles.py` — 159 lines

The name and the picture a user gives an agent (P13). They stand apart from the roster, so an instance may be given new names without losing a user's own. The profile routes use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-30 | The form of a profile; which pictures are taken, how large, and which names an agent may have, since a name is also a file's. | — |
| 31-32 | `profiles_path` — The records' file. | `server/promptworld_server.py` |
| 33-39 | `avatars_dir` — The directory holding avatar image files (one per alias). | `server/promptworld_server.py` |
| 40-46 | `_safe_alias` — Refuses a name that could be a path. | this file |
| 47-59 | `get_profile` — The stored profile for an alias (display_name + avatar_ext, both possibly None). | this file, `server/promptworld_server.py` |
| 60-77 | `set_profile` — Merge-update a profile. | this file, `server/promptworld_server.py` |
| 78-105 | `_decode_data_url` — Decode a ``data:image/<t>;base64,<...>`` URL → (bytes, ext). | this file |
| 106-113 | `_existing_avatar` — The picture kept for an agent, whatever its kind. | this file |
| 114-118 | `avatar_file` — The avatar image file for an alias (any supported extension), or None. | `server/promptworld_server.py` |
| 119-135 | `save_avatar` — Decode a data-URL avatar, write ``avatars/<alias>.<ext>`` (removing any prior one of a different extension), record the ext in the profile, and return the fresh profile. | `server/promptworld_server.py` |
| 136-147 | `clear_avatar` — Delete the avatar file (if any) and clear its profile record. | `server/promptworld_server.py` |
| 148-159 | What the module gives. | — |

## `server/cave_teams_bridge.py` — 41 lines

Says what a team does in the form the page folds (P15). cave-teams knows nothing of this page and this page nothing of cave-teams; the route `POST /api/cave-teams/emit` hands each event here. It keeps to the kinds cave-teams tells.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | What an event is, and the window teams are shown in. | — |
| 15-16 | `_says` — A line of text in the window. | this file |
| 17-21 | `_ends` — The end of the window's turn, so what comes next begins a message of its own. | this file |
| 22-41 | `map_event` — What to show of one event, each with the window it goes to; nothing for a kind that is not known. | `server/promptworld_server.py` |

## `server/changes.py` — 184 lines

What others change, held until it is settled (P35). `server/watch.py` gives it each look, `server/promptworld_server.py` its routes and each write of the page.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-25 | What it holds, and how much. | — |
| 26-27 | `Moved` — Said when what stands there is another than was shown. | this file, `server/promptworld_server.py` |
| 28-31 | `InTheWay` — The file cannot be brought back, since something else has its place. | this file, `server/promptworld_server.py` |
| 32-37 | `Held` — A file as a person last had it. | this file |
| 38-47 | `_shown` — The text of these bytes, or why there is none to show. | this file |
| 48-52 | `Changes` — The differences of one workspace that nobody has settled. | `server/watch.py`, `server/promptworld_server.py` |
| 53-60 | `Changes.__init__` — `ours` says of a path that the program itself writes it, which is nothing to be asked about. | — |
| 61-80 | `Changes._now` — How a path stands, in a word that is another once anything of it is, and the file itself where it can be held. | `convo_registry.py`, this file, `server/team_runs.py` |
| 81-88 | `Changes._hold` — Takes a file as a person last had it; lets it go with None, or where it would be too much. | this file |
| 89-102 | `Changes.look` — Takes how the files stand; whether what waits is another than before. | this file, `server/watch.py`, `server/scores.py` |
| 103-117 | `Changes._found` — A file that another made, changed or removed: it waits, or waits no more when it is as the person had it. | this file |
| 118-122 | `Changes.list` — What waits, by path, without the texts. | `p_main_agent.py`, `convo_registry.py`, `server/group_templates.py`, `server/promptworld_agent.py`, `server/promptworld_automations.py` |
| 123-137 | `Changes.one` — One that waits: each side's text, or in words why it is not shown, and how it `stands`. | — |
| 138-146 | `Changes.done_by_a_person` — A person wrote, renamed or deleted this at the page, a folder with all in it: it is theirs as it stands. | this file, `server/promptworld_server.py` |
| 147-162 | `Changes.settle` — Keeps a change, or puts the file back as it was, its mode with it. | `server/promptworld_server.py` |
| 163-184 | `Changes._put_back` — Writes the bytes and the mode back, or takes away what was made; refuses where something else has the place. | this file |

## `server/courses.py` — 64 lines

The tome's frameworks as courses (P36). `server/promptworld_server.py` answers its routes from it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-18 | What a course is, and its parts' files. | — |
| 19-37 | `_chapters` — Each course's chapter by its skill's name. | this file |
| 38-42 | `_text` — One part's text. | this file |
| 43-49 | `_title` — The framework's name, from the first heading of its chapter, else the skill's. | this file |
| 50-55 | `list_courses` — Every course, with the parts it has. | `server/promptworld_server.py` |
| 56-64 | `course` — One course, its parts as their text | this file, `server/promptworld_server.py` |

## `server/file_api.py` — 166 lines

The workbench's files (P11). The page writes files by name, so what a name comes to is settled here, once, for every operation. The file routes use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-22 | What it refuses; the folders left out of the tree; the largest file and depth. | — |
| 23-24 | `Changed` — The file is no longer what it was when it was read. | this file, `server/promptworld_server.py`, `server/panels.py` |
| 25-28 | `PathJailError` — Raised when a requested path resolves outside the workspace root. | this file, `server/promptworld_server.py` |
| 29-33 | `resolve_workspace_root` — The folder the workbench shows: the `workspace` setting, else the instance itself, whose files are its agents. | `server/promptworld_server.py` |
| 34-49 | `jail_resolve` — The real path `rel` comes to under `root`, whether or not anything is there yet. | this file |
| 50-58 | `the_thing_itself` — The path of what stands at `rel` itself, for moving or deleting it: a link is the link, never what it leads to. | `server/changes.py`, this file |
| 59-95 | `build_tree` — The workspace's folders and files, each path from the root. | `server/promptworld_server.py` |
| 96-109 | `read_file` — A text file's content. | `server/promptworld_server.py` |
| 110-124 | `write_file` — Writes a text file, making the folders it stands in. | `server/promptworld_server.py` |
| 125-133 | `make_dir` — Makes a folder; one that is there is left as it is. | `server/promptworld_server.py` |
| 134-148 | `rename_path` — Moves a file or folder. | `server/promptworld_server.py` |
| 149-166 | `delete_path` — Deletes a file, or a folder with all that is in it. | `server/promptworld_server.py` |

## `server/group_templates.py` — 55 lines

The layouts kept by name (P17). The Group page's routes use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-11 | The form of a layout. | — |
| 12-13 | `templates_path` — The records' file. | `server/promptworld_server.py` |
| 14-33 | `_normalize_agents` — Coerce the incoming agents list into [{alias,label,color}] of strings, dropping anything without an alias. | this file |
| 34-38 | `list_templates` — All saved templates as a list (insertion order of the underlying dict). | `server/promptworld_server.py` |
| 39-49 | `save_template` — Keeps a layout under its name, in place of one of that name, and gives back what was kept. | `server/promptworld_server.py` |
| 50-55 | `delete_template` — Takes a layout away; whether there was one. | `server/promptworld_server.py` |

## `server/gym_specs.py` — 187 lines

The Gym's records (P18): specs, and under each its observations, runs and papers. The Gym's routes use it; what a turn finds is written here by the route that asked for it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-29 | The form of a spec, and the states it may be in. | — |
| 30-31 | `specs_path` — The records' file. | `server/scores.py`, `server/promptworld_server.py` |
| 32-37 | `_new_id` — The title's words and the time, with a count where that is taken. | this file |
| 38-46 | `_change` — Changes one spec and gives it back | `server/team_runs.py`, this file |
| 47-51 | `_slug` — A title as the first part of an id. | this file |
| 52-61 | `list_specs` — The specs in the order they were made, those of one status or owner when it is given. | `server/promptworld_server.py` |
| 62-65 | `get_spec` — One spec, or none. | `server/scores.py`, `server/promptworld_server.py` |
| 66-96 | `create_spec` — A new spec, a draft; its owner researches it when no other agent is named. | `server/scores.py`, `server/promptworld_server.py` |
| 97-121 | `update_spec` — Changes what is given and leaves the rest; an empty `schedule` clears it. | `server/promptworld_server.py` |
| 122-129 | `add_observation` — Adds what was seen, with a measure when there is one. | `server/scores.py`, `server/promptworld_server.py` |
| 130-134 | `add_run_record` — Adds a request sent to an agent and the beginning of its reply. | `server/promptworld_server.py` |
| 135-147 | `add_paper` — Adds a paper; it has a title or a text. | `server/promptworld_server.py` |
| 148-168 | `update_paper` — Changes what is given of one paper | `server/promptworld_server.py` |
| 169-172 | `set_published` — Sets a spec's mark. | `server/promptworld_server.py` |
| 173-187 | What the module gives. | — |

## `server/panels.py` — 256 lines

What the panels beside a window show (P34). `server/promptworld_server.py` answers its routes from it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-57 | The library, the bounds, the rules, and the frame that draws an own panel: it cleans what a worker gave back. | — |
| 58-71 | `files_named` — The files beneath an agent's folder that `wanted` takes, by their path from it; links are passed over. | this file |
| 72-92 | `head` — The library, the bounds, the rules, and the frame that draws an own panel: it cleans what a worker gave back. | this file |
| 93-96 | `_read` — A file's text. | `convo_registry.py`, `server/scores.py`, this file |
| 97-116 | `skills` — Each skill beneath the folder: its name, the line Claude Code lists it by, and what keeps an agent from finding it. | `p_main_agent.py`, `server/promptworld_agent.py`, `server/scores.py`, `server/__main__.py`, `server/promptworld_server.py` |
| 117-128 | `team` — The subagents defined beneath the folder, by the `.claude/agents` they stand in: those of one are one team. | `promptworld_client.py`, `server/team_runs.py`, `server/cave_teams_bridge.py`, `server/promptworld_server.py` |
| 129-133 | What a file may have filled in from the environment. | — |
| 134-146 | `servers` — The tool servers named in each `.mcp.json` beneath the folder: what each runs, the names it is given from this server's environment, and how its entry `stands`. | `p_main_agent.py`, `server/promptworld_server.py`, this file |
| 147-151 | `_servers` — The servers one `.mcp.json` names. | `p_main_agent.py`, this file |
| 152-155 | `_mark` — An entry in a word that is another once the entry is. | `server/scores.py`, this file |
| 156-161 | `_asks` — The names of the environment that an entry has filled in. | this file |
| 162-178 | `server_as_shown` — The entry of a tool server this folder names, as it was shown | `server/promptworld_server.py` |
| 179-182 | `Changed` — A tool server's entry is no longer what a person was shown. | `server/file_api.py`, `server/promptworld_server.py`, this file |
| 183-228 | `ask_server` — Starts a tool server in its file's folder, asks it for its tools, or calls one, and ends it. | `server/promptworld_server.py` |
| 229-244 | `_reached` — The line to a server. | this file |
| 245-256 | `own` — The frame that draws a panel of the instance's own, and the rule it is answered with | — |

## `server/promptworld_agent.py` — 168 lines

The instance at work (P5, P10): the lead in the place CAVE has for its agent, the wizards beside it, what the lead finds in its folder, and the stream every open page reads. `server/promptworld_server.py` calls it for every turn.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-31 | The two halves, and why the lead stands in CAVE's place. | — |
| 32-34 | `PromptWorldAgent` — An instance at work: the lead, the wizards and the sockets their turns are shown on. | `server/__main__.py`, `server/promptworld_server.py` |
| 35-59 | `PromptWorldAgent.__init__` — Makes CAVE's agent for the instance, then puts the lead in its place with its persona written out whole, and lays out what the lead finds. | — |
| 60-79 | `PromptWorldAgent.set_out_the_lead` — Lays out what the lead alone has, as a plugin among the records: a subagent for each wizard, made from that wizard's `CLAUDE.md`, and a link to each skill of the instance. | this file |
| 80-90 | `PromptWorldAgent._take_back_what_every_agent_had` — Takes the same things out of the instance's `.claude/`, where the program laid them out before 1.1.0: its own subagents and its own links, and nothing a person put there. | this file |
| 91-105 | `PromptWorldAgent._subagent` — A wizard as a subagent of the lead: its own words, its imports written out, and the folder it may work in. | this file |
| 106-110 | `PromptWorldAgent.broadcast_event` — Shows one event of an agent's turn, under the agent's name, so the page puts it in that agent's window. | this file, `server/promptworld_server.py` |
| 111-127 | `PromptWorldAgent.broadcast` — Sends a message to every page open now, from any thread. | this file, `server/promptworld_server.py` |
| 128-140 | `PromptWorldAgent.apart` — The agent `alias` once more, the same in all it is, under a name and with conversations of its own: a member of a team run, or the lead leading it. | this file, `server/scores.py` |
| 141-146 | `PromptWorldAgent._asked` — Shows in an agent's window what it was asked, whoever asked: a schedule, a caller outside, another page. | this file |
| 147-156 | `PromptWorldAgent.chat` — One turn of the lead, shown as it goes; gives back what it said, and whether it was an answer. | this file |
| 157-161 | `PromptWorldAgent.run_gym` — One turn of a wizard in the person's own conversation with it, shown as it goes in that wizard's window. | this file, `server/promptworld_server.py` |
| 162-168 | `PromptWorldAgent.ask` — One turn of whichever agent is named: what it said, and whether it was an answer. | — |

## `server/promptworld_automations.py` — 218 lines

The schedules and the heartbeats (P14), over CAVE's engine: it makes the job that asks for a turn, and lists, switches, fires and removes jobs. The schedules' routes and the Gym's use it; CAVE's clock calls `fire_agent_turn` by the name the job's file holds.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-31 | What it takes of CAVE and what it leaves, and the shortest interval. | — |
| 32-61 | `fire_agent_turn` — What CAVE's clock runs when a job is due: asks this server for a turn, at the job's route. | this file |
| 62-70 | `_croniter` — The package that reads cron expressions, or none. | this file |
| 71-89 | `normalize_schedule` — A schedule CAVE's clock fires; every fifteen minutes when nothing is said. | `server/promptworld_server.py` |
| 90-111 | `schema_dict` — A job in CAVE's own form | `server/promptworld_server.py` |
| 112-122 | `register_automation` — Makes a job, puts it on CAVE's clock and keeps its file; one of the same name is replaced. | `server/promptworld_server.py` |
| 123-137 | `_describe` — A job as the page shows it. | this file |
| 138-142 | `list_automations` — Every job, as the page shows it. | `server/promptworld_server.py` |
| 143-147 | `get_automation` — One job, or none. | `server/promptworld_server.py` |
| 148-161 | `set_enabled` — Switches a job on or off and keeps it so. | `server/promptworld_server.py` |
| 162-169 | `remove_automation` — Takes a job off the clock and its file away. | `server/promptworld_server.py` |
| 170-196 | `view` — The next fires of every job that is on, soonest first, within `days` and at most `most` of them. | `server/scores.py`, `server/promptworld_server.py` |
| 197-204 | `fire_now` — Runs a job's act now, due or not. | `server/promptworld_server.py` |
| 205-218 | What the module gives. | — |

## `server/promptworld_server.py` — 938 lines

The routes (P9 to P18). Each family is one method, and holds what the web needs of it alone: what is refused, and in which words; the records and the turns are other modules'.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-60 | The imports, where the built page stands, what a wizard is asked on a research turn. | — |
| 61-63 | `_write_all` — Writes the whole of what was typed, however much the terminal takes at once. | this file |
| 64-71 | `_wait_for` — Waits for a shell to end, and ends it when it does not. | this file |
| 72-76 | What is said of a craft the Gym leaves alone. | — |
| 77-79 | `PromptWorldHTTPServer` — The server of one instance. | `server/__main__.py` |
| 80-114 | `PromptWorldHTTPServer.__init__` — `host` is this machine alone when not given; one that other machines reach needs `key` (`access.py`). | — |
| 115-125 | `PromptWorldHTTPServer._register_cave_teams_bridge` — What a team started with cave-teams does, shown in the Cave Teamwizard's window: cave-teams posts each event to `$CAVE_TEAMS_GALLERY_URL`, `cave_teams_bridge.map_event` says it as that window shows it. | this file |
| 126-130 | `PromptWorldHTTPServer._register_team_run_routes` — A team of the wizards that the lead runs, each member in a session of its own (`team_runs.py`). | this file |
| 131-135 | `known` — A run, or 404. | `p_main_agent.py`, `server/changes.py`, this file, `server/panels.py` |
| 136-139 | `GET /api/team-runs` — Every run. | the page |
| 140-151 | `POST /api/team-runs` — Starts one; 400 for what cannot be run, 409 while one is at work. | the page |
| 152-155 | `GET /api/team-runs/{run_id}` — One run with what was said in it. | the page |
| 156-162 | `POST /api/team-runs/{run_id}/stop` — Stops it. | the page |
| 163-169 | `POST /api/team-runs/{run_id}/say` — Hands the lead a person's words. | the page |
| 170-177 | `PromptWorldHTTPServer._agent_for_alias` — The agent a name stands for; a name that stands for none is answered 404. | this file |
| 178-207 | `PromptWorldHTTPServer._register_conversation_routes` — The conversations a person has had with each agent. | this file |
| 208-215 | `PromptWorldHTTPServer._register_file_routes` — The workbench's files | this file |
| 216-221 | `changed_here` — A person did this at the page: it waits for nobody, and every open page is told. | this file |
| 222-225 | `GET /api/files/tree` — The tree, without what tools make. | the page |
| 226-236 | `GET /api/files/read` — A file's text; refuses a path outside, a folder, one too large or no text. | the page |
| 237-255 | `PUT /api/files/write` — Writes a file and tells every open page. | the page |
| 256-269 | `POST /api/files/mkdir` — Makes a folder. | the page |
| 270-288 | `POST /api/files/rename` — Moves a file or folder, both names within the root. | the page |
| 289-301 | `DELETE /api/files/delete` — Deletes a file, or a folder with what it holds. | the page |
| 302-305 | `GET /api/changes` — What waits. | the page |
| 306-312 | `GET /api/changes/one` — One that waits, with both texts. | the page |
| 313-330 | `POST /api/changes/settle` — Keeps what another changed, or puts it back; refused when it is no longer as it was shown. | the page |
| 331-334 | `PromptWorldHTTPServer._register_panel_routes` — What stands beside an agent's window (`panels.py`): what its folder holds, its tool servers asked, and the instance's own pages, each answered with the rule that shuts it off. | this file |
| 335-338 | `folder` — An agent's folder; the lead's is the instance. | `p_main_agent.py`, `settings.py`, `promptgym.py`, `server/promptworld_agent.py`, `server/team_runs.py` |
| 339-343 | `GET /api/panels/{alias}` — What an agent's folder holds. | the page |
| 344-359 | `POST /api/panels/{alias}/tools` — Starts one of the agent's tool servers and gives its tools, or calls the one named. | the page |
| 360-367 | `GET /panels/{name}` — A page of the instance's own, with the rule that shuts it off. | the page |
| 368-373 | `PromptWorldHTTPServer._register_score_routes` — What a craft's judge gave the things the craft made, and the judge's own trial (`scores.py`). | this file |
| 374-377 | `craft` — A craft of this instance; another name is answered 404. | `promptgym.py`, `server/promptworld_agent.py`, `server/scores.py`, this file |
| 378-381 | `GET /api/scores/{alias}` — The judge and the things. | the page |
| 382-394 | `POST /api/scores/{alias}` — Has one read, each refusal with its own status. | the page |
| 395-403 | `POST /api/scores/{alias}/trial` — Begins the trial. | the page |
| 404-423 | `PromptWorldHTTPServer._register_course_routes` — The tome's frameworks that a person can read and follow (`courses.py`). | this file |
| 424-447 | `PromptWorldHTTPServer._register_group_template_routes` — The Group page's saved layouts: which agents stand side by side, in which order, colour and name. | this file |
| 448-452 | `PromptWorldHTTPServer._register_gym_routes` — The Gym: a person writes what they want to exist, or to know why it cannot yet; the wizard whose craft it is researches it, once or on a schedule, and writes papers of what was proven. | this file |
| 453-455 | `GET /api/gym-specs` — Every spec. | the page |
| 456-475 | `POST /api/gym-specs` — Makes one; its researcher is an agent of the roster. | the page |
| 476-482 | `GET /api/gym-specs/{spec_id}` — One spec. | the page |
| 483-504 | `PUT /api/gym-specs/{spec_id}` — Changes its words, its state or its researcher. | the page |
| 505-515 | `POST /api/gym-specs/{spec_id}/observe` — Adds an observation, with a measure or none. | the page |
| 516-531 | `POST /api/gym-specs/{spec_id}/run` — Sends an agent a request on the spec and keeps the beginning of the reply; a failed turn is said to be one. | the page |
| 532-553 | `POST /api/gym-specs/{spec_id}/research` — One research turn on a spec, which a schedule asks for and a person may: its wizard's reply is kept as a paper. | the page |
| 554-577 | `POST /api/gym-specs/{spec_id}/schedule` — Starts a spec's research loop: its schedule kept, the spec active, and a job of CAVE's that asks for a research turn each time it is due. | the page |
| 578-587 | `POST /api/gym-specs/{spec_id}/schedule/stop` — Ends a spec's research loop: its job taken away and its schedule cleared. | the page |
| 588-598 | `POST /api/gym-specs/{spec_id}/papers` — Adds a paper a person wrote. | the page |
| 599-612 | `PUT /api/gym-specs/{spec_id}/papers/{paper_id}` — Changes a paper or its mark. | the page |
| 613-621 | `POST /api/gym-specs/{spec_id}/publish` — Sets the spec's mark. | the page |
| 622-625 | `PromptWorldHTTPServer._route` — Where a turn of an agent is asked for. | this file |
| 626-632 | `PromptWorldHTTPServer._schedule` — A schedule as CAVE's clock reads it; one it would never fire, or never stop firing, is answered 400. | this file |
| 633-639 | `PromptWorldHTTPServer._register_automation_routes` — The schedules, each a job of CAVE's that asks for a turn of an agent when it is due | this file |
| 640-643 | `_reg` — CAVE's keeper of jobs. | this file |
| 644-647 | `GET /api/automations` — The jobs. | the page |
| 648-651 | `GET /api/automations/view` — What comes in the next days. | the page |
| 652-673 | `POST /api/automations` — Makes a job for an agent of the roster; an interval or a cron expression. | the page |
| 674-680 | `POST /api/automations/{name}/enable` — Switches it on. | the page |
| 681-687 | `POST /api/automations/{name}/disable` — Switches it off. | the page |
| 688-694 | `POST /api/automations/{name}/fire` — Fires it now. | the page |
| 695-699 | `DELETE /api/automations/{name}` — Removes it. | the page |
| 700-702 | `_hb_name` — A heartbeat's fixed name. | this file |
| 703-715 | `GET /api/heartbeat/{alias}` — An agent's heartbeat, or that it has none. | the page |
| 716-734 | `PUT /api/heartbeat/{alias}` — Sets it, on or off. | the page |
| 735-738 | `PromptWorldHTTPServer._known_aliases` — The names that stand for an agent here. | this file |
| 739-746 | `PromptWorldHTTPServer._register_agent_profile_routes` — How each agent is shown: the name and picture its user gave it, else the roster's (`agent_personas.json`), read anew at each request. | this file |
| 747-748 | `_persona` — What the roster says of an agent. | this file |
| 749-756 | `_bundled_avatar` — The roster's picture of an agent, or None. | this file |
| 757-772 | `_public` — An agent as the page shows it. | this file |
| 773-778 | `GET /api/agents/{alias}/profile` — An agent's name and picture. | the page |
| 779-795 | `PUT /api/agents/{alias}/profile` — Sets or clears them. | the page |
| 796-806 | `GET /api/agents/{alias}/avatar` — The picture. | the page |
| 807-813 | `PromptWorldHTTPServer._mount_frontend` — The built page's files, the editor's among them, so nothing is loaded from another site. | this file |
| 814-829 | `PromptWorldHTTPServer._register_websocket` — `/ws`: a page connects, and from then on is told every event. | this file |
| 830-835 | `PromptWorldHTTPServer._register_terminal_ws` — `/ws/terminal`: a shell on a terminal of its own; what it writes is sent in order, what is typed is written whole, and it ends with its page. | this file |
| 836-886 | `WEBSOCKET /ws/terminal` — `/ws/terminal` — a shell on a terminal of its own; what it writes is sent in order, what is typed is written whole, and it ends with its page. | the page |
| 887-890 | `PromptWorldHTTPServer._register_promptworld_routes` — The page, the health, the roster and the turns. | this file |
| 891-897 | `GET /` — The page; what to do when it is not built. | the page |
| 898-914 | `GET /api/health` — What runs here, what its agents run on, and which tome they wield. | the page |
| 915-919 | `GET /api/agents` — The agents of this instance, the lead first. | the page |
| 920-923 | `GET /api/config` — The name of the instance, in CAVE's place. | the page |
| 924-930 | `POST /api/chat` — A turn of the lead. | the page |
| 931-938 | `POST /api/gym/{ctype}` — A turn of a wizard. | the page |

## `server/scores.py` — 413 lines

What is made, scored (P39): a judge's page, a reading, its trial, the numbers. `server/promptworld_agent.py` holds one for the instance, `server/promptworld_server.py` answers its routes from it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-58 | What a judge is, the bounds, and the words it is asked with. | — |
| 59-60 | `NoJudge` — Why a craft's judge cannot be used. | this file, `server/promptworld_server.py` |
| 61-64 | `NoReading` — Why an answer counts as none. | this file, `server/promptworld_server.py` |
| 65-68 | `AtWork` — This craft's judge is being tried already. | this file, `server/promptworld_server.py` |
| 69-77 | `Thing` — A made thing as a judge is given it, what of that is the thing's own, without the names the program put between, the files whose texts those are, by their names, and how the thing `stands`: a word over the bytes of every file it was made up from. | this file |
| 78-88 | `Page` — A judge's page as the program reads it. | this file |
| 89-91 | `Page.of` — The points there are at most. | — |
| 92-95 | `_mark` — A text in a word that is another once the text is. | this file, `server/panels.py` |
| 96-118 | `page` — A craft's judge. | `server/changes.py`, `server/promptworld_agent.py`, this file, `server/promptworld_server.py`, `server/panels.py` |
| 119-139 | `things` — What the craft made that its judge can read, by the path from its folder. | this file |
| 140-169 | `shown` — The texts of a thing as a judge is given them: each file's name and what stands in it. | `server/changes.py`, this file, `server/promptworld_server.py` |
| 170-173 | `_plain` — A text with its line breaks and spaces made one. | this file |
| 174-185 | `_carry` — Whether these words are enough to carry a point: more than one word of some length, or a whole line of the thing. | this file |
| 186-205 | `taken` — A judge's answer as a reading: its points added up, and each question's reason. | this file, `server/gym_specs.py` |
| 206-232 | `came_to` — What keeps a judge from holding, by its trial's readings of each thing; nothing when it holds. | this file |
| 233-239 | `tells_nothing` — The questions that gave every thing the same points in every reading: they tell nothing apart, which whoever writes the page is to know. | this file |
| 240-244 | `Scores` — The judges of one instance and what they gave. | `server/promptworld_agent.py` |
| 245-250 | `Scores.__init__` — `tell` takes a message for every page, which names a craft and never an `alias`: a message with one is shown in that agent's window as part of a turn | — |
| 251-254 | `Scores._file` — The records' file. | `settings.py`, `server/team_runs.py`, this file |
| 255-264 | `Scores._samples` — The texts of the four things a trial reads. | this file |
| 265-271 | `Scores._stands` — What a trial holds for, as far as it is known before a turn: the page, the four things, the words of the program's own, and which model is asked for and where. | this file |
| 272-286 | `Scores._judge` — A craft's judge, once it holds, and the model it holds for. | this file |
| 287-294 | `Scores._read` — One reading. | `convo_registry.py`, this file, `server/panels.py` |
| 295-307 | `Scores._readings` — So many readings of a thing, those that count as none had again up to `MORE` times; and why the last such one did. | this file |
| 308-331 | `Scores.score` — Reads one thing three times and keeps the middle number, with its reasons. | `server/promptworld_server.py` |
| 332-344 | `Scores.try_judge` — Begins a judge's trial and gives back how many turns it takes at least. | `server/promptworld_server.py` |
| 345-372 | `Scores._try` — The trial itself; whatever breaks, it ends, and what it came to is kept. | this file |
| 373-387 | `Scores._keep` — Keeps what a trial came to, and notes it on the Gym's spec of this judge, which is made the first time. | this file |
| 388-413 | `Scores.view` — A craft's judge, how it stands, and each thing with its numbers, the newest first. | `server/promptworld_automations.py`, `server/promptworld_server.py` |

## `server/team_runs.py` — 240 lines

The lead's team (P28): it makes each member and the lead an agent with a session of the run's own, has cave-teams run them, and keeps what became of it. `server/promptworld_agent.py` holds the one there is; the routes and the skill `run-the-team` start runs through it; it calls `cave_teams.runner`.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-40 | What a run is, where it is kept, how the lead starts one; the limits and the words each seat is given. | — |
| 41-42 | `_now` — The time as it is written. | `convo_registry.py`, `server/changes.py`, this file |
| 43-47 | `_short` — A run without what was said in it. | this file |
| 48-51 | `Busy` — A run is at work already. | this file, `server/promptworld_server.py` |
| 52-57 | `_Seat` — A member, or the lead, as cave-teams asks one | — |
| 58-59 | `_Seat.__init__` — The agent, and where its turn is shown. | — |
| 60-66 | `_Seat.run` — One turn: what was asked is shown, then the turn; a failed one is raised. | — |
| 67-71 | `TeamRuns` — The runs of one instance. | `server/promptworld_agent.py` |
| 72-84 | `TeamRuns.__init__` — `make_agent(alias, name, registry, words)` gives an agent with conversations of its own | — |
| 85-88 | `TeamRuns._file` — A run's record. | `settings.py`, this file, `server/scores.py` |
| 89-93 | `TeamRuns.list` — Every run, the newest first, without what was said in it. | `p_main_agent.py`, `convo_registry.py`, `server/group_templates.py`, `server/changes.py`, `server/promptworld_agent.py` |
| 94-98 | `TeamRuns.get` — One run with what was said in it, or none. | — |
| 99-107 | `TeamRuns._change` — Writes what changed of a run and tells every open page. | this file, `server/gym_specs.py` |
| 108-132 | `TeamRuns.start` — Starts a team on a task and gives back the run at once; it goes on by itself. | `server/promptworld_agent.py`, `server/promptworld_automations.py`, this file, `server/access.py`, `server/watch.py` |
| 133-138 | `TeamRuns._seat` — An agent of the instance in a session of this run's, shown in a window of its own, `<alias>@<run>`. | this file |
| 139-153 | `TeamRuns._led` — The lead's next message as cave-teams asks for it: with what the person who follows the run said, and an end once the run was stopped and no turn is at work, since one that is cannot be unasked. | this file |
| 154-177 | `TeamRuns._run` — Runs the team to its end, and tells how it ended, whatever breaks. | this file, `server/watch.py` |
| 178-185 | `TeamRuns._end` — Writes how it ended, and frees the place. | this file |
| 186-192 | `TeamRuns.stop` — Has a run end once the turns at work in it have ended; false when it is not at work. | `promptworld_client.py`, `server/watch.py`, `server/promptworld_server.py` |
| 193-199 | `TeamRuns.say` — Hands the lead a person's words at its next step in the run; false when it is not at work. | — |
| 200-205 | `TeamRuns.news` — What the lead has not been told yet of runs that ended, for its next turn with the person, and which runs. | `server/promptworld_agent.py` |
| 206-210 | `TeamRuns.told` — Marks runs the lead has been told of, once the turn it was told in was had. | `p_main_agent.py`, `server/promptworld_agent.py` |
| 211-236 | `main` — The command: the task and the crafts in, the run's id out; it asks the server at work, with its key. | `settings.py`, `promptworld_client.py`, this file, `server/tome.py`, `server/__main__.py` |
| 237-240 | Run as a command. | — |

## `server/tome.py` — 99 lines

The author's tome, as the agents reach it (P19). It holds no path and no search: SkillTome's own functions find the configuration and the nearest skills. The skill `wield-the-tome` runs it as a command; the server asks it which tome stands, for the health, and has it name the tome in the environment.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-23 | What a tome is to this program, and how an agent asks it. | — |
| 24-25 | `NoTome` — Why the tome cannot be asked. | this file, `server/courses.py`, `server/promptworld_server.py` |
| 26-41 | `_book` — SkillTome's own search: the package where it is installed, else the plugin the lead loads. | this file, `server/courses.py` |
| 42-52 | `configuration` — The configuration of the tome these agents wield. | this file, `server/courses.py`, `server/__main__.py` |
| 53-61 | `consult` — The skills of the tome nearest to a task, nearest first; empty when none shares a word with it. | this file |
| 62-69 | `standing` — Which tome is wielded, or why none is. | `server/watch.py`, `server/promptworld_server.py` |
| 70-78 | `name_it` — Leaves the tome's configuration in the environment, where SkillTome's own commands look for it, so an agent in any folder reaches the same tome. | `server/promptworld_server.py` |
| 79-95 | `main` — The command: a task in, the nearest skills out, a line each. | `settings.py`, `promptworld_client.py`, `server/team_runs.py`, this file, `server/__main__.py` |
| 96-99 | Run as a command. | — |

## `server/watch.py` — 109 lines

Finds what the workbench's own routes do not tell: a file changed by an agent's tools, the terminal or another program (P40). `server/promptworld_server.py` starts one with the server; it reads the folders `server/file_api.py` leaves out.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-24 | How it looks, how often, and how much at most. | — |
| 25-26 | `TooMany` — The workspace holds more files than are looked at. | this file |
| 27-53 | `standing` — Each file the workbench's tree may show, by its path from the root, with its time and size. | `server/tome.py`, this file, `server/promptworld_server.py` |
| 54-58 | `Watch` — Looks at one workspace while someone looks at the page. | `server/promptworld_server.py` |
| 59-67 | `Watch.__init__` — `tell` takes a message for every page | — |
| 68-75 | `Watch.look` — The files changed, made or gone since the look before; none at the first. | `server/changes.py`, this file, `server/scores.py` |
| 76-78 | `Watch.start` — Begins looking. | `server/promptworld_agent.py`, `server/promptworld_automations.py`, `server/team_runs.py`, `server/access.py`, this file |
| 79-81 | `Watch.stop` — Ends it. | `promptworld_client.py`, `server/team_runs.py`, `server/promptworld_server.py` |
| 82-99 | `Watch.once` — One look, and what it found told; gives back the seconds to the next. | `store.py`, `promptworld_client.py`, `server/team_runs.py`, this file |
| 100-109 | `Watch._run` — Looks until it is stopped. | `server/team_runs.py`, this file |
