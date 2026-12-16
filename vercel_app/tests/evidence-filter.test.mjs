import assert from "node:assert/strict";
import test from "node:test";
import { filterEvidence } from "../lib/evidence-filter.mjs";

// Deliberately artificial records test presentation logic, not research outcomes.
const rows = Object.freeze([
  Object.freeze({ id: "C00", dataset: "Example LiDAR", scope: "recorded replay", remaining_gate: "physical return absent", archive_independently_reviewed_for_this_run: true }),
  Object.freeze({ id: "C01", dataset: "Example camera", scope: "offline replay", remaining_gate: "external confirmation absent", archive_independently_reviewed_for_this_run: false }),
  Object.freeze({ id: "C02", dataset: "Example LiDAR", scope: "offline replay", remaining_gate: "calibration absent" }),
]);

test("empty search retains all records in source order without mutation", () => {
  const result = filterEvidence(rows, " \t ");
  assert.deepEqual(result, rows);
  assert.notEqual(result, rows);
  assert.equal(result[0], rows[0]);
});
test("case-insensitive search covers ID, dataset, scope and remaining gate", () => {
  for (const query of ["c00", "LIDAR recorded", "physical return"]) {
    assert.deepEqual(filterEvidence(rows, query).map((row) => row.id), ["C00"]);
  }
});
test("all search terms must match, even across fields", () => {
  assert.deepEqual(filterEvidence(rows, "  LiDAR  offline ").map((row) => row.id), ["C02"]);
  assert.deepEqual(filterEvidence(rows, "camera physical"), []);
});
test("only explicit true counts as independently reviewed for this archived run", () => {
  assert.deepEqual(filterEvidence(rows, "", "reviewed").map((row) => row.id), ["C00"]);
  assert.deepEqual(filterEvidence(rows, "", "not-marked").map((row) => row.id), ["C01", "C02"]);
});
test("review filter combines with search without changing evidence flags", () => {
  assert.deepEqual(filterEvidence(rows, "lidar", "not-marked").map((row) => row.id), ["C02"]);
  assert.equal(rows[2].archive_independently_reviewed_for_this_run, undefined);
});
test("no matches and an empty catalogue return empty arrays", () => {
  assert.deepEqual(filterEvidence(rows, "missing dataset"), []);
  assert.deepEqual(filterEvidence([], "", "reviewed"), []);
});
