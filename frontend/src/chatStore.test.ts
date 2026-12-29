import { afterEach, describe, expect, it, vi } from "vitest";
import { publish } from "./agentBus";
import { ensureAgents, getAgentState, sendMessage, startNewConversation } from "./chatStore";

const says = (text: string) => ({ type: "assistant", message: { content: [{ type: "text", text }] } });
const shown = (alias: string) => JSON.stringify(getAgentState(alias).messages);

describe("a window shows its own conversation", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("lets a turn begun before it was emptied go by, and shows the next", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ conversation: { id: "new" } }))));
    ensureAgents(["skill"]);
    await sendMessage("skill", "the old question");
    await sendMessage("skill", "the old one's second question");
    publish("skill", says("the old begins"));
    await startNewConversation("skill");
    await sendMessage("skill", "the new question");
    publish("skill", says("the old goes on"));
    publish("skill", { type: "result" });
    publish("skill", says("the old answers its second"));
    publish("skill", { type: "result" });
    expect(shown("skill")).not.toContain("the old");
    expect(getAgentState("skill").isRunning).toBe(true); // the new question still waits for its answer
    publish("skill", says("the new answer"));
    publish("skill", { type: "result" });
    expect(shown("skill")).toContain("the new answer");
    expect(getAgentState("skill").isRunning).toBe(false);
  });
});
