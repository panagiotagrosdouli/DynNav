"""C22 scheduler and bridge contracts without ROS or Torch."""
import importlib.util
import unittest

from build import ROOT, generate, registry
from run_robot import mission_command

path=ROOT/registry("C22")[0]["directory"]/"robot/research.py"
spec=importlib.util.spec_from_file_location("mentor_research",path)
mentor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mentor)


class MentorTest(unittest.TestCase):
    def test_schedule(self):
        for strategy,expected in (("curriculum",[.18,.36,.54]),("fixed_target",[.54]*3)):
            scheduler=mentor.make_scheduler(strategy)
            values=[]
            for _ in range(3):
                values.append(scheduler.current.goal_dist_range[0])
                scheduler.record_episode(False)
            self.assertEqual(values,expected)
        with self.assertRaises(ValueError):
            mentor.make_scheduler("unknown")

    def test_bridge_and_routing(self):
        r=registry("C22")[0]
        _,_,normal,m=generate(r)
        self.assertFalse(m["ppo_control"])
        self.assertEqual(m["simulation_lidar_rate_hz"],5.)
        _,_,pilot,m=generate(r,ppo_control=True)
        self.assertTrue(m["ppo_control"])
        self.assertEqual(m["simulation_lidar_rate_hz"],10.)
        self.assertEqual([x["ros_topic_name"] for x in normal if x["direction"]=="ROS_TO_GZ"],["/cmd_vel"])
        self.assertEqual([x["ros_topic_name"] for x in pilot if x["direction"]=="ROS_TO_GZ"],["/c22/ppo_cmd_vel"])
        self.assertTrue(any(x["ros_topic_name"]=="/c22/ground_truth" for x in pilot))
        self.assertEqual(mission_command("C22",ROOT/"unused",.4,True)[-2:],["--strategy","fixed_target"])
        with self.assertRaises(ValueError):
            mission_command("C21",ROOT/"unused",.4,True)
