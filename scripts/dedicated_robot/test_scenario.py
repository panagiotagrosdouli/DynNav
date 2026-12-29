"""All 26 explicit scenes preserve the frozen commissioning contracts."""
import json
import unittest
import xml.etree.ElementTree as ET

from build import ROOT, generate, registry


class ScenarioTest(unittest.TestCase):
    def test_all_individual_scenes(self):
        names=set()
        hashes=set()
        for r in registry(",".join(f"C{i:02d}" for i in range(1,27))):
            with self.subTest(id=r["id"]):
                default, urdf, bridge, baseline=generate(r)
                sdf, u, b, m=generate(r,research_scene=True)
                w=ET.fromstring(sdf).find("world")
                old=ET.fromstring(default).find("world")
                self.assertEqual(m["world_variant"],"research_scene")
                self.assertEqual(baseline["world_variant"],"commissioning")
                self.assertEqual(m["source_sha256"],baseline["source_sha256"])
                self.assertEqual(u,urdf)
                self.assertEqual(b,bridge)
                self.assertEqual(m["bounding_radius_m"],baseline["bounding_radius_m"])
                self.assertEqual(w.get("name"),m["world_name"])
                self.assertNotIn(w.get("name"),names)
                self.assertNotIn(m["scenario_sha256"],hashes)
                names.add(w.get("name"))
                hashes.add(m["scenario_sha256"])
                self.assertEqual(len(w.findall("model"))-len(old.findall("model")),
                                 m["scenario_fixture_count"] - (3 if r["id"]=="C26" else 0))
                scene=json.loads((ROOT/r["directory"]/"robot/scenario.json").read_text())
                for fixture in scene["fixtures"]:
                    model=w.find("model[@name='"+fixture["name"]+"']")
                    self.assertIsNotNone(model)
                    self.assertEqual(model.findtext("static"),"true")
                    self.assertIsNotNone(model.find("link/collision/geometry/box"))
                self.assertFalse(any("ground_truth" in t["gz_topic_name"] for t in b))
        self.assertEqual(len(names),26)
