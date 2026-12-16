// Synthetic fixtures; never counted as authentic-data measurements.
const test = require("node:test");
const assert = require("node:assert/strict");
const {analyze} = require("../experiments/eval_mrclam_ranges.cjs");
const mapping = "1 11\n2 12\n3 13\n4 14\n5 15";
function fixture() {
  return [mapping, ...Array.from({length:5}, (_, i) => {
    const target = 11 + (i + 1) % 5;
    return `0 ${target} 2 0\n1 ${target} 3 0\n2 ${target} 4 0`;
  })];
}
test("invalid boundary rows do not shift chronological split", () => {
  const inputs = fixture();
  inputs[1] = "-100 12 -1 0\n" + inputs[1] + "\n100 12 -1 0";
  const report = analyze(inputs);
  assert.equal(report.split_s, 1);
  assert.equal(report.per_robot[0].invalid, 2);
  assert.equal(report.inter_robot_rows, 15);
  assert.equal(report.scored_rows, 10);
});
test("duplicate barcode mapping fails closed", () => {
  const inputs = fixture();
  inputs[0] += "\n6 11";
  assert.throws(() => analyze(inputs), /duplicate barcode/);
});
test("empty robot log rejected", () => {
  const inputs = fixture();
  inputs[1] = "";
  assert.throws(() => analyze(inputs), /No valid measurements/);
});
test("no inter-robot observations cannot yield an infinite minimum", () => {
  const inputs = [mapping, ...Array.from({length:5}, (_, i) => `0 ${11+i} 2 0\n1 ${11+i} 2 0`)];
  assert.throws(() => analyze(inputs), /No inter-robot measurements/);
});
