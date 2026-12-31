import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml
from recording_view import GAZEBO, rviz_view

ROOT = Path(__file__).resolve().parents[2]


class RecordingView(unittest.TestCase):
    def test_every_robot_keeps_its_displays_without_panels(self):
        files = sorted(ROOT.glob("contributions/*/robot/robot.rviz"))
        self.assertEqual(len(files), 26)
        for path in files:
            before = [d["Name"] for d in yaml.safe_load(path.read_text())["Visualization Manager"]["Displays"]]
            view = rviz_view(yaml.safe_load(path.read_text()))
            self.assertEqual([d["Name"] for d in view["Visualization Manager"]["Displays"]], before)
            self.assertEqual(view["Panels"], [])

    def test_gazebo_layout_is_well_formed(self):
        root = ET.fromstring("<c>" + GAZEBO.split("?>", 1)[1] + "</c>")
        self.assertEqual([p.get("filename") for p in root.findall("plugin")], ["MinimalScene", "GzSceneManager"])


if __name__ == "__main__":
    unittest.main()
