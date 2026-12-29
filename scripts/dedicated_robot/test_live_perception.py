import unittest

import numpy as np
from live_perception_core import cbf_diagnostic, event_diagnostic, grayscale, topology_diagnostic


class LivePerceptionTest(unittest.TestCase):
    def test_rgb_and_events(self):
        image=grayscale(bytes([255,0,0]*16),4,4,12,"rgb8")
        self.assertTrue(np.allclose(image,.299))
        frames=[np.full((8,8),.2),np.full((8,8),.8)]
        r=event_diagnostic(frames,[100000000,200000000])
        self.assertEqual(r["trace"][0]["generated_events"],0)
        self.assertEqual(r["trace"][1]["on_events"],64)

    def test_unknown_not_connected(self):
        grid=np.zeros((8,8),dtype=int)
        grid[:,3]=-1
        report=topology_diagnostic(grid,.05,tile=4)
        self.assertEqual(report["components"],2)
        self.assertEqual(report["unknown_cells"],8)
        self.assertEqual(report["free_cells"],56)
        self.assertTrue(report["passed"])

    def test_cbf_finite_and_infeasible(self):
        scan=np.full(1080,2.)
        r=cbf_diagnostic(scan,-np.pi,2*np.pi/1079,.08,8.,[.1,0.],0.,.4)
        self.assertTrue(all(x["constraint_feasible"] for x in r["rows"]))
        with self.assertRaises(ValueError):
            cbf_diagnostic(np.full(1080,np.inf),-np.pi,2*np.pi/1079,.08,8.,[0.,0.],0.,.4)
