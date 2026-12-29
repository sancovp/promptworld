/**
 * chatStore — a GLOBAL, per-alias chat-state singleton.
 *
 * WHY: the 3-page layout (Main / Specialist / Group) mounts and UNMOUNTS chat windows as
 * the user switches pages. If each AgentWindow held its own React state (the old gallery
 * design), switching pages would WIPE that agent's history, and an agent that streams while
 * its window isn't mounted (a schedule's turn, say) would
 * silently drop events. So the live stream-folding + message history live HERE, once per
 * alias, independent of which window/page is mounted. AgentWindow becomes a stateless VIEW.
 *
 * Each alias subscribes ONCE to the agentBus (fed by App's single /ws). Events fold into a
 * per-alias assistant message via reduceEvent (the same pure logic the gallery used). Windows
 * read via useAgentChat() (useSyncExternalStore) and send via sendMessage().
 */
import { useCallback, useSyncExternalStore } from "react";
import type { ThreadMessageLike } from "@assistant-ui/react";
import { subscribe } from "./agentBus";
import { LEAD } from "./agents";
import { sayToRun, whoIn } from "./teamRunsApi";
import { emptyAssistant, reduceEvent, type AssistantAcc } from "./eventMapping";
import { listConversations, newConversation, setActiveConversation, getTranscript, type Conversation } from "./conversationsApi";

export interface AgentChatState {
  messages: ThreadMessageLike[];
  isRunning: boolean;
}

interface AgentInternal {
  state: AgentChatState;
  acc: AssistantAcc; // the in-flight assistant turn accumulator
  asstId: string | null; // id of the in-flight assistant bubble (null between turns)
  seq: number;
  owed: number; // the turns asked for and not ended
  letBy: number; // of them, those asked for before the window was emptied: what they still say is of another conversation
  listeners: Set<() => void>;
  unsub: () => void;
}

/** This page among those open, so that it knows its own words when they come back over /ws. */
const PAGE = Math.random().toString(36).slice(2);

const registry = new Map<string, AgentInternal>();

function accToContent(acc: AssistantAcc) {
  return acc.parts.length ? (acc.parts as any) : [{ type: "text", text: "" }];
}

function emit(it: AgentInternal) {
  for (const l of it.listeners) l();
}

function onEvent(alias: string, ev: any) {
  const it = ensure(alias);
  if (ev?.type === "asked") { // what this agent was asked, by a schedule, a caller outside, another page, or its team's lead
    if (ev.by === PAGE) return; // this page showed its own words as they were sent
    const asked: ThreadMessageLike = { role: "user", id: `u-${alias}-${it.seq++}`, content: [{ type: "text", text: ev.text ?? "" }] };
    it.owed++;
    it.state = { messages: [...it.state.messages, asked], isRunning: true };
    emit(it);
    return;
  }
  const ends = ev?.type === "result";
  if (ends) it.owed = Math.max(0, it.owed - 1);
  if (it.letBy) {
    if (ends) it.letBy--;
    return;
  }
  // start a fresh assistant bubble at the beginning of each turn (after a prior result)
  if (it.asstId === null) {
    const id = `a-${alias}-${it.seq++}`;
    it.asstId = id;
    it.acc = emptyAssistant();
    it.state = {
      messages: [
        ...it.state.messages,
        { role: "assistant", id, content: [{ type: "text", text: "" }] },
      ],
      isRunning: true,
    };
  }
  it.acc = reduceEvent(it.acc, ev);
  const id = it.asstId as string;
  const msg: ThreadMessageLike = { role: "assistant", id, content: accToContent(it.acc) };
  it.state = {
    messages: it.state.messages.map((m) => (m.id === id ? msg : m)),
    isRunning: it.state.isRunning,
  };
  if (ev?.type === "result") {
    it.asstId = null;
    it.state = { messages: it.state.messages, isRunning: it.owed > 0 };
  }
  emit(it);
}

function ensure(alias: string): AgentInternal {
  let it = registry.get(alias);
  if (it) return it;
  it = {
    state: { messages: [], isRunning: false },
    acc: emptyAssistant(),
    asstId: null,
    seq: 0,
    owed: 0,
    letBy: 0,
    listeners: new Set(),
    unsub: () => {},
  };
  registry.set(alias, it);
  it.unsub = subscribe(alias, (ev: any) => onEvent(alias, ev));
  return it;
}

/** Pre-create + subscribe stores for these aliases so NO stream event is missed before a
 *  window mounts (App calls this for every known alias). */
export function ensureAgents(aliases: string[]): void {
  for (const a of aliases) ensure(a);
}

export function getAgentState(alias: string): AgentChatState {
  return ensure(alias).state;
}

export function subscribeAgent(alias: string, cb: () => void): () => void {
  const it = ensure(alias);
  it.listeners.add(cb);
  return () => {
    it.listeners.delete(cb);
  };
}

/** Replace an alias's messages (assistant-ui's external-store setMessages contract). */
export function setAgentMessages(alias: string, messages: ThreadMessageLike[]): void {
  const it = ensure(alias);
  it.state = { messages, isRunning: it.state.isRunning };
  emit(it);
}

/** LOAD a conversation's messages into the window, resetting the in-flight turn (clean switch). */
function loadMessages(alias: string, messages: ThreadMessageLike[]): void {
  const it = ensure(alias);
  it.letBy = Math.max(it.owed, it.state.isRunning ? 1 : 0); // a turn at work when the page was opened is not counted
  it.acc = emptyAssistant();
  it.asstId = null;
  it.state = { messages, isRunning: false };
  emit(it);
}

/** Start a FRESH conversation for `alias`: open it server-side (becomes active) and clear the
 *  window. The next turn the user sends rolls forward in this new conversation. */
export async function startNewConversation(alias: string): Promise<Conversation | null> {
  try {
    const conv = await newConversation(alias);
    loadMessages(alias, []);
    return conv;
  } catch {
    return null;
  }
}

/** RESUME a past conversation: make it active server-side, then load its transcript into the window
 *  (empty if it never ran). The next turn the user sends continues THIS conversation. */
export async function resumeConversation(alias: string, conv: Conversation): Promise<boolean> {
  try {
    await setActiveConversation(alias, conv.session_id ?? conv.id);
    const msgs = conv.session_id ? await getTranscript(alias, conv.session_id) : [];
    loadMessages(alias, msgs);
    return true;
  } catch {
    return false;
  }
}

/** Shows the conversation each agent is in, as it stands, when the page is opened anew; what has come since is kept. */
export async function showActive(aliases: string[]): Promise<void> {
  await Promise.all(
    aliases.map(async (alias) => {
      try {
        const active = (await listConversations(alias)).find((c) => c.active);
        const past = active?.session_id ? await getTranscript(alias, active.session_id) : [];
        const it = ensure(alias);
        if (past.length && !it.state.messages.length) loadMessages(alias, past);
      } catch {
        /* the window stays empty; the conversation is in its menu */
      }
    }),
  );
}

/** Hands a person's words to the lead of a run, and shows in the window they were written in what became of them. */
async function sayTo(alias: string, run: string, text: string): Promise<void> {
  let became = "The lead hears this at its next step.";
  try {
    await sayToRun(run, text);
  } catch (e: any) {
    became = e.message;
  }
  const it = ensure(alias);
  it.state = {
    messages: [
      ...it.state.messages,
      { role: "user", id: `u-${alias}-${it.seq++}`, content: [{ type: "text", text }] },
      { role: "assistant", id: `s-${alias}-${it.seq++}`, content: [{ type: "text", text: became }] },
    ],
    isRunning: it.state.isRunning,
  };
  emit(it);
}

/** After the line to the server broke: what was said meanwhile was not heard, and a turn may have ended unseen, so each window
 *  shows its active conversation as the server has it. */
export async function showAnew(aliases: string[]): Promise<void> {
  const own = aliases.filter((a) => !whoIn(a).run); // what was said in a team's run is not read back: its windows keep what they show
  for (const alias of own) {
    const it = ensure(alias);
    it.owed = it.letBy = 0;
    it.state = { messages: [], isRunning: false };
    loadMessages(alias, []);
  }
  await showActive(own);
}

/** A message the server did not take is answered here, whatever turn is let by. */
function refused(alias: string, why: { type: string; is_error: boolean; result: string }): void {
  const it = ensure(alias);
  const letBy = it.letBy;
  it.letBy = 0;
  onEvent(alias, why);
  it.letBy = letBy;
}

/** Sends what the user wrote to an agent; the reply comes over /ws, through the bus, into this store. */
export async function sendMessage(alias: string, text: string): Promise<void> {
  const t = (text ?? "").trim();
  if (!t) return;
  const { run } = whoIn(alias);
  if (run) return sayTo(alias, run, t);
  const it = ensure(alias);
  it.owed++;
  it.state = {
    messages: [
      ...it.state.messages,
      { role: "user", id: `u-${alias}-${it.seq++}`, content: [{ type: "text", text: t }] },
    ],
    isRunning: true,
  };
  emit(it);
  const lead = alias === LEAD;
  try {
    const r = await fetch(lead ? "/api/chat" : `/api/gym/${alias}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ [lead ? "message" : "request"]: t, by: PAGE }),
    });
    if (!r.ok) refused(alias, { type: "result", is_error: true, result: `The server refused this (${r.status}).` });
  } catch {
    refused(alias, { type: "result", is_error: true, result: "The server cannot be reached." });
  }
}

/** React hook — subscribe a component to one alias's live chat state. */
export function useAgentChat(alias: string): AgentChatState {
  const sub = useCallback((cb: () => void) => subscribeAgent(alias, cb), [alias]);
  const get = useCallback(() => getAgentState(alias), [alias]);
  return useSyncExternalStore(sub, get, get);
}
