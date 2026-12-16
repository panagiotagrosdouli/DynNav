"""Differential regression against the stable canonical weight normalization."""
import math
import unittest
from fractions import Fraction

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityWeights, recoverability_map
from benchmarks.agent10.recoverability_candidate import linear_map
from benchmarks.agent10.compact_candidate import compact_map


class WeightStability(unittest.TestCase):
    def test_exhaustive_small_maps(self):
        cells = [(x, y) for x in range(3) for y in range(3)]
        vectors = [(1., 1., 1.), (2., .5, 3.), (1e308, 1e308, 1e308),
                   (1e308, 1e-300, 1e308), (5e-324, 5e-324, 5e-324),
                   (0., 0., 1e308)]
        mismatches = checks = 0
        for mask in range(512):
            grid = GridMap.from_obstacles(3, 3, [v for i, v in enumerate(cells) if mask & (1 << i)])
            for safe in (set(), {(0, 0)}, set(cells)):
                for vector in vectors:
                    w = RecoverabilityWeights(*vector)
                    expected = recoverability_map(grid, safe, w)
                    weights = tuple(map(Fraction, vector))
                    for fn in (linear_map, compact_map):
                        actual = fn(grid, safe, w)
                        self.assertEqual(list(actual), list(expected))
                        for cell, state in actual.items():
                            ref = expected[cell]
                            target = float(sum(a * Fraction(b) for a, b in zip(weights, (ref.escape_deficit, ref.bottleneck_exposure, ref.return_failure))) / sum(weights))
                            checks += 1
                            if state != ref or not math.isclose(state.irreversibility, target, rel_tol=1e-14, abs_tol=5e-324):
                                mismatches += 1
        print(f'cell checks={checks}, mismatches={mismatches}')
        self.assertEqual(mismatches, 0)

    def test_invalid_weights_even_on_empty_grid(self):
        for grid in (GridMap(1, 1), GridMap.from_obstacles(1, 1, [(0, 0)])):
            for v in ((0, 0, 0), (-1, 1, 1), (math.nan, 1, 1), (math.inf, 1, 1)):
                for fn in (linear_map, compact_map):
                    with self.subTest(grid=grid, vector=v, method=fn.__name__):
                        with self.assertRaises(ValueError):
                            fn(grid, set(), RecoverabilityWeights(*v))


if __name__ == '__main__':
    unittest.main()
