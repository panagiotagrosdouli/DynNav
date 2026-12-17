"""Verify the monitor bearer cannot use the operator API."""
from http.client import HTTPConnection
import json
import threading
import unittest
from orchestrator.dashboard import server
from test_orchestrator_monitor_status import fixture


class QueueFixture:
    def __init__(self):
        self.controls = []

    def snapshot(self):
        return fixture()

    def control(self, *args):
        self.controls.append(args)


class MonitorAccess(unittest.TestCase):
    def test_separate_permissions(self):
        q = QueueFixture()
        operator = 'o' * 32
        monitor = 'm' * 32
        http = server(q, operator, 0, monitor_token=monitor)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(http.shutdown)

        def request(method, path, token, body=None):
            conn = HTTPConnection('127.0.0.1', http.server_port, timeout=5)
            try:
                headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}
                conn.request(method, path, body=body, headers=headers)
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()

        status, data = request('GET', '/api/monitor-status', monitor)
        self.assertEqual(status, 200)
        self.assertNotIn('SECRET_', json.dumps(data))
        self.assertIs(data['tasks'][0]['reported_mission_passed'], False)
        self.assertEqual(request('GET', '/api/status', monitor)[0], 401)
        self.assertEqual(request('POST', '/api/control', monitor, '{"action":"stop"}')[0], 401)
        self.assertEqual(request('GET', '/api/monitor-status', operator)[0], 401)
        self.assertEqual(request('GET', '/api/status', operator)[0], 200)
        self.assertEqual(q.controls, [])

    def test_shared_token_refused(self):
        with self.assertRaises(ValueError):
            server(QueueFixture(), 'x' * 32, 0, monitor_token='x' * 32)
