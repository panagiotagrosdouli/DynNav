"""C26 consensus arithmetic and independent simulated model contracts."""
import importlib.util
import unittest
import xml.etree.ElementTree as ET

import numpy as np
from build import ROOT, generate, registry

path=ROOT/registry("C26")[0]["directory"]/"robot/research.py"
spec=importlib.util.spec_from_file_location("local_c26",path)
c26=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c26)


class ConsensusTest(unittest.TestCase):
    def test_ros_topic_tokens(self):
        names=[c26.consensus_topic(i) for i in range(len(c26.NAMES))]
        self.assertEqual(len(set(names)),4)
        for name in names:
            self.assertRegex(name,r"^/c26/consensus/agent_[0-3]$")
            for token in name.split("/")[1:]:
                self.assertRegex(token,r"^[A-Za-z_][A-Za-z0-9_]*$")
        for invalid in (-1,4,True):
            with self.assertRaises(ValueError):
                c26.consensus_topic(invalid)

    def test_ring_convergence(self):
        values=np.array([[0,0],[-1.5,1.5],[-1.5,-1.5],[1.5,-1.5]])
        mean=values.mean(axis=0)
        for _ in range(c26.ROUNDS):
            values=np.array([c26.update(values[i],[values[j] for j in c26.neighbors(i)]) for i in range(4)])
            np.testing.assert_allclose(values.mean(axis=0),mean,atol=1e-10)
        self.assertLess(np.linalg.norm(values-mean,axis=1).max(),.01)
        with self.assertRaises(ValueError):
            c26.update([0,0],[[0,0]])

    def test_four_models_no_peer_command_bridge(self):
        sdf,_,bridge,_=generate(registry("C26")[0])
        root=ET.fromstring(sdf)
        for name in c26.NAMES:
            robot=root.find(f"world/model[@name='{name}']")
            self.assertIsNotNone(robot)
            self.assertEqual(robot.findtext("plugin[@name='gz::sim::systems::OdometryPublisher']/odom_topic"),
                             f"/model/{name}/ground_truth")
        self.assertFalse(any("peer" in t["gz_topic_name"] or "ground_truth" in t["gz_topic_name"] for t in bridge))
