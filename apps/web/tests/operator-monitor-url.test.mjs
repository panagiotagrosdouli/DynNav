import assert from "node:assert/strict";
import test from "node:test";
import { operatorUrl } from "../lib/operator-monitor-url.ts";

test("explicit numeric loopback operator link", () => {
  assert.equal(operatorUrl("http://127.0.0.1:8766"), "http://127.0.0.1:8766/");
});
test("no implicit local link or public service", () => {
  for (const value of [undefined, "", "http://127.0.0.1/", "https://example.com:8766/", "http://localhost:8766/", "http://127.0.0.1.example.com:8766/"]) assert.equal(operatorUrl(value), null);
});
test("no credentials, query, fragments or administrative path", () => {
  for (const value of ["http://user:pass@127.0.0.1:8766/", "http://127.0.0.1:8766/?token=abc", "http://127.0.0.1:8766/#token", "http://127.0.0.1:8766/admin"]) assert.equal(operatorUrl(value), null);
});
