"""C21 simulation adapter contracts, no ROS or Torch required."""
import importlib.util
import unittest

import numpy as np
from build import ROOT, generate, registry

path = ROOT / registry("C21")[0]["directory"] / "robot/research.py"
spec = importlib.util.spec_from_file_location("local_c21", path)
c21 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c21)


class PioneerTest(unittest.TestCase):
    def test_feedback_guard_diagnostics(self):
        state={"odom":(1_000_000_000,[0,0,0,0],9.5),
               "scan":(1_200_000_000,1.,9.5),"truth":(1_100_000_000,[0,0],9.5)}
        good=c21.feedback_snapshot(state,10.,1,1,.3)
        self.assertTrue(all(good["checks"].values()))
        stale=c21.feedback_snapshot(state,11.5,1,1,.3)
        self.assertFalse(stale["checks"]["fresh_wall_receipt"])
        skew=dict(state,truth=(1_400_000_000,[0,0],9.5))
        self.assertFalse(c21.feedback_snapshot(skew,10.,1,1,.3)["checks"]["stamp_skew_within_limit"])
        self.assertFalse(c21.feedback_snapshot(state,10.,2,1,.3)["checks"]["exclusive_subscriber"])
        self.assertFalse(c21.feedback_snapshot(state,10.,1,2,.3)["checks"]["exclusive_publisher"])
        missing=dict(state);missing.pop("truth")
        self.assertFalse(c21.feedback_snapshot(missing,10.,1,1,.3)["checks"]["all_streams_present"])
        invalid=dict(state,scan=(1_200_000_000,None,9.5))
        self.assertFalse(c21.feedback_snapshot(invalid,10.,1,1,.3)["checks"]["usable_scan"])
        close=dict(state,scan=(1_200_000_000,.5,9.5))
        self.assertFalse(c21.feedback_snapshot(close,10.,1,1,.3)["checks"]["conservative_clearance"])

    def test_post_optimizer_feedback_requires_new_messages(self):
        prior={"odom":100,"scan":100,"truth":100}
        state={key:(101,None,10.1) for key in prior}
        self.assertTrue(c21.fresh_after_boundary(state,prior,10.))
        for key in prior:
            with self.subTest(key=key):
                self.assertFalse(c21.fresh_after_boundary(dict(state,**{key:(100,None,10.1)}),prior,10.))
                self.assertFalse(c21.fresh_after_boundary(dict(state,**{key:(101,None,9.9)}),prior,10.))
                missing=dict(state);missing.pop(key)
                self.assertFalse(c21.fresh_after_boundary(missing,prior,10.))

    def test_negative_receipt_age_rejected(self):
        state={"odom":(100,[0,0,0,0],10.1),"scan":(100,1.,9.5),"truth":(100,[0,0],9.5)}
        self.assertFalse(c21.feedback_snapshot(state,10.,1,1,.3)["checks"]["fresh_wall_receipt"])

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

    def test_exclusive_bridge(self):
        r=registry("C21")[0]
        _,_,normal,m=generate(r)
        self.assertFalse(m["ppo_control"])
        self.assertEqual(m["simulation_lidar_rate_hz"],5.)
        _,_,pilot,m=generate(r,ppo_control=True)
        self.assertTrue(m["ppo_control"])
        self.assertEqual(m["simulation_lidar_rate_hz"],10.)
        self.assertEqual([x["ros_topic_name"] for x in normal if x["direction"]=="ROS_TO_GZ"],["/cmd_vel"])
        self.assertEqual([x["ros_topic_name"] for x in pilot if x["direction"]=="ROS_TO_GZ"],[c21.TOPIC])
        self.assertTrue(any(x["ros_topic_name"]=="/c21/ground_truth" for x in pilot))
        with self.assertRaises(ValueError):
            generate(registry("C20")[0],ppo_control=True)
        with self.assertRaises(ValueError):
            generate(r,research_scene=True,ppo_control=True)
