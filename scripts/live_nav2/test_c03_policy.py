"""Synthetic policy dispatch tests; not live mission evidence."""
import unittest
from unittest.mock import patch

from mission import Grid, plans
from test_mission_grid import grid


class C03PolicyTests(unittest.TestCase):
    def test_weights_and_shared_endpoints(self):
        g = Grid(grid(), .25)
        start = (.55, .55)
        baseline, b = plans("C03", g, start, policy="baseline")
        experimental, e = plans("C03", g, start, policy="experimental")
        self.assertEqual(b["lambda_uncert"], 0.)
        self.assertEqual(e["lambda_uncert"], 2.)
        self.assertEqual(b["policy"], "baseline")
        self.assertEqual(e["policy"], "experimental")
        self.assertEqual(baseline[0], experimental[0])
        self.assertEqual(baseline[-1], experimental[-1])
        self.assertGreater(e["cost"], b["cost"])

    def test_default_preserved(self):
        g = Grid(grid(), .25)
        self.assertEqual(plans("C03", g, (.55, .55)),
                         plans("C03", g, (.55, .55), policy="experimental"))

    def test_unsupported_policy_rejected_before_planning(self):
        with patch("mission.load") as load:
            for rid, policy in [("C01", "baseline"), ("C04", "baseline"),
                                ("C07", "baseline"), ("C03", "unknown")]:
                with self.subTest(rid=rid, policy=policy):
                    with self.assertRaises(ValueError):
                        plans(rid, None, None, policy=policy)
            load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
