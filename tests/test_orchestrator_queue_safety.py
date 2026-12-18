"""Regression cases for canonical scheduler lease and containment contracts."""

import tempfile
import unittest
from pathlib import Path

from orchestrator.queue import Queue


class QueueSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.now = 1_000.0

    def queue(self, name, workers=1):
        return Queue(self.root / f"{name}.db", workers=workers, clock=lambda: self.now)

    def test_invalid_claim_leases_leave_task_queued(self):
        for i, lease in enumerate((True, False, None, "30", [], 10**400,
                                   float("nan"), float("inf"), float("-inf"),
                                   0.5, 301)):
            with self.subTest(case=i):
                q = self.queue(f"claim-{i}")
                q.submit("audit", "01", "archive", {}, "input")
                with self.assertRaises(ValueError):
                    q.claim("invalid", lease=lease)
                self.assertEqual(q.snapshot()["tasks"][0]["state"], "queued")
                self.assertEqual(q.snapshot()["tasks"][0]["attempts"], 0)

    def test_invalid_heartbeat_leases_do_not_change_live_lease(self):
        for i, lease in enumerate((True, False, None, "30", [], 10**400,
                                   float("nan"), float("inf"), float("-inf"),
                                   0.5, 301)):
            with self.subTest(case=i):
                q = self.queue(f"heartbeat-{i}")
                q.submit("audit", "01", "archive", {}, "input")
                task = q.claim("valid", lease=30)
                with self.assertRaises(ValueError):
                    q.heartbeat("audit", task["token"], lease=lease)
                with q.tx() as c:
                    row = c.execute("SELECT lease, heartbeat FROM tasks").fetchone()
                    self.assertEqual(tuple(row), (self.now + 30, self.now))

    def test_fractional_leases_remain_supported(self):
        q = self.queue("fractional")
        q.submit("audit", "01", "archive", {}, "input")
        task = q.claim("valid", lease=1.5)
        self.assertEqual(task["lease"], self.now + 1.5)
        self.now += 1
        self.assertTrue(q.heartbeat("audit", task["token"], lease=2.5))
        with q.tx() as c:
            self.assertEqual(c.execute("SELECT lease FROM tasks").fetchone()[0],
                             self.now + 2.5)

    def test_missing_legacy_local_lease_recovered_and_fenced(self):
        q = self.queue("legacy-local")
        q.submit("audit", "01", "archive", {}, "input")
        task = q.claim("old")
        # A legacy nonfinite lease serialized by SQLite as NULL could strand
        # a running row. Inject this persisted state; no worker is launched.
        with q.tx() as c:
            c.execute("UPDATE tasks SET lease=NULL WHERE id='audit'")
        self.assertEqual(q.snapshot()["tasks"][0]["state"], "queued")
        self.assertFalse(q.finish("audit", task["token"], True, {}))
        self.now += 3
        new = q.claim("new")
        self.assertEqual(new["attempts"], 2)
        self.assertNotEqual(new["token"], task["token"])
        self.assertTrue(q.finish("audit", new["token"], True, {}))

    def test_missing_legacy_external_lease_quarantined(self):
        q = self.queue("legacy-external", workers=2)
        q.submit("external", "01", "codex", {}, "input")
        old = q.claim("old")
        with q.tx() as c:
            c.execute("UPDATE tasks SET lease=NULL WHERE id='external'")
        snap = q.snapshot()
        self.assertEqual(snap["tasks"][0]["state"], "failed")
        self.assertEqual(snap["quarantines"][0]["task"], "external")
        self.assertFalse(q.finish("external", old["token"], True, {}))

    def test_expired_external_lease_still_reserves_worker_capacity(self):
        q = self.queue("orphan-slot")
        q.submit("external", "01", "codex", {}, "input", priority=1)
        q.submit("audit", "02", "archive", {}, "separate")
        external = q.claim("old", lease=1)
        self.assertEqual(external["id"], "external")
        self.now += 2
        # An expired external lease is not proof the old process has stopped.
        # An unrelated role must not consume the last global worker slot.
        self.assertIsNone(q.claim("new"))
        snap = q.snapshot()
        self.assertEqual(snap["quarantines"][0]["task"], "external")
        self.assertEqual({row["id"]: row["state"] for row in snap["tasks"]},
                         {"external": "failed", "audit": "queued"})

    def test_partial_remaining_capacity_operates_and_blocks_extra_claim(self):
        q = self.queue("remaining", workers=2)
        q.submit("external", "01", "codex", {}, "external", priority=1)
        q.submit("audit-a", "02", "archive", {}, "a")
        q.submit("audit-b", "03", "archive", {}, "b")
        external = q.claim("old", lease=1)
        self.assertEqual(external["id"], "external")
        self.now += 2
        a = q.claim("new")
        self.assertEqual(a["id"], "audit-a")
        self.assertIsNone(q.claim("extra"))
        self.assertTrue(q.finish(a["id"], a["token"], True, {}))
        self.assertEqual(q.claim("next")["id"], "audit-b")

    def test_failed_local_work_does_not_consume_quarantine_capacity(self):
        q = self.queue("local-failure")
        q.submit("a", "01", "archive", {}, "a", attempts=1)
        a = q.claim("old")
        self.assertTrue(q.finish(a["id"], a["token"], False, {}))
        q.submit("b", "02", "archive", {}, "b")
        self.assertEqual(q.claim("new")["id"], "b")


if __name__ == "__main__":
    unittest.main()
