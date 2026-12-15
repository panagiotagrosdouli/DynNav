"""Coverage tracking in a planar ROS occupancy-grid coordinate system."""

import math

import numpy as np


class CoverageGrid:
    def __init__(self, width, height, resolution, origin_x=0.0, origin_y=0.0, yaw=0.0):
        if width <= 0 or height <= 0:
            raise ValueError("grid dimensions must be positive")
        if not math.isfinite(resolution) or resolution <= 0:
            raise ValueError("resolution must be finite and positive")
        if not all(math.isfinite(v) for v in (origin_x, origin_y, yaw)):
            raise ValueError("map origin must be finite")
        self.resolution = resolution
        self.origin_x = origin_x
        self.origin_y = origin_y
        self.yaw = yaw
        self.coverage = np.zeros((height, width), dtype=np.uint8)

    def world_to_cell(self, x, y):
        if not math.isfinite(x) or not math.isfinite(y):
            return None
        dx, dy = x - self.origin_x, y - self.origin_y
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        col = math.floor((c * dx + s * dy) / self.resolution)
        row = math.floor((-s * dx + c * dy) / self.resolution)
        if 0 <= row < self.coverage.shape[0] and 0 <= col < self.coverage.shape[1]:
            return col, row
        return None

    def cell_center(self, cell):
        col, row = cell
        if not (0 <= row < self.coverage.shape[0] and 0 <= col < self.coverage.shape[1]):
            raise ValueError("cell outside map")
        x, y = (col + 0.5) * self.resolution, (row + 0.5) * self.resolution
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        return self.origin_x + c * x - s * y, self.origin_y + s * x + c * y

    def mark_visited(self, x, y):
        cell = self.world_to_cell(x, y)
        if cell is not None:
            col, row = cell
            self.coverage[row, col] = 1
        return cell

    def coverage_ratio(self):
        """Fraction of all grid cells visited, not of navigable space."""
        return np.count_nonzero(self.coverage) / self.coverage.size
