const LOCAL_API_URL = "http://127.0.0.1:8000";
const LOOPBACK_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]"]);

// A deployed static portal must not silently target the visitor's machine.
export function resolveApiUrl(configured?: string, hostname?: string): string {
  const value = configured?.trim();
  if (!value) return hostname && LOOPBACK_HOSTS.has(hostname) ? LOCAL_API_URL : "";
  try {
    const url = new URL(value);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password || url.search || url.hash) return "";
    return url.href.replace(/\/+$/, "");
  } catch {
    return "";
  }
}

export const API_URL = resolveApiUrl(
  process.env.NEXT_PUBLIC_DYNNAV_API_URL,
  typeof window === "undefined" ? undefined : window.location.hostname,
);

export function createApiClient(baseUrl: string, timeoutMs = 15_000) {
  return async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
    if (!baseUrl) throw new Error("Research API URL is not configured. Set NEXT_PUBLIC_DYNNAV_API_URL before building the portal.");
    const controller = new AbortController();
    const callerSignal = init?.signal;
    const forwardAbort = () => controller.abort(callerSignal?.reason);
    if (callerSignal?.aborted) forwardAbort();
    else callerSignal?.addEventListener("abort", forwardAbort, { once: true });
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, timeoutMs);
    try {
      const headers = new Headers(init?.headers);
      if (typeof init?.body === "string" && !headers.has("Content-Type")) {
        headers.set("Content-Type", "application/json");
      }
      const response = await fetch(`${baseUrl}${path}`, {
        ...init,
        headers,
        signal: controller.signal,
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
        } catch (error) {
          if (controller.signal.aborted) throw error;
          // Keep the HTTP status when the response is not JSON.
        }
        throw new Error(detail);
      }
      return (await response.json()) as T;
    } catch (error) {
      if (timedOut) throw new Error("Research API request timed out. Check the connection before retrying; execution may still be running on the server.");
      throw error;
    } finally {
      clearTimeout(timer);
      callerSignal?.removeEventListener("abort", forwardAbort);
    }
  };
}

export const apiRequest = createApiClient(API_URL);
