/** panelsApi — what the panels beside an agent's window show (server/panels.py), and a tool server asked by hand. */
import { ask } from "./ask";

export interface Skill {
  name: string;
  listed: string; // as Claude Code lists it
  letters: number; // of the whole description
  wrong: string[];
  path: string;
  loaded: boolean; // the agent's own, and not one it made for elsewhere
}

export interface Team {
  at: string; // the folder that defines it
  members: { name: string; what: string; tools: string; model: string; path: string }[];
}

export interface ToolServer {
  file: string;
  name: string;
  runs: string;
  asks: string[]; // what it is given of the server's environment, by name
  stands: string; // its entry, in a word that is another once the entry is
  wrong?: string;
}

export interface Beside {
  alias: string;
  skills: Skill[];
  team: Team[];
  tools: ToolServer[];
}

export interface Tool {
  name: string;
  what: string;
  takes: { properties?: Record<string, { type?: string; description?: string }>; required?: string[] };
}

export const getBeside = (alias: string) => ask<Beside>(`/api/panels/${encodeURIComponent(alias)}`);

const toServer = <T,>(alias: string, s: ToolServer, more: object = {}) =>
  ask<{ answer: T }>(`/api/panels/${encodeURIComponent(alias)}/tools`, { file: s.file, name: s.name, stands: s.stands, ...more }).then((a) => a.answer);

export const toolsOf = (alias: string, s: ToolServer) => toServer<Tool[]>(alias, s);
export const callTool = (alias: string, s: ToolServer, tool: string, args: object) =>
  toServer<{ failed: boolean; said: string }>(alias, s, { tool, arguments: args });

/** What was written in a tool's fields, as the arguments it takes: a text as it is, anything else as JSON, and a field left empty
 *  left out unless it is needed. Throws, naming the field, for what is no JSON. */
export function argumentsOf(tool: Tool, written: Record<string, string>): Record<string, unknown> {
  const found: Record<string, unknown> = {};
  for (const [name, p] of Object.entries(tool.takes.properties ?? {})) {
    const text = written[name] ?? "";
    if (text === "") {
      if (tool.takes.required?.includes(name)) throw new Error(`${name} is needed`);
    } else if (p.type === "string") found[name] = text;
    else {
      try {
        found[name] = JSON.parse(text);
      } catch {
        if (p.type) throw new Error(`${name} is to be ${p.type}, written as JSON`);
        found[name] = text; // a field of no one type takes a plain word too
      }
    }
  }
  return found;
}
