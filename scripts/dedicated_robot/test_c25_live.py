"""C25 data-health/recovery contracts on synthetic fixtures, not robot evidence."""
import importlib.util
import unittest
import numpy as np
from build import ROOT,registry

path=ROOT/registry("C25")[0]["directory"]/"robot/research.py"
spec=importlib.util.spec_from_file_location("local_c25",path)
c25=importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name]=c25
spec.loader.exec_module(c25)


def rows():
    return [dict(stamp_ns=(i+1)*100000000,ranges=np.full(1080,2.),range_min=.08,
                 range_max=8.,angle_min=-3.14,angle_increment=.0058) for i in range(12)]


class ResilientTest(unittest.TestCase):
    def test_recovery_and_baseline(self):
        data=rows()
        copy=[row["ranges"].copy() for row in data]
        report=c25.evaluate(data,.3)
        self.assertTrue(report["passed"])
        self.assertEqual(report["actual_faults_injected"],0)
        for fixture in report["fixtures"].values():
            self.assertTrue(fixture["guarded"]["fixture_blocked"])
            self.assertEqual(fixture["guarded"]["recovery_delay_observations"],3)
            self.assertEqual(fixture["immediate"]["recovery_delay_observations"],1)
            self.assertFalse(any(row["motion_authorized"] for row in fixture["guarded_trace"]))
        for row,original in zip(data,copy):
            np.testing.assert_array_equal(row["ranges"],original)

    def test_invalid_fails_closed(self):
        data=rows()
        ref=[-3.14,.0058,.08,8.]
        gate=c25.HealthGate()
        for row in data[:3]:
            decision=gate.update(row,ref)
        self.assertTrue(decision["data_usable"])
        bad=dict(data[3],ranges=np.full(1080,np.nan))
        self.assertFalse(gate.update(bad,ref)["data_usable"])
        self.assertFalse(gate.update(data[4],ref)["data_usable"])
        self.assertFalse(gate.update(data[5],ref)["data_usable"])
        self.assertTrue(gate.update(data[6],ref)["data_usable"])
        self.assertFalse(gate.update(data[6],ref)["data_usable"])

    def test_bad_geometry(self):
        data=rows()
        gate=c25.HealthGate()
        decision=gate.update(dict(data[0],angle_increment=0),[-3.14,.0058,.08,8.])
        self.assertEqual(decision["health"],"invalid_geometry")
        self.assertFalse(decision["motion_authorized"])
