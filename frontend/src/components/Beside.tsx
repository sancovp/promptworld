import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";
import { agentPanels } from "../agents";
import { onOpenFile } from "../editorBus";
import { FileExplorer } from "./FileExplorer";
import { LIBRARY, Panel } from "./Panels";

const WORKSPACE = "";

/** Beside — what stands beside an agent's window: the workspace, and the panels the roster names for that agent. */
export function Beside({ alias }: { alias: string }) {
  const panels = agentPanels(alias);
  const [chosen, setChosen] = useState(WORKSPACE);
  const shown = panels.includes(chosen) ? chosen : WORKSPACE;

  // a panel names a file to open: the workspace takes its place, and finds the file waiting (editorBus)
  useEffect(() => (shown === WORKSPACE ? undefined : onOpenFile((path) => {
    setChosen(WORKSPACE);
    setOpenNext(path);
  })), [shown]);
  const [openNext, setOpenNext] = useState<string | null>(null);

  if (!panels.length) return <FileExplorer alias={alias} />;
  return (
    <div className="beside">
      <div className="beside-tabs" role="tablist">
        {[WORKSPACE, ...panels].map((p) => (
          <button key={p} role="tab" aria-selected={p === shown} className={cn("beside-tab", p === shown && "active")} onClick={() => setChosen(p)}>
            {p === WORKSPACE ? "Workspace" : LIBRARY[p] ?? p}
          </button>
        ))}
      </div>
      <div className="beside-body">
        {shown === WORKSPACE ? <FileExplorer alias={alias} first={openNext} onFirst={() => setOpenNext(null)} /> : <Panel key={`${alias} ${shown}`} alias={alias} name={shown} />}
      </div>
    </div>
  );
}
