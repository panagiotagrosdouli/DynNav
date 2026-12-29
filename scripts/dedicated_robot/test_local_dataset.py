import json
import tempfile
import unittest
from pathlib import Path

from local_dataset import ROOT, validate, verify_calibration


class DatasetTest(unittest.TestCase):
    def test_all(self):
        robots=json.loads((ROOT/"configs/contributions/robot_fleet.json").read_text())["robots"]
        for r in robots:
            with self.subTest(id=r["id"]):
                v=validate(r["id"],ROOT/r["directory"]/"robot")
                self.assertEqual(v["status"],"HISTORICAL_CONTRACT_VERIFIED")
                self.assertEqual(v["physical_calibration"]["status"],"MISSING")
                self.assertFalse(v["full_real_world_validation"])

    def test_missing_original_measurements(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"manifest.json"
            p.write_text(json.dumps(dict(id="C01",physical_robot_id="fixture",operator="fixture",
                measurement_date="2026-01-01",measurements=[dict(role="geometry",measurement="fixture",
                method="fixture",units="m",uncertainty="fixture",artifacts=[dict(path="missing",sha256="0"*64)])])))
            with self.assertRaises(ValueError):
                verify_calibration(p,"C01",["geometry"])
