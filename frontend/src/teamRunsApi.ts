/**
 * teamRunsApi — the runs of the lead's team (server/team_runs.py), and what the page knows of them now. Each change of a run
 * comes over /ws (App hands it to `publishRun`), without what was said in the run, which is asked for when it is looked at.
 * In a run an agent's window is named `<alias>@<run>`.
 */
import { useSyncExternalStore } from "react";
import { ask } from "./ask";

export interface TeamEvent {
  kind: string; // dispatch · response · blocked · report · done
  ts?: number;
  data: Record<string, any>;
}

export interface TeamRun {
  id: string;
  task: string;
  members: string[];
  state: string; // working · done · stopped · failed · broken off
  started: string;
  ended: string | null;
  report: string;
  events?: TeamEvent[];
}

/** An agent's name in a window, parted: who it is, and the run it is at work in, or none. */
export function whoIn(alias: string): { who: string; run: string | null } {
  const [who, run] = alias.split("@");
  return { who, run: run ?? null };
}

const at = (id: string) => `/api/team-runs/${encodeURIComponent(id)}`;
export const getRun = (id: string) => ask<TeamRun>(at(id));
export const startRun = (task: string, members: string[]) => ask<TeamRun>("/api/team-runs", { task, members });
export const stopRun = (id: string) => ask(`${at(id)}/stop`, {});
export const sayToRun = (id: string, message: string) => ask(`${at(id)}/say`, { message });

let runs: TeamRun[] = []; // the newest first; a new list at each change, so a component sees it
const listeners = new Set<() => void>();
let asked = false;

function set(next: TeamRun[]): void {
  runs = [...next].sort((a, b) => b.started.localeCompare(a.started));
  for (const l of listeners) l();
}

export function publishRun(run: TeamRun): void {
  set([run, ...runs.filter((r) => r.id !== run.id)]);
}

export function useRuns(): TeamRun[] {
  return useSyncExternalStore((l) => {
    listeners.add(l);
    if (!asked) {
      asked = true;
      ask<{ runs: TeamRun[] }>("/api/team-runs")
        .then((a) => set([...runs, ...a.runs.filter((r) => !runs.some((known) => known.id === r.id))]))
        .catch(() => {
          asked = false;
        });
    }
    return () => listeners.delete(l);
  }, () => runs);
}
