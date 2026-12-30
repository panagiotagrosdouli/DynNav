"""All 26 contributions own their launch, configuration and reproducible bundle."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from build import ROOT, generate, main, parameters, registry
from run_robot import MISSION_IDS
from stack_config import read_stack, verify_bundle


def template():
    return {
        "global_costmap":{"global_costmap":{"ros__parameters":{}}},
        "local_costmap":{"local_costmap":{"ros__parameters":{}}},
        "bt_navigator":{"ros__parameters":{}},
        "planner_server":{"ros__parameters":{"planner_plugins":["GridBased"],"GridBased":{"plugin":"baseline_fixture"}}},
        "controller_server":{"ros__parameters":{"general_goal_checker":{},
            "progress_checker":{"plugin":"nav2_controller::SimpleProgressChecker"},
            "controller_plugins":["FollowPath"],"FollowPath":{"plugin":"nav2_mppi_controller::MPPIController",
            "motion_model":"DiffDrive","vx_max":.5,"vx_min":-.35,"vy_max":.5,"wz_max":1.9,
            "ax_max":3.,"ax_min":-3.,"az_max":3.5,"critics":["CostCritic"],"CostCritic":{"enabled":True}}}},
        "velocity_smoother":{"ros__parameters":{"max_accel":[2.5,0.,3.2],"max_decel":[-2.5,0.,-3.2]}},
    }


class LocalStackTest(unittest.TestCase):
    def test_all_local_configs(self):
        for r in registry(",".join(f"C{i:02d}" for i in range(1,27))):
            with self.subTest(id=r["id"]):
                robot=ROOT/r["directory"]/"robot"
                c,h=read_stack(r,robot/"stack.json")
                self.assertEqual(c["mission"]["mode"]!="not_integrated",r["id"] in MISSION_IDS)
                for name in ("simulation.launch.py","prepare.py","robot.rviz","STACK.md"):
                    self.assertTrue((robot/name).is_file())
                for name in ("simulation.launch.py","prepare.py"):
                    compile((robot/name).read_text(),str(robot/name),"exec")
                self.assertIn(r["name"],(robot/"robot.rviz").read_text())
                self.assertEqual(subprocess.run([sys.executable,str(robot/"prepare.py"),"--help"],
                                 capture_output=True,timeout=10).returncode,0)
                _,_,_,m=generate(r)
                self.assertEqual(m["stack_sha256"],h)
                p=parameters(r,m,template(),{"slam_toolbox":{"ros__parameters":{}}})
                self.assertEqual(p["global_costmap"]["global_costmap"]["ros__parameters"]["robot_radius"],m["bounding_radius_m"])
                self.assertTrue(p["global_costmap"]["global_costmap"]["ros__parameters"]["track_unknown_space"])
                self.assertFalse(p["local_costmap"]["local_costmap"]["ros__parameters"]["track_unknown_space"])
                self.assertEqual(p["slam_toolbox"]["ros__parameters"],
                                 {**c["slam"],"check_min_dist_and_heading_precisely":True})
                self.assertEqual(p["velocity_smoother"]["ros__parameters"]["max_velocity"],c["nav2"]["max_velocity"])
                self.assertTrue(all(type(x) is float for x in p["velocity_smoother"]["ros__parameters"]["max_velocity"]))
                self.assertTrue(all(type(x) is float for x in p["velocity_smoother"]["ros__parameters"]["min_velocity"]))
                self.assertIs(type(p["controller_server"]["ros__parameters"]["progress_checker"]["movement_time_allowance"]),float)
                self.assertIs(type(p["slam_toolbox"]["ros__parameters"]["max_laser_range"]),float)

    def test_mppi_prediction_matches_smoother_without_relaxing_gates(self):
        for r in registry(",".join(f"C{i:02d}" for i in range(1,27))):
            with self.subTest(id=r["id"]):
                _,_,_,m=generate(r)
                original=template()
                p=parameters(r,m,original,{"slam_toolbox":{"ros__parameters":{}}})
                c=p["controller_server"]["ros__parameters"]
                v=p["velocity_smoother"]["ros__parameters"]
                ctrl=c["FollowPath"]
                self.assertEqual([ctrl["vx_min"],ctrl["vx_max"],ctrl["vy_max"],ctrl["wz_max"]],
                    [v["min_velocity"][0],v["max_velocity"][0],0.,v["max_velocity"][2]])
                self.assertEqual([ctrl["ax_min"],ctrl["ax_max"],ctrl["az_max"]],[-2.5,2.5,3.2])
                self.assertTrue(ctrl["CostCritic"]["enabled"])
                self.assertEqual(c["general_goal_checker"]["xy_goal_tolerance"],.10)
                self.assertEqual(c["general_goal_checker"]["yaw_goal_tolerance"],.25)
                self.assertEqual(c["progress_checker"]["required_movement_radius"],.10)
                self.assertEqual(c["progress_checker"]["movement_time_allowance"],20.)
                self.assertEqual(original["controller_server"]["ros__parameters"]["FollowPath"]["vx_max"],.5)
                original["controller_server"]["ros__parameters"]["FollowPath"]["motion_model"]="Omni"
                with self.assertRaises(ValueError):
                    parameters(r,m,original,{"slam_toolbox":{"ros__parameters":{}}})

    def test_generated_bundle_hash_and_wrong_robot(self):
        r=registry("C01")[0]
        robot=ROOT/r["directory"]/"robot"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            nav=p/"nav.yaml"; nav.write_text(yaml.safe_dump(template()))
            slam=p/"slam.yaml"; slam.write_text(yaml.safe_dump({"slam_toolbox":{"ros__parameters":{}}}))
            out=p/"bundle"
            main(["--id","C01","--out",str(out),"--scenario","--nav2-params",str(nav),"--slam-params",str(slam)])
            self.assertEqual(verify_bundle("C01",robot,out),out)
            with self.assertRaises(ValueError):
                verify_bundle("C02",ROOT/registry("C02")[0]["directory"]/"robot",out)
            (out/"robot.urdf").write_text("tampered")
            with self.assertRaises(ValueError):
                verify_bundle("C01",robot,out)
