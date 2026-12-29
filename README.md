# PromptWorld

**A workshop of agents that make the parts of Claude Code systems, over your own SkillTome.**

You talk to one agent, the **Archwizard**. It builds skills, MCP servers, prompts, harnesses, teams, workflows and whole AI
operating systems — itself, or by handing the work to a wizard who knows that one craft. Before it makes anything it can ask
your tome, the book of what you have already made, and a finished thing can go back into it. It is one web page, served from
one container on your machine.

## Install

From Claude Code, add this repository as a plugin and say *"install PromptWorld"*: the `install-promptworld` skill has your
agent build the image, start the container, try it and give you the address. By hand:

```bash
export MINIMAX_API_KEY=...            # the default provider's key; or sign in with Claude later, in the page's terminal
bash deploy/build.sh build
bash deploy/build.sh boot             # prints http://localhost:3858/?key=…
bash deploy/build.sh test             # tries it: the page, the agents, a turn, a piece of work handed on
```

It listens to this machine alone, and opens with the key in that address.

## What you get

| page | what it is |
|---|---|
| **Main** | the Archwizard, beside a file workbench on the instance's own folder |
| **Specialist** | one wizard at a time, in conversations of its own, with the workbench and its craft's panels |
| **Group** | several of them side by side, in layouts you name and keep; and the lead's team at work on one task |
| **Crons** | prompts sent to an agent on a schedule, and each agent's heartbeat |
| **Gym** | specs of what you want to exist, or to know why it cannot yet; the wizard whose craft it is researches them, once or on a schedule, and writes papers of what it proved |
| **Courses** | the frameworks of your tome, read and followed step by step beside the Archwizard |

Beside a wizard stand panels of its craft: its skills as Claude Code lists them, its team drawn, its tool servers to be tried by
hand, and what its judge gave the things it made, once that judge has shown on a trial that its numbers hold. What an agent changes in the files is shown as a difference to keep or put back. In the editor, select lines and ask the
agent beside you about them, from the menu of the right mouse button.

A terminal stands under every page, for `claude auth login` and for work by hand.

| craft | the wizard | what it builds |
|---|---|---|
| `skill` | Skillwizard | a skill: a lean `SKILL.md` and its resources |
| `mcp` | Toolwizard | an MCP server |
| `prompt` | Promptwizard | a prompt or a persona |
| `harness` | Harnesswizard | a sequence of typed steps an agent is led through |
| `team` | Teamwizard | a Claude Code team on a shared task list |
| `cave_team` | Cave Teamwizard | a team run from code, of mixed models, watched as it works ([cave-teams](https://github.com/sancovp/cave-teams)) |
| `workflow` | Flowwizard | a script that hands work to subagents in phases |
| `operating_system` | Systemwizard | an AI operating system: a folder an agent lives in, with a loop that governs it |

## Make it yours

**The directory codes the agent.** A wizard is a folder, `promptgym/<craft>/`; edit its `CLAUDE.md` in the workbench and you
have edited the wizard. `promptgym/agent_personas.json` names the agents: add a line and a folder, and there is another one.
`promptgym/archwizard.md` is the lead, `promptgym/world-context.md` the world they share. So a folder with a roster, a lead,
some wizards and a settings file is an app of its own, on the same program:

```bash
python3 -m server --dir <that folder>
```

An author's own wizard, over the book of what they have made, is such a folder too: ask the Archwizard for one, or run
`skills/fill-out-for-an-author/fill_out.py <tome.config.json> <an empty folder>`.

`--new --dir <an empty folder>` lays a new instance out first. Choose one with no Claude Code skills, subagents,
commands or workflows in a `.claude/` above it: Claude Code would give them to every agent, so no turn is had there.

Settings stand in the instance's `promptworld.json` or in the environment, which wins. `python3 -m settings` lists them all.

| setting | variable | what it is |
|---|---|---|
| `model` | `PROMPTWORLD_MODEL` | the model of every agent |
| `base_url` · `token` | `PROMPTWORLD_BASE_URL` · `PROMPTWORLD_TOKEN` or `MINIMAX_API_KEY` | the provider; with no token, the login Claude Code has |
| `host` · `port` · `key` | `PROMPTWORLD_HOST` · `PORT` · `PROMPTWORLD_KEY` | where it listens, and the key it asks for; a key is needed to listen beyond this machine |
| `claude` | `PROMPTWORLD_CLAUDE` | the Claude Code that runs the turns; unset, the newer of the one on the path and the one the Agent SDK brings |
| `workspace` · `data` | `PROMPTWORLD_WORKSPACE` · `PROMPTWORLD_DATA` | what the workbench shows, and where records are kept |
| `tome` | `SKILLTOME_CONFIG` | the tome the agents wield: SkillTome's `tome.config.json` |
| `plugins` | `PROMPTWORLD_PLUGINS` | the Claude Code plugins each agent loads. What a plugin's hooks say is sent to the provider with every turn: look at one before you name it |
| `tools` | | the tool servers (MCP) an agent has; a key in it is written `$NAME` and read from the environment |
| `turn_seconds` | `PROMPTWORLD_TURN_SECONDS` | how long a turn may take |

## From another program

```bash
export PROMPTWORLD_URL=http://127.0.0.1:3858 PROMPTWORLD_KEY=...
python3 promptworld_client.py agents
python3 promptworld_client.py ask "a skill that reads a CSV" --of skill
python3 promptworld_client.py how "$(python3 promptworld_client.py team "a skill and the MCP server it calls" --with skill,mcp)" --wait
```

It is one file and needs nothing but Python; `PromptWorld(url, key)` in it gives the same as calls. What is asked this way stands
in the agent's window on the page, like any conversation.

## How it works

Every turn is Claude Code, run headless through the Claude Agent SDK in the agent's own folder with that folder's settings and
none of yours. The server is a [CAVE](https://github.com/sancovp/cave) application. `DESIGN.md` says what every part is and why.

```bash
cd frontend && npm ci && npm run build      # the page
python3 -m server                           # needs tmux on the path; serves this folder on http://localhost:3858
python3 -m pytest tests                     # asks no model anything
```

## Licence

The GNOSYS Personal Builder License, in [LICENSE](LICENSE): free to run, change and share for yourself and inside your own
organization; selling it or running it as a service needs a separate licence.
