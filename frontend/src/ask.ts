/** ask — one request to the server: with a body a POST, else a GET. What it refuses is thrown in its own words, with the status. */
export async function ask<T>(url: string, body?: unknown): Promise<T> {
  const r = await fetch(url, body === undefined ? undefined : {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const answer = await r.json().catch(() => ({}));
  if (r.ok) return answer as T;
  const why = typeof answer?.detail === "string" ? answer.detail : `the server refused this (${r.status})`;
  throw Object.assign(new Error(why), { status: r.status });
}
