"""Synthetic arithmetic/trace contracts; not actual DDS execution evidence."""
import copy
import importlib.util
import unittest
import numpy as np
from build import ROOT, registry
from run_robot import mission_command

path=ROOT/registry("C26")[0]["directory"]/"robot/independent_research.py"
spec=importlib.util.spec_from_file_location("c26_independent",path)
c26=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c26)


def fixture():
    initial=np.array([[0.,0.],[-1.5,1.5],[-1.5,-1.5],[1.5,-1.5]])
    trace=[initial]
    for _ in range(c26.ROUNDS):
        old=trace[-1]
        trace.append((old+np.roll(old,1,axis=0)+np.roll(old,-1,axis=0))/3.)
    states=np.stack(trace,axis=1)
    return [dict(agent=i,model=c26.MODELS[i],pid=100+i,passed=True,
                 initial_pose=dict(stamp_ns=100,xy=initial[i].tolist()),
                 final_pose=dict(stamp_ns=200,xy=initial[i].tolist()),
                 states=states[i].tolist(),
                 received=[dict(round=k,**{"from":j},estimate=states[j,k].tolist())
                           for k in range(c26.ROUNDS) for j in c26.neighbors(i)])
            for i in range(c26.N)]


class IndependentConsensusTest(unittest.TestCase):
    def test_valid_ros_topics_and_passive_bridges(self):
        for i,b in enumerate(c26.bridge_config()):
            self.assertEqual(b["direction"],"GZ_TO_ROS")
            self.assertEqual(b["ros_topic_name"],c26.pose_topic(i))
            for topic in (c26.pose_topic(i),c26.state_topic(i)):
                for token in topic.split("/")[1:]:
                    self.assertRegex(token,r"^[A-Za-z_][A-Za-z0-9_]*$")
        for i in (True,-1,4,0.5):
            with self.assertRaises(ValueError):
                c26.state_topic(i)

    def test_known_answer_trace(self):
        report=c26.audit(fixture())
        self.assertTrue(report["passed"])
        self.assertEqual(report["received_messages_used"],160)

    def test_forged_sender_and_duplicate_pid(self):
        rows=fixture()
        rows[0]["received"][0]["estimate"]=[10.,10.]
        with self.assertRaises(ValueError):
            c26.audit(rows)
        rows=fixture();rows[1]["pid"]=rows[0]["pid"]
        with self.assertRaises(ValueError):
            c26.audit(rows)

    def test_movement_is_not_stationary_evidence(self):
        rows=fixture();rows[0]["final_pose"]["xy"]=[1.,0.]
        self.assertFalse(c26.audit(rows)["passed"])

    def test_distinct_cli_modes(self):
        baseline=mission_command("C26",ROOT/"unused",.4)
        independent=mission_command("C26",ROOT/"unused",.4,independent_consensus=True)
        self.assertTrue(baseline[1].endswith("/research.py"))
        self.assertTrue(independent[1].endswith("/independent_research.py"))
        with self.assertRaises(ValueError):
            mission_command("C22",ROOT/"unused",.4,independent_consensus=True)
