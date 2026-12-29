"""C27 mathematical fixtures, not robot observations."""
import importlib.util
import unittest
from pathlib import Path

import numpy as np

spec=importlib.util.spec_from_file_location("c27_reference",Path(__file__).with_name("research.py"))
ref=importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)


class ReferenceTest(unittest.TestCase):
    def test_line_and_unknown(self):
        a=np.full((3,12),-1)
        a[1,:]=0
        r=ref.evaluate(a)
        self.assertTrue(r["passed"])
        self.assertEqual(r["connected_cells"],12)
        self.assertEqual(r["observed_free_cells"],12)
        self.assertAlmostEqual(r["results"][0]["values"][2]["exact"],.125)
        self.assertAlmostEqual(r["results"][1]["values"][2]["exact"],.5)
        with self.assertRaises(ValueError):
            ref.evaluate(np.full((3,12),-1))

    def test_room(self):
        r=ref.evaluate(np.zeros((12,12),dtype=int))
        self.assertTrue(r["passed"])
        self.assertEqual(r["results"][1]["values"][-1]["exact"],0.)
