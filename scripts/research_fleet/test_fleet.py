import json
import unittest
import xml.etree.ElementTree as ET

from fleet_common import ROOT, bridge_config, profile, registry, world


class FleetTest(unittest.TestCase):
    def setUp(self):
        self.robots = registry(",".join(f"C{i:02}" for i in range(1, 27)))

    def test_models_and_namespace(self):
        self.assertEqual(len(self.robots), 26)
        for r in self.robots:
            model = ET.parse(ROOT / r["directory"] / "robot/model.sdf").getroot().find("model")
            self.assertEqual(model.get("name"), r["namespace"])
            sensors = [s.get("name") for s in model.findall(".//sensor")]
            self.assertEqual(set(sensors), {"scan" if s == "lidar" else s for s in r["sensors"]})
            self.assertTrue((ROOT / r["directory"] / "robot/overview.svg").exists())
            self.assertTrue((ROOT / r["directory"] / "robot/README.md").exists())
            self.assertNotEqual(profile(r, 1)[:2], (0, 0))
            self.assertEqual(profile(r, 5)[:2], (0, 0))

    def test_world_and_bridge(self):
        root = ET.fromstring(world(self.robots, True))
        names = [m.get("name") for m in root.findall(".//world/model")]
        self.assertEqual(len(names), 53)
        self.assertEqual(len(set(names)), len(names))
        topics = bridge_config(self.robots, True)
        self.assertEqual(len({t["ros_topic_name"] for t in topics}), len(topics))
        for r in self.robots:
            t = next(t for t in topics if t["ros_topic_name"] == f"/model/{r['namespace']}/cmd_vel")
            self.assertEqual(t["direction"], "ROS_TO_GZ")

    def test_reject_unknown_and_duplicate(self):
        for ids in ("C01,C01", "C99", ""):
            with self.assertRaises(ValueError):
                registry(ids)


if __name__ == "__main__":
    unittest.main()
