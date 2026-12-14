import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from record_mission import MCAP_MAGIC, stop_process, validate_bag


class RecordingTests(unittest.TestCase):
    def test_interrupt_and_bounded_escalation(self):
        for ignore in (False, True):
            code = ("import signal,time; "
                    + ("signal.signal(signal.SIGINT, signal.SIG_IGN); " if ignore else "")
                    + "print('ready',flush=True); time.sleep(60)")
            child = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
            try:
                self.assertEqual(child.stdout.readline().strip(), b"ready")
                result = stop_process(child, grace=.2)
                self.assertEqual(result["escalation"], "SIGTERM" if ignore else "SIGINT")
                self.assertIsNotNone(child.poll())
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
                child.stdout.close()

    def test_missing_metadata_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                validate_bag(Path(root), ["/scan"])

    def test_framing_and_topic_count_gate(self):
        import json
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)
            # Structural fixture only: not a real MCAP recording.
            (p / "metadata.yaml").write_text(json.dumps({"rosbag2_bagfile_information": {
                "storage_identifier": "mcap", "message_count": 1,
                "topics_with_message_count": [{"topic_metadata": {"name": "/scan"}, "message_count": 1}],
                "relative_file_paths": ["bag_0.mcap"]}}))
            f = p / "bag_0.mcap"
            f.write_bytes(MCAP_MAGIC + b"fixture" + MCAP_MAGIC)
            self.assertEqual(validate_bag(p, ["/scan"])["message_count"], 1)
            with self.assertRaises(ValueError):
                validate_bag(p, ["/odom"])
            f.write_bytes(MCAP_MAGIC + b"truncated")
            with self.assertRaises(ValueError):
                validate_bag(p, ["/scan"])


if __name__ == "__main__":
    unittest.main()
