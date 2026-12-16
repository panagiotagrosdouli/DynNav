"""Regression checks for the publication preflight, using copies of retained data."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from check_numeric_evidence import ROOT, check


class NumericEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("main.tex", "evidence_manifest.json", "unavoidable_scenario_tied.csv",
                     "unavoidable_scenario_improved.csv", "unavoidable_difference_ranked.csv"):
            shutil.copyfile(ROOT / name, self.root / name)

    def replace(self, name, old, new):
        path = self.root / name
        original = path.read_text()
        self.assertIn(old, original)
        path.write_text(original.replace(old, new, 1))

    def test_retained_primary_counts(self):
        report = check(self.root)
        self.assertTrue(report["passed"])
        self.assertEqual(report["primary"]["state_only_failures"], 17862)
        self.assertEqual(report["primary"]["history_failures"], 15985)
        self.assertEqual(report["primary"]["improved"], 36)
        low, high = report["primary"]["bootstrap_95"]
        self.assertAlmostEqual(low, -0.109, places=10)
        self.assertAlmostEqual(high, -0.04983333333333333, places=10)

    def test_reject_duplicate_scenario(self):
        self.replace("unavoidable_scenario_tied.csv", "frozen_01,", "frozen_00,")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check(self.root)

    def test_reject_off_grid_rate(self):
        self.replace("unavoidable_scenario_tied.csv", "0.896,0.896", "0.895,0.895")
        with self.assertRaisesRegex(ValueError, "trial grid"):
            check(self.root)

    def test_reject_inconsistent_rank(self):
        self.replace("unavoidable_difference_ranked.csv", "-0.632000", "-0.631000")
        with self.assertRaisesRegex(ValueError, "ranked difference"):
            check(self.root)

    def test_reject_table_change(self):
        self.replace("main.tex", "& 0.7443 &", "& 0.7444 &")
        with self.assertRaisesRegex(ValueError, "Primary table mismatch"):
            check(self.root)

    def test_reject_manifest_aggregate_change(self):
        path = self.root / "evidence_manifest.json"
        m = json.loads(path.read_text())
        m["reviewer_measurement_expansion"]["aggregate"]["history_exact"]["return_infeasible_rate"] = 0.5
        path.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, "Primary aggregate mismatch"):
            check(self.root)

    def test_reject_manifest_interval_change(self):
        path = self.root / "evidence_manifest.json"
        m = json.loads(path.read_text())
        effect = m["reviewer_measurement_expansion"]["aggregate"][
            "history_vs_state_only_exact_scenario_risk_difference"]
        effect["bootstrap_95"] = [-0.10, -0.04]
        path.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, "Primary bootstrap interval mismatch"):
            check(self.root)

    def test_reject_bootstrap_seed_change(self):
        path = self.root / "evidence_manifest.json"
        m = json.loads(path.read_text())
        m["reviewer_measurement_expansion"]["generator_seed"] = 20260926
        path.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, "Frozen bootstrap seed changed"):
            check(self.root)

    def test_reject_timing_change(self):
        self.replace("main.tex", "72 & 36 & 5.16 & 5.74", "72 & 36 & 5.16 & 5.75")
        with self.assertRaisesRegex(ValueError, "Scaling table mismatch"):
            check(self.root)


if __name__ == "__main__":
    unittest.main()
