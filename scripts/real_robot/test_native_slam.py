"""Local deterministic contracts, not recorded-data results."""
import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from replay_native_slam import frame, stamp_ns, transform_values, validate_map
from scripts.real_robot.native_slam_sources import source_spec, verify_bag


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

    def test_pinned_sessions(self):
        first=source_spec("dynamics_0")
        second=source_spec("lt_changes_0")
        self.assertEqual((first["scan_count"],first["odom_count"]),(2400,2328))
        self.assertEqual((second["scan_count"],second["odom_count"]),(6540,6347))
        self.assertNotEqual(first["sha256"],second["sha256"])
        with self.assertRaises(ValueError):
            source_spec("unknown")

    def test_exact_bytes_and_digest(self):
        raw=b"synthetic fixture"
        spec=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        with TemporaryDirectory() as directory:
            p=Path(directory)/"source.bag"
            p.write_bytes(raw)
            self.assertEqual(verify_bag(p,spec),spec["sha256"])
            p.write_bytes(b"x"+raw[1:])
            with self.assertRaises(ValueError):
                verify_bag(p,spec)
            p.write_bytes(raw[:-1])
            with self.assertRaises(ValueError):
                verify_bag(p,spec)
