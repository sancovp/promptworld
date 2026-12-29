/**
 * agents — who is on this instance's roster, the lead first: names, colours, and where each one's prompt stands. The
 * server reads it from `promptgym/agent_personas.json` (GET /api/agents); `loadRoster` is awaited before the page is drawn
 * (main.tsx), so every reader finds the lists filled.
 */
export interface AgentDef {
  alias: string;
  lead: boolean;
  label: string; // shown until the agent's profile has loaded
  color: string; // a Group window may be given another
  auto_research: boolean; // whether the Gym may research this craft by itself
  prompt: string; // the file its prompt is, from the instance's folder
  panels: string[]; // what may stand beside its window: names of the library's, or of the instance's own
}

/** The lead's alias, its name in every route. */
export const LEAD = "ceo";

export const ALL_AGENTS: AgentDef[] = [];
export const SPECIALISTS: AgentDef[] = [];

const byAlias = new Map<string, AgentDef>();

export function setRoster(agents: AgentDef[]): void {
  ALL_AGENTS.splice(0, ALL_AGENTS.length, ...agents);
  SPECIALISTS.splice(0, SPECIALISTS.length, ...agents.filter((a) => !a.lead));
  byAlias.clear();
  for (const a of agents) byAlias.set(a.alias, a);
}

export async function loadRoster(): Promise<void> {
  const r = await fetch("/api/agents");
  if (!r.ok) throw new Error(`the server gave no roster (${r.status})`);
  setRoster((await r.json()).agents ?? []);
}

export function agentLabel(alias: string): string {
  return byAlias.get(alias)?.label ?? alias;
}

export function agentColor(alias: string): string {
  return byAlias.get(alias)?.color ?? "#232a32";
}

export function autoResearches(alias: string): boolean {
  return byAlias.get(alias)?.auto_research ?? true;
}

export function agentPanels(alias: string): string[] {
  return byAlias.get(alias)?.panels ?? [];
}

/** The file an agent's prompt is; the workbench opens it (editorBus). */
export function agentPromptPath(alias: string): string {
  return byAlias.get(alias)?.prompt ?? `promptgym/${alias}/CLAUDE.md`;
}
