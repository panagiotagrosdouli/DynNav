"""Cross-runtime HTTP QA using temporary SQLite and synthetic archive evidence."""
import base64
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from apps.agent_monitor.server import fetch_snapshot, handler
from orchestrator.dashboard import server
from orchestrator.queue import Queue
from orchestrator.worker import run_one
from test_orchestrator_simulation_integration import fixture

OPERATOR = "o" * 32
MONITOR = "m" * 32
PASSWORD = "p" * 32


@unittest.skipUnless(sys.version_info >= (3, 11), "Agent 11 archive auditor requires Python 3.11+")
class CrossRuntime(unittest.TestCase):
    def start_server(self, http):
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(http.shutdown)
        return http.server_port

    def request(self, port, path, authorization=None, method="GET"):
        headers = {"Authorization": authorization} if authorization else {}
        conn = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            conn.request(method, path, headers=headers)
            result = conn.getresponse()
            return result.status, result.read().decode()
        finally:
            conn.close()

    def test_sqlite_projection_private_monitor_and_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            queue = Queue(root / "queue.db", workers=2)
            payload = fixture(root)
            queue.submit("role-11", "11", "simulation_audit", payload,
                         "simulation-archive:" + payload["archive_sha256"], attempts=1)
            self.assertTrue(run_one(queue, "fixture-worker", root, root / "work"))
            queue.submit("failed", "01", "archive", {}, "SECRET_RESOURCE", attempts=1)
            queue.submit("blocked", "02", "archive", {}, "child", deps=("failed",))
            task = queue.claim("fixture-worker")
            self.assertEqual(task["id"], "failed")
            self.assertTrue(queue.finish(task["id"], task["token"], False, "SECRET_RESULT", retry=False))
            queue.submit("held", "03", "codex", {}, "SECRET_QUARANTINE")
            # Seed a containment record, not an actual external model execution.
            with queue.tx() as conn:
                row = conn.execute("SELECT * FROM tasks WHERE id='held'").fetchone()
                queue.quarantine(conn, row, queue.clock(), "SECRET_REASON")
            port = self.start_server(server(queue, OPERATOR, 0, monitor_token=MONITOR))
            snapshot = fetch_snapshot(port, MONITOR)
            self.assertEqual(snapshot["schema_version"], "dynnav-monitor-v1")
            self.assertEqual(len(snapshot["agents"]), 12)
            tasks = {item["id"]: item for item in snapshot["tasks"]}
            self.assertIs(tasks["role-11"]["reported_mission_passed"], False)
            self.assertEqual(tasks["blocked"]["status"], "blocked")
            self.assertEqual(snapshot["quarantines"][0]["task"], "held")
            dash = self.start_server(ThreadingHTTPServer(
                ("127.0.0.1", 0), handler(lambda: fetch_snapshot(port, MONITOR), PASSWORD)))
            basic = "Basic " + base64.b64encode(("operator:" + PASSWORD).encode()).decode()
            code, page = self.request(dash, "/", basic)
            self.assertEqual(code, 200)
            for value in ("Archived mission FAIL", "blocked", "quarantined", "API usage/cost not reported"):
                self.assertIn(value, page)
            for value in ("SECRET_", OPERATOR, MONITOR, PASSWORD):
                self.assertNotIn(value, page)
            self.assertEqual(self.request(dash, "/")[0], 401)
            self.assertEqual(self.request(dash, "/", basic, "POST")[0], 405)
            self.assertEqual(self.request(port, "/api/status", "Bearer " + MONITOR)[0], 401)
            self.assertEqual(self.request(port, "/api/control", "Bearer " + MONITOR, "POST")[0], 401)
            self.assertEqual(self.request(port, "/api/monitor-status", "Bearer " + OPERATOR)[0], 401)
            self.assertFalse(queue.is_stopped())
