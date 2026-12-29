"""C20 adapter contract tests without ROS; fixtures are not failure evidence."""
import importlib.util
import unittest

import numpy as np
from build import ROOT, registry

path = ROOT / registry("C20")[0]["directory"] / "robot/research.py"
spec = importlib.util.spec_from_file_location("local_c20", path)
c20 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c20)


def fixture():
    return (dict(stamp_ns=1000000000, ranges=np.full(1080, 2.), range_min=.08,
                 range_max=8., angle_min=-3.14, angle_increment=.0058),
            dict(stamp_ns=1100000000, xy=[1., 2.], velocity=[0., 0.]),
            dict(stamp_ns=1200000000, rgb=np.zeros((4, 5, 3), dtype=np.uint8)))


class ClarityTest(unittest.TestCase):
    def test_alignment_and_abstention(self):
        s, o, i = fixture()
        self.assertIsNotNone(c20.aligned([s], [o], [i]))
        report = c20.evaluate(s, o, i)
        self.assertTrue(report["passed"])
        self.assertEqual(report["observed"]["failure_status"], "not_established")
        self.assertEqual(report["observed"]["nearest_scan_return_m"], 2.)
        self.assertEqual(report["observed"]["root_causes"], [])
        self.assertEqual(report["counterfactual"]["native_failure_type"], "sensor_fault")
        self.assertFalse(report["counterfactual"]["actual_sensor_fault"])
        self.assertIsNone(report["counterfactual"]["causal_confidence"])
        self.assertFalse(report["vlm_enabled"])
        self.assertFalse(report["causal_enabled"])

    def test_missing_and_stale(self):
        s, o, i = fixture()
        self.assertIsNone(c20.aligned([s], [], [i]))
        i["stamp_ns"] += 1000000000
        self.assertIsNone(c20.aligned([s], [o], [i]))
        with self.assertRaises(ValueError):
            c20.evaluate(s, o, i)

    def test_invalid_inputs(self):
        s, o, i = fixture()
        s["ranges"][:] = np.inf
        with self.assertRaises(ValueError):
            c20.evaluate(s, o, i)
        s, o, i = fixture()
        o["xy"][0] = float("nan")
        with self.assertRaises(ValueError):
            c20.evaluate(s, o, i)
