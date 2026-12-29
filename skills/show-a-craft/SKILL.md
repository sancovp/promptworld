---
name: show-a-craft
description: "WHAT: make what a craft's page outside is made of, from a thing its wizard really made. WHEN: PromptWorld or an app made with it is to be shown to people who do not have it, or a craft's worked example is to be another."
---

# show-a-craft — one that was made, and how to make yours

A page that says what a wizard can do is believed when it shows one thing the wizard did. This makes the parts of that page. It sends
nothing anywhere: whoever keeps the site takes the folder.

`WAYS` is `ways_in.py`, beside this file, run from the application's own checkout.

1. **Read the way in**, `promptgym/<craft>/way-in.md`. It is for somebody who does not know the word: what one is, what they have in
   the end, what they tell the wizard, what it asks back, what to know before. No promise of time or money. Mend it where the craft
   does something else by now.
2. **Have one made**, in an instance: ask the wizard as a person would, for something small that a stranger understands. Keep the words
   you asked in, whole, in a file.
3. **Have it read**, in the panel Scores beside that wizard. A judge that was not tried yet is tried first.
4. **Take it in**:
   ```bash
   python3 "$WAYS" --take <craft> <its path in the craft's folder> --asked <the file> --from <the instance>
   ```
   It is taken as it stands, with its number, whatever the number is. Do not mend it before: the page says that a wizard made it.
   Where it holds something the judge does not read, a picture, a repository, notes in `docs/`, it is refused and named: copy the
   thing beside itself without that, and have the copy read.
5. **Give them out**, into an empty folder: `python3 "$WAYS" <folder>`, or some of them with `--only skill,prompt`. What a craft lacks
   is said, and then nothing is written.
6. **Read every file** that was given out, as a stranger would: for a name, an address, a number, a customer. The program knows keys, home
   folders, mail addresses and the name of whoever runs it; it knows no other name. Then hand the folder over.
