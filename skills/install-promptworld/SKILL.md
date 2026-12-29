---
name: install-promptworld
description: "WHAT: build and boot the PromptWorld container and hand back a URL. WHEN: the user wants PromptWorld installed, launched or deployed."
---

# install-promptworld — you do the whole deploy; the user opens one address

PromptWorld is one container: the Archwizard, a wizard for each craft, the web page with its file workbench and terminal,
and the plugins its agents load. It answers this machine alone, and only with its key. You build it, start it, try it and
hand the user the address. They type no command.

## What you need

- Docker on this machine (`docker info`). Where it is missing, say so and stop: installing it is the user's.
- What its agents run on, one of these:
  - a provider's key in the environment, `MINIMAX_API_KEY` for the default provider. Ask the user to set it; never ask them
    to paste a key into the conversation, and never print one;
  - or the user's own Claude login: they sign in once in the page's terminal (`claude auth login`).

## Do this

`APP` is the folder two above this file, the one that holds `deploy/`.

1. Build the image; the first time takes some minutes:
   ```bash
   bash "$APP/deploy/build.sh" build
   ```
   A part it says is `left out` could not be reached: the instance runs without it. Without `skilltome` the agents have no
   tome to ask. Tell the user which.
2. Start it. The last line it prints is the address, key and all:
   ```bash
   bash "$APP/deploy/build.sh" boot
   ```
   Another port: `PROMPTWORLD_PORT=4000` in front. To let its agents wield the user's own tome:
   `PROMPTWORLD_TOME_ROOT=<the folder that holds the tome and its sources> SKILLTOME_CONFIG=<its tome.config.json>` in
   front; it is shown to them to read only. To take this machine's Claude login along, only when the user asks for it:
   `PROMPTWORLD_COPY_LOGIN=1` in front, and say that a login used in two places can sign this machine out.
3. Try it from inside: the page, the agents, the refusal without a key, one real turn, one piece of work handed to a wizard:
   ```bash
   bash "$APP/deploy/build.sh" test
   ```
   With no provider's key the two turns fail until the user has signed in: say so, and run it again after.
4. Give the user the address and one line on what they see: talk to the Archwizard on Main, to one wizard on Specialist, to
   several on Group; schedules on Crons; specs and papers on Gym.

## After

- The address again: `build.sh url`. Take the container away: `build.sh stop`; the agents, their conversations and the login
  stay on the volumes `promptworld-instance` and `promptworld-claude`, and the next `boot` finds them. Never remove those
  volumes without the user's word.
- A newer version: build, then boot. The volume's agents are kept as the user has them.
- It does not come up: `docker logs promptworld`.
