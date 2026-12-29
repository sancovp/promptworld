/**
 * editorBus — asks the workbench to open a file from anywhere in the page (the profile's "Edit prompt"). On a page with no
 * workbench the file waits, and whoever turns the pages (App) is asked to go to one.
 */
type OpenHandler = (path: string) => void;

const handlers = new Set<OpenHandler>();
let waiting: string | null = null;
let goToOne: () => void = () => {};

export function onOpenFile(handler: OpenHandler): () => void {
  handlers.add(handler);
  if (waiting) {
    const path = waiting;
    waiting = null;
    handler(path);
  }
  return () => {
    handlers.delete(handler);
  };
}

/** `go` turns to a page that has a workbench. */
export function whenNoneIsThere(go: () => void): void {
  goToOne = go;
}

export function openFileInEditor(path: string): void {
  if (handlers.size) for (const h of handlers) h(path);
  else {
    waiting = path;
    goToOne();
  }
}
