import { useCallback, useEffect, useRef, useState } from "react";
import Editor, { type OnMount } from "@monaco-editor/react";
import {
  Folder,
  FolderOpen,
  FolderPlus,
  FileText,
  FilePlus,
  Save,
  RefreshCw,
  Send,
  Plus,
  Pencil,
  Trash2,
  X,
} from "lucide-react";
import {
  getTree,
  readFile,
  writeFile,
  createFile,
  makeDir,
  deletePath,
  renamePath,
  languageForPath,
  type TreeNode,
} from "../fileApi";
import { onOpenFile } from "../editorBus";
import { askAbout, type Selected } from "../askAbout";
import { ALL_AGENTS, agentLabel } from "../agents";
import { getDifference, settle, useChanges } from "../changesApi";
import { sendMessage } from "../chatStore";
import { DifferenceView } from "./DifferenceView";
import { listen } from "../socket";
import * as wb from "../workbenchStore";
import { useWorkbench } from "../workbenchStore";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuSeparator,
  ContextMenuTrigger,
} from "@/components/ui/context-menu";
import { cn } from "@/lib/utils";

// The workbench: the workspace's tree, open files in tabs, and Monaco, over the server's /api/files. What others changed is
// shown as a difference to keep or put back, and an agent can be asked about the lines selected: the page's own by the
// editor's menu, any other by its command palette (F1).

function basename(p: string): string {
  const parts = p.split("/");
  return parts[parts.length - 1] || p;
}

function dirname(p: string): string {
  const i = p.lastIndexOf("/");
  return i < 0 ? "" : p.slice(0, i);
}

const countFiles = (n: TreeNode): number => (n.type === "file" ? 1 : (n.children ?? []).reduce((sum, c) => sum + countFiles(c), 0));

type CodeEditor = Parameters<OnMount>[0];

/** `alias` is the agent whose window stands beside; `first` a file to open once this is shown. */
export function FileExplorer({ alias, first = null, onFirst }: { alias: string; first?: string | null; onFirst?: () => void }) {
  const [tree, setTree] = useState<TreeNode[]>([]);
  const { tabs, active: activePath } = useWorkbench();
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());
  const [newName, setNewName] = useState("");
  const [newDir, setNewDir] = useState("");
  const [theme, setTheme] = useState("vs-dark");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const changes = useChanges();
  const [looking, setLooking] = useState<string | null>(null); // the difference shown in the editor's place
  const difference = changes.find((c) => c.path === looking);
  const [editor, setEditor] = useState<CodeEditor | null>(null);
  const [asking, setAsking] = useState<{ of: string; about: Selected } | null>(null);
  const [question, setQuestion] = useState("");
  const field = useRef<HTMLInputElement>(null);

  const active = tabs.find((t) => t.path === activePath) ?? null;

  const refreshTree = useCallback(async () => {
    try {
      setBusy(true);
      const t = await getTree();
      setTree(t.tree);
    } catch (e: any) {
      setStatus("tree error: " + e.message);
    } finally {
      setBusy(false);
    }
  }, []);

  const open = useCallback(async (path: string) => {
    if (wb.getTab(path)) return wb.activate(path);
    try {
      wb.opened(path, (await readFile(path)).content);
      setStatus(`opened ${path}`);
    } catch (e: any) {
      setStatus(`open error: ${e.message}`);
    }
  }, []);

  const closeTab = useCallback((path: string, e?: React.MouseEvent) => {
    e?.stopPropagation();
    if (wb.unsavedWithin(path).length && !window.confirm(`${path} has changes that are not saved. Close it without them?`)) return;
    wb.closed(path);
  }, []);

  const onChange = useCallback((value: string | undefined) => {
    const { active: path } = wb.getWorkbench();
    if (path) wb.edited(path, value ?? "");
  }, []);

  const save = useCallback(async () => {
    const tab = wb.getTab(wb.getWorkbench().active);
    if (!tab) return;
    const over = `${tab.path} was changed by someone else since you opened it. Write yours over it?`;
    if (tab.outside && !window.confirm(over)) return;
    try {
      const r = await writeFile(tab.path, tab.content, tab.outside ? undefined : tab.saved).catch((e) => {
        if (e.status !== 409) throw e;
        wb.foundOnDisk(tab.path, null); // changed a moment ago, before the watch could say so
        return window.confirm(over) ? writeFile(tab.path, tab.content) : null;
      });
      if (!r) return setStatus(`${tab.path} is not saved: someone else changed it`);
      wb.wrote(tab.path, tab.content);
      setStatus(`saved ${tab.path} (${r.bytes} bytes)`);
    } catch (e: any) {
      setStatus(`save error: ${e.message}`);
    }
  }, []);

  /** Makes an empty file and opens it; what stands there already is opened as it is. */
  const makeFile = useCallback(
    async (path: string) => {
      const made = await createFile(path);
      await refreshTree();
      await open(path);
      setStatus(made ? `created ${path}` : `${path} was there already`);
    },
    [refreshTree, open],
  );

  const createNamed = useCallback(async () => {
    const name = newName.trim();
    if (!name) return;
    try {
      await makeFile(name);
      setNewName("");
    } catch (e: any) {
      setStatus(`create error: ${e.message}`);
    }
  }, [newName, makeFile]);

  const createFolder = useCallback(async () => {
    const name = newDir.trim();
    if (!name) return;
    try {
      await makeDir(name);
      setNewDir("");
      setStatus(`created folder ${name}`);
      await refreshTree();
    } catch (e: any) {
      setStatus(`mkdir error: ${e.message}`);
    }
  }, [newDir, refreshTree]);

  const remove = useCallback(
    async (node: TreeNode, e?: React.MouseEvent) => {
      e?.stopPropagation();
      const { path } = node;
      const what = node.type === "dir" ? `the folder ${path} and all that is in it (${countFiles(node)} files shown here)` : path;
      const unsaved = wb.unsavedWithin(path).length ? " Changes that are not saved go with it." : "";
      if (!window.confirm(`Delete ${what}?${unsaved} This cannot be undone.`)) return;
      try {
        await deletePath(path);
        wb.closed(path);
        setStatus(`deleted ${path}`);
        await refreshTree();
      } catch (err: any) {
        setStatus(`delete error: ${err.message}`);
      }
    },
    [refreshTree],
  );

  // Context-menu actions. `baseDir` = the folder to create inside (a dir node's own path, or a
  // file node's parent). Names come from a prompt (kept simple + reliable).
  const createAt = useCallback(
    async (baseDir: string, kind: "file" | "dir") => {
      const label = kind === "file" ? "New file name:" : "New folder name:";
      const name = window.prompt(label);
      if (!name || !name.trim()) return;
      const rel = baseDir ? `${baseDir}/${name.trim()}` : name.trim();
      try {
        if (kind === "file") {
          await makeFile(rel);
        } else {
          await makeDir(rel);
          await refreshTree();
          setStatus(`created ${rel}`);
        }
      } catch (e: any) {
        setStatus(`create error: ${e.message}`);
      }
    },
    [refreshTree, makeFile],
  );

  const renameNode = useCallback(
    async (path: string) => {
      const next = window.prompt("Rename to:", basename(path));
      if (!next || !next.trim() || next.trim() === basename(path)) return;
      const dir = dirname(path);
      const to = dir ? `${dir}/${next.trim()}` : next.trim();
      try {
        await renamePath(path, to);
        wb.moved(path, to);
        setStatus(`renamed ${path} -> ${to}`);
        await refreshTree();
      } catch (e: any) {
        setStatus(`rename error: ${e.message}`);
      }
    },
    [refreshTree],
  );

  const toggleDir = (path: string) =>
    setCollapsed((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });

  // external "open this file" requests (e.g. the profile editor's Edit-prompt button)
  useEffect(() => onOpenFile((path) => {
    setLooking(null);
    void open(path);
  }), [open]);
  useEffect(() => {
    if (!first) return;
    void open(first);
    onFirst?.();
  }, [first, onFirst, open]);

  // the editor's own menu asks the agent beside it about the lines selected, its command palette any agent
  useEffect(() => {
    if (!editor) return;
    const about = (of: string) => () => {
      const model = editor.getModel();
      const chosen = editor.getSelection();
      const path = wb.getWorkbench().active;
      if (!model || !chosen || !path) return;
      const [from, to] = [chosen.startLineNumber, chosen.endLineNumber > chosen.startLineNumber && chosen.endColumn === 1 ? chosen.endLineNumber - 1 : chosen.endLineNumber];
      const text = model.getValueInRange({ startLineNumber: from, startColumn: 1, endLineNumber: to, endColumn: model.getLineMaxColumn(to) });
      setAsking({ of, about: { path, from, to, text, language: languageForPath(path) } });
    };
    const added = ALL_AGENTS.map((a) => editor.addAction({
      id: `promptworld.ask.${a.alias}`,
      label: `Ask ${agentLabel(a.alias)} about these lines`,
      run: about(a.alias),
      ...(a.alias === alias ? { contextMenuGroupId: "navigation", contextMenuOrder: 0 } : {}),
    }));
    return () => added.forEach((a) => a.dispose());
  }, [editor, alias]);
  useEffect(() => field.current?.focus(), [asking]);

  const askIt = useCallback(() => {
    if (!asking || !question.trim()) return;
    void sendMessage(asking.of, askAbout(asking.about, question));
    setStatus(`asked ${agentLabel(asking.of)}; the answer comes in its window`);
    setAsking(null);
    setQuestion("");
  }, [asking, question]);

  const keepAll = useCallback(async () => {
    if (!window.confirm(`Keep all ${changes.length} changes as they are, without looking at each?`)) return;
    let kept = 0;
    for (const c of changes) {
      try {
        await settle(await getDifference(c.path), true);
        kept++;
      } catch {
        /* another by now: it stays in the list */
      }
    }
    setLooking(null);
    setStatus(`kept ${kept} of ${changes.length} changes`);
  }, [changes]);

  // initial tree + live /ws file_changed handling
  useEffect(() => {
    refreshTree();
    return listen((obj) => {
      if (obj?.type !== "file_changed") return;
      // the tree first, and then the open file it names, if that is still there: one that was deleted cannot be read
      getTree()
        .then(async (t) => {
          setTree(t.tree);
          const changed: string[] = obj.paths ?? [obj.path]; // the watch names several at once, a route one
          const there = (path: string, nodes: TreeNode[]): boolean => nodes.some((n) => n.path === path || there(path, n.children ?? []));
          for (const path of changed) if (wb.getTab(path) && there(path, t.tree)) wb.foundOnDisk(path, (await readFile(path)).content);
        })
        .catch(() => {});
    });
  }, [refreshTree]);

  // recursive tree
  const renderTree = (nodes: TreeNode[], depth = 0) =>
    nodes.map((n) => {
      if (n.type === "dir") {
        const isOpen = !collapsed.has(n.path);
        return (
          <div key={n.path} className="flex flex-col">
            <ContextMenu>
              <ContextMenuTrigger asChild>
                <div
                  className="tree-dir group flex items-center rounded px-1 py-0.5 hover:bg-accent cursor-pointer"
                  style={{ paddingLeft: depth * 12 + 4 }}
                  onClick={() => toggleDir(n.path)}
                >
                  {isOpen ? (
                    <FolderOpen className="h-4 w-4 mr-1.5 shrink-0 text-amber-400" />
                  ) : (
                    <Folder className="h-4 w-4 mr-1.5 shrink-0 text-amber-400" />
                  )}
                  <span className="text-sm truncate flex-1">{n.name}</span>
                  <button
                    className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:bg-destructive/20"
                    title="Delete folder"
                    onClick={(e) => remove(n, e)}
                  >
                    <Trash2 className="h-3 w-3 text-muted-foreground" />
                  </button>
                </div>
              </ContextMenuTrigger>
              <ContextMenuContent>
                <ContextMenuItem onSelect={() => createAt(n.path, "file")}>
                  <FilePlus /> New File
                </ContextMenuItem>
                <ContextMenuItem onSelect={() => createAt(n.path, "dir")}>
                  <FolderPlus /> New Folder
                </ContextMenuItem>
                <ContextMenuSeparator />
                <ContextMenuItem onSelect={() => renameNode(n.path)}>
                  <Pencil /> Rename
                </ContextMenuItem>
                <ContextMenuItem className="text-destructive focus:text-destructive" onSelect={() => remove(n)}>
                  <Trash2 /> Delete
                </ContextMenuItem>
              </ContextMenuContent>
            </ContextMenu>
            {isOpen && n.children && n.children.length > 0 && renderTree(n.children, depth + 1)}
          </div>
        );
      }
      return (
        <ContextMenu key={n.path}>
          <ContextMenuTrigger asChild>
            <div
              className={cn(
                "tree-file group flex items-center rounded px-1 py-0.5 cursor-pointer hover:bg-accent",
                activePath === n.path && "bg-accent",
              )}
              style={{ paddingLeft: depth * 12 + 4 }}
              onClick={() => {
                setLooking(null);
                void open(n.path);
              }}
              title={n.path}
            >
              <FileText className="h-4 w-4 mr-1.5 shrink-0 text-sky-400" />
              <span className="text-sm truncate flex-1">{n.name}</span>
              <button
                className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:bg-destructive/20"
                title="Delete file"
                onClick={(e) => remove(n, e)}
              >
                <Trash2 className="h-3 w-3 text-muted-foreground" />
              </button>
            </div>
          </ContextMenuTrigger>
          <ContextMenuContent>
            <ContextMenuItem onSelect={() => createAt(dirname(n.path), "file")}>
              <FilePlus /> New File
            </ContextMenuItem>
            <ContextMenuItem onSelect={() => createAt(dirname(n.path), "dir")}>
              <FolderPlus /> New Folder
            </ContextMenuItem>
            <ContextMenuSeparator />
            <ContextMenuItem onSelect={() => renameNode(n.path)}>
              <Pencil /> Rename
            </ContextMenuItem>
            <ContextMenuItem className="text-destructive focus:text-destructive" onSelect={() => remove(n)}>
              <Trash2 /> Delete
            </ContextMenuItem>
          </ContextMenuContent>
        </ContextMenu>
      );
    });

  return (
    <Card className="flex h-full w-full min-w-0 flex-1 flex-col overflow-hidden rounded-none border-0">
      <CardHeader className="flex-none border-b p-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium">Workspace</CardTitle>
          <div className="flex items-center gap-2">
            <Select value={theme} onValueChange={setTheme}>
              <SelectTrigger className="h-8 w-[150px] text-xs" title="Editor theme">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="vs-dark">Dark</SelectItem>
                <SelectItem value="vs-light">Light</SelectItem>
                <SelectItem value="hc-black">High Contrast Dark</SelectItem>
                <SelectItem value="hc-light">High Contrast Light</SelectItem>
              </SelectContent>
            </Select>
            {active && (
              <Button variant="outline" size="sm" onClick={save} disabled={!wb.isDirty(active)}>
                <Save className="mr-1 h-4 w-4" />
                Save
              </Button>
            )}
            <Button variant="outline" size="icon" className="h-8 w-8" onClick={refreshTree} title="Refresh">
              <RefreshCw className={cn("h-4 w-4", busy && "animate-spin")} />
            </Button>
          </div>
        </div>
      </CardHeader>
      {changes.length > 0 && (
        <div className="changes-bar">
          <span>Changed by others</span>
          {changes.map((c) => (
            <button key={c.path} className={cn("changes-one", c.kind, c.path === looking && "active")} title={`${c.path}: ${c.kind}. See the difference`} onClick={() => setLooking(c.path)}>
              {c.path.split("/").slice(-2).join("/")}
            </button>
          ))}
          {changes.length > 1 && <Button variant="ghost" size="sm" className="h-7 text-xs" onClick={keepAll}>Keep all {changes.length}</Button>}
        </div>
      )}
      <CardContent className="flex flex-1 overflow-hidden p-0">
        {/* TREE SIDEBAR */}
        <div className="flex w-60 flex-none flex-col overflow-hidden border-r">
          <div className="flex flex-col gap-1 border-b p-2">
            <div className="flex items-center gap-1">
              <Input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && createNamed()}
                placeholder="new/file.py"
                className="h-8 text-xs"
              />
              <Button variant="outline" size="sm" className="h-8" onClick={createNamed} disabled={!newName.trim()} title="New file">
                <Plus className="h-3 w-3" />
              </Button>
            </div>
            <div className="flex items-center gap-1">
              <Input
                value={newDir}
                onChange={(e) => setNewDir(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && createFolder()}
                placeholder="new/folder"
                className="h-8 text-xs"
              />
              <Button variant="outline" size="sm" className="h-8" onClick={createFolder} disabled={!newDir.trim()} title="New folder">
                <FolderPlus className="h-3 w-3" />
              </Button>
            </div>
          </div>
          <ScrollArea className="flex-1">
            <div className="p-1">
              {tree.length > 0 ? (
                renderTree(tree)
              ) : (
                <div className="p-4 text-center text-xs text-muted-foreground">Empty workspace</div>
              )}
            </div>
          </ScrollArea>
        </div>

        {/* EDITOR AREA */}
        <div className="flex flex-1 flex-col overflow-hidden">
          {/* OPEN-FILE TABS */}
          <div className="flex flex-none items-stretch overflow-x-auto border-b bg-background">
            {tabs.length === 0 && (
              <span className="px-3 py-2 text-xs text-muted-foreground">No file open — pick one from the tree</span>
            )}
            {tabs.map((t) => (
              <div
                key={t.path}
                role="tab"
                onClick={() => {
                  setLooking(null);
                  wb.activate(t.path);
                }}
                title={t.path}
                className={cn(
                  "editor-tab flex max-w-[220px] cursor-pointer items-center gap-2 border-r px-3 py-2 text-sm",
                  t.path === activePath
                    ? "bg-card text-foreground shadow-[inset_0_2px_0_hsl(var(--primary))]"
                    : "text-muted-foreground hover:bg-accent",
                )}
              >
                <span className="truncate">{basename(t.path)}</span>
                <span
                  className="rounded p-0.5 hover:bg-accent"
                  onClick={(e) => closeTab(t.path, e)}
                  title="Close"
                >
                  {wb.isDirty(t) ? <span className="text-amber-400">●</span> : <X className="h-3 w-3" />}
                </span>
              </div>
            ))}
          </div>

          {/* MONACO */}
          <div className="relative min-h-0 flex-1">
            {difference ? (
              <DifferenceView key={difference.path} change={difference} theme={theme} onClose={() => setLooking(null)} onSaid={setStatus} />
            ) : active ? (
              <Editor
                theme={theme}
                path={active.path}
                language={languageForPath(active.path)}
                value={active.content}
                onChange={onChange}
                onMount={(mounted, monaco) => {
                  mounted.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => save());
                  mounted.onDidDispose(() => setEditor(null));
                  setEditor(mounted);
                }}
                options={{ fontSize: 13, minimap: { enabled: true }, wordWrap: "on", automaticLayout: true }}
              />
            ) : (
              <div className="flex h-full flex-col items-center justify-center text-muted-foreground">
                <FileText className="mb-3 h-14 w-14 opacity-20" />
                <p className="text-sm">Open a file to start editing</p>
              </div>
            )}
          </div>
          {asking && (
            <div className="ask-bar">
              <span>{agentLabel(asking.of)} · {basename(asking.about.path)} {asking.about.from === asking.about.to ? `line ${asking.about.from}` : `lines ${asking.about.from}–${asking.about.to}`}</span>
              <Input
                ref={field}
                value={question}
                placeholder="What do you want to know, or have done?"
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") askIt();
                  if (e.key === "Escape") setAsking(null);
                }}
                className="h-8 text-xs"
              />
              <Button size="sm" className="h-8" onClick={askIt} disabled={!question.trim()}><Send className="mr-1 h-3 w-3" />Ask</Button>
              <Button size="sm" variant="ghost" className="h-8" onClick={() => setAsking(null)} title="Not now"><X className="h-3 w-3" /></Button>
            </div>
          )}
          <div className="flex-none truncate border-t px-3 py-1 font-mono text-xs text-muted-foreground">
            {active ? active.path : ""}
            {active && wb.isDirty(active) ? "  ●" : ""}
            {active?.outside ? "   changed by someone else meanwhile" : ""}
            {status ? `   ${status}` : ""}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
