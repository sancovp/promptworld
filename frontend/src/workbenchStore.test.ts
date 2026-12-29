import { beforeEach, describe, expect, it } from "vitest";
import * as wb from "./workbenchStore";

describe("what a person writes in the workbench is not lost unseen", () => {
  beforeEach(() => {
    for (const t of wb.getWorkbench().tabs) wb.closed(t.path);
    wb.opened("a/x.md", "one");
    wb.opened("a/y.md", "two");
  });

  it("knows a changed file, and one brought back to what it was", () => {
    wb.edited("a/x.md", "one more");
    expect(wb.unsavedWithin("a").map((t) => t.path)).toEqual(["a/x.md"]);
    wb.edited("a/x.md", "one");
    expect(wb.unsavedWithin("a")).toEqual([]);
  });

  it("keeps the text typed while a save was on its way", () => {
    wb.edited("a/x.md", "saved");
    wb.edited("a/x.md", "saved, and more");
    wb.wrote("a/x.md", "saved");
    expect(wb.getTab("a/x.md")).toMatchObject({ content: "saved, and more", saved: "saved" });
    wb.foundOnDisk("a/x.md", "saved"); // its own save, told by the server
    expect(wb.getTab("a/x.md")!.outside).toBe(false);
  });

  it("takes up what another wrote only where nothing is being edited, and says so elsewhere", () => {
    wb.edited("a/x.md", "mine");
    wb.foundOnDisk("a/x.md", "theirs");
    wb.foundOnDisk("a/y.md", "theirs");
    expect(wb.getTab("a/x.md")).toMatchObject({ content: "mine", outside: true });
    expect(wb.getTab("a/y.md")).toMatchObject({ content: "theirs", outside: false });
  });

  it("follows a folder that is moved or deleted, and no other of a like name", () => {
    wb.opened("ab/z.md", "");
    wb.activate("a/x.md");
    wb.moved("a", "b");
    expect(wb.getWorkbench()).toMatchObject({ active: "b/x.md", tabs: [{ path: "b/x.md" }, { path: "b/y.md" }, { path: "ab/z.md" }] });
    wb.closed("b");
    expect(wb.getWorkbench()).toMatchObject({ active: "ab/z.md", tabs: [{ path: "ab/z.md" }] });
  });

  it("opens a file that is open already as it stands", () => {
    wb.edited("a/x.md", "mine");
    wb.opened("a/x.md", "one");
    expect(wb.getTab("a/x.md")!.content).toBe("mine");
  });
});
