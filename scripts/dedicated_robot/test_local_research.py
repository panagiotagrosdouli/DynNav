"""Pure tests for the five contribution-owned adapters; no ROS or external calls."""
import importlib.util
import sys
import unittest
import numpy as np
from build import ROOT,registry


def load(rid):
    path=ROOT/registry(rid)[0]["directory"]/"robot/research.py"
    spec=importlib.util.spec_from_file_location("local_"+rid,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scans():
    return [dict(stamp_ns=1000000000+i*200000000,ranges=np.full(1080,2.+i*.001),
                 angle_min=-np.pi,angle_increment=2*np.pi/1079,range_min=.08,range_max=8.)
            for i in range(4)]


class LocalResearchTest(unittest.TestCase):
    def test_c11(self):
        r=load("C11").evaluate([dict(rgb=np.full((16,20,3),127,dtype=np.uint8),stamp_ns=1)],.3)
        self.assertTrue(r["passed"])
        self.assertEqual(len(r["checks"]),5)

    def test_c12(self):
        r=load("C12").evaluate(scans(),.3)
        self.assertTrue(r["passed"])
        self.assertEqual(len(r["scores"]),1)
        self.assertGreater(r["scores"][0]["compared_bins"],0)

    def test_c13(self):
        self.assertTrue(load("C13").evaluate(scans(),.3)["passed"])

    def test_c14(self):
        self.assertTrue(load("C14").evaluate(scans(),.3)["passed"])

    def test_c19(self):
        grid=np.zeros((40,40),dtype=np.int8);grid[:,20]=-1
        r=load("C19").evaluate([dict(grid=grid,resolution=.1,origin=[0,0,0,0,0,0,1])],.3)
        self.assertTrue(r["passed"])
        self.assertEqual(len(r["resolved_waypoints"]),2)
        self.assertTrue(all(c[1]<20 for c in r["declared_zone_cells"]) or
                        all(c[1]>20 for c in r["declared_zone_cells"]))
