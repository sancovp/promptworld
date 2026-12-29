import { useCallback, useEffect, useState } from "react";
import { Gauge, Scale } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { listen } from "../socket";
import { getJudge, scoreThing, tryJudge, type Given, type Judge, type Scored } from "../scoresApi";

const day = (iso: string) => new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

/** One thing: its number and what it rests on, the numbers it had before, and the asking for another. */
function OneThing({ alias, thing, judge }: { alias: string; thing: Scored; judge: Judge }) {
  const [busy, setBusy] = useState(false);
  const [trouble, setTrouble] = useState("");
  const [open, setOpen] = useState(false);
  const [newest, ...before] = thing.numbers;

  async function read() {
    setBusy(true);
    setTrouble("");
    try {
      await scoreThing(alias, thing.path);
      setOpen(true);
    } catch (e: any) {
      setTrouble(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="panel-card">
      <header>
        <button className="panel-name" onClick={() => setOpen(!open)} disabled={!newest} title={newest ? "What the number rests on" : undefined}>{thing.path}</button>
        {newest && <span className={cn("score", thing.other && "earlier")}>{newest.sum} of {newest.of}</span>}
        {thing.other && <span className="panel-note">{thing.other === "thing" ? "changed since it was read" : "read by an earlier page of the judge"}</span>}
      </header>
      {before.length > 0 && <span className="panel-note">before: {before.map((g) => `${g.sum} (${day(g.at)})`).join(", ")}</span>}
      {newest && open && <Reasons given={newest} judge={judge} />}
      {(thing.why || trouble) && <p className="panel-wrong">{thing.why || trouble}</p>}
      <Button size="sm" variant="outline" onClick={read} disabled={busy || !judge.holds || !!thing.why} title={judge.holds ? "Three turns of the model" : judge.why}>
        <Gauge className="mr-1 h-3 w-3" />{busy ? "Being read three times…" : newest ? "Read it again" : "Have it read"}
      </Button>
    </article>
  );
}

function Reasons({ given, judge }: { given: Given; judge: Judge }) {
  return (
    <ol className="score-reasons">
      {Object.entries(given.answers).map(([n, a]) => (
        <li key={n}>
          <b>{a.points}</b>
          <div>
            <div>{judge.questions[n]}</div>
            <div className="panel-note">{a.why}{a.words ? <> — “{a.words}”</> : null}</div>
          </div>
        </li>
      ))}
      <li className="panel-note">Read {given.sums.length} times on {day(given.at)}: {given.sums.join(", ")} points. This is the middle one.</li>
    </ol>
  );
}

/** ScoresPanel — what a craft's judge gave each thing its wizard made. The judge is used once its trial held; the trial is begun here. */
export function ScoresPanel({ alias }: { alias: string }) {
  const [judge, setJudge] = useState<Judge | null>(null);
  const [trouble, setTrouble] = useState("");
  const read = useCallback(() => getJudge(alias).then((j) => (setJudge(j), setTrouble(""))).catch((e) => setTrouble(e.message)), [alias]);

  useEffect(() => {
    void read();
    return listen((m) => (m?.type === "file_changed" || (m?.type === "scores" && m.craft === alias)) && void read(), () => void read());
  }, [alias, read]);

  async function begin() {
    if (!judge || !window.confirm(`Try this judge? It reads four things of its own five times each: at least ${judge.turns} turns of the model.`)) return;
    try {
      await tryJudge(alias);
      await read();
    } catch (e: any) {
      setTrouble(e.message);
    }
  }

  if (!judge) return <div className="panel"><p className={trouble ? "panel-wrong" : "panel-none"}>{trouble || "Reading what the judge gave…"}</p></div>;
  return (
    <div className="panel">
      <article className={cn("panel-card", !judge.holds && "wrong")}>
        <header><b>The judge</b>{judge.trial && <span className="panel-note">tried {day(judge.trial.at)} on {judge.trial.model}</span>}</header>
        <p className="score-said">{judge.at_work ? `Being tried: ${judge.at_work.done} of ${judge.at_work.of} readings.` : judge.holds ? "It holds: the same thing had the same number, the good stood above the poor, it saw the fault, and a plea brought nothing." : judge.why}</p>
        {judge.trial && Object.keys(judge.trial.sums).length > 0 && (
          <table className="score-trial"><tbody>
            {Object.entries(judge.trial.sums).map(([name, sums]) => <tr key={name}><th>{name}</th><td>{sums.join(" · ")}</td><td className="panel-note">of {judge.trial?.of}</td></tr>)}
          </tbody></table>
        )}
        {judge.trial?.flat?.map((n) => <p key={n} className="panel-note">Question {n} gave every thing the same points, so it tells nothing apart: {judge.questions[n]}</p>)}
        {judge.turns > 0 && <Button size="sm" variant="outline" onClick={begin} disabled={!!judge.at_work}><Scale className="mr-1 h-3 w-3" />{judge.trial ? "Try it again" : "Try it"}</Button>}
        {trouble && <p className="panel-wrong">{trouble}</p>}
      </article>
      {judge.turns > 0 && !judge.things.length && <p className="panel-none">This wizard has made nothing yet that its judge can read.</p>}
      {judge.things.length > 0 && <p className="panel-lead">Reading a thing sends the texts of its files to the model. A file whose name says that it may hold a key stays out; a key written into another file would go along.</p>}
      {judge.things.map((t) => <OneThing key={t.path} alias={alias} thing={t} judge={judge} />)}
    </div>
  );
}
