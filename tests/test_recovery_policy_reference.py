"""Known answers and independent exhaustive policy-tree comparisons."""

import random
import unittest
from fractions import Fraction

from dynnav.recovery_policy_reference import recovery_bounds


def brute(edges, worlds, node, safe, budget):
    if node in safe:
        return sum(weight for weight, _ in worlds)
    values = [0]
    for i, (source, target, cost) in enumerate(edges):
        if source != node or cost > budget:
            continue
        opened = [(w, e) for w, e in worlds if i in e]
        closed = [(w, e) for w, e in worlds if i not in e]
        values.append(brute(edges, opened, target, safe, budget - cost)
                      + brute(edges, closed, node, safe, budget - cost))
    return max(values)


class RecoveryTests(unittest.TestCase):
    def test_strict_information_gap(self):
        edges = ((0, 1, 1), (0, 2, 1))
        worlds = ((1, {0}), (1, {1}))
        one = recovery_bounds(range(3), edges, worlds, 0, {1, 2}, 1)
        two = recovery_bounds(range(3), edges, worlds, 0, {1, 2}, 2)
        self.assertEqual((one.fixed_path, one.adaptive, one.clairvoyant),
                         (Fraction(1, 2), Fraction(1, 2), 1))
        self.assertEqual((two.fixed_path, two.adaptive, two.clairvoyant),
                         (Fraction(1, 2), 1, 1))

    def test_resource_and_direction_limit(self):
        edges = ((0, 1, 2), (1, 2, 2))
        worlds = ((3, {0, 1}),)
        self.assertEqual(recovery_bounds(range(3), edges, worlds, 0, {2}, 3).clairvoyant, 0)
        self.assertEqual(recovery_bounds(range(3), edges, worlds, 2, {0}, 9).adaptive, 0)
        self.assertEqual(recovery_bounds(range(3), edges, worlds, 0, {0}, 0).adaptive, 1)
        self.assertEqual(recovery_bounds(range(3), edges, worlds, 0, {2}, 4).adaptive, 1)

    def test_history_conditioning_and_correlation(self):
        edges = ((0, 1, 1), (0, 2, 1))
        anti = ((1, {0}), (1, {1}))
        positive = ((1, set()), (1, {0, 1}))
        self.assertEqual(recovery_bounds(range(3), edges, anti, 0, {1, 2}, 2).adaptive, 1)
        self.assertEqual(recovery_bounds(range(3), edges, positive, 0, {1, 2}, 2).adaptive,
                         Fraction(1, 2))

    def test_invalid_inputs(self):
        for worlds, budget in [(((0, {0}),), 1), (((1, {2}),), 1), (((1, {0}),), -1)]:
            with self.assertRaises(ValueError):
                recovery_bounds(range(2), ((0, 1, 1),), worlds, 0, {1}, budget)

    def test_paired_random_exhaustive_reference(self):
        for seed in range(80):
            rng = random.Random(seed)
            edges = tuple((u, v, rng.randint(1, 2)) for u, v in
                          [(0, 1), (0, 2), (1, 0), (1, 3), (2, 3), (2, 1)])
            worlds = tuple((rng.randint(1, 4), {i for i in range(len(edges)) if rng.random() < .6})
                           for _ in range(3))
            previous = Fraction(0)
            for budget in range(5):
                result = recovery_bounds(range(4), edges, worlds, 0, {3}, budget)
                expected = Fraction(brute(edges, worlds, 0, {3}, budget), sum(w for w, _ in worlds))
                self.assertEqual(result.adaptive, expected)
                self.assertLessEqual(result.fixed_path, result.adaptive)
                self.assertLessEqual(result.adaptive, result.clairvoyant)
                self.assertLessEqual(previous, result.adaptive)
                previous = result.adaptive


if __name__ == "__main__":
    unittest.main()
