"""Regression controls for upgrading queues with legacy failed model tasks."""
import tempfile
import unittest
from pathlib import Path
from orchestrator.queue import Queue


class LegacyQuarantine(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'legacy.db'
        self.now = 1000
        self.q = Queue(self.path, clock=lambda: self.now)

    def legacy_failure(self):
        self.q.submit('model', '08', 'codex', {}, 'paper', priority=10)
        task = self.q.claim('old')
        # Reproduce the old durable state, before the quarantine table existed.
        with self.q.tx() as c:
            c.execute("UPDATE tasks SET state='failed',token=NULL,lease=NULL,result='expired lease' WHERE id=?", (task['id'],))
            c.execute('DROP TABLE quarantines')
        return task

    def test_legacy_failed_model_blocks_role_and_resource_after_upgrade(self):
        self.legacy_failure()
        q = Queue(self.path, clock=lambda: self.now)
        q.submit('same-resource', '01', 'archive', {}, 'paper', priority=10)
        q.submit('same-role', '08', 'archive', {}, 'other', priority=10)
        q.submit('independent', '06', 'archive', {}, 'data')
        task = q.claim('new')
        self.assertEqual(task['id'], 'independent')
        self.assertTrue(q.finish(task['id'], task['token'], True, {}))
        q.control('resume', '08')
        self.assertIsNone(q.claim('blocked'))
        records = q.snapshot()['quarantines']
        self.assertEqual([(r['task'], r['agent'], r['resource']) for r in records], [('model','08','paper')])
        self.assertEqual(Queue(self.path, clock=lambda: self.now).snapshot()['quarantines'], records)

    def test_overlapping_legacy_running_task_cannot_publish(self):
        self.q.submit('model', '08', 'codex', {}, 'paper', priority=10)
        self.q.submit('overlap', '01', 'archive', {}, 'paper')
        model = self.q.claim('old')
        # Legacy failure releases the resource before the upgraded scheduler sees it.
        with self.q.tx() as c:
            c.execute("UPDATE tasks SET state='failed',token=NULL,lease=NULL WHERE id=?", (model['id'],))
        other = self.q.claim('legacy-other')
        self.assertEqual(other['id'], 'overlap')
        with self.q.tx() as c:
            c.execute('DROP TABLE quarantines')
        q = Queue(self.path, clock=lambda: self.now)
        self.assertFalse(q.heartbeat(other['id'], other['token']))
        self.assertTrue(q.finish(other['id'], other['token'], True, {}))
        self.assertNotEqual(next(r['state'] for r in q.snapshot()['tasks'] if r['id']=='overlap'), 'done')
        self.now += 3
        self.assertIsNone(q.claim('blocked'))

    def test_successful_model_and_failed_local_work_not_quarantined(self):
        self.q.submit('completed-model', '08', 'codex', {}, 'paper')
        t = self.q.claim('old')
        self.q.finish(t['id'], t['token'], True, {})
        self.q.submit('failed-local', '01', 'archive', {}, 'science', attempts=1)
        t = self.q.claim('old')
        self.q.finish(t['id'], t['token'], False, {})
        with self.q.tx() as c:
            c.execute('DROP TABLE quarantines')
        q = Queue(self.path, clock=lambda: self.now)
        self.assertEqual(q.snapshot()['quarantines'], [])


if __name__ == '__main__':
    unittest.main()
