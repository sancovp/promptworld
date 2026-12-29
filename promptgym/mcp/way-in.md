# Build a tool server

A tool server gives Claude new things it can do: look something up in your system, work out a number, put an entry into a list. Each
is a tool with a name, what it needs and what it gives back. "MCP" is the common form in which such tools are offered, so one server
serves every program that speaks it.

**What you have in the end:** a small program in a folder. You name it once in Claude Code's settings, and its tools are there in
every conversation.

**What you tell the wizard:** what Claude should be able to do that it cannot do now, what it has to be given for that, and what
comes back. If another system is behind it, say which, and where its instructions are.

**What it may ask back:** what is to happen when something is missing or wrong, and where a key would come from. A key never goes
into the program itself.

**What to know before:** a tool does what it is made for, for whoever calls it. A tool that deletes or sends will delete and send
when Claude thinks it is wanted.
