"""Synthetic regression fixtures only; no new recorded or physical evidence."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np

PATH = Path(__file__).resolve().parents[2] / 'scripts/dataset_program/c27_session_revisit.py'
if not PATH.is_file():
    PATH = Path(__file__).with_name('c27_session_revisit.py')
spec = importlib.util.spec_from_file_location('c27_session_revisit', PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class GapIntegrityTests(unittest.TestCase):
    def setUp(self):
        t = np.arange(0, 90.01, .05)
        self.table = np.column_stack([t, .1*t, np.zeros_like(t), np.zeros_like(t)])

    def without(self, lo, hi):
        t = self.table[:, 0]
        return self.table[~((t > lo) & (t < hi))]

    def accepted(self, table, diagnostics=None):
        return [r['time_s'] for r in m.cases(table, diagnostics)]

    def test_dense_control(self):
        self.assertEqual(self.accepted(self.table), [11, 51])

    def test_future_gap_between_integer_samples(self):
        self.assertEqual(self.accepted(self.without(15.1, 15.9)), [51])

    def test_past_gap_between_integer_samples(self):
        self.assertEqual(self.accepted(self.without(5.1, 5.9)), [51])

    def test_gap_in_second_window_only(self):
        self.assertEqual(self.accepted(self.without(45.1, 45.9)), [11])

    def test_gap_spanning_integer_sample(self):
        self.assertEqual(self.accepted(self.without(14.8, 15.2)), [51])

    def test_short_gap_below_limit(self):
        self.assertEqual(self.accepted(self.without(15.10, 15.25)), [11, 51])

    def test_exclusion_accounting(self):
        counts = {}
        self.accepted(self.without(15.1, 15.9), counts)
        self.assertEqual(counts, dict(candidate_windows=2, excluded_gap=1,
                                     excluded_already_home=0, retained=1))

    def test_stationary_already_home(self):
        self.table[:, 1] = 0
        counts = {}
        self.assertEqual(self.accepted(self.table, counts), [])
        self.assertEqual(counts, dict(candidate_windows=2, excluded_gap=0,
                                     excluded_already_home=2, retained=0))

    def test_frozen_parameters(self):
        self.assertEqual((m.PAST, m.FUTURE, m.STRIDE, m.RADIUS, m.MAX_GAP),
                         (10, 30, 40, .30, .25))


if __name__ == '__main__':
    unittest.main()
