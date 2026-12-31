import json
import tempfile
import unittest
from pathlib import Path

from stage_video_candidates import FILES, candidate, digest


class Candidate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "dedicated-C01"
        self.folder.mkdir()
        for name in FILES:
            (self.folder / name).write_text(name)
        self.report = {"contribution": "C01", "arm": "default", "run_id": "7", "physical_robot_trials": 0,
                       "experiment_exit_code": 1, "duration_seconds": 3, "source_revision": "a" * 40,
                       "scope": "scoped_experiment", "sha256": {n: digest(self.folder / n) for n in FILES}}

    def row(self):
        (self.folder / "video_evidence.json").write_text(json.dumps(self.report))
        return candidate(self.folder, {"dedicated-C01": 5}, 7)

    def test_keeps_a_failed_outcome(self):
        self.assertEqual((self.row()["exit_code"], self.row()["artifact_id"]), (1, 5))

    def test_rejects_changed_media_and_other_runs(self):
        self.report["run_id"] = "8"
        self.assertRaises(ValueError, self.row)
        self.report["run_id"] = "7"
        (self.folder / "preview.gif").write_text("other")
        self.assertRaises(ValueError, self.row)

    def test_skips_the_second_arm(self):
        self.report["arm"] = "fixed_target"
        self.assertIsNone(self.row())


if __name__ == "__main__":
    unittest.main()
