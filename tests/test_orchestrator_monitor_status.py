import json
import unittest
from orchestrator.monitor_status import project_status


def fixture():
    return {
        'agents': [{'id': f'{i:02}', 'responsibility': 'role', 'branch': 'branch',
                    'paused': 0} for i in range(1, 13)],
        'tasks': [{'id': 'audit', 'agent': '11', 'kind': 'simulation_audit',
                   'state': 'done', 'attempts': 1, 'heartbeat': 123,
                   'result': json.dumps({'integrity_status': 'verified',
                                         'reported_mission_passed': False,
                                         'private': 'SECRET_RESULT'}), 'resource': 'SECRET_RESOURCE'}],
        'quarantines': [{'task': 'other', 'agent': '01', 'at': 123, 'reason': 'SECRET_REASON'}],
        'events': [{'seq': 1, 'at': 123, 'task': 'audit', 'event': 'done', 'detail': 'SECRET_DETAIL'}],
        'stopped': False, 'reserved_cents': 100, 'actual_provider_cost_cents': None,
    }


class ProjectionTests(unittest.TestCase):
    def test_failed_mission_not_success(self):
        status = project_status(fixture())
        self.assertEqual(status['tasks'][0]['status'], 'done')
        self.assertIs(status['tasks'][0]['reported_mission_passed'], False)
        self.assertEqual(status['schema_version'], 'dynnav-monitor-v1')

    def test_cancelled_mission_not_published(self):
        for state in ('queued', 'failed', 'blocked', 'running'):
            with self.subTest(state=state):
                source = fixture()
                source['tasks'][0]['state'] = state
                self.assertIsNone(project_status(source)['tasks'][0]['reported_mission_passed'])

    def test_raw_fields_not_exposed(self):
        status = project_status(fixture())
        self.assertNotIn('SECRET_', json.dumps(status))
        self.assertIsNone(status['actual_provider_cost_cents'])
        self.assertEqual(len(status['quarantines']), 1)

    def test_malformed_receipt_is_unknown(self):
        for value in ('invalid', '[]', '{}', '{"integrity_status":"verified","reported_mission_passed":1}'):
            with self.subTest(value=value):
                source = fixture()
                source['tasks'][0]['result'] = value
                self.assertIsNone(project_status(source)['tasks'][0]['reported_mission_passed'])

    def test_bounds(self):
        source = fixture()
        source['tasks'] *= 2001
        with self.assertRaises(ValueError):
            project_status(source)


if __name__ == '__main__':
    unittest.main()
