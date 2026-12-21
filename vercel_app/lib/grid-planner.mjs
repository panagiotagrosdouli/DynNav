/** Unit-cost, four-connected A* for the synthetic browser demo.
 * Returns both endpoints, or [] if no route exists.
 * @param {number} size
 * @param {Iterable<number>} obstacles
 * @param {number} [start]
 * @param {number} [goal]
 * @returns {number[]}
 */
export function findPath(size, obstacles, start = 0, goal = size * size - 1) {
  if (!Number.isSafeInteger(size) || size < 1 || !Number.isSafeInteger(size * size)) {
    throw new RangeError("Grid size must be a positive safe integer");
  }
  const total = size * size;
  const valid = (cell) => Number.isInteger(cell) && cell >= 0 && cell < total;
  const blocked = new Set(obstacles);
  for (const cell of blocked) {
    if (!valid(cell)) throw new RangeError("Obstacle cell must be a valid grid index");
  }
  if (!valid(start) || !valid(goal) || blocked.has(start) || blocked.has(goal)) return [];
  const heuristic = (cell) =>
    Math.abs(Math.floor(cell / size) - Math.floor(goal / size)) +
    Math.abs(cell % size - goal % size);
  const open = new Set([start]);
  const cost = new Map([[start, 0]]);
  const previous = new Map();
  while (open.size) {
    let current = start;
    let best = Infinity;
    for (const cell of open) {
      const score = cost.get(cell) + heuristic(cell);
      if (score < best) {
        current = cell;
        best = score;
      }
    }
    if (current === goal) {
      const path = [current];
      while (previous.has(current)) {
        current = previous.get(current);
        path.push(current);
      }
      return path.reverse();
    }
    open.delete(current);
    const neighbors = [];
    if (current % size > 0) neighbors.push(current - 1);
    if (current % size < size - 1) neighbors.push(current + 1);
    if (current >= size) neighbors.push(current - size);
    if (current + size < total) neighbors.push(current + size);
    for (const next of neighbors) {
      if (blocked.has(next)) continue;
      const nextCost = cost.get(current) + 1;
      if (nextCost >= (cost.get(next) ?? Infinity)) continue;
      cost.set(next, nextCost);
      previous.set(next, current);
      open.add(next);
    }
  }
  return [];
}
