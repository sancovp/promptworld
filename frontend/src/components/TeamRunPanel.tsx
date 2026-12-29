import { useEffect, useState } from "react";
import { Play, Square, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { LEAD, agentLabel } from "../agents";
import { getRun, startRun, stopRun, useRuns, type TeamEvent, type TeamRun } from "../teamRunsApi";

/** What one event of a run says, in a line; nothing for one the windows show already. */
function line(e: TeamEvent): string {
  const d = e.data ?? {};
  if (e.kind === "dispatch") return `the lead → ${agentLabel(d.to)}: ${d.prompt ?? ""}`;
  if (e.kind === "response") return `${agentLabel(d.frm)}: ${d.text ?? ""}`;
  if (e.kind === "blocked") return `the lead was asked again: ${d.error ?? ""}`;
  return "";
}

/**
 * TeamRunPanel — on Group: the lead's team at work. Starts a run of the wizards chosen on the page, or opens an earlier one;
 * shows its task, how it stands, what was handed over and the report. The members' windows are the page's.
 */
export function TeamRunPanel({ chosen, open, onOpen }: { chosen: string[]; open: string | null; onOpen: (id: string | null) => void }) {
  const runs = useRuns();
  const run = runs.find((r) => r.id === open);
  const [task, setTask] = useState("");
  const [trouble, setTrouble] = useState("");
  const [said, setSaid] = useState<TeamRun | null>(null);

  // what was said in the run is asked for anew at each change of it
  useEffect(() => {
    let over = false;
    if (run) getRun(run.id).then((r) => !over && setSaid(r)).catch(() => {});
    return () => {
      over = true;
    };
  }, [run]);

  async function act(what: () => Promise<unknown>) {
    setTrouble("");
    try {
      await what();
    } catch (e: any) {
      setTrouble(e.message);
    }
  }

  const lines = said?.id === open ? (said?.events ?? []).map(line).filter(Boolean) : [];
  return (
    <div className="team-run">
      <div className="team-run-bar">
        <span className="page-toolbar-label">Team</span>
        <Input
          placeholder={chosen.length ? `A task for ${chosen.map(agentLabel).join(", ")}, led by ${agentLabel(LEAD)}` : "Choose wizards above, then give them a task together"}
          value={task}
          onChange={(e) => setTask(e.target.value)}
        />
        <Button
          size="sm"
          disabled={!task.trim() || !chosen.length || runs.some((r) => r.state === "working")}
          title="The lead starts them as a team, each in a session of its own"
          onClick={() => act(async () => {
            onOpen((await startRun(task.trim(), chosen)).id);
            setTask("");
          })}
        >
          <Play size={14} /> Start
        </Button>
        <Select value={open ?? ""} onValueChange={onOpen}>
          <SelectTrigger className="w-[260px]">
            <SelectValue placeholder={runs.length ? "Open a run…" : "No runs yet"} />
          </SelectTrigger>
          <SelectContent>
            {runs.map((r) => (
              <SelectItem key={r.id} value={r.id}>{`${r.state} · ${r.task.slice(0, 40)}`}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        {run?.state === "working" && (
          <Button variant="outline" size="sm" title="Ends once the turns at work have ended" onClick={() => act(() => stopRun(run.id))}>
            <Square size={14} /> Stop
          </Button>
        )}
        {run && (
          <Button variant="ghost" size="sm" title="Back to the agents' own windows" onClick={() => onOpen(null)}>
            <X size={14} /> Close
          </Button>
        )}
      </div>
      {trouble && <div className="team-run-trouble">{trouble}</div>}
      {run && (
        <div className="team-run-said">
          <div><b>{run.state}</b> · {run.task}</div>
          {lines.map((text, i) => <div key={i} className="team-run-line" title={text}>{text}</div>)}
          {run.report && <div className="team-run-report">{run.report}</div>}
        </div>
      )}
    </div>
  );
}
