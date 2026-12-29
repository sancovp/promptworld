/**
 * workbenchStore — the workbench's open files, kept apart from the pages for the reason chatStore keeps the chats: Main and
 * Specialist each draw a workbench of their own, and what a person has written must outlive the page it was written on. A
 * window with something unsaved is not left without being asked.
 */
import { useSyncExternalStore } from "react";

export interface Tab {
  path: string;
  content: string; // as it stands in the editor
  saved: string; // as it was last read from the disk or written to it
  outside: boolean; // changed on the disk by someone else while it was being edited here
}

export interface Workbench {
  tabs: Tab[];
  active: string | null;
}

export const isDirty = (t: Tab): boolean => t.content !== t.saved;

/** Whether a path is that file or folder, or stands within it. */
export const isWithin = (path: string, of: string): boolean => path === of || path.startsWith(of + "/");

let state: Workbench = { tabs: [], active: null };
const listeners = new Set<() => void>();

function set(next: Workbench): void {
  state = next;
  for (const l of listeners) l();
}

const change = (path: string, how: (t: Tab) => Tab): void =>
  set({ ...state, tabs: state.tabs.map((t) => (t.path === path ? how(t) : t)) });

export const getWorkbench = (): Workbench => state;
export const getTab = (path: string | null): Tab | undefined => state.tabs.find((t) => t.path === path);
export const activate = (path: string): void => set({ ...state, active: path });
export const edited = (path: string, content: string): void => change(path, (t) => ({ ...t, content }));

export function opened(path: string, content: string): void {
  if (!getTab(path)) state = { ...state, tabs: [...state.tabs, { path, content, saved: content, outside: false }] };
  activate(path);
}

/** `written` is the text that was written, which may no longer be what stands in the editor. */
export const wrote = (path: string, written: string): void => change(path, (t) => ({ ...t, saved: written, outside: false }));

/** What the disk holds now: taken up where nothing is being edited, else only said, so that nobody's text is lost unseen.
 *  `null` is another text, not known which. */
export const foundOnDisk = (path: string, content: string | null): void =>
  change(path, (t) => {
    if (content === null) return { ...t, outside: true };
    if (content === t.saved) return t;
    return isDirty(t) && t.content !== content ? { ...t, outside: true } : { ...t, content, saved: content, outside: false };
  });

/** Closes a file's tab, or those of all that stood in a folder; the one beside a closed active tab is shown. */
export function closed(path: string): void {
  const at = state.tabs.findIndex((t) => t.path === state.active);
  const tabs = state.tabs.filter((t) => !isWithin(t.path, path));
  const active = tabs.some((t) => t.path === state.active) ? state.active : (tabs[Math.min(at, tabs.length - 1)]?.path ?? null);
  set({ tabs, active });
}

/** A file or folder has another name: its tabs go on under it. */
export function moved(from: string, to: string): void {
  const name = (p: string) => (isWithin(p, from) ? to + p.slice(from.length) : p);
  set({ tabs: state.tabs.map((t) => ({ ...t, path: name(t.path) })), active: state.active && name(state.active) });
}

export const unsavedWithin = (path: string): Tab[] => state.tabs.filter((t) => isWithin(t.path, path) && isDirty(t));

export function useWorkbench(): Workbench {
  return useSyncExternalStore((l) => {
    listeners.add(l);
    return () => listeners.delete(l);
  }, getWorkbench);
}

if (typeof window !== "undefined") {
  window.addEventListener("beforeunload", (e) => {
    if (state.tabs.some(isDirty)) e.preventDefault(); // the browser asks
  });
}
