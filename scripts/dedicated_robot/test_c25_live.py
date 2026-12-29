"""C25 local defensive contracts; no ROS injection."""
import importlib.util
import unittest

import numpy as np
from build import ROOT, registry

path=ROOT/registry("C25")[0]["directory"]/"robot/research.py"
spec=importlib.util.spec_from_file_location("local_c25",path)
c25=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c25)


class DefensiveTest(unittest.TestCase):
    def test_quality_and_availability(self):
        ref=c25.cloud(np.ones(1080),-3.14,.0058,.08,8.)
        self.assertEqual(ref.shape,(1080,3))
        self.assertFalse(c25.decision(ref,ref,0.)["alarm"])
        self.assertFalse(c25.decision(ref,None,0.)["available"])
        self.assertFalse(c25.decision(ref,ref,1.)["available"])
        self.assertTrue(c25.decision(ref,ref,.1)["available"])
        with self.assertRaises(ValueError):
            c25.cloud(np.full(1080,np.nan),-3.14,.0058,.08,8.)
