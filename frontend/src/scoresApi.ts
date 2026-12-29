/** scoresApi — what a craft's judge gave the things the craft made (server/scores.py), a number asked for, and the judge's own trial. */
import { ask } from "./ask";

export interface Given {
  sum: number;
  of: number;
  sums: number[]; // of each reading; `sum` is the middle one
  at: string;
  answers: Record<string, { points: number; words: string; why: string }>;
}

export interface Scored {
  path: string;
  numbers: Given[]; // the newest first
  other: "" | "thing" | "judge"; // which of the two is another since the newest number was given
  why: string; // why it cannot be read, where it cannot
}

export interface Judge {
  alias: string;
  holds: boolean;
  why: string; // why it may not be used, where it may not
  questions: Record<string, string>;
  turns: number; // that a trial takes at least; none where there is no judge to try
  trial: { at: string; of: number; sums: Record<string, number[]>; model: string; flat?: number[] } | null; // `flat`: questions that gave every thing the same
  at_work: { done: number; of: number } | null;
  things: Scored[];
}

const at = (alias: string) => `/api/scores/${encodeURIComponent(alias)}`;
export const getJudge = (alias: string) => ask<Judge>(at(alias));
export const scoreThing = (alias: string, path: string) => ask<Given>(at(alias), { path });
export const tryJudge = (alias: string) => ask<{ turns: number }>(`${at(alias)}/trial`, {});
