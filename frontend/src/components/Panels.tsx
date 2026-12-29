import { useCallback, useEffect, useRef, useState } from "react";
import { Play, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { agentLabel } from "../agents";
import { listen } from "../socket";
import { openFileInEditor } from "../editorBus";
import { ScoresPanel } from "./ScoresPanel";
import { argumentsOf, callTool, getBeside, toolsOf, type Beside, type Skill, type Team, type Tool, type ToolServer } from "../panelsApi";

/** The panels of the library; any other name in the roster is a page of the instance's own. */
export const LIBRARY: Record<string, string> = { skills: "Skills", team: "Team", tools: "Tools", scores: "Scores" };

function Skills({ skills }: { skills: Skill[] }) {
  if (!skills.length) return <p className="panel-none">No skill stands in this agent's folder yet.</p>;
  return (
    <>
      <p className="panel-lead">Each skill as Claude Code lists it. An agent takes one by this line alone.</p>
      {skills.map((s) => (
        <article key={s.path} className={"panel-card" + (s.wrong.length ? " wrong" : "")}>
          <header>
            <button className="panel-name" onClick={() => openFileInEditor(s.path)} title={`Open ${s.path}`}>{s.name}</button>
            <span className="panel-note">{s.loaded ? "this agent's own" : "made here"} · {s.letters} letters</span>
          </header>
          <p>{s.listed || <i>nothing</i>}</p>
          {s.wrong.map((w) => <p key={w} className="panel-wrong">{w}</p>)}
        </article>
      ))}
    </>
  );
}

function Teams({ teams }: { teams: Team[] }) {
  if (!teams.length) return <p className="panel-none">No team is defined in this agent's folder yet: a subagent is a file in a folder's <code>.claude/agents/</code>.</p>;
  return (
    <>
      {teams.map((t) => (
        <section key={t.at} className="panel-team">
          <div className="panel-team-lead" title={t.at}>{t.at.replace(/\/?\.claude\/agents$/, "") || "the instance"}</div>
          <div className="panel-team-members">
            {t.members.map((m) => (
              <div key={m.path} className="panel-member">
              <article className="panel-card">
                <button className="panel-name" onClick={() => openFileInEditor(m.path)} title={`Open ${m.path}`}>{m.name}</button>
                <p>{m.what || <i>it does not say what it is for</i>}</p>
                <span className="panel-note">{m.tools || "every tool"}{m.model ? ` · ${m.model}` : ""}</span>
              </article>
              </div>
            ))}
          </div>
        </section>
      ))}
    </>
  );
}

function OneTool({ alias, server, tool }: { alias: string; server: ToolServer; tool: Tool }) {
  const [written, setWritten] = useState<Record<string, string>>({});
  const [answer, setAnswer] = useState<{ failed: boolean; said: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function call() {
    setBusy(true);
    try {
      setAnswer(await callTool(alias, server, tool.name, argumentsOf(tool, written)));
    } catch (e: any) {
      setAnswer({ failed: true, said: e.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel-tool">
      <b>{tool.name}</b> <span>{tool.what}</span>
      {Object.entries(tool.takes.properties ?? {}).map(([name, p]) => (
        <label key={name} title={p.description}>
          <span>{name}{tool.takes.required?.includes(name) ? "" : " (may be left out)"}</span>
          <Input value={written[name] ?? ""} placeholder={p.type ?? ""} onChange={(e) => setWritten({ ...written, [name]: e.target.value })} className="h-8 text-xs" />
        </label>
      ))}
      <Button size="sm" variant="outline" onClick={call} disabled={busy}><Play className="mr-1 h-3 w-3" />{busy ? "Calling…" : "Call"}</Button>
      {answer && <pre className={answer.failed ? "panel-wrong" : ""}>{answer.said || "(it answered nothing)"}</pre>}
    </div>
  );
}

function OneServer({ alias, server }: { alias: string; server: ToolServer }) {
  const [tools, setTools] = useState<Tool[] | null>(null);
  const [trouble, setTrouble] = useState(server.wrong ?? "");
  const [busy, setBusy] = useState(false);

  async function look() {
    setBusy(true);
    setTrouble("");
    try {
      setTools(await toolsOf(alias, server));
    } catch (e: any) {
      setTools(null);
      setTrouble(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className={"panel-card" + (trouble ? " wrong" : "")}>
      <header>
        <button className="panel-name" onClick={() => openFileInEditor(server.file)} title={`Open ${server.file}`}>{server.name || server.file}</button>
        <span className="panel-note">{server.runs}</span>
      </header>
      {server.asks.length > 0 && <p className="panel-note">It is given {server.asks.join(", ")} from where PromptWorld runs.</p>}
      {server.name && (
        <Button size="sm" variant="outline" onClick={look} disabled={busy} title={`Runs: ${server.runs}`}>
          <RefreshCw className="mr-1 h-3 w-3" />{busy ? "Starting it…" : tools ? "Ask it again" : "Start it and list its tools"}
        </Button>
      )}
      {trouble && <p className="panel-wrong">{trouble}</p>}
      {tools?.map((t) => <OneTool key={t.name} alias={alias} server={server} tool={t} />)}
      {tools?.length === 0 && <p className="panel-none">It answers, and offers no tool.</p>}
    </article>
  );
}

/** A page the instance holds, in a frame shut off from this one: it is told what the library reads, and can ask for nothing. */
function Own({ name, beside }: { name: string; beside: Beside }) {
  const frame = useRef<HTMLIFrameElement>(null);
  const give = useCallback(() => frame.current?.contentWindow?.postMessage({ promptworld: beside }, "*"), [beside]); // its origin has no name
  useEffect(() => {
    give();
    const heard = (e: MessageEvent) => {
      if (e.source === frame.current?.contentWindow && e.data?.ready) give();
    };
    window.addEventListener("message", heard);
    return () => window.removeEventListener("message", heard);
  }, [give]);
  return <iframe ref={frame} className="panel-own" title={name} sandbox="allow-scripts" src={`/panels/${encodeURIComponent(name)}`} />;
}

/** Panel — one of an agent's panels. */
export function Panel({ alias, name }: { alias: string; name: string }) {
  return name === "scores" ? <ScoresPanel alias={alias} /> : <Holds alias={alias} name={name} />;
}

/** A panel of what the agent's folder holds, read anew whenever a file of the workspace is another. */
function Holds({ alias, name }: { alias: string; name: string }) {
  const [beside, setBeside] = useState<Beside | null>(null);
  const [trouble, setTrouble] = useState("");

  useEffect(() => {
    let over = false;
    const read = () => getBeside(alias).then((b) => !over && (setBeside(b), setTrouble(""))).catch((e) => !over && setTrouble(e.message));
    void read();
    const stop = listen((m) => m?.type === "file_changed" && void read(), () => void read());
    return () => {
      over = true;
      stop();
    };
  }, [alias]);

  if (trouble) return <div className="panel"><p className="panel-wrong">{trouble}</p></div>;
  if (beside?.alias !== alias) return <div className="panel"><p className="panel-none">Reading what {agentLabel(alias)} holds…</p></div>;
  if (!(name in LIBRARY)) return <Own name={name} beside={beside} />;
  return (
    <div className="panel">
      {name === "skills" && <Skills skills={beside.skills} />}
      {name === "team" && <Teams teams={beside.team} />}
      {name === "tools" && (beside.tools.length
        ? beside.tools.map((s) => <OneServer key={`${s.file} ${s.name} ${s.stands}`} alias={alias} server={s} />)
        : <p className="panel-none">No <code>.mcp.json</code> in this agent's folder names a tool server yet.</p>)}
    </div>
  );
}
