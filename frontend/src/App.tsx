import { useEffect, useRef, useState } from "react";
import { SidePanel } from "./components/SidePanel";
import { MainPage } from "./components/MainPage";
import { SpecialistPage } from "./components/SpecialistPage";
import { GroupPage } from "./components/GroupPage";
import { CronsPage } from "./components/CronsPage";
import { GymPage } from "./components/GymPage";
import { CoursesPage } from "./components/CoursesPage";
import { TerminalPanel } from "./components/TerminalPanel";
import { publish } from "./agentBus";
import { ensureAgents, showActive, showAnew } from "./chatStore";
import { whenNoneIsThere } from "./editorBus";
import { readChanges } from "./changesApi";
import { listen } from "./socket";
import { publishRun } from "./teamRunsApi";
import { ALL_AGENTS } from "./agents";
import type { Page } from "./pages";

// Every agent's stream is folded from the start, whether or not a page shows its window.
const SEED_ALIASES = ALL_AGENTS.map((a) => a.alias);

const PAGE_NOTE: Record<Page, string> = {
  main: "the lead + workspace editor",
  specialist: "one specialist + workspace editor",
  group: "group — side-by-side agent windows",
  crons: "crons — scheduled automations + agent heartbeat",
  gym: "gym — specs, statuses, observations + research-runs",
  courses: "courses — the tome's frameworks, read and followed",
};

export default function App() {
  const known = useRef<Set<string>>(new Set(SEED_ALIASES));
  const [page, setPage] = useState<Page>("main");
  useEffect(() => whenNoneIsThere(() => setPage("main")), []);
  const [termOpen, setTermOpen] = useState(true); // the terminal panel is collapsible

  // One socket for every agent, each event put on the agentBus under its agent's alias; the chatStore folds it whatever
  // page is shown. A message with no alias (a changed file) is the FileExplorer's.
  useEffect(() => {
    ensureAgents(SEED_ALIASES);
    void showActive(SEED_ALIASES);
    return listen((obj) => {
      if (obj.type === "team_run") return publishRun(obj.run);
      if (obj.type === "changes") return void readChanges();
      const alias = obj?.alias;
      if (!alias) return;
      if (!known.current.has(alias)) {
        known.current.add(alias);
        ensureAgents([alias]);
      }
      publish(alias, obj.event ?? obj);
    }, () => {
      void showAnew([...known.current]);
      void readChanges();
    });
  }, []);

  return (
    <div className="app-shell">
      <SidePanel page={page} onNavigate={setPage} />
      <div className="app-body">
        <header className="app-header">
          PromptWorld <span>— {PAGE_NOTE[page]}</span>
        </header>
        <div className="app-page">
          {page === "main" && <MainPage />}
          {page === "specialist" && <SpecialistPage />}
          {page === "group" && <GroupPage />}
          {page === "crons" && <CronsPage />}
          {page === "gym" && <GymPage />}
          {page === "courses" && <CoursesPage />}
        </div>
        <section className={"pane pane-terminal" + (termOpen ? "" : " collapsed")}>
          <div className="pane-title">
            <button
              className="term-toggle"
              onClick={() => setTermOpen((o) => !o)}
              title={termOpen ? "Hide the terminal" : "Show the terminal"}
            >
              {termOpen ? "▾" : "▸"} Terminal
            </button>
            <span className="pane-title-note">
              — not signed in? run <code>claude auth login</code> here
            </span>
          </div>
          {termOpen && <TerminalPanel />}
        </section>
      </div>
    </div>
  );
}
