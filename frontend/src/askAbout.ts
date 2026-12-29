/** askAbout — what an agent is asked about lines selected in the editor: the file, the lines as they stand there, the question. */
export interface Selected {
  path: string; // from the workspace's folder
  from: number;
  to: number;
  text: string;
  language: string;
}

export function askAbout(s: Selected, question: string): string {
  const longest = Math.max(0, ...(s.text.match(/`+/g) ?? []).map((run) => run.length)); // so that no fence in the text ends it
  const fence = "`".repeat(Math.max(3, longest + 1));
  const lines = s.from === s.to ? `line ${s.from}` : `lines ${s.from} to ${s.to}`;
  return `About ${lines} of the workspace's \`${s.path}\`:\n\n${fence}${s.language}\n${s.text}\n${fence}\n\n${question.trim()}`;
}
