"""Fixture tests for frozen real-recorded weights and time-aligned transfer."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from recorded_motion_transfer import EVIDENCE, evaluate_odometry, load_models


class TransferTest(unittest.TestCase):
    def test_constant_speed_persistence(self):
        weights, sha = load_models()
        t = np.arange(0, 161, dtype=np.int64)*100000000 + 10**18
        xy = np.c_[np.arange(161)*.01, np.zeros(161)]
        out = evaluate_odometry(t, xy, weights)
        self.assertEqual(len(out["windows"]), 4)
        self.assertLess(out["metrics"]["persistence"]["vector_mae_m_s"], 1e-12)
        self.assertGreater(out["metrics"]["weighted_fedavg"]["vector_mae_m_s"], 0.)
        self.assertEqual(len(sha),64)

    def test_reject_stale_model(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"model.json"
            p.write_bytes(EVIDENCE.read_bytes()+b" ")
            with self.assertRaises(ValueError):
                load_models(p)

    def test_reject_gaps(self):
        w,_ = load_models()
        t = np.arange(0, 10, dtype=np.int64)*2100000000+1
        with self.assertRaises(ValueError):
            evaluate_odometry(t, np.zeros((10,2)), w)
