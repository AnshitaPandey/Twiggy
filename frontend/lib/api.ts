export const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Line = { dish_id: string; name: string; quantity: number; line_total: number; blocked_reason?: string | null };
export type Cart = { restaurant_name: string | null; items: Line[]; total: number; eta_minutes: number | null; warnings: string[] };
export type Order = {
  order_id: string; status: string; restaurant_name: string; total: number; eta_minutes: number;
  can_cancel: boolean; timeline: { status: string; at: string }[];
};

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

export async function request(path: string, token: string | null, method = "GET", body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const detail = Array.isArray(data.detail) ? data.detail.map((d: { msg: string }) => d.msg).join(", ") : data.detail;
    throw new ApiError(data.message ?? detail ?? "Request failed", res.status);
  }
  return res;
}

export type ChatEvent = {
  type: string; session_id?: string; name?: string; text?: string; message?: string; summary?: string; ok?: boolean;
};

export async function streamChat(token: string, message: string, sessionId: string | null, veg: boolean, onEvent: (e: ChatEvent) => void) {
  const res = await request("/api/genie/chat", token, "POST", { message, session_id: sessionId, veg_only: veg });
  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop()!;
    for (const part of parts) if (part.startsWith("data: ")) onEvent(JSON.parse(part.slice(6)));
  }
}