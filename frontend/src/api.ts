import type { Link, Stats, Summary } from "./types";

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

/** FastAPI sends errors as {detail: "text"} or, for bad input, {detail: [{msg: "..."}]}. */
function messageFrom(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return "Check what you entered and try again";
  return "Something went wrong. Try again";
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(messageFrom(data.detail), res.status);
  return data as T;
}

const send = (method: string, body?: unknown): RequestInit => ({
  method,
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  me: () => request<{ username: string }>("/api/me"),
  logout: () => request<void>("/api/logout", send("POST")),
  ceremonyStart: (kind: "register" | "login", username: string) =>
    request<{ flow_id: string; options: unknown }>(`/api/${kind}/options`, send("POST", { username })),
  ceremonyFinish: (kind: "register" | "login", flow_id: string, credential: unknown) =>
    request<{ username: string }>(`/api/${kind}/verify`, send("POST", { flow_id, credential })),

  summary: () => request<Summary>("/api/summary"),
  links: (q: string) => request<{ items: Link[]; total: number }>(`/api/links?q=${encodeURIComponent(q)}`),
  link: (id: number) => request<Link>(`/api/links/${id}`),
  createLink: (body: { url: string; alias?: string; expires_in_days?: number }) =>
    request<Link>("/api/links", send("POST", body)),
  updateLink: (id: number, url: string) => request<Link>(`/api/links/${id}`, send("PATCH", { url })),
  deleteLink: (id: number) => request<void>(`/api/links/${id}`, send("DELETE")),
  stats: (id: number, days: number) => request<Stats>(`/api/links/${id}/stats?days=${days}`),
};
