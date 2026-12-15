"""C21 simulation adapter contracts, no ROS or Torch required."""
import importlib.util
import unittest
import numpy as np
from build import ROOT, registry, generate

path = ROOT / registry("C21")[0]["directory"] / "robot/research.py"
spec = importlib.util.spec_from_file_location("local_c21", path)
c21 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c21)


class PioneerTest(unittest.TestCase):
    def test_action_and_goal_frame(self):
        np.testing.assert_allclose(c21.observation([0,0,np.pi/2,0],[0,1],3),[1,0,1,0,1],atol=1e-10)
        np.testing.assert_allclose(c21.bounded_command([100,-100]),[.12,-.35])
        with self.assertRaises(ValueError):
            c21.bounded_command([np.nan,0])

    def test_scan_and_reward(self):
        self.assertEqual(c21.scan_min(np.full(1080,2.),.08,8.),2.)
        with self.assertRaises(ValueError):
            c21.scan_min(np.full(1080,np.inf),.08,8.)
        a=np.array([0,0,1.,0,1]); b=np.array([0,0,.9,0,1])
        self.assertGreater(c21.reward(a,b,[.1,0],2.,.3),0)

    def test_feedback_gates_are_unchanged(self):
        state={"scan":(1000000000,1.0,10.),"odom":(1000000000,[0,0,0,0],10.),
               "truth":(1000000000,[0,0],10.)}
        self.assertIsNone(c21.feedback_issue(state,11.,1,1,.3))
        self.assertEqual(c21.feedback_issue(state,12.,1,1,.3),"stale feedback")
        self.assertEqual(c21.feedback_issue(state,11.,0,1,.3),"exclusive command route")
        self.assertEqual(c21.feedback_issue({},11.,1,1,.3),"missing feedback")
        bad=dict(state,scan=(1000000000,.5,10.))
        self.assertEqual(c21.feedback_issue(bad,11.,1,1,.3),"conservative clearance")
        bad=dict(state,scan=(1000000000,None,10.))
        self.assertEqual(c21.feedback_issue(bad,11.,1,1,.3),"invalid scan")
        skew=dict(state,scan=(1350000001,1.,10.))
        self.assertEqual(c21.feedback_issue(skew,11.,1,1,.3),"feedback timestamp skew")

    def test_exclusive_bridge(self):
        r=registry("C21")[0]
        _,_,normal,m=generate(r)
        self.assertFalse(m["ppo_control"])
        _,_,pilot,m=generate(r,ppo_control=True)
        self.assertTrue(m["ppo_control"])
        self.assertEqual([x["ros_topic_name"] for x in normal if x["direction"]=="ROS_TO_GZ"],["/cmd_vel"])
        self.assertEqual([x["ros_topic_name"] for x in pilot if x["direction"]=="ROS_TO_GZ"],[c21.TOPIC])
        self.assertTrue(any(x["ros_topic_name"]=="/c21/ground_truth" for x in pilot))
        with self.assertRaises(ValueError):
            generate(registry("C20")[0],ppo_control=True)
        with self.assertRaises(ValueError):
            generate(r,research_scene=True,ppo_control=True)
