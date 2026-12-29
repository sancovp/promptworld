import { useEffect, useRef, useState } from "react";
import { DiffEditor, type DiffOnMount } from "@monaco-editor/react";
import { Check, Undo2, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { getDifference, settle, type Change, type Difference } from "../changesApi";
import { languageForPath } from "../fileApi";

const SAID = { made: "was made by someone else", changed: "was changed by someone else", gone: "was deleted by someone else" };
const BACK = { made: "Delete it", changed: "Put it back", gone: "Bring it back" };

/** DifferenceView — one file as it was and as another left it, side by side: kept, or put back. */
export function DifferenceView({ change, theme, onClose, onSaid }: { change: Change; theme: string; onClose: () => void; onSaid: (what: string) => void }) {
  const [shown, setShown] = useState<Difference | null>(null);
  const editor = useRef<Parameters<DiffOnMount>[0] | null>(null);
  const { path, kind } = change;

  // the texts are let go before the editor is: the library lets them go first, at which the editor complains
  useEffect(() => () => {
    const texts = editor.current?.getModel();
    editor.current?.setModel(null);
    texts?.original.dispose();
    texts?.modified.dispose();
  }, []);

  // `change` is another object each time the server says that something is another, so the texts are read anew
  useEffect(() => {
    let over = false;
    getDifference(path).then((d) => !over && setShown(d)).catch((e) => !over && onSaid(e.message));
    return () => {
      over = true;
    };
  }, [change, path, onSaid]);

  async function decide(keep: boolean) {
    if (!shown) return;
    if (!keep && shown.kind === "made" && !window.confirm(`Delete ${path}? It was not there before.`)) return;
    try {
      await settle(shown, keep);
      onSaid(keep ? `${path} is kept as it is` : shown.kind === "made" ? `${path} is deleted` : `${path} is as it was`);
      onClose();
    } catch (e: any) {
      onSaid(e.message);
      if (e.status === 409) getDifference(path).then(setShown).catch(onClose);
    }
  }

  // a side that is there and cannot be shown leaves nothing to compare
  const readable = shown && !(shown.before === null && shown.before_note) && !(shown.after === null && shown.after_note);
  const other = readable && (shown.before_note || shown.after_note);
  return (
    <div className="difference">
      <div className="difference-bar">
        <span className="difference-said" title={path}><b>{path}</b> {SAID[kind]}{other ? `; ${other}` : ""}</span>
        <Button size="sm" onClick={() => decide(true)} disabled={!shown}><Check className="mr-1 h-4 w-4" />Keep</Button>
        <Button size="sm" variant="outline" onClick={() => decide(false)} disabled={!shown}><Undo2 className="mr-1 h-4 w-4" />{BACK[kind]}</Button>
        <Button size="sm" variant="ghost" onClick={onClose} title="Decide later"><X className="h-4 w-4" /></Button>
      </div>
      <div className="difference-texts">
        {shown && !readable && (
          <p className="difference-none">
            {shown.before === null && shown.before_note && <>As you had it: {shown.before_note}.<br /></>}
            {shown.after === null && shown.after_note && <>As it is now: {shown.after_note}.<br /></>}
            It can be kept or undone all the same.
          </p>
        )}
        {shown && readable && (
          <DiffEditor
            theme={theme}
            language={languageForPath(path)}
            keepCurrentOriginalModel
            keepCurrentModifiedModel
            onMount={(mounted) => (editor.current = mounted)}
            original={shown.before ?? ""}
            modified={shown.after ?? ""}
            options={{ readOnly: true, fontSize: 13, wordWrap: "on", automaticLayout: true, minimap: { enabled: false } }}
          />
        )}
      </div>
    </div>
  );
}
