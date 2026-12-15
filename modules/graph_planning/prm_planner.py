"""Continuous point-space PRM prototype with explicit edge validity and risk."""
import heapq
import math

import numpy as np


class PRMPlanner:
    def __init__(self, n_samples=500, k=10, bounds=(0,10,0,10), *,
                 segment_is_free=None, edge_risk=None, assume_free_space=False, seed=None):
        self.n_samples = n_samples
        self.k = k
        self.bounds = tuple(bounds)
        if n_samples < 0 or k < 1 or len(self.bounds) != 4 or not all(map(math.isfinite,self.bounds)):
            raise ValueError("invalid PRM configuration")
        if not (self.bounds[0] < self.bounds[1] and self.bounds[2] < self.bounds[3]):
            raise ValueError("invalid PRM bounds")
        self.segment_is_free = segment_is_free
        self.edge_risk = edge_risk
        self.assume_free_space = assume_free_space
        self.rng = np.random.default_rng(seed)

    def sample_points(self):
        xmin,xmax,ymin,ymax = self.bounds
        return self.rng.uniform([xmin,ymin],[xmax,ymax],size=(self.n_samples,2))

    def build_graph(self, points):
        points = np.asarray(points, dtype=float)
        neighbors = []
        for i, point in enumerate(points):
            distances = np.linalg.norm(points-point,axis=1)
            neighbors.append([int(j) for j in np.argsort(distances,kind="stable") if j != i][:self.k])
        return neighbors

    def _inside(self, point):
        xmin,xmax,ymin,ymax = self.bounds
        return point.shape == (2,) and np.all(np.isfinite(point)) and xmin <= point[0] <= xmax and ymin <= point[1] <= ymax

    def plan(self, start, goal, *, lambda_weight=0.0):
        start, goal = np.asarray(start,dtype=float), np.asarray(goal,dtype=float)
        if not self._inside(start) or not self._inside(goal):
            return None
        if not math.isfinite(lambda_weight) or lambda_weight < 0:
            raise ValueError("lambda_weight must be finite and nonnegative")
        if lambda_weight and self.edge_risk is None:
            raise ValueError("nonzero lambda_weight requires an explicit edge risk model")
        if self.segment_is_free is None and not self.assume_free_space:
            raise ValueError("provide a collision check or explicitly assume free space")
        if np.array_equal(start,goal):
            return [start] if self.segment_is_free is None or self.segment_is_free(start,goal) else None
        points = np.vstack([start,goal,self.sample_points()])
        adjacency = [[] for _ in points]
        for i, neighbors in enumerate(self.build_graph(points)):
            for j in neighbors:
                a,b = points[i],points[j]
                if self.segment_is_free is not None and not self.segment_is_free(a,b):
                    continue
                risk = 0.0 if self.edge_risk is None else float(self.edge_risk(a,b))
                if not math.isfinite(risk) or risk < 0:
                    raise ValueError("edge risk must be finite and nonnegative")
                adjacency[i].append((j,float(np.linalg.norm(a-b))+lambda_weight*risk))
        costs, parent = {0:0.0},{0:None}
        heap = [(0.0,0)]
        while heap:
            cost,i = heapq.heappop(heap)
            if cost > costs[i]:
                continue
            if i == 1:
                route=[]
                while i is not None:
                    route.append(points[i])
                    i=parent[i]
                return route[::-1]
            for j,weight in adjacency[i]:
                new=cost+weight
                if new < costs.get(j,math.inf):
                    costs[j],parent[j]=new,i
                    heapq.heappush(heap,(new,j))
        return None
