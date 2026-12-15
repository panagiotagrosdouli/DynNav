"""Four-connected free cells bordering unobserved occupancy cells."""

import numpy as np


def neighbors(cell, width, height):
    x, y = cell
    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        if 0 <= nx < width and 0 <= ny < height:
            yield nx, ny


def find_frontiers(occupancy, coverage):
    occupancy = np.asarray(occupancy)
    coverage = np.asarray(coverage)
    if occupancy.ndim != 2 or occupancy.shape != coverage.shape:
        raise ValueError("occupancy and coverage must have matching 2-D shapes")
    height, width = occupancy.shape
    frontiers = []
    for y, x in np.argwhere((occupancy == 0) & (coverage == 0)):
        cell = int(x), int(y)
        if any(occupancy[ny, nx] == -1 for nx, ny in neighbors(cell, width, height)):
            frontiers.append(cell)
    return frontiers
