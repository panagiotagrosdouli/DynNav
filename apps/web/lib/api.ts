export const API_URL = (process.env.NEXT_PUBLIC_DYNNAV_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) {
        const messages = body.detail.map((item) => {
          if (item && typeof item === "object" && "msg" in item) return String(item.msg);
          return "Invalid field";
        });
        if (messages.length) detail = messages.join("; ");
      }
    } catch {
      // Keep the HTTP status when the response is not JSON.
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}
