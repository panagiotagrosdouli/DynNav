"""Deterministic hash/field tests, not empirical sensor evidence."""
import math
from types import SimpleNamespace as N
import unittest

from replay_native_sensors import Digest, field_digest


def scan():
    return N(header=N(stamp=N(sec=1,nanosec=2),frame_id="scan_front_link"),
             angle_min=-1.,angle_max=1.,angle_increment=1.,time_increment=0.,
             scan_time=.1,range_min=.1,range_max=8.,
             ranges=[1.,float("nan"),float("inf")],intensities=[])


class DigestTest(unittest.TestCase):
    def test_standard_fnv1a(self):
        d=Digest()
        d.bytes(b"hello")
        self.assertEqual(d.state,0xa430d84680aabd0b)

    def test_field_mutation(self):
        a,b=scan(),scan()
        self.assertEqual(field_digest("scan",a),field_digest("scan",b))
        b.ranges[0]=1.01
        self.assertNotEqual(field_digest("scan",a),field_digest("scan",b))
        b=scan()
        b.header.frame_id="/scan_front_link"
        self.assertNotEqual(field_digest("scan",a),field_digest("scan",b))
        b=scan()
        b.ranges[1]=0.
        self.assertNotEqual(field_digest("scan",a),field_digest("scan",b))
        with self.assertRaises(ValueError):
            field_digest("unknown",a)

    def test_nan_and_infinity_are_distinct(self):
        d,e=Digest(),Digest()
        d.scalar(math.nan,4)
        e.scalar(math.inf,4)
        self.assertNotEqual(d.state,e.state)
