"""Conservative frontier approach selection for live occupancy grids.

Pure Python reference baseline; no motion commands or ground truth.
Coordinates are (column, row). Unknown and occupied cells are nonfree.
"""
from collections import deque
from math import ceil, isfinite


def select_goal(grid, start, resolution, clearance, excluded=()):
    """Return a reachable free approach cell or None.

    clearance is the required robot radius plus safety margin in metres.
    Frontier approaches must have a nearby unknown cell, but their entire
    conservative square clearance neighbourhood must be observed free.
    """
    if not isfinite(resolution) or resolution <= 0:
        raise ValueError("resolution must be positive and finite")
    if not isfinite(clearance) or clearance < 0:
        raise ValueError("clearance must be nonnegative and finite")
    h = len(grid)
    w = len(grid[0]) if h else 0
    if not w or any(len(row) != w for row in grid):
        raise ValueError("grid must be nonempty and rectangular")
    radius = ceil(clearance / resolution)
    blocked = set(excluded)

    def safe(x, y):
        return (radius <= x < w-radius and radius <= y < h-radius
                and all(grid[j][i] == 0
                        for j in range(y-radius, y+radius+1)
                        for i in range(x-radius, x+radius+1)))

    def frontier(x, y):
        reach = radius + 1
        return any(grid[j][i] == -1
                   for j in range(max(0, y-reach), min(h, y+reach+1))
                   for i in range(max(0, x-reach), min(w, x+reach+1)))

    if not safe(*start):
        return None
    queue = deque([start])
    seen = {start}
    while queue:
        x, y = queue.popleft()
        if (x, y) != start and (x, y) not in blocked and frontier(x, y):
            return x, y
        for cell in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
            if cell not in seen and safe(*cell):
                seen.add(cell)
                queue.append(cell)
    return None
