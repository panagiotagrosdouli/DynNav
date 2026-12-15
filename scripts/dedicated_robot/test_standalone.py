"""Verify the independently addressable entry points without a ROS installation."""
import subprocess
import sys
import unittest

from build import registry
from run_robot import ROOT, MISSION_IDS, mission_command


class StandaloneTest(unittest.TestCase):
    def test_all_launchers(self):
        for robot in registry(",".join(f"C{i:02d}" for i in range(1, 27))):
            with self.subTest(id=robot["id"]):
                launch = ROOT / robot["directory"] / "robot/launch.py"
                proc = subprocess.run([sys.executable, str(launch), "--help"],
                                      capture_output=True, text=True, timeout=10)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(robot["id"] + " dedicated", proc.stdout)
                self.assertIn("--check-only", proc.stdout)

    def test_mission_routes(self):
        for rid in sorted(MISSION_IDS):
            with self.subTest(id=rid):
                cmd = mission_command(rid, ROOT / "unused", 0.4)
                self.assertTrue(__import__("pathlib").Path(cmd[1]).is_file())
                self.assertNotIn("TurtleBot3", " ".join(cmd))
        for i in range(11, 27):
            if f"C{i:02d}" in MISSION_IDS:
                continue
            with self.assertRaises(ValueError):
                mission_command(f"C{i:02d}", ROOT / "unused", 0.4)


if __name__ == "__main__":
    unittest.main()
