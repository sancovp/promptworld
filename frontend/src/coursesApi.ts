/** coursesApi — the tome's frameworks a person can follow (server/courses.py): each a story, how it works, and its steps. */
import { ask } from "./ask";

export type Part = "story" | "how" | "steps";

export interface Course {
  name: string; // its skill's
  title: string;
  what_for: string;
  parts: Part[];
}

export interface WholeCourse extends Omit<Course, "parts"> {
  parts: Partial<Record<Part, string>>;
}

/** The courses, and why there are none where there is no tome. */
export const listCourses = () => ask<{ courses: Course[]; none?: string }>("/api/courses");
export const getCourse = (name: string) => ask<WholeCourse>(`/api/courses/${encodeURIComponent(name)}`);

/** The page of steps parted: what stands before the first, each step's text, and what follows the last. A heading within a code
 *  block parts nothing. */
export function partSteps(page: string): { before: string; steps: string[]; after: string } {
  const parts: { before: string[]; steps: string[][]; after: string[] } = { before: [], steps: [], after: [] };
  let into = parts.before;
  let fence = "";
  for (const line of page.split("\n")) {
    const mark = /^ {0,3}(`{3,}|~{3,})/.exec(line)?.[1] ?? "";
    if (fence) {
      if (mark && mark[0] === fence[0] && mark.length >= fence.length && line.trim() === mark) fence = "";
    } else if (mark) fence = mark;
    else if (/^### Step \d+\s*$/.test(line)) {
      parts.steps.push((into = []));
      continue;
    } else if (parts.steps.length && /^#{1,2} /.test(line)) into = parts.after;
    into.push(line);
  }
  const text = (lines: string[]) => lines.join("\n").trim();
  return { before: text(parts.before), steps: parts.steps.map(text), after: text(parts.after) };
}
