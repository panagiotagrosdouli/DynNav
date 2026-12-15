"""Local deterministic contracts, not recorded-data results."""
import unittest
from types import SimpleNamespace
import numpy as np
from replay_native_slam import frame,stamp_ns,validate_map,transform_values


class ContractTest(unittest.TestCase):
    def test_map(self):
        a=validate_map([-1,0,100,0],2,2,.05)
        np.testing.assert_array_equal(a,[[-1,0],[100,0]])
        with self.assertRaises(ValueError):validate_map([101],1,1,.05)
        with self.assertRaises(ValueError):validate_map([0],1,1,0.)
        with self.assertRaises(ValueError):validate_map([0],2,2,.05)

    def test_frame_and_time(self):
        self.assertEqual(frame("/scan_front_link"),"scan_front_link")
        with self.assertRaises(ValueError):frame("scan bad")
        self.assertEqual(stamp_ns(SimpleNamespace(sec=1,nanosec=5)),1000000005)
        with self.assertRaises(ValueError):stamp_ns(SimpleNamespace(sec=1,nanosec=-1))

    def test_extrinsic(self):
        p=SimpleNamespace(x=1.,y=0.,z=0.)
        q=SimpleNamespace(x=0.,y=0.,z=0.,w=1.)
        self.assertEqual(transform_values(p,q),([1.,0.,0.],[0.,0.,0.,1.]))
        q.w=0.
        with self.assertRaises(ValueError):transform_values(p,q)
