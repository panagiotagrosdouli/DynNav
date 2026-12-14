"""Check all 26 generated model contracts."""
import unittest
import xml.etree.ElementTree as ET

from build import generate, registry


class DedicatedTest(unittest.TestCase):
    def test_all_26_models(self):
        for r in registry(",".join(f"C{i:02}" for i in range(1,27))):
            with self.subTest(id=r["id"]):
                sdf,urdf,bridge,m=generate(r)
                robot=ET.fromstring(sdf).find("world/model[@name='"+r["namespace"]+"']")
                self.assertIsNotNone(robot)
                scan=robot.find(".//sensor[@name='scan']")
                self.assertIsNotNone(scan)
                self.assertEqual(scan.findtext("lidar/scan/horizontal/samples"),"1080")
                self.assertEqual(m["simulation_lidar_samples"],1080)
                self.assertEqual(m["original_lidar_samples"],180 if "lidar" in r["sensors"] else None)
                u=ET.fromstring(urdf)
                self.assertEqual(u.get("name"),r["namespace"])
                links={l.get("name") for l in u.findall("link")}
                self.assertTrue({"base_footprint","base_link","scan_link","imu_link","left_wheel","right_wheel"}<=links)
                children=[j.find("child").get("link") for j in u.findall("joint")]
                self.assertEqual(len(children),len(set(children)))
                self.assertEqual(set(children),links-{"base_footprint"})
                for j in u.findall("joint"):
                    self.assertIn(j.find("parent").get("link"),links)
                self.assertEqual(m["added_simulation_lidar"],"lidar" not in r["sensors"])
                self.assertEqual(m["physical_robot_trials"],0)
                self.assertEqual(m["planner"],"c01_ergo" if r["id"]=="C01" else "baseline")
                self.assertEqual(len({t["ros_topic_name"] for t in bridge}),len(bridge))
                self.assertFalse(any("ground_truth" in t["gz_topic_name"] for t in bridge))
                self.assertTrue(any(t["ros_topic_name"]=="/joint_states" for t in bridge))
                self.assertTrue(0.25<m["bounding_radius_m"]<0.5)
                if r["id"]=="C09":
                    peer=ET.fromstring(sdf).find("world/model[@name='c09_peer']")
                    self.assertIsNotNone(peer)
                    self.assertEqual(peer.findtext("plugin[@name='gz::sim::systems::OdometryPublisher']/odom_topic"),
                                     "/model/c09_peer/ground_truth")
                    self.assertFalse(any("c09_peer" in t["gz_topic_name"] for t in bridge))
                if r["id"]=="C10":
                    self.assertIsNotNone(ET.fromstring(sdf).find("world/model[@name='declared_person_proxy']"))


if __name__=="__main__":
    unittest.main()
