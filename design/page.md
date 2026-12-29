# The page

REFERENCE DETAIL — READ when its topic is the active task; NOT deprecated, NOT skippable

Details `../DESIGN.md` §5: P16, P17, P29, and what P34 to P36 show. How it is made and checked is in `../.claude/rules/`. Then every line of `frontend/`.

## What a person sees

A rail on the left with six pages and a terminal beneath whichever is open, folded away or not.

- **Main** — the lead, and the workbench beside it.
- **Specialist** — one wizard, chosen by name and picture, and the workbench. Where the roster names panels for an agent, tabs
  over the workbench lead to them; a file opened from a panel stands in the workbench.
- **Group** — any of the agents side by side; each window's place, colour and name can be set, and the whole kept as a layout.
  The wizards chosen may be given a task together (P29): the page then shows that run, the lead and each member in a window of
  its own, with what the run asked of it, and above them the task, how it stands, what was handed over and the report. An
  earlier run is opened the same way. What a person writes in such a window goes to the run's lead.
- **Crons** — an agent's heartbeat, new jobs by interval or cron expression, the jobs, and what comes in the next days.
- **Gym** — the specs, and for the one chosen its state, research loop, papers, observations and runs, with the window of the
  agent at work on it.
- **Scores**, a panel beside a wizard: how its judge stands and the trial that lets it be used, and each thing made, with its number,
  the reasons it opens to, and the numbers it had before.
- **Courses** — the tome's frameworks that carry a chapter; the one chosen as its story, how it works and its steps, each step to
  be marked done in this browser and to be handed to the lead, whose window stands beside.

In the workbench a strip names what others changed (P35), each opened as the file before and after, side by side, with one button
to keep it and one to put it back; all may be kept at once. The editor's menu asks the agent beside it about the lines selected,
and its command palette any agent: a field takes the question, and the agent is sent the file's name, the lines as they stand in
the editor, and the question.

Every agent's window is the same: its picture and name, which open its profile; its conversations; its chat, with thoughts and
tools' calls folded in, code coloured, and a failed turn's reason as its last words.

## How it holds together

- **The roster first.** The page asks which agents there are before it draws anything (`loadRoster`), so another instance's
  roster is another page with no build of its own.
- **The streams stand apart from the windows.** `App.tsx` listens once, `agentBus.ts` parts the events by agent, `chatStore.ts`
  folds them, and a window only shows a store. So an answer goes on while its window is closed, and Main, Specialist and Group
  show one conversation in the same state.
- **A window shows its own conversation.** When another is begun or taken up while a turn is at work, what that turn still says is
  let by; it stands in the conversation it belongs to.
- **A person's text is never lost unseen.** The open files stand in a store of their own, `workbenchStore.ts`, so they outlive the
  page they were opened on. A new file never takes the place of one that is there: that one is opened. Closing a changed file,
  leaving the window with one, and deleting anything ask first, and a deletion names what goes. A file someone else changes is
  taken up where nothing is being edited, and stands in the strip of what others changed; where something is being edited, that
  is said, and saving over it asks. A save
  carries what the file was when it was read, and the server refuses it where the file is another now.
- **A page opened anew shows what was said.** The active conversation of each agent is read back once. A line that broke is
  taken up again by itself, and then every window is shown anew.
- **The libraries at their full strength.** The chat is assistant-ui's own thread, the workbench Monaco with shadcn's
  components, the terminal xterm. What a library draws is not drawn again by hand.
- **Nothing from another site.** The editor's files are served by this server, so the page works without the network.
- **The frame is filled.** Every region grows into its part of the window at any size.

`frontend/components.json` tells shadcn's tool where its components go; `frontend/package.json`, `frontend/package-lock.json`
and `frontend/tsconfig.json` hold the packages and the compiler's settings. A build copies Monaco beside the page.

<!-- the code -->

## `frontend/index.html` — 16 lines

The page's frame: one element the program draws into. Vite takes it in and names the built files.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-16 | The head, the element `root`, the program. | — |

## `frontend/postcss.config.js` — 6 lines

Has the build run Tailwind.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-6 | Tailwind, then the prefixes browsers need. | — |

## `frontend/src/App.tsx` — 91 lines

The page's frame: the rail, the page chosen, the terminal under it, and the one socket the agents' events come on.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-21 | The imports and every agent's name. | — |
| 22-30 | `PAGE_NOTE` — What the header says of each page. | this file |
| 31-91 | `App` — Listens, shows the active conversations, draws the chosen page; the terminal folds away and is ended when it does. | — |

## `frontend/src/agentBus.ts` — 26 lines

Parts one socket's events by agent. `App.tsx` puts them on it; `chatStore.ts` takes each agent's off.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-4 | What it is. | — |
| 5-8 | `Handler` — Who listens, by agent. | this file |
| 9-15 | `subscribe` — Listens to one agent. | `agentProfiles.ts`, `chatStore.ts` |
| 16-26 | `publish` — Hands an event to that agent's listeners; one that fails stops no other. | `App.tsx`, `chatStore.test.ts`, `gymApi.ts`, `components/GymPage.tsx` |

## `frontend/src/agentProfiles.ts` — 132 lines

An agent's name and picture, one store for every place that shows them (P13), so a change is seen everywhere at once.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-2 | What the file is, and its imports. | — |
| 3-16 | `AgentProfile` — What it holds. | this file |
| 17-22 | `getProfile` — Asks for one. | this file |
| 23-45 | `saveProfile` — Saves one and tells every place. | this file, `components/ProfileEditor.tsx` |
| 46-50 | `store` — What is known, and who looks. | this file, `gymApi.ts`, `chatStore.ts`, `components/AgentWindow.tsx`, `components/AgentAvatar.tsx` |
| 51-54 | `emit` — Tells them. | this file, `chatStore.ts` |
| 55-59 | `setStored` — Puts one in. | this file |
| 60-75 | `subscribe` — Looks, and asks the server the first time. | this file, `agentBus.ts`, `chatStore.ts` |
| 76-77 | `EMPTY` — One with nothing yet. | this file, `components/GroupPage.tsx` |
| 78-89 | `useAgentProfile` — The same for a component. | this file, `components/AgentWindow.tsx`, `components/AgentAvatar.tsx`, `components/ProfileEditor.tsx`, `components/SpecialistPage.tsx` |
| 90-132 | `fileToAvatarDataUrl` — Makes a chosen picture square and small before it is sent. | this file, `components/ProfileEditor.tsx` |

## `frontend/src/agents.ts` — 56 lines

The roster as the page holds it (P3). Every list, colour and label of an agent is read from here.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-15 | `AgentDef` — What the page knows of an agent. | this file |
| 16-18 | `LEAD` — The lead's name in every route. | `chatStore.ts`, `components/CronsPage.tsx`, `components/AgentWindow.tsx`, `components/GroupPage.tsx`, `components/CoursesPage.tsx` |
| 19-19 | `ALL_AGENTS` — Every agent, the lead first. | `App.tsx`, this file, `components/CronsPage.tsx`, `components/GroupPage.tsx`, `components/FileExplorer.tsx` |
| 20-21 | `SPECIALISTS` — The wizards. | this file, `components/SpecialistPage.tsx` |
| 22-23 | `byAlias` — The same by name. | this file, `eventMapping.test.ts` |
| 24-30 | `setRoster` — Fills the lists in place, so that every reader sees them. | this file |
| 31-36 | `loadRoster` — Asks the server. | `main.tsx`, this file |
| 37-40 | `agentLabel` — A name to show until the profile has loaded. | `components/CronsPage.tsx`, `components/AgentWindow.tsx`, `components/AgentAvatar.tsx`, `components/CoursesPage.tsx`, `components/TeamRunPanel.tsx` |
| 41-44 | `agentColor` — Its colour. | `components/AgentWindow.tsx`, `components/AgentAvatar.tsx`, `components/GroupPage.tsx`, `components/ProfileEditor.tsx` |
| 45-52 | `autoResearches` — Whether the Gym may research it by itself. | `components/GymPage.tsx` |
| 53-56 | `agentPromptPath` — The file its prompt is. | `components/ProfileEditor.tsx` |

## `frontend/src/ask.ts` — 12 lines

One request to the server, its refusal in its own words. `changesApi.ts`, `panelsApi.ts`, `coursesApi.ts` and `teamRunsApi.ts` ask through it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-12 | `ask` — Asks, and throws what was refused with its status. | — |

## `frontend/src/askAbout.ts` — 15 lines

The words an agent is asked in about lines of the editor (P35). `components/FileExplorer.tsx` sends them.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-9 | `Selected` — The lines, and where they stand. | this file, `components/FileExplorer.tsx` |
| 10-15 | `askAbout` — The file, the lines in a fence no line of theirs ends, the question. | this file, `beside.test.ts`, `components/FileExplorer.tsx` |

## `frontend/src/automationsApi.ts` — 103 lines

Asks for the schedules and heartbeats (P14); the Crons page uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-47 | `Automation` — A job, a heartbeat, and the asking they share. | this file, `components/CronsPage.tsx` |
| 48-59 | `listAutomations` — Lists, and what comes next. | `components/CronsPage.tsx` |
| 60-85 | `createAutomation` — Makes, switches, fires and removes a job. | `components/CronsPage.tsx` |
| 86-103 | `getHeartbeat` — Reads and sets a heartbeat. | `components/CronsPage.tsx` |

## `frontend/src/beside.test.ts` — 39 lines

Proves `askAbout.ts`, `partSteps` and `argumentsOf`: a fence in the lines, a heading in a code block, a field that is no JSON.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-39 | The cases. | — |

## `frontend/src/changesApi.ts` — 46 lines

What others changed (P35): the list, one as its two texts, and its settling. `App.tsx` has it read anew; `components/FileExplorer.tsx` and `components/DifferenceView.tsx` show it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-7 | What it is. | — |
| 8-12 | `Change` — One of the list. | this file, `components/DifferenceView.tsx` |
| 13-20 | `Difference` — One with its texts. | this file, `components/DifferenceView.tsx` |
| 21-22 | `getDifference` — Asks for one, settles one. | `components/DifferenceView.tsx`, `components/FileExplorer.tsx` |
| 23-29 | `settle` — Settles one as it was shown. | this file, `components/DifferenceView.tsx`, `components/FileExplorer.tsx` |
| 30-39 | `readChanges` — Reads the list. | `App.tsx`, this file |
| 40-46 | `useChanges` — The list, for a component. | `components/FileExplorer.tsx` |

## `frontend/src/chatStore.test.ts` — 30 lines

Proves that a window shows its own conversation.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-30 | A turn begun before the window was emptied, and the next one. | — |

## `frontend/src/chatStore.ts` — 265 lines

What every window shows (P10), kept apart from the windows: a page left and come back to, and a turn no window was open for, lose nothing.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-22 | Why it stands apart from the windows. | — |
| 23-27 | `AgentChatState` — What a window is given. | this file |
| 28-41 | `AgentInternal` — The same with the answer in the making. | this file |
| 42-43 | `registry` — One for each agent. | `gymApi.ts`, this file |
| 44-47 | `accToContent` — An answer as the chat takes it. | this file |
| 48-51 | `emit` — Tells the windows. | `agentProfiles.ts`, this file |
| 52-94 | `onEvent` — Folds an event into the answer in the making; begins one after a turn has ended. | this file |
| 95-112 | `ensure` — An agent's store, made and listening from the first time it is asked for. | this file |
| 113-118 | `ensureAgents` — Makes them all at the start. | `App.tsx`, `chatStore.test.ts` |
| 119-122 | `getAgentState` — What there is now. | `chatStore.test.ts`, this file |
| 123-130 | `subscribeAgent` — Listens. | this file |
| 131-137 | `setAgentMessages` — Puts the chat's own changes in. | `components/AgentWindow.tsx` |
| 138-147 | `loadMessages` — Puts a conversation in the place of what was shown. | this file |
| 148-159 | `startNewConversation` — Begins one. | `chatStore.test.ts`, `components/ConversationsMenu.tsx` |
| 160-172 | `resumeConversation` — Takes one up, with what was said. | `components/ConversationsMenu.tsx` |
| 173-188 | `showActive` — Shows the active conversations when the page is opened anew. | `App.tsx`, this file |
| 189-208 | `sayTo` — Hands a person's words to a run's lead, and says what became of them. | this file |
| 209-221 | `showAnew` — Every window as the server has it, after the line broke. | `App.tsx` |
| 222-230 | `refused` — A message the server did not take, answered in the window. | `ask.ts`, this file |
| 231-259 | `sendMessage` — Sends what the person wrote; a server that refuses or is gone is shown as the answer. | `chatStore.test.ts`, this file, `components/AgentWindow.tsx`, `components/CoursesPage.tsx`, `components/FileExplorer.tsx` |
| 260-265 | `useAgentChat` — The same for a component. | this file, `components/AgentWindow.tsx` |

## `frontend/src/components/AgentAvatar.tsx` — 48 lines

An agent's circle, wherever it is shown.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-48 | The picture, else the first letter on the agent's colour. | — |

## `frontend/src/components/AgentWindow.tsx` — 99 lines

One window for one agent: its name and picture, its conversations, its chat. Main, Specialist, Group and Gym all show agents by it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-16 | What it is given. | — |
| 17-99 | `AgentWindow` — Gives the chat what the store holds and the store what the person writes; a click on the name opens the profile. | `agentBus.ts`, `gymApi.ts`, `chatStore.ts`, this file, `components/GroupPage.tsx` |

## `frontend/src/components/Beside.tsx` — 38 lines

What stands beside an agent's window (P34): tabs for the workspace and each panel. `components/MainPage.tsx` and `components/SpecialistPage.tsx` draw it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-7 | What it stands on. | — |
| 8-9 | `WORKSPACE` — The tab that is always there. | this file |
| 10-38 | `Beside` — The tabs and what is chosen; a file a panel names is opened in the workspace. | `panelsApi.ts`, this file, `components/Panels.tsx`, `components/SpecialistPage.tsx`, `components/MainPage.tsx` |

## `frontend/src/components/ConversationsMenu.tsx` — 111 lines

The menu of an agent's conversations (P2), in its window's head.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-6 | What the file is, and its imports. | — |
| 7-22 | `fmtWhen` — A time in short. | `components/CronsPage.tsx`, this file, `components/GymPage.tsx` |
| 23-111 | `ConversationsMenu` — Lists them when opened, begins one, takes one up. | `components/AgentWindow.tsx`, this file |

## `frontend/src/components/CoursesPage.tsx` — 129 lines

The page Courses (P36). `App.tsx` draws it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-10 | What it stands on. | — |
| 11-11 | `NAMES` — The parts' names. | this file |
| 12-13 | `FILES` — The parts as a chapter's links name them. | this file |
| 14-15 | `placeOf` — Where the browser keeps what is done. | this file |
| 16-34 | `useDone` — Which steps are done. | this file |
| 35-57 | `Steps` — The steps, each to be marked and handed to the lead. | this file |
| 58-129 | `CoursesPage` — The list, the part that is read, the lead beside it. | `App.tsx` |

## `frontend/src/components/CronsPage.tsx` — 361 lines

The schedules and heartbeats (P14).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-23 | What the file is, and its imports. | — |
| 24-43 | `fmtSchedule` — A schedule in words, a time in short. | this file |
| 44-361 | `CronsPage` — An agent's heartbeat; a new job by interval or cron expression; the jobs with their switches; what comes in the next seven days. | `App.tsx`, this file |

## `frontend/src/components/DifferenceView.tsx` — 81 lines

One file before and after another changed it (P35). `components/FileExplorer.tsx` shows it in the editor's place.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-7 | What it stands on. | — |
| 8-8 | `SAID` — What is said of each kind. | this file |
| 9-10 | `BACK` — What putting back is called. | this file |
| 11-81 | `DifferenceView` — Both texts, to keep or put back. | this file, `components/FileExplorer.tsx` |

## `frontend/src/components/FileExplorer.tsx` — 579 lines

The workbench (P11): the tree, the open files in tabs, the editor.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-54 | What the file is, and its imports. | — |
| 55-64 | `basename` — A path's parts. | this file |
| 65-68 | `countFiles` — How many files a folder shows, for the question before it is deleted. | this file |
| 69-579 | `FileExplorer` — Opens, edits, saves, makes, moves and deletes; takes up a file changed elsewhere unless it is being edited; the menu on a right click; the editor and its line of state. | `App.tsx`, `components/Beside.tsx` |

## `frontend/src/components/GroupPage.tsx` — 226 lines

Several agents side by side (P17).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-24 | What the file is, and its imports. | — |
| 25-226 | `GroupPage` — Choosing the agents; each window's order, colour and name; keeping, loading and removing a layout; the windows. | `App.tsx` |

## `frontend/src/components/GymPage.tsx` — 590 lines

The Gym (P18).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-26 | What the file is, and its imports. | — |
| 27-48 | `fmtWhen` — A time in short. | `components/CronsPage.tsx`, `components/ConversationsMenu.tsx`, this file |
| 49-590 | `GymPage` — New specs and their list on the left; on the right the chosen one: its state, its research loop, its papers, its observations, its runs, and the window of the agent at work on it. | `App.tsx`, this file |

## `frontend/src/components/MainPage.tsx` — 17 lines

The lead beside the workbench.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-17 | The two halves. | — |

## `frontend/src/components/Markdown.tsx` — 20 lines

A text of the tome's as a page. `components/CoursesPage.tsx` uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-2 | What it stands on. | — |
| 3-20 | `Markdown` — The text drawn; HTML in it is shown as text. | this file, `components/CoursesPage.tsx` |

## `frontend/src/components/Panels.tsx` — 173 lines

The panels (P34). `components/Beside.tsx` draws one.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-10 | What it stands on. | — |
| 11-13 | `LIBRARY` — The library's, by name. | `components/Beside.tsx`, this file |
| 14-32 | `Skills` — Each skill's line, and what is wrong with it. | `eventMapping.test.ts`, this file |
| 33-56 | `Teams` — Each team drawn. | this file, `components/GymPage.tsx` |
| 57-87 | `OneTool` — A tool: a field for each argument, a call, its answer. | this file |
| 88-124 | `OneServer` — A server: started and asked for its tools. | this file |
| 125-139 | `Own` — A page of the instance's own, in a frame shut off. | — |
| 140-144 | `Panel` — One panel, read anew when a file is another. | `components/Beside.tsx`, this file |
| 145-173 | `Holds` — A panel of what the folder holds, read anew when a file is another. | this file |

## `frontend/src/components/ProfileEditor.tsx` — 147 lines

The form for an agent's name and picture (P13), and the way to its prompt.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-9 | What the file is, and its imports. | — |
| 10-147 | `ProfileEditor` — Takes a name and a picture, saves them, and opens the agent's prompt in the workbench. | `components/AgentWindow.tsx`, this file |

## `frontend/src/components/ScoresPanel.tsx` — 105 lines

The panel `scores` (P39). `components/Panels.tsx` draws it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-7 | What it stands on. | — |
| 8-9 | `day` — A time in short. | — |
| 10-46 | `OneThing` — A thing, its number, the numbers before, the asking. | this file |
| 47-63 | `Reasons` — Each question with its points, why, and the words. | this file |
| 64-105 | `ScoresPanel` — The judge and its trial above, the things beneath. | `components/Panels.tsx`, this file |

## `frontend/src/components/SecondsInput.tsx` — 26 lines

A number of seconds as one types it; the Crons page uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-3 | The imports. | — |
| 4-5 | `LEAST_SECONDS` — The least the server takes. | this file |
| 6-26 | `SecondsInput` — What is typed stands; it is brought to the least on leaving. | `components/CronsPage.tsx` |

## `frontend/src/components/SidePanel.tsx` — 37 lines

The rail on the left.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-4 | What the file is, and its imports. | — |
| 5-17 | `NAV` — The pages, each with its sign. | — |
| 18-37 | `SidePanel` — One button each. | `App.tsx`, `pages.ts`, this file |

## `frontend/src/components/SpecialistPage.tsx` — 58 lines

One wizard, chosen from the roster, beside the workbench.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-14 | What the file is, and its imports. | — |
| 15-26 | `SpecialistOption` — A wizard in the list. | this file |
| 27-58 | `SpecialistPage` — The choice, the window, the workbench. | `App.tsx` |

## `frontend/src/components/TeamRunPanel.tsx` — 99 lines

The lead's team on Group (P29).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-8 | What the file is, and its imports. | — |
| 9-17 | `line` — An event of a run in a line. | `askAbout.ts`, `socket.ts`, `gymApi.ts`, `coursesApi.ts`, `chatStore.ts` |
| 18-99 | `TeamRunPanel` — Starts a run of the wizards chosen, opens an earlier one, stops one; its task, state, what was handed over, its report. | `components/GroupPage.tsx`, this file |

## `frontend/src/components/TerminalPanel.tsx` — 73 lines

The terminal in the page (P12).

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-5 | What the file is, and its imports. | — |
| 6-73 | `TerminalPanel` — Draws it, sends what is typed and its size, writes what comes, ends with the panel. | `App.tsx` |

## `frontend/src/components/Thread.tsx` — 50 lines

The chat itself: assistant-ui's own, with code coloured. Every window uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-33 | The languages code is coloured for, each named, since the build cannot take in one chosen while it runs. | — |
| 34-35 | `MarkdownText` — Markdown with coloured code. | this file |
| 36-50 | `Thread` — The chat. | `main.tsx`, `components/AgentWindow.tsx`, this file |

## `frontend/src/components/ui/button.tsx` — 44 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-44 | A button in its kinds and sizes. | — |

## `frontend/src/components/ui/card.tsx` — 30 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-30 | A card and its parts. | — |

## `frontend/src/components/ui/context-menu.tsx` — 60 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-60 | The menu on a right click. | — |

## `frontend/src/components/ui/input.tsx` — 21 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-21 | A line to type in. | — |

## `frontend/src/components/ui/label.tsx` — 19 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-19 | A field's name. | — |

## `frontend/src/components/ui/scroll-area.tsx` — 40 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-40 | A region that scrolls with a bar of its own. | — |

## `frontend/src/components/ui/select.tsx` — 100 lines

A shadcn component, as that library gives it, over Radix. The pages use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-100 | A choice from a list. | — |

## `frontend/src/conversationsApi.ts` — 57 lines

Asks for an agent's conversations (P2); the store and the menu use it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-10 | What a conversation is. | — |
| 11-24 | `Conversation` — Its fields, and how a refusal is said. | this file, `chatStore.ts`, `components/ConversationsMenu.tsx` |
| 25-31 | `listConversations` — Lists them. | `chatStore.ts`, `components/ConversationsMenu.tsx` |
| 32-38 | `newConversation` — Begins one. | `chatStore.ts` |
| 39-49 | `setActiveConversation` — Takes one up. | `chatStore.ts` |
| 50-57 | `getTranscript` — What was said in one. | `chatStore.ts` |

## `frontend/src/coursesApi.ts` — 40 lines

The courses (P36), and their page of steps parted. `components/CoursesPage.tsx` uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-3 | What it is. | — |
| 4-5 | `Part` — A course's parts. | this file, `components/CoursesPage.tsx` |
| 6-12 | `Course` — One of the list. | this file, `components/CoursesPage.tsx` |
| 13-16 | `WholeCourse` — One with its texts. | this file, `components/CoursesPage.tsx` |
| 17-18 | `listCourses` — Asks for the list. | `components/CoursesPage.tsx` |
| 19-20 | `getCourse` — Asks for one. | `components/CoursesPage.tsx` |
| 21-40 | `partSteps` — What stands before the steps, each step, what follows. | `beside.test.ts`, `components/CoursesPage.tsx` |

## `frontend/src/editorBus.ts` — 34 lines

Has the workbench open a file asked for elsewhere: the profile's "Edit prompt".

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-6 | `OpenHandler` — Who opens. | this file |
| 7-10 | `handlers` — Who opens, and the file that waits for one. | this file |
| 11-22 | `onOpenFile` — The workbench listens. | `components/Beside.tsx`, `components/FileExplorer.tsx` |
| 23-27 | `whenNoneIsThere` — What turns to a page with a workbench. | `App.tsx` |
| 28-34 | `openFileInEditor` — Anyone asks. | `components/ProfileEditor.tsx`, `components/Panels.tsx` |

## `frontend/src/eventMapping.test.ts` — 107 lines

Proves `eventMapping.ts` on made-up streams.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-107 | A tool-using turn; text that goes on; a tool that failed; events that show nothing; a turn that failed; two agents' streams mixed. | — |

## `frontend/src/eventMapping.ts` — 126 lines

Turns events into what a window shows (P10): the one piece of logic on which every chat stands, so it knows nothing of the page and is tested alone. `chatStore.ts` uses it; `transcript_from_jsonl` of `p_main_agent.py` does the same for a past conversation.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-19 | The events' forms. | — |
| 20-31 | `AssistantPart` — Text, a thought, a tool's call with its result. | this file |
| 32-36 | `AssistantAcc` — An answer as it grows. | this file, `chatStore.ts` |
| 37-38 | `emptyAssistant` — One with nothing yet. | this file, `chatStore.ts`, `eventMapping.test.ts` |
| 39-53 | `normalizeToolResult` — A tool's result as text. | this file, `eventMapping.test.ts` |
| 54-103 | `reduceEvent` — One event more: text goes on, a tool's result joins its call, a failed turn says why. | this file, `chatStore.ts`, `eventMapping.test.ts` |
| 104-108 | `reduceEvents` — Many at once. | `eventMapping.test.ts` |
| 109-126 | `routeByAlias` — A mixed stream parted by agent. | `eventMapping.test.ts` |

## `frontend/src/fileApi.ts` — 97 lines

Asks for the workspace's files (P11); the workbench uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-2 | What the file is, and its imports. | — |
| 3-24 | `TreeNode` — A file or folder, and how a refusal is said. | this file, `components/FileExplorer.tsx` |
| 25-28 | `getTree` — The tree. | `components/FileExplorer.tsx` |
| 29-32 | `readFile` — Reads. | `components/FileExplorer.tsx` |
| 33-44 | `writeFile` — Writes. | `components/FileExplorer.tsx` |
| 45-56 | `createFile` — Makes a new file, or says that one is there. | `components/FileExplorer.tsx` |
| 57-67 | `makeDir` — Makes a folder. | `components/FileExplorer.tsx` |
| 68-74 | `deletePath` — Deletes. | `components/FileExplorer.tsx` |
| 75-85 | `renamePath` — Moves. | `components/FileExplorer.tsx` |
| 86-97 | `languageForPath` — The language the editor colours a file as. | `components/DifferenceView.tsx`, `components/FileExplorer.tsx` |

## `frontend/src/groupTemplatesApi.ts` — 36 lines

Asks for the layouts (P17); the Group page uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-11 | `GroupAgentConfig` — One window of it. | this file, `components/GroupPage.tsx` |
| 12-16 | `GroupTemplate` — The whole. | this file, `components/GroupPage.tsx` |
| 17-23 | `listTemplates` — Lists. | `components/GroupPage.tsx` |
| 24-33 | `saveTemplate` — Keeps. | `components/GroupPage.tsx` |
| 34-36 | `deleteTemplate` — Removes. | `components/GroupPage.tsx` |

## `frontend/src/gymApi.ts` — 190 lines

Asks for the Gym's specs (P18); the Gym page uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-48 | `GymStatus` — The states and the records' forms. | this file, `components/GymPage.tsx` |
| 49-62 | `jfetch` — The asking they share. | this file |
| 63-75 | `listSpecs` — Lists and reads specs. | `components/GymPage.tsx` |
| 76-103 | `createSpec` — Makes and changes one. | `components/GymPage.tsx` |
| 104-111 | `observe` — Adds an observation. | this file, `components/GymPage.tsx` |
| 112-126 | `runResearch` — Sends an agent a request on a spec. | `components/GymPage.tsx` |
| 127-169 | `researchNow` — Asks for one research turn, begins and ends the loop. | `components/GymPage.tsx` |
| 170-190 | `updatePaper` — Changes a paper's mark and a spec's. | `components/GymPage.tsx` |

## `frontend/src/index.css` — 55 lines

The values behind those names. Loaded by `src/main.tsx` before the chat's own style.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-55 | Tailwind's layers and the dark palette. | — |

## `frontend/src/lib/utils.ts` — 6 lines

Joins class names, the later of two that contradict winning; every shadcn component uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-3 | The imports. | — |
| 4-6 | `cn` — Joins them. | — |

## `frontend/src/main.tsx` — 25 lines

Starts the page: styles, the editor's place, then the roster, and only then the page, since its windows are the roster's.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-25 | The styles in their order; dark; the roster asked for; the page drawn, or why it could not be. | — |

## `frontend/src/monacoSetup.ts` — 11 lines

Has the editor load itself from this server, never from another site. Bundling it would ask more memory than a small machine has.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-11 | The address of the editor's files. | — |

## `frontend/src/pages.ts` — 2 lines

The names of the five pages, for the rail and the page.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-2 | `Page` — The five. | `App.tsx`, `components/SidePanel.tsx` |

## `frontend/src/panelsApi.ts` — 68 lines

What a panel shows, and a tool server asked by hand (P34). `components/Panels.tsx` uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-3 | What it is. | — |
| 4-12 | `Skill` — What stands in an agent's folder. | this file, `components/Panels.tsx`, `components/GymPage.tsx` |
| 13-17 | `Team` — A folder's subagents. | this file, `components/TeamRunPanel.tsx`, `components/Panels.tsx` |
| 18-26 | `ToolServer` — A server named in a file. | this file, `components/Panels.tsx` |
| 27-33 | `Beside` — All of it. | this file, `components/Beside.tsx`, `components/Panels.tsx`, `components/SpecialistPage.tsx`, `components/MainPage.tsx` |
| 34-39 | `Tool` — A tool and what it takes. | this file, `beside.test.ts`, `components/Panels.tsx` |
| 40-41 | `getBeside` — Asks for all of it. | `components/Panels.tsx` |
| 42-44 | `toServer` — Asks a server. | this file |
| 45-45 | `toolsOf` — Its tools. | `components/Panels.tsx` |
| 46-48 | `callTool` — A call of one. | `components/Panels.tsx` |
| 49-68 | `argumentsOf` — What was written in the fields, as the arguments. | `beside.test.ts`, `components/Panels.tsx` |

## `frontend/src/scoresApi.ts` — 33 lines

Asks for what a judge gave (P39). `components/ScoresPanel.tsx` uses it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-3 | What it is. | — |
| 4-11 | `Given` — A number and what it rests on. | this file, `components/ScoresPanel.tsx` |
| 12-18 | `Scored` — A thing and its numbers. | this file, `components/ScoresPanel.tsx` |
| 19-29 | `Judge` — The judge, how it stands, the things. | this file, `components/ScoresPanel.tsx` |
| 30-30 | `at` — The routes' address. | — |
| 31-31 | `getJudge` — Asks for all of it. | `components/ScoresPanel.tsx` |
| 32-32 | `scoreThing` — Has a thing read. | `components/ScoresPanel.tsx` |
| 33-33 | `tryJudge` — Begins the trial. | `components/ScoresPanel.tsx` |

## `frontend/src/socket.ts` — 40 lines

The page's line to `/ws` (P10), taken up again when it breaks. `App.tsx` listens for the agents' events, `FileExplorer.tsx` for changed files.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-40 | `listen` — Opens the line, hands on each message, opens it again two seconds after it broke; gives back what ends it. | `App.tsx`, `components/Panels.tsx`, `components/ScoresPanel.tsx`, `components/FileExplorer.tsx` |

## `frontend/src/styles.css` — 510 lines

The page's layout and what the libraries do not draw. Loaded last, over Tailwind and the chat's style. Every region grows to fill its part of the frame.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-8 | The page as a whole and its header. | — |
| 9-31 | A window: its frame in the agent's colour, its head, the dot while it works. | — |
| 32-45 | The marks of lists and headings, which the chat's own style takes away. | — |
| 46-62 | The terminal's band, open and folded. | — |
| 63-104 | The rail and the split of chat and workbench. | — |
| 105-137 | The conversations' menu. | — |
| 138-182 | The Group page. | — |
| 183-233 | The circle and the name; the profile's form. | — |
| 234-249 | The choice of a wizard, and an idle window. | — |
| 250-296 | The Crons page. | — |
| 297-510 | The Gym page. | — |

## `frontend/src/teamRunsApi.ts` — 64 lines

Asks for the runs of the lead's team, and holds what the page knows of them (P29). `App.tsx` hands each change in; `TeamRunPanel.tsx` and `GroupPage.tsx` read it; `chatStore.ts` and `AgentWindow.tsx` part a window's name by it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-8 | What it is. | — |
| 9-14 | `TeamEvent` — What happened in a run. | this file, `components/TeamRunPanel.tsx` |
| 15-25 | `TeamRun` — A run. | this file, `components/TeamRunPanel.tsx` |
| 26-32 | `whoIn` — Who a window shows, and in which run. | `chatStore.ts`, `components/AgentWindow.tsx` |
| 33-37 | `getRun` — One run, a start, a stop, a word to the lead. | `components/TeamRunPanel.tsx` |
| 38-41 | `runs` — The runs known now. | `App.tsx`, `conversationsApi.ts`, `panelsApi.ts`, this file, `gymApi.ts` |
| 42-46 | `set` — Puts them in order and tells who looks. | — |
| 47-50 | `publishRun` — A run that changed. | `App.tsx`, this file |
| 51-64 | `useRuns` — The same for a component; asks the server the first time. | `components/GroupPage.tsx`, `components/TeamRunPanel.tsx` |

## `frontend/src/workbenchStore.test.ts` — 49 lines

Proves that a person's text is not lost unseen.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-49 | A text typed while a save is on its way, a file another wrote, a folder moved or deleted. | — |

## `frontend/src/workbenchStore.ts` — 85 lines

The open files and what stands in them (P16), apart from the pages, so that no page takes a person's text with it. `FileExplorer.tsx` draws it.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-7 | Why it stands apart from the pages. | — |
| 8-14 | `Tab` — An open file: its text here, its text on the disk, whether another changed it. | — |
| 15-19 | `Workbench` — The open files and the one shown. | this file |
| 20-21 | `isDirty` — Whether something is not saved. | this file, `components/FileExplorer.tsx` |
| 22-24 | `isWithin` — Whether a path stands in a folder. | this file |
| 25-32 | `state` — The files open now, and telling who looks. | this file, `teamRunsApi.ts`, `chatStore.ts`, `components/CronsPage.tsx`, `components/AgentWindow.tsx` |
| 33-35 | `change` — Changes one. | this file, `teamRunsApi.ts`, `components/TeamRunPanel.tsx`, `components/DifferenceView.tsx`, `components/FileExplorer.tsx` |
| 36-40 | `getWorkbench` — What there is now, one file of it, the one shown, and what is typed. | this file, `workbenchStore.test.ts`, `components/FileExplorer.tsx` |
| 41-45 | `opened` — Opens a file; one that is open stays as it stands. | `workbenchStore.test.ts`, `chatStore.ts`, `components/FileExplorer.tsx` |
| 46-48 | `wrote` — A save that came through. | `fileApi.ts`, `workbenchStore.test.ts`, `chatStore.ts`, `components/FileExplorer.tsx` |
| 49-57 | `foundOnDisk` — What another wrote: taken up, or said. | `workbenchStore.test.ts`, `components/FileExplorer.tsx` |
| 58-65 | `closed` — Closes a file, or all of a folder. | this file, `workbenchStore.test.ts`, `components/FileExplorer.tsx`, `components/ui/select.tsx`, `components/ui/context-menu.tsx` |
| 66-71 | `moved` — Another name. | `workbenchStore.test.ts`, `components/FileExplorer.tsx` |
| 72-73 | `unsavedWithin` — What is not saved in a file or folder. | `workbenchStore.test.ts`, `components/FileExplorer.tsx` |
| 74-85 | `useWorkbench` — The same for a component; and the window asks before it is left with something unsaved. | `components/FileExplorer.tsx` |

## `frontend/tailwind.config.js` — 29 lines

The names of the page's colours and corners, as the shadcn components ask for them; their values are `src/index.css`'s.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-29 | Dark by a class; the colours; the corners; the movements. | — |

## `frontend/vite.config.ts` — 16 lines

How the page is built.

| lines | what it is, and what it does | who uses it |
|---|---|---|
| 1-16 | Addresses relative, so that it can be served at any place; `@` is `src/`. | — |
