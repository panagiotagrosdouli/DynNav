"""Finite-budget grid RRT* prototype with collision-checked rewiring."""
import numpy as np

from modules.planning.grid_contract import free, reconstruct, segment_free, steer


class RRTStar:
    def __init__(self, step=5, radius=20, max_iter=2000, seed=None):
        if not np.isfinite(step) or not np.isfinite(radius) or min(step, radius) <= 0 or max_iter < 0:
            raise ValueError("invalid RRT* parameters")
        self.step, self.radius, self.max_iter = step, radius, max_iter
        self.rng = np.random.default_rng(seed)

    def dist(self, a, b):
        return float(np.linalg.norm(np.asarray(a)-np.asarray(b)))

    def steer(self, a, b):
        return steer(a, b, self.step)

    def near(self, nodes, node):
        return [n for n in nodes if self.dist(n, node) <= self.radius]

    def plan(self, occ, start, goal):
        if not free(occ, start) or not free(occ, goal):
            return None
        if start == goal:
            return [start]
        nodes, parent, cost = [start], {start: None}, {start: 0.0}
        children = {start: set()}
        h, w = occ.shape
        for i in range(self.max_iter):
            rnd = goal if i % 10 == 0 else (int(self.rng.integers(w)), int(self.rng.integers(h)))
            nearest = min(nodes, key=lambda n: self.dist(n, rnd))
            new = self.steer(nearest, rnd)
            if new in parent or not segment_free(occ, nearest, new):
                continue
            candidates = [n for n in self.near(nodes, new) if segment_free(occ, n, new)]
            best = min(set(candidates + [nearest]), key=lambda n: (cost[n]+self.dist(n,new), n))
            nodes.append(new)
            parent[new], cost[new] = best, cost[best]+self.dist(best,new)
            children[new] = set()
            children[best].add(new)
            for n in candidates:
                proposed = cost[new]+self.dist(new,n)
                if n == start or proposed >= cost[n]-1e-12:
                    continue
                children[parent[n]].remove(n)
                parent[n] = new
                children[new].add(n)
                delta = proposed-cost[n]
                stack = [n]
                while stack:
                    child = stack.pop()
                    cost[child] += delta
                    stack.extend(children[child])
        candidates = [n for n in nodes if self.dist(n,goal) <= self.step and segment_free(occ,n,goal)]
        if not candidates:
            return None
        best = min(candidates, key=lambda n: (cost[n]+self.dist(n,goal),n))
        path = reconstruct(parent,best)
        return path if best == goal else path+[goal]
