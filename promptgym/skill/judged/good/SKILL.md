---
name: count-words
description: Count the words of a text file and say how long it takes to read aloud. Use it when someone asks how long a text, a speech or a script is, or whether it fits into so many minutes.
---

# Count the words of a text

What comes in: the path of a text file. What comes out: its number of words, and the minutes it takes to read aloud.

1. Ask for the file's path if none was given.
2. Run `wc -w <the file>`. It is on every Mac and Linux machine and nothing has to be installed.
3. Divide the number by 130, the words read aloud in a minute, and round up to half a minute.
4. Answer in one line: "<words> words, about <minutes> minutes aloud."

It worked when the line holds the same number of words that `wc -w` printed. If `wc` says "No such file", say which path was not
found and ask again; never guess a number.
