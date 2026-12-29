"""Fixture-only tests for recording provenance and README publication."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from video_evidence import END, FILES, ROOT, START, publish, record


class VideoEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.artifact = self.root / "artifact"
        self.artifact.mkdir()
        (self.artifact / "source_revision.txt").write_text("a" * 40 + "\n")
        (self.artifact / "mission.mp4").write_bytes(b"fixture only")
        (self.artifact / "preview.gif").write_bytes(b"GIF89afixture only")
        (self.artifact / "windows.txt").write_text("Gazebo and RViz fixture")
        (self.artifact / "video_metadata.json").write_text(json.dumps({
            "format": {"duration": "2.5"}, "streams": [{"codec_type": "video"}],
        }))
        self.robot = self.root / "contributions/01_example"
        (self.robot / "robot").mkdir(parents=True)
        self.readme = self.robot / "README.md"
        self.original = f"# Title\n\n{START}\npending\n{END}\n\nKeep historical text.\n"
        self.readme.write_text(self.original)
        config = self.root / "configs/contributions"
        config.mkdir(parents=True)
        (config / "robot_fleet.json").write_text(json.dumps({"robots": [
            {"id": "C01", "directory": "contributions/01_example"}]}))
        self.url = "https://github.com/panagiotagrosdouli/DynNav/actions/runs/42/artifacts/13"

    def record_fixture(self, status=0, scope="scoped_experiment"):
        with patch.dict(os.environ, {"GITHUB_RUN_ID": "42"}):
            return record(self.artifact, "C01", "default", scope, status)

    def test_record_and_publish_failure(self):
        result = self.record_fixture(6)
        self.assertEqual(set(result["sha256"]), set(FILES))
        publish(self.artifact, self.url, self.root)
        text = self.readme.read_text()
        self.assertIn("failed (exit 6)", text)
        self.assertIn("Keep historical text.", text)
        self.assertIn("robot/research_video.gif", text)
        self.assertIn(self.url, text)
        self.assertEqual((self.robot / "robot/research_video.gif").read_bytes(),
                         (self.artifact / "preview.gif").read_bytes())

    def test_readiness_not_research_success(self):
        self.record_fixture(scope="base_readiness_only")
        publish(self.artifact, self.url, self.root)
        self.assertIn("base readiness only", self.readme.read_text())
        self.assertIn("execution only", self.readme.read_text())

    def test_wrong_run_does_not_change_readme(self):
        self.record_fixture()
        with self.assertRaises(ValueError):
            publish(self.artifact, self.url.replace("/42/", "/43/"), self.root)
        self.assertEqual(self.readme.read_text(), self.original)

    def test_corrupt_file_does_not_publish(self):
        self.record_fixture()
        (self.artifact / "preview.gif").write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            publish(self.artifact, self.url, self.root)
        self.assertFalse((self.robot / "robot/research_video.gif").exists())

    def test_reject_theory_as_robot(self):
        with patch.dict(os.environ, {"GITHUB_RUN_ID": "42"}):
            with self.assertRaises(ValueError):
                record(self.artifact, "C27", "default", "scoped_experiment", 0)

    def test_explicit_theory_reference_publication(self):
        directory = self.root / "contributions/27_Recoverability_Theory"
        (directory / "reference").mkdir(parents=True)
        readme = directory / "README.md"
        readme.write_text(self.original)
        with patch.dict(os.environ, {"GITHUB_RUN_ID": "42"}):
            record(self.artifact, "C27", "default", "theory_reference", 0)
        publish(self.artifact, self.url, self.root)
        self.assertIn("reference/research_video.gif", readme.read_text())
        self.assertTrue((directory / "reference/research_video.json").exists())
        self.assertFalse((directory / "robot").exists())
        with patch.dict(os.environ, {"GITHUB_RUN_ID": "42"}):
            with self.assertRaises(ValueError):
                record(self.artifact, "C01", "default", "theory_reference", 0)

    def test_no_provenance_no_record(self):
        with patch.dict(os.environ, {"GITHUB_RUN_ID": ""}):
            with self.assertRaises(ValueError):
                record(self.artifact, "C01", "default", "scoped_experiment", 0)


class RepositoryReadmeContracts(unittest.TestCase):
    def test_all_contribution_readmes_have_managed_block(self):
        robots = json.loads((ROOT / "configs/contributions/robot_fleet.json").read_text())["robots"]
        tracks = json.loads((ROOT / "configs/contributions/dataset_program.json").read_text())["tracks"]
        self.assertEqual(len(robots), 26)
        self.assertEqual(len(tracks), 27)
        robots.append({"id": "C27", "directory": "contributions/27_Recoverability_Theory"})
        for robot, track in zip(robots, tracks, strict=False):
            self.assertEqual(robot["id"], track["id"])
            text = (ROOT / robot["directory"] / "README.md").read_text()
            self.assertEqual(text.count(START), 1, robot["id"])
            self.assertEqual(text.count(END), 1, robot["id"])
            self.assertIn(track["official_source"], text)
            self.assertIn(track["retained_report"], text)
            self.assertIn(track["remaining_gate"], text)


if __name__ == "__main__":
    unittest.main()
