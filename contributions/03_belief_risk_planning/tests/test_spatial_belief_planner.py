"""Independent simple-path oracle for the additive trace model."""

import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parents[1] / "code" / "spatial_belief_planner.py"
SPEC = importlib.util.spec_from_file_location("spatial_belief_planner", FILE)
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def brute(grid, noise, start, goal, initial, weight):
    best = math.inf

    def visit(path, trace, cost):
        nonlocal best
        x, y = path[-1]
        if (x, y) == goal:
            best = min(best, cost)
            return
        for a, b in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if (0 <= a < grid.shape[1] and 0 <= b < grid.shape[0]
                    and grid[b, a] == 0 and (a, b) not in path):
                updated = trace + noise[b, a]
                visit(path + [(a, b)], updated, cost + 1 + weight * updated)

    visit([start], initial, 0)
    return best


class SpatialBeliefTests(unittest.TestCase):
    def test_longer_low_noise_path_can_win(self):
        grid = np.zeros((2, 3), dtype=int)
        noise = np.array([[0, 9, 0], [0, 0, 0]])
        deterministic = MOD.spatial_belief_astar(grid, (0, 0), (2, 0), noise,
                                                 initial_trace=0, uncertainty_weight=0)
        aware = MOD.spatial_belief_astar(grid, (0, 0), (2, 0), noise,
                                         initial_trace=0, uncertainty_weight=1)
        self.assertEqual(len(deterministic['path'])-1, 2)
        self.assertEqual(aware['cost'], 4)
        self.assertEqual(len(aware['path'])-1, 4)

    def test_constant_noise_matches_length_formula(self):
        grid = np.zeros((3, 3), dtype=int)
        result = MOD.spatial_belief_astar(grid, (0, 0), (2, 2), np.full((3, 3), .25),
                                           initial_trace=.5, uncertainty_weight=2)
        n = len(result['path'])-1
        self.assertEqual(n, 4)
        self.assertAlmostEqual(result['cost'], n + 2*(n*.5 + .25*n*(n+1)/2))

    def test_invalid_inputs(self):
        grid = np.zeros((2, 2), dtype=int)
        for noise in (np.full((2, 2), -1), np.full((2, 2), math.nan)):
            with self.assertRaises(ValueError):
                MOD.spatial_belief_astar(grid, (0, 0), (1, 1), noise)
        with self.assertRaises(ValueError):
            MOD.spatial_belief_astar(grid, (-1, 0), (1, 1), grid)

    def test_independent_exhaustive_paths(self):
        for seed in range(100):
            rng = random.Random(seed)
            grid = np.array([[int(rng.random() < .2) for _ in range(3)] for _ in range(3)])
            grid[0, 0] = grid[2, 2] = 0
            noise = np.array([[rng.randrange(5)/4 for _ in range(3)] for _ in range(3)])
            for weight in (0, .5, 2):
                result = MOD.spatial_belief_astar(grid, (0, 0), (2, 2), noise,
                                                   initial_trace=.25, uncertainty_weight=weight)
                expected = brute(grid, noise, (0, 0), (2, 2), .25, weight)
                self.assertEqual(result['cost'], expected)
                self.assertEqual(result['found'], math.isfinite(expected))


if __name__ == "__main__":
    unittest.main()
