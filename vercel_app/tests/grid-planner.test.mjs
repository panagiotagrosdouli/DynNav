import test from "node:test";
import assert from "node:assert/strict";
import { findPath } from "../lib/grid-planner.mjs";

const initial = [12, 13, 14, 24, 34, 44, 54, 55, 56, 67, 77, 78, 79];

function verifyPath(size, obstacles, path, start = 0, goal = size * size - 1) {
  assert.equal(path[0], start);
  assert.equal(path.at(-1), goal);
  assert.equal(new Set(path).size, path.length);
  for (const [i, cell] of path.entries()) {
    assert.ok(cell >= 0 && cell < size * size);
    assert.ok(!obstacles.includes(cell), "path intersects an obstacle");
    if (i > 0) {
      const prior = path[i - 1];
      assert.equal(Math.abs(Math.floor(cell / size) - Math.floor(prior / size)) +
        Math.abs(cell % size - prior % size), 1);
    }
  }
}

function bfsDistance(size, obstacles) {
  const goal = size * size - 1;
  const blocked = new Set(obstacles);
  if (blocked.has(0) || blocked.has(goal)) return Infinity;
  const queue = [[0, 0]];
  const seen = new Set([0]);
  for (let i = 0; i < queue.length; i++) {
    const [cell, distance] = queue[i];
    if (cell === goal) return distance;
    for (let next = 0; next <= goal; next++) {
      if (seen.has(next) || blocked.has(next)) continue;
      const delta = Math.abs(Math.floor(cell / size) - Math.floor(next / size)) +
        Math.abs(cell % size - next % size);
      if (delta !== 1) continue;
      seen.add(next);
      queue.push([next, distance + 1]);
    }
  }
  return Infinity;
}

test("initial route and repeated obstacle injection never cross obstacles", () => {
  const obstacles = [...initial];
  for (let i = 0; i < 10; i++) {
    const path = findPath(10, obstacles);
    if (!path.length) {
      assert.equal(bfsDistance(10, obstacles), Infinity);
      break;
    }
    verifyPath(10, obstacles, path);
    assert.equal(path.length - 1, bfsDistance(10, obstacles));
    obstacles.push(path[1]);
  }
});

test("disconnection, removal, invalid endpoints and one-cell grids", () => {
  assert.deepEqual(findPath(3, [1, 3]), []);
  verifyPath(3, [3], findPath(3, [3]));
  assert.deepEqual(findPath(3, [0]), []);
  assert.deepEqual(findPath(3, [8]), []);
  assert.deepEqual(findPath(3, [], -1), []);
  assert.deepEqual(findPath(1, []), [0]);
  assert.throws(() => findPath(0, []), RangeError);
});

test("A* agrees with independent BFS on every 3x3 obstacle mask", () => {
  for (let mask = 0; mask < 128; mask++) {
    const obstacles = Array.from({length: 7}, (_, i) => i + 1)
      .filter((_, i) => (mask & (1 << i)) !== 0);
    const expected = bfsDistance(3, obstacles);
    const path = findPath(3, obstacles);
    if (expected === Infinity) assert.deepEqual(path, []);
    else {
      verifyPath(3, obstacles, path);
      assert.equal(path.length - 1, expected);
    }
  }
});

test("invalid obstacle indices are rejected instead of silently ignored", () => {
  for (const cell of [-1, 9, 1.5, NaN, Infinity, "1"]) {
    assert.throws(() => findPath(3, [cell]), RangeError);
  }
  assert.deepEqual(findPath(3, [1, 1]), findPath(3, [1]));
});

test("non-default endpoints and zero-step routes", () => {
  verifyPath(3, [4], findPath(3, [4], 8, 0), 8, 0);
  assert.deepEqual(findPath(3, [], 4, 4), [4]);
  assert.deepEqual(findPath(3, [4], 4, 4), []);
});
