"""Choose a route by the chance of getting back within an energy budget (C04).

Cells that were driven over may close. If any other way back exists it does not
matter which route was taken, so "is there a way back?" barely depends on the
planner. What depends on it is whether the round trip fits the budget. This
planner proposes a few routes, closes their cells at random according to a
calibrated risk estimate, and keeps the route whose round trip fits most often.
The shortest route is always a candidate.
"""

from __future__ import annotations

import heapq

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize

Cell = tuple[int, int]
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class ClosureCalibration:
    """Turn a noisy risk map into closure probabilities, fitted to observed closures."""

    def __init__(self, sigma: float = 0.0, scale: float = 1.0, power: float = 1.0):
        self.sigma, self.scale, self.power = sigma, scale, power

    def fit(self, estimates: np.ndarray, closed: np.ndarray, sigmas=(0.0, 0.5, 1.0, 1.5, 2.0)) -> ClosureCalibration:
        best = np.inf
        for sigma in sigmas:
            smooth = np.stack([self._smooth(e, sigma) for e in estimates])

            def loss(x, smooth=smooth):
                p = np.clip(1 / (1 + np.exp(-x[0])) * smooth ** np.exp(x[1]), 1e-6, 1 - 1e-6)
                return -np.mean(np.where(closed, np.log(p), np.log(1 - p)))

            result = minimize(loss, [0.0, 0.0], method="Nelder-Mead")
            if result.fun < best:
                best = result.fun
                self.sigma, self.scale, self.power = sigma, 1 / (1 + np.exp(-result.x[0])), np.exp(result.x[1])
        return self

    @staticmethod
    def _smooth(estimate, sigma):
        return np.clip(gaussian_filter(estimate, sigma) if sigma else estimate, 0, 1)

    def __call__(self, estimate: np.ndarray) -> np.ndarray:
        return np.clip(self.scale * self._smooth(estimate, self.sigma) ** self.power, 0, 0.95)


def cheapest_path(free: np.ndarray, cost: np.ndarray, start: Cell, goal: Cell) -> list[Cell] | None:
    """Dijkstra over positive cell costs; None when the goal cannot be reached."""
    best, parent, queue = {start: 0.0}, {}, [(0.0, start)]
    while queue:
        value, cell = heapq.heappop(queue)
        if value > best[cell]:
            continue
        if cell == goal:
            break
        for dr, dc in NEIGHBOURS:
            other = (cell[0] + dr, cell[1] + dc)
            if not (0 <= other[0] < free.shape[0] and 0 <= other[1] < free.shape[1] and free[other]):
                continue
            total = value + float(cost[other])
            if total < best.get(other, np.inf):
                best[other], parent[other] = total, cell
                heapq.heappush(queue, (total, other))
    if goal not in best:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1]


def round_trips(free: np.ndarray, path: list[Cell], closures: np.ndarray) -> np.ndarray:
    """Length of path plus shortest way back, per closure draw; infinity if cut off."""
    one = np.ones(free.shape)
    lengths, memory = [], {}
    for event in closures:
        shut = tuple(cell for cell in path[1:-1] if event[cell])
        if shut not in memory:
            left = free.copy()
            for cell in shut:
                left[cell] = False
            back = cheapest_path(left, one, path[-1], path[0])
            memory[shut] = np.inf if back is None else len(back) - 1
        lengths.append(len(path) - 1 + memory[shut])
    return np.array(lengths, dtype=float)


def plan(free: np.ndarray, probability: np.ndarray, start: Cell, goal: Cell, budget: float,
         rng: np.random.Generator, draws: int = 100) -> tuple[list[Cell], float]:
    """Return the chosen route and its estimated chance of a round trip within ``budget``."""
    shortest = cheapest_path(free, np.ones(free.shape), start, goal)
    if shortest is None:
        raise ValueError("goal cannot be reached")
    hazard = -np.log(1 - np.clip(probability, 0, 0.95))
    routes = [shortest] + [cheapest_path(free, 1 + w * hazard, start, goal) for w in (0.3, 1, 3, 10)]
    for w in (0.3, 1, 3):
        routes += [cheapest_path(free, (1 + w * hazard) * rng.uniform(0.6, 1.4, free.shape), start, goal) for _ in range(3)]
    closures = rng.random((draws, *free.shape)) < probability
    best, chance = shortest, -1.0
    for route in dict.fromkeys(map(tuple, routes)):
        fits = float(np.mean(round_trips(free, list(route), closures) <= budget))
        if fits > chance:
            best, chance = list(route), fits
    return best, chance
