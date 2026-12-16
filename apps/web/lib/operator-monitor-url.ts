/** Explicit local operator links only. No credentials or automatic requests. */
export function operatorUrl(value: string | undefined): string | null {
  try {
    const url = new URL(value ?? "");
    return url.protocol === "http:" && url.hostname === "127.0.0.1" && url.port && url.pathname === "/" && !url.search && !url.hash && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}
