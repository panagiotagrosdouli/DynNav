import assert from "node:assert/strict";
import { createServer } from "node:http";
import { after, before, test } from "node:test";
import { createApiClient, resolveApiUrl } from "../lib/api.ts";

let server;
let base;
before(async () => {
  server = createServer((req, res) => {
    const json = (status, data) => {
      res.writeHead(status, { "Content-Type": "application/json" });
      res.end(JSON.stringify(data));
    };
    if (req.url === "/slow") {
      const timer = setTimeout(() => json(200, { ok: true }), 2_000);
      res.on("close", () => clearTimeout(timer));
    } else if (req.url === "/slow-body") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.write('{"ok":');
      const timer = setTimeout(() => res.end("true}"), 2_000);
      res.on("close", () => clearTimeout(timer));
    } else if (req.url === "/invalid") {
      json(422, { detail: [{ msg: "Invalid seed" }, { msg: "Invalid weight" }] });
    } else if (req.url === "/error") {
      res.writeHead(503);
      res.end("offline");
    } else {
      json(200, { method: req.method, contentType: req.headers["content-type"] ?? null, custom: req.headers["x-test"] ?? null });
    }
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  base = `http://127.0.0.1:${server.address().port}`;
});
after(async () => {
  server.closeAllConnections();
  await new Promise(resolve => server.close(resolve));
});

test("public hosts require explicit configuration; local development keeps its fallback", () => {
  assert.equal(resolveApiUrl(undefined, "dyn-nav.vercel.app"), "");
  assert.equal(resolveApiUrl(undefined, undefined), "");
  assert.equal(resolveApiUrl(undefined, "localhost"), "http://127.0.0.1:8000");
  assert.equal(resolveApiUrl(undefined, "127.0.0.1"), "http://127.0.0.1:8000");
  assert.equal(resolveApiUrl(" https://example.com/api/ ", "public.example"), "https://example.com/api");
  for (const bad of ["javascript:alert(1)", "relative/path", "https://user:pass@example.com", "https://example.com?secret=x", "https://example.com/#fragment"]) assert.equal(resolveApiUrl(bad, "localhost"), "");
});
test("unconfigured client fails before performing a request", async () => {
  await assert.rejects(createApiClient("")("/v1/system"), /not configured/);
});
test("GET sends no unnecessary JSON header; explicit headers survive", async () => {
  const result = await createApiClient(base)("/echo", { headers: new Headers({ "X-Test": "kept" }) });
  assert.deepEqual(result, { method: "GET", contentType: null, custom: "kept" });
});
test("JSON POST sets content type without overriding caller headers", async () => {
  const request = createApiClient(base);
  assert.equal((await request("/echo", { method: "POST", body: "{}" })).contentType, "application/json");
  assert.equal((await request("/echo", { method: "POST", body: "data", headers: { "Content-Type": "text/plain" } })).contentType, "text/plain");
});
test("retains structured validation messages and non-JSON HTTP status", async () => {
  const request = createApiClient(base);
  await assert.rejects(request("/invalid"), /Invalid seed; Invalid weight/);
  await assert.rejects(request("/error"), /503/);
});
test("timeout covers both headers and body consumption", async () => {
  const request = createApiClient(base, 100);
  await assert.rejects(request("/slow"), /timed out/);
  await assert.rejects(request("/slow-body"), /timed out/);
});
test("caller cancellation is preserved and is not reported as timeout", async () => {
  const controller = new AbortController();
  const request = createApiClient(base, 2_000);
  const pending = request("/slow", { signal: controller.signal });
  controller.abort(new Error("user cancelled"));
  await assert.rejects(pending, /user cancelled/);
  await assert.rejects(request("/echo", { signal: controller.signal }), /user cancelled/);
});
