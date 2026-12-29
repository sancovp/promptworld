import { useEffect, useMemo, useState } from "react";
import { GraduationCap, MessageSquare } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { LEAD, agentLabel } from "../agents";
import { sendMessage } from "../chatStore";
import { getCourse, listCourses, partSteps, type Course, type Part, type WholeCourse } from "../coursesApi";
import { AgentWindow } from "./AgentWindow";
import { Markdown } from "./Markdown";

const NAMES: Record<Part, string> = { story: "The story", how: "How it works", steps: "The steps" };
const FILES: Record<string, Part> = { "./blog1.md": "story", "./blog2.md": "how", "./steps.md": "steps" }; // as a chapter's own links name them

const placeOf = (name: string) => `promptworld course ${name}`;

/** Which steps of a course are done, kept in this browser. */
function useDone(name: string): [number[], (n: number) => void] {
  const [done, setDone] = useState<number[]>([]);
  useEffect(() => {
    try {
      const kept = JSON.parse(localStorage.getItem(placeOf(name)) ?? "[]");
      setDone(Array.isArray(kept) ? kept : []);
    } catch {
      setDone([]);
    }
  }, [name]);
  const turn = (n: number) => {
    const next = done.includes(n) ? done.filter((d) => d !== n) : [...done, n];
    setDone(next);
    localStorage.setItem(placeOf(name), JSON.stringify(next));
  };
  return [done, turn];
}

function Steps({ course, text }: { course: WholeCourse; text: string }) {
  const { before, steps, after } = useMemo(() => partSteps(text), [text]);
  const [done, turn] = useDone(course.name);
  return (
    <>
      <Markdown text={before} />
      {steps.map((step, i) => (
        <section key={i} className={cn("course-step", done.includes(i) && "done")}>
          <header>
            <label><input type="checkbox" checked={done.includes(i)} onChange={() => turn(i)} /> Step {i + 1} of {steps.length}</label>
            <Button size="sm" variant="outline" onClick={() => void sendMessage(LEAD,
              `I am following the course "${course.title}" (the skill ${course.name} of the tome). This is its step ${i + 1} of ${steps.length}:\n\n${step}\n\nDo it with me: say what I do and what you do, then begin.`)}>
              <MessageSquare className="mr-1 h-3 w-3" />Do this with {agentLabel(LEAD)}
            </Button>
          </header>
          <Markdown text={step} />
        </section>
      ))}
      {after && <Markdown text={after} />}
    </>
  );
}

/** COURSES page — a framework of the tome read and followed: its story, how it works and its steps, beside the lead, whose tome
 *  holds the framework's skill, so that what is taught is done at once. */
export function CoursesPage() {
  const [courses, setCourses] = useState<Course[] | null>(null);
  const [none, setNone] = useState("");
  const [open, setOpen] = useState("");
  const [course, setCourse] = useState<WholeCourse | null>(null);
  const [part, setPart] = useState<Part>("story");

  useEffect(() => {
    listCourses().then((said) => {
      setCourses(said.courses);
      setNone(said.none ?? "");
      setOpen(said.courses[0]?.name ?? "");
    }).catch((e) => {
      setCourses([]);
      setNone(e.message);
    });
  }, []);

  useEffect(() => {
    if (!open) return;
    let over = false;
    getCourse(open).then((c) => {
      if (over) return;
      setCourse(c);
      setPart((Object.keys(NAMES) as Part[]).find((p) => c.parts[p]) ?? "story");
    }).catch((e) => !over && setNone(e.message));
    return () => {
      over = true;
    };
  }, [open]);

  const text = course?.parts[part] ?? "";
  return (
    <div className="page page-split">
      <aside className="course-list">
        {(courses ?? []).map((c) => (
          <button key={c.name} className={cn("course-card", c.name === open && "active")} onClick={() => setOpen(c.name)} title={c.what_for}>
            <b>{c.title}</b>
            <span>{c.what_for}</span>
          </button>
        ))}
      </aside>
      <section className="course-page">
        {course ? (
          <>
            <div className="beside-tabs" role="tablist">
              {(Object.keys(NAMES) as Part[]).filter((p) => course.parts[p]).map((p) => (
                <button key={p} role="tab" aria-selected={p === part} className={cn("beside-tab", p === part && "active")} onClick={() => setPart(p)}>{NAMES[p]}</button>
              ))}
            </div>
            <div className="course-text" key={`${course.name} ${part}`}>
              {part === "steps"
                ? <Steps course={course} text={text} />
                : <Markdown text={text} within={(href) => (course.parts[FILES[href]] ? () => setPart(FILES[href]) : null)} />}
            </div>
          </>
        ) : (
          <div className="course-none">
            <GraduationCap size={56} strokeWidth={1} />
            <p>{courses === null ? "Reading the tome…" : "The tome holds no course yet. A framework written up with SkillTome's chapter, and folded into the tome, is one."}</p>
            {none && <p className="panel-note">{none}</p>}
          </div>
        )}
      </section>
      <section className="page-chat course-chat">
        <AgentWindow alias={LEAD} />
      </section>
    </div>
  );
}
