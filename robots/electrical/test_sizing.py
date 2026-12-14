import json
import math
from pathlib import Path
import unittest

from size_platform import ROOT, calculate, energy


class SizingTest(unittest.TestCase):
    def setUp(self):
        self.robots=json.loads((ROOT/"configs/contributions/robot_fleet.json").read_text())["robots"]
        self.motor=json.loads(Path(__file__).with_name("candidate_parts.json").read_text())["motor"]

    def test_all_26_nominal_and_stress(self):
        self.assertEqual(len(self.robots),26)
        for robot in self.robots:
            a=calculate(robot,self.motor,6.,5.,.2,.2,.03,1.5)
            b=calculate(robot,self.motor,8.,5.,.2,.2,.03,1.5)
            self.assertTrue(a["torque_screen_pass"])
            self.assertEqual(b["torque_screen_pass"], robot["wheel_radius_m"] <= .09)
            self.assertTrue(a["speed_screen_pass"] and b["speed_screen_pass"])
            self.assertAlmostEqual(b["design_wheel_torque_Nm"]/a["design_wheel_torque_Nm"],8/6)
            self.assertGreater(b["modeled_current_A_per_motor"],a["modeled_current_A_per_motor"])
            self.assertEqual(a["physical_trials"],0)

    def test_overload_is_reported_not_hidden(self):
        a=calculate(self.robots[0],self.motor,18.,10.,.5,.2,.05,2.)
        self.assertFalse(a["torque_screen_pass"])

    def test_invalid_inputs(self):
        for m in (0.,float("nan"),3.):
            with self.assertRaises(ValueError):
                calculate(self.robots[0],self.motor,m,5.,.2,.2,.03,1.5)

    def test_energy_identity(self):
        a=energy(self.motor)
        self.assertAlmostEqual(a["modeled_runtime_h"],128*.8*.85/42.2)
        self.assertEqual(a["theoretical_both_motors_stall_A"],11.)


if __name__=="__main__":
    unittest.main()
