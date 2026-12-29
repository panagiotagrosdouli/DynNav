"""Conversion regression fixtures, not real-map results."""
import unittest

import numpy as np
from external_real_map import grid_variants


class GridTests(unittest.TestCase):
    def test_unknown_blocked_and_conservative_coarsening(self):
        a=np.full((17,23),205,dtype=np.uint8)
        a[5:15,5:15]=254
        a[7,7]=0
        variants,origin=grid_variants(a)
        fine,coarse=variants["native_5cm"],variants["training_resolution_25cm"]
        self.assertEqual(int(fine.sum()),99)
        self.assertEqual(int(coarse.sum()),3)
        self.assertEqual(origin,[0,0])

    def test_empty_blocked_map(self):
        with self.assertRaises(ValueError):
            grid_variants(np.zeros((10,10),dtype=np.uint8))


if __name__=="__main__":
    unittest.main()
