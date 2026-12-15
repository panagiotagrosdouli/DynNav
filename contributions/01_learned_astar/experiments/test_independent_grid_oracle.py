"""Synthetic oracle controls, not real-world experimental results."""
import itertools
import unittest

import numpy as np

from independent_grid_oracle import shortest_distance


class OracleTests(unittest.TestCase):
    def test_all_3x3_maps_against_relaxation(self):
        for bits in itertools.product((False,True),repeat=7):
            free=np.array((True,*bits,True),dtype=bool).reshape(3,3)
            # Independent repeated relaxation across all grid edges.
            d=[99]*9
            d[0]=0
            for _ in range(9):
                for u in range(9):
                    if not free.flat[u]:
                        continue
                    for v in range(9):
                        if free.flat[v] and abs(u%3-v%3)+abs(u//3-v//3)==1:
                            d[v]=min(d[v],d[u]+1)
            self.assertEqual(shortest_distance(free,0,8),-1 if d[8]==99 else d[8])

    def test_no_row_wrap(self):
        free=np.array([[False,True],[True,False]])
        self.assertEqual(shortest_distance(free,1,2),-1)

    def test_invalid_endpoint(self):
        with self.assertRaises(ValueError):
            shortest_distance(np.ones((2,2),dtype=bool),-1,2)

    def test_stationary(self):
        self.assertEqual(shortest_distance(np.ones((1,1),dtype=bool),0,0),0)
