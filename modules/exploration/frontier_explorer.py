import numpy as np
from scipy.ndimage import label


class FrontierExplorer:
    def __init__(self, occ_grid):
        """
        occ_grid: Occupancy grid
        -1 = unknown
        0 = free
        100 = obstacle
        """
        self.grid = occ_grid

    def get_frontiers(self):
        unknown = (self.grid == -1)
        free = (self.grid == 0)

        frontier = np.zeros_like(free)
        frontier[1:, :] |= unknown[:-1, :]
        frontier[:-1, :] |= unknown[1:, :]
        frontier[:, 1:] |= unknown[:, :-1]
        frontier[:, :-1] |= unknown[:, 1:]
        frontier &= free
        clusters, n = label(frontier)
        frontier_list = []

        for i in range(1, n + 1):
            pts = np.argwhere(clusters == i)
            frontier_list.append(pts)

        return frontier_list
