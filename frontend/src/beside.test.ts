import { describe, expect, it } from "vitest";
import { askAbout } from "./askAbout";
import { partSteps } from "./coursesApi";
import { argumentsOf, type Tool } from "./panelsApi";

describe("what an agent is asked about lines", () => {
  const lines = { path: "promptgym/skill/CLAUDE.md", from: 3, to: 4, text: "a\nb", language: "markdown" };
  it("names the file and the lines, and holds them as they stand", () => {
    expect(askAbout(lines, " why? ")).toBe("About lines 3 to 4 of the workspace's `promptgym/skill/CLAUDE.md`:\n\n```markdown\na\nb\n```\n\nwhy?");
  });
  it("is not ended by a fence in the text", () => {
    const said = askAbout({ ...lines, to: 3, text: "```js\nx\n```" }, "?");
    expect(said).toContain("line 3 of");
    expect(said).toContain("````markdown\n```js\nx\n```\n````");
  });
});

describe("the steps of a course", () => {
  it("are parted, with what stands before and after them", () => {
    const page = "# Bread — the steps\n\n## What you do\n\n### Step 1\n\nMix.\n\n### Step 2\n\nBake.\n\n## You are finished\n\nEat.\n";
    expect(partSteps(page)).toEqual({ before: "# Bread — the steps\n\n## What you do", steps: ["Mix.", "Bake."], after: "## You are finished\n\nEat." });
  });
  it("are not parted by a heading within a code block", () => {
    expect(partSteps("### Step 1\n\n```\n### Step 2\n# a comment\n```\nthen").steps).toEqual(["```\n### Step 2\n# a comment\n```\nthen"]);
  });
  it("may be none", () => expect(partSteps("only words")).toEqual({ before: "only words", steps: [], after: "" }));
});

describe("a tool's arguments", () => {
  const tool: Tool = { name: "bake", what: "", takes: { properties: { what: { type: "string" }, minutes: { type: "integer" }, any: {} }, required: ["what"] } };
  it("are a text as written, else JSON, and none for a field left empty", () => {
    expect(argumentsOf(tool, { what: "12", minutes: "30", any: "hot" })).toEqual({ what: "12", minutes: 30, any: "hot" });
    expect(argumentsOf(tool, { what: "x", minutes: "" })).toEqual({ what: "x" });
  });
  it("say which field is wrong", () => {
    expect(() => argumentsOf(tool, {})).toThrow("what is needed");
    expect(() => argumentsOf(tool, { what: "x", minutes: "soon" })).toThrow("minutes is to be integer");
  });
});
