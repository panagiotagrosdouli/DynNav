"""Choose the nearest reachable unvisited frontier by free-cell path length."""

from collections import deque

import numpy as np

from .coverage_grid import CoverageGrid
from .frontier_selector import find_frontiers, neighbors


class CPPManager:
    def __init__(self, occ_width, occ_height, resolution, origin_x=0.0, origin_y=0.0, yaw=0.0):
        self.cg = CoverageGrid(occ_width, occ_height, resolution, origin_x, origin_y, yaw)
        self.current_cell = None

    def update_pose(self, x, y):
        self.current_cell = self.cg.mark_visited(x, y)
        return self.current_cell

    def decide_next_goal(self, occupancy):
        occupancy = np.asarray(occupancy)
        frontiers = set(find_frontiers(occupancy, self.cg.coverage))
        if self.current_cell is None or not frontiers:
            return None
        x, y = self.current_cell
        if occupancy[y, x] != 0:
            return None
        height, width = occupancy.shape
        queue = deque([self.current_cell])
        visited = {self.current_cell}
        while queue:
            cell = queue.popleft()
            if cell in frontiers:
                return cell
            for nx, ny in neighbors(cell, width, height):
                nxt = nx, ny
                if nxt not in visited and occupancy[ny, nx] == 0:
                    visited.add(nxt)
                    queue.append(nxt)
        return None
