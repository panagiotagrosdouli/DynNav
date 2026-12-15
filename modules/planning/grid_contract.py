"""Shared conservative point-grid contract: coordinates (x, y), zero is free."""
import math

import numpy as np

from dynnav.planners.astar import astar
from dynnav.planners.grid_map import GridMap


def free(grid, cell):
    x, y = cell
    h, w = grid.shape
    return 0 <= x < w and 0 <= y < h and grid[y, x] == 0


def plan_astar(grid, start, goal):
    grid = np.asarray(grid)
    if grid.ndim != 2 or not grid.size:
        raise ValueError("occupancy must be a non-empty 2-D grid")
    start, goal = tuple(start), tuple(goal)
    if not free(grid, start) or not free(grid, goal):
        return None
    obstacles = ((int(x), int(y)) for y, x in np.argwhere(grid != 0))
    model = GridMap.from_obstacles(grid.shape[1], grid.shape[0], obstacles)
    result = astar(model, start, goal)
    return result.path if result.success else None


def segment_free(grid, a, b):
    """Check all intersected cells, including both sides at a corner crossing."""
    if not free(grid, a) or not free(grid, b):
        return False
    x, y = a
    gx, gy = b
    dx, dy = abs(gx-x), abs(gy-y)
    sx = 1 if gx > x else -1
    sy = 1 if gy > y else -1
    ix = iy = 0
    while ix < dx or iy < dy:
        lhs, rhs = (1 + 2*ix)*dy, (1 + 2*iy)*dx
        if lhs == rhs:
            if not free(grid, (x+sx, y)) or not free(grid, (x, y+sy)):
                return False
            x, y = x+sx, y+sy
            ix, iy = ix+1, iy+1
        elif lhs < rhs:
            x += sx
            ix += 1
        else:
            y += sy
            iy += 1
        if not free(grid, (x, y)):
            return False
    return True


def steer(a, b, step):
    if not math.isfinite(step) or step <= 0:
        raise ValueError("step must be finite and positive")
    delta = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    distance = np.linalg.norm(delta)
    if distance <= step:
        return tuple(b)
    return tuple(int(v) for v in np.rint(np.asarray(a) + delta*step/distance))


def reconstruct(parent, goal):
    if goal not in parent:
        return None
    path = []
    seen = set()
    while goal is not None:
        if goal in seen:
            raise RuntimeError("cycle in planner parents")
        seen.add(goal)
        path.append(goal)
        goal = parent[goal]
    return path[::-1]
