"""Finite-budget RRT on an integer occupancy grid."""
import numpy as np

from modules.planning.grid_contract import free, reconstruct, segment_free, steer


class RRT:
    def __init__(self, step=5, max_iter=2000, seed=None):
        if not np.isfinite(step) or step <= 0 or max_iter < 0:
            raise ValueError("invalid RRT parameters")
        self.step, self.max_iter = step, max_iter
        self.rng = np.random.default_rng(seed)

    def distance(self, a, b):
        return float(np.linalg.norm(np.asarray(a)-np.asarray(b)))

    def steer(self, from_node, to_node):
        return steer(from_node, to_node, self.step)

    def nearest(self, nodes, rnd):
        return min(nodes, key=lambda n: self.distance(n, rnd))

    def is_collision_free(self, occ, p):
        return free(occ, p)

    def plan(self, occ_grid, start, goal):
        if not free(occ_grid, start) or not free(occ_grid, goal):
            return None
        if start == goal:
            return [start]
        nodes, parent = [start], {start: None}
        h, w = occ_grid.shape
        for i in range(self.max_iter):
            rnd = goal if i % 10 == 0 else (int(self.rng.integers(w)), int(self.rng.integers(h)))
            near = self.nearest(nodes, rnd)
            new = self.steer(near, rnd)
            if new in parent or not segment_free(occ_grid, near, new):
                continue
            nodes.append(new)
            parent[new] = near
            if new == goal:
                return reconstruct(parent, goal)
            if self.distance(new, goal) <= self.step and segment_free(occ_grid, new, goal):
                parent[goal] = new
                return reconstruct(parent, goal)
        return None
