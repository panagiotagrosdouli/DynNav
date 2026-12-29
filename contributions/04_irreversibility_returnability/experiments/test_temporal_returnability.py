"""Regression fixtures, not real data."""
import unittest

import numpy as np
from eval_temporal_returnability import compare, select_anchors


class ReturnTests(unittest.TestCase):
    def test_observed_blockage_and_unknown_differ(self):
        a=np.array([[0,0,0,0]])
        blocked=compare(a,np.array([[0,1,0,0]]),(0,0))
        unknown=compare(a,np.array([[0,-1,0,0]]),(0,0))
        self.assertEqual(blocked["unreachable_even_optimistic"],3)
        self.assertEqual(unknown["unreachable_even_optimistic"],0)
        self.assertEqual(unknown["unknown_dependent"],3)

    def test_all_unknown_and_anchor_blocked(self):
        a=np.zeros((4,4),dtype=int)
        r=compare(a,np.full_like(a,-1),(0,0))
        self.assertEqual(r["unknown_dependent"],16)
        self.assertEqual(r["confirmed_graph_reachable"],0)
        b=np.zeros_like(a);b[0,0]=1
        self.assertEqual(compare(a,b,(0,0))["unreachable_even_optimistic"],16)

    def test_anchor_sampling_deterministic(self):
        a=np.zeros((4,4),dtype=int)
        self.assertEqual(select_anchors(a,17),select_anchors(a,17))

if __name__=="__main__":
    unittest.main()
