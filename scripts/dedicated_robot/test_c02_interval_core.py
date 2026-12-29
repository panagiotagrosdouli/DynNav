"""Deterministic fixtures, not simulator evidence."""
import unittest

from c02_interval_core import evaluate


class IntervalTests(unittest.TestCase):
    def test_chronological_split_and_fixed_transform_invariance(self):
        odom = [(i*50_000_000+1, i*.006, 0.) for i in range(120)]
        truth = [(t+1_000_000, 2., 3.+x*.98) for t,x,_ in odom]
        result = evaluate(odom, truth)
        self.assertEqual(result["paired_count"],120)
        self.assertEqual(result["fit_count"]+result["later_test_count"],result["evaluated_count"])
        self.assertAlmostEqual(result["maximum_header_difference_s"],.001)
        self.assertGreater(result["test_mae_m"],0)
        self.assertGreater(result["scale_factor"],0)
        self.assertTrue(0<=result["scaled"]["coverage_1x"]<=1)

    def test_missing_motion_and_nonadvancing_stamps(self):
        rows = [(i*50_000_000+1,0.,0.) for i in range(120)]
        with self.assertRaises(ValueError):
            evaluate(rows,rows)
        with self.assertRaises(ValueError):
            evaluate(rows,rows[::-1])


if __name__ == "__main__":
    unittest.main()
