"""The committed queue outcome, not raw child success, governs attempt receipts."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from orchestrator.queue import Queue
from orchestrator.worker import run_one


class ReceiptFencing(unittest.TestCase):
    def run_case(self, mode, expected):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "input.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("evidence.txt", "fixture")
            now = [100.0]
            q = Queue(root / "queue.db", clock=lambda: now[0])
            q.submit("one", "11", "archive",
                     {"path": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()},
                     "receipt-test", attempts=1 if mode == "terminal" else 2, timeout=30)
            original = q.finish

            def finish(ident, token, ok, result, **kwargs):
                self.assertTrue(ok, result)
                if mode in ("stop", "terminal"):
                    q.control("stop")
                    q.control("resume_all")
                elif mode == "pause":
                    q.control("pause", "11")
                    q.control("resume", "11")
                elif mode == "expired":
                    now[0] += 1000
                return original(ident, token, ok, result, **kwargs)

            with patch.object(q, "finish", finish):
                self.assertTrue(run_one(q, "fixture", root, root / "work"))
            receipts = list((root / "work").glob("*/*/receipt.json"))
            if mode == "expired":
                self.assertEqual(receipts, [])
                return
            state = q.snapshot()["tasks"][0]["state"]
            self.assertEqual(state, expected)
            self.assertEqual(len(receipts), 1)
            receipt = json.loads(receipts[0].read_text())
            self.assertIs(receipt["worker_reported_ok"], True)
            self.assertIs(receipt["worker_ok"], expected == "done")
            self.assertEqual(receipt["task_state"], expected)

    def test_normal(self):
        self.run_case("normal", "done")

    def test_stop_then_resume(self):
        self.run_case("stop", "queued")

    def test_pause_then_resume(self):
        self.run_case("pause", "queued")

    def test_cancelled_terminal_attempt(self):
        self.run_case("terminal", "failed")

    def test_expired_lease_does_not_publish(self):
        self.run_case("expired", None)


if __name__ == "__main__":
    unittest.main()
