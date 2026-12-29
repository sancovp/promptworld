---
name: fill-out-for-an-author
description: "WHAT: make an author's own wizard, PromptWorld filled out for their tome. WHEN: someone wants a wizard that knows what they have made, or a tome is to have its application."
---

# fill-out-for-an-author — a wizard that knows one author's tome

The base application is nobody's: it names no author, and stays so. An author's wizard is an instance of it, a folder of its
own whose lead wields that author's tome. You make it; the author opens it.

`FILL` is `fill_out.py`, beside this file.

1. **Whose tome.** Ask whose it is and where it stands, unless you were told. A tome is a `tome.config.json` and what a bind
   wrote beside it. There is none: make it first, with SkillTome's `bind-a-tome`, over the folders the author's things already
   sit in. Do this before anything else; a wizard with an empty tome knows nothing of its author.
2. **Make it**, in an empty folder of the author's:
   ```bash
   python3 "$FILL" <tome.config.json> <folder>
   ```
   Where this machine has Crystal Ball's tool server, give it to the lead: `--tool-server crystal-ball="<its command>"`. With it
   the wizard reaches each made thing by its address; without it, by the tome's search. No key goes into a command or the
   settings file: a tool server's key is named there as `$NAME` and read from the environment.
3. **Start it** by the line it prints, at a port of its own (`--port`).
4. **Try it** before you hand it over: `GET /api/health` names that tome; asked for something the author has made, the lead
   names it and uses it; asked for something the tome does not hold, it says so.
5. **Hand over** the address and one line: whose it is, and what to ask first.

A new thing the author makes is found after the next bind; the wizard needs no change. A newer base application serves the same
folder; its texts there are the author's now, and are renewed only by making the folder anew.
