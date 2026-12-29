/**
 * changesApi — what others changed in the workspace and nobody has settled (server/changes.py). App has the list read anew
 * when the server says it is another; the workbench shows each as a difference, to keep or to put back.
 */
import { useSyncExternalStore } from "react";
import { ask } from "./ask";

export interface Change {
  path: string;
  kind: "made" | "changed" | "gone";
}

export interface Difference extends Change {
  before: string | null; // as the person last had it; null where the file is new, or `before_note` says why it is not shown
  before_note: string;
  after: string | null; // as it is now; null where it is gone, or `after_note` says why it is not shown
  after_note: string;
  stands: string; // what is there now, in a word that is another once anything of it is
}

export const getDifference = (path: string) => ask<Difference>(`/api/changes/one?path=${encodeURIComponent(path)}`);

/** Settles a difference as it was shown; the server refuses (409) when the file is another by now. */
export const settle = (d: Difference, keep: boolean) => ask("/api/changes/settle", { path: d.path, keep, stands: d.stands });

let changes: Change[] = [];
let asked = false;
const listeners = new Set<() => void>();

export async function readChanges(): Promise<void> {
  asked = true;
  try {
    changes = (await ask<{ changes: Change[] }>("/api/changes")).changes;
    for (const l of listeners) l();
  } catch {
    asked = false; // asked again when the list is next looked at
  }
}

export function useChanges(): Change[] {
  return useSyncExternalStore((l) => {
    listeners.add(l);
    if (!asked) void readChanges();
    return () => listeners.delete(l);
  }, () => changes);
}
