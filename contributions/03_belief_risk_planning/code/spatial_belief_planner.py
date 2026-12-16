"""Pareto-label A* for spatially varying additive covariance trace.

A reference for the declared model, not an estimator of real collision risk.
"""

import heapq
import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Label:
    cell: tuple[int, int]
    cost: float
    trace: float
    parent: int | None


def spatial_belief_astar(grid, start, goal, noise_trace, *, initial_trace=0.02,
                         uncertainty_weight=1.0):
    """Minimize sum of 1 + weight * post-step trace on a four-neighbor grid.

    noise_trace[y,x] = tr(Q) for entering that cell, Q positive semidefinite.
    No measurement update or covariance-dependent collision model is assumed.
    Retain nondominated (accumulated cost, trace) labels per cell.
    """
    grid, noise = np.asarray(grid), np.asarray(noise_trace, dtype=float)
    if grid.ndim != 2 or noise.shape != grid.shape or not np.isin(grid, [0, 1]).all():
        raise ValueError("expected a binary 2-D grid and matching noise field")
    if not np.isfinite(noise).all() or (noise < 0).any():
        raise ValueError("noise traces must be finite and nonnegative")
    if any(not math.isfinite(v) or v < 0 for v in (initial_trace, uncertainty_weight)):
        raise ValueError("initial trace and weight must be finite and nonnegative")
    height, width = grid.shape

    def free(cell):
        x, y = cell
        return 0 <= x < width and 0 <= y < height and grid[y, x] == 0

    def heuristic(cell):
        return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])

    if not free(start) or not free(goal):
        raise ValueError("start and goal must be free")
    labels = [Label(start, 0.0, float(initial_trace), None)]
    active = {start: [0]}
    queue = [(heuristic(start), 0)]
    expanded = 0
    while queue:
        _, index = heapq.heappop(queue)
        current = labels[index]
        if index not in active[current.cell]:
            continue
        expanded += 1
        if current.cell == goal:
            path, traces = [], []
            cursor = index
            while cursor is not None:
                label = labels[cursor]
                path.append(label.cell)
                traces.append(label.trace)
                cursor = label.parent
            return dict(found=True, path=path[::-1], traces=traces[::-1],
                        cost=current.cost, expansions=expanded, labels=len(labels))
        x, y = current.cell
        for nxt in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if not free(nxt):
                continue
            trace = current.trace + float(noise[nxt[1], nxt[0]])
            cost = current.cost + 1.0 + uncertainty_weight * trace
            if not math.isfinite(cost) or not math.isfinite(trace):
                raise OverflowError("nonfinite propagated trace or cost")
            peers = active.setdefault(nxt, [])
            if any(labels[i].cost <= cost and labels[i].trace <= trace for i in peers):
                continue
            peers[:] = [i for i in peers if not (cost <= labels[i].cost and trace <= labels[i].trace)]
            new = len(labels)
            labels.append(Label(nxt, cost, trace, index))
            peers.append(new)
            heapq.heappush(queue, (cost + heuristic(nxt), new))
    return dict(found=False, path=None, traces=[], cost=math.inf,
                expansions=expanded, labels=len(labels))
