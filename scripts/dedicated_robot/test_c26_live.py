"""C26 protocol and bundle contracts; synthetic traces are not DDS evidence."""
import copy
import importlib.util
import unittest
import xml.etree.ElementTree as ET
import numpy as np
from build import ROOT,registry,generate
from test_c26_topics import TopicContractTest  # collected by unittest with this module

path=ROOT/registry("C26")[0]["directory"]/"robot/research.py"
spec=importlib.util.spec_from_file_location("local_c26",path)
c26=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c26)


def fixture():
    x=np.array([[0,0],[-1.5,1.5],[-1.5,-1.5],[1.5,-1.5]],float)
    history=[x.copy()]
    for _ in range(c26.ROUNDS):
        x=np.stack([c26.update(x[i],*[x[p] for p in c26.neighbors(i)]) for i in range(4)])
        history.append(x)
    a=np.stack(history,axis=1)
    return [dict(agent=i,model=c26.MODELS[i],pid=i+100,passed=True,
                 initial_pose=dict(stamp_ns=1000000000,xy=a[i,0].tolist()),
                 final_pose=dict(stamp_ns=2000000000,xy=a[i,0].tolist()),states=a[i].tolist(),
                 received=[dict(round=k,**{"from":p},estimate=a[p,k].tolist())
                           for k in range(c26.ROUNDS) for p in c26.neighbors(i)]) for i in range(4)]


class HarmoniaTest(unittest.TestCase):
    def test_trace_convergence(self):
        report=c26.audit(fixture())
        self.assertTrue(report["passed"])
        self.assertEqual(report["received_messages_used"],160)
        self.assertLess(report["max_centroid_error_m"][-1],1e-4)
        self.assertLess(report["max_mean_drift_m"],1e-10)

    def test_inconsistent_message_rejected(self):
        a=fixture()
        a[0]["received"][0]["estimate"]=[99,99]
        with self.assertRaises(ValueError):
            c26.audit(a)
        a=fixture()
        a[1]["pid"]=a[0]["pid"]
        with self.assertRaises(ValueError):
            c26.audit(a)

    def test_stationarity_is_not_assumed(self):
        a=fixture()
        a[0]["final_pose"]["xy"]=[.2,0]
        self.assertFalse(c26.audit(a)["passed"])

    def test_four_distinct_models_and_passive_bridges(self):
        r=registry("C26")[0]
        sdf,_,bridge,m=generate(r,swarm_consensus=True)
        world=ET.fromstring(sdf).find("world")
        self.assertEqual(m["swarm_models"],c26.MODELS)
        self.assertFalse(any(x["direction"]=="ROS_TO_GZ" for x in bridge))
        self.assertEqual({x["ros_topic_name"] for x in bridge if x["ros_topic_name"].startswith("/c26/consensus/")},
                         {c26.consensus_topic("pose", i) for i in range(c26.N)})
        for i,name in enumerate(c26.MODELS):
            model=world.find(f"model[@name='{name}']")
            self.assertIsNotNone(model)
            self.assertEqual(model.find("plugin[@name='gz::sim::systems::OdometryPublisher']/robot_base_frame").text,name+"/truth")
            self.assertTrue(any(x["ros_topic_name"]==f"/c26/consensus/pose/agent_{i}" and
                                x["gz_topic_name"]==f"/model/{name}/ground_truth" for x in bridge))
        sdf,_,bridge,m=generate(r)
        self.assertFalse(m["swarm_consensus"])
        self.assertEqual(m["swarm_models"],[])
        self.assertTrue(any(x["ros_topic_name"]=="/cmd_vel" for x in bridge))
        with self.assertRaises(ValueError):
            generate(r,research_scene=True,swarm_consensus=True)
        with self.assertRaises(ValueError):
            generate(registry("C25")[0],swarm_consensus=True)
