"""Integrated synthetic queue tests; no model, simulator or remote transport."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile
import zlib

from orchestrator.config import ROLES
from orchestrator.queue import Queue
from orchestrator.worker import run_one, execute
from tools import agent11_orchestrator_worker as audit


def record(op, body):
    return struct.pack("<BQ", op, len(body)) + body


def string(value):
    data = value.encode()
    return struct.pack("<I", len(data)) + data


def fixture(root):
    header = record(1, string("ros2") + string("fixture"))
    channel = record(4, struct.pack("<HH", 1, 0) + string("/odom") + string("cdr") + b"\0" * 4)
    msg = record(5, struct.pack("<HIQQ", 1, 0, 1, 1) + b"fixture")
    chunk_data = channel + msg
    chunk = record(6, struct.pack("<QQQI", 1, 1, len(chunk_data), zlib.crc32(chunk_data))
                   + string("") + struct.pack("<Q", len(chunk_data)) + chunk_data)
    bag = audit.MAGIC + header + chunk + record(15, b"\0" * 4) + record(2, b"\0" * 20) + audit.MAGIC
    files = {"source_revision.txt": b"a" * 40, "bag/bag_0.mcap": bag,
             "bag/metadata.yaml": b"fixture", "mission.mp4": b"video",
             "preview.gif": b"gif", "video_metadata.json": b"{}", "windows.txt": b"fixture"}
    files["recording.json"] = json.dumps(dict(passed=False, mission_returncode=1,
        physical_robot_trials=0, bag=dict(message_count=1, topic_counts={"/odom": 1},
        mcap_sha256={"bag_0.mcap": audit.digest(bag)},
        metadata_sha256=audit.digest(files["bag/metadata.yaml"])))).encode()
    files["mission/mission.json"] = json.dumps(dict(id="C03", passed=False, physical_robot_trials=0)).encode()
    files["video_evidence.json"] = json.dumps(dict(contribution="C03", source_revision="a" * 40,
        run_id="123", experiment_exit_code=1, physical_robot_trials=0,
        sha256={k: audit.digest(files[k]) for k in ("mission.mp4", "preview.gif", "video_metadata.json", "windows.txt")})).encode()
    path = root / "simulation.zip"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return dict(task_id="role-11", kind=audit.KIND, archive=path.name,
                archive_sha256=audit.digest(path.read_bytes()), source_revision="a" * 40,
                run_id="123", artifact_id=456, contribution="C03")


@unittest.skipUnless(sys.version_info >= (3, 11), "Agent 11 requires Python 3.11+")
class SharedSimulationQueue(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.q = Queue(self.root / "queue.db", workers=12)
        self.payload = fixture(self.root)
        self.resource = "simulation-archive:" + self.payload["archive_sha256"]

    def test_invalid_binding_and_direct_execution(self):
        cases = [("wrong", "11", self.resource, 0), ("role-11", "10", self.resource, 0),
                 ("role-11", "11", "other", 0), ("role-11", "11", self.resource, 1)]
        for ident, agent, resource, cost in cases:
            with self.subTest(ident=ident, agent=agent, resource=resource, cost=cost):
                with self.assertRaises(ValueError):
                    self.q.submit(ident, agent, "simulation_audit", self.payload, resource, cost_cents=cost)
                task = dict(id=ident, agent=agent, kind="simulation_audit", resource=resource,
                            cost_cents=cost, payload=json.dumps(self.payload))
                with self.assertRaises(ValueError):
                    execute(task, self.root, self.root / "work")
        self.assertEqual(self.q.snapshot()["tasks"], [])

    def test_twelve_role_local_jobs(self):
        self.q.submit("role-11", "11", "simulation_audit", self.payload, self.resource,
                      attempts=1, timeout=60)
        expected = {}
        for role in ROLES:
            if role == "11":
                continue
            path = self.root / (role + ".zip")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("evidence.txt", role)
            expected[role] = hashlib.sha256(role.encode()).hexdigest()
            self.q.submit("role-" + role, role, "archive",
                          dict(path=path.name, sha256=audit.digest(path.read_bytes())),
                          "archive-" + role, attempts=1, timeout=60)
        original_claim = self.q.claim
        observations = []
        def check_leases():
            rows = self.q.snapshot()["tasks"]
            self.assertEqual(sum(r["state"] == "running" for r in rows), 12)
            self.assertIsNone(original_claim("thirteenth"))
        gate = threading.Barrier(12, action=check_leases, timeout=30)
        def synchronized_claim(*args, **kwargs):
            task = original_claim(*args, **kwargs)
            self.assertIsNotNone(task)
            observations.append((task["id"], task["agent"], task["token"]))
            gate.wait()
            return task
        with patch.object(self.q, "claim", synchronized_claim):
            with ThreadPoolExecutor(max_workers=12) as pool:
                results = [pool.submit(run_one, self.q, "worker-" + str(i),
                                       self.root, self.root / "work") for i in range(12)]
                self.assertTrue(all(f.result(timeout=100) for f in results))
        self.assertEqual({a for _, a, _ in observations}, set(ROLES))
        self.assertEqual(len({t for _, _, t in observations}), 12)
        snapshot = self.q.snapshot()
        self.assertEqual(snapshot["reserved_cents"], 0)
        self.assertEqual(len(snapshot["tasks"]), 12)
        for row in snapshot["tasks"]:
            self.assertEqual(row["state"], "done")
            result = json.loads(row["result"])
            if row["agent"] == "11":
                self.assertEqual(result["integrity_status"], "verified")
                self.assertIs(result["reported_mission_passed"], False)
                self.assertEqual(result["physical_validation"], "not_assessed")
            else:
                self.assertEqual(result["members"]["evidence.txt"], expected[row["agent"]])
        receipts = list((self.root / "work").glob("*/*/receipt.json"))
        self.assertEqual(len(receipts), 12)
        self.assertTrue(all(json.loads(p.read_text())["worker_ok"] for p in receipts))


if __name__ == "__main__":
    unittest.main()
