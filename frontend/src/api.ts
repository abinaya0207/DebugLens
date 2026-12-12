import { z } from "zod";
import type { Finding } from "./types";
export const credentials = z.object({
  email: z.email(),
  password: z.string().min(12, "Use at least 12 characters").max(128),
});
export const source = z
  .string()
  .refine(
    (v) =>
      v.trim() &&
      !v.includes("\0") &&
      new TextEncoder().encode(v).length <= 32000 &&
      v.split("\n").length <= 1200,
    "Use 1–32,000 bytes and at most 1,200 lines.",
  );
const origin = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");
export async function api<T>(
  path: string,
  token?: string,
  body?: unknown,
  method = body ? "POST" : "GET",
): Promise<T> {
  const response = await fetch(origin + "/api/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(105000),
  });
  if (response.status === 401 && token)
    window.dispatchEvent(new Event("session-expired"));
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok || !data)
    throw new Error(
      data?.detail || "API unavailable. Check the backend connection.",
    );
  return data;
}
export function download(name: string, content: string) {
  const url = URL.createObjectURL(
    new Blob([content], { type: "text/plain;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function compare(before: Finding[], after: Finding[]) {
  const pool = [...after],
    resolved: Finding[] = [],
    remaining: Finding[] = [];
  before.forEach((f) => {
    const i = pool.findIndex((g) => g.rule === f.rule && g.title === f.title);
    if (i === -1) resolved.push(f);
    else remaining.push(...pool.splice(i, 1));
  });
  return { resolved, remaining, introduced: pool };
}
