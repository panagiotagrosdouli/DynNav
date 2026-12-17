import multiprocessing as mp
import tempfile
import unittest
from pathlib import Path
from orchestrator.config import ROLES
from orchestrator.queue import Queue


def claim_and_hold(path, start, release, out):
    q = Queue(path, workers=12)
    if not start.wait(30):
        raise RuntimeError('start timeout')
    task = q.claim(str(mp.current_process().pid), lease=120)
    if task is None:
        raise RuntimeError('no eligible task')
    out.put((task['agent'], task['token'], mp.current_process().pid))
    if not release.wait(60) or not q.finish(task['id'], task['token'], True, {}):
        raise RuntimeError('finish failed')


class QuarantineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'queue.db'
        self.now = 1000
        self.q = Queue(self.path, clock=lambda: self.now)

    def test_expired_codex_blocks_other_role_on_same_resource(self):
        self.q.submit('model', '08', 'codex', {}, 'paper', priority=10)
        self.q.submit('overlap', '01', 'archive', {}, 'paper', priority=5)
        self.q.submit('independent', '06', 'archive', {}, 'dataset')
        old = self.q.claim('old', lease=2)
        self.now += 3
        new = self.q.claim('new')
        self.assertEqual(new['id'], 'independent')
        self.assertFalse(self.q.finish(old['id'], old['token'], True, {}))
        self.assertTrue(self.q.finish(new['id'], new['token'], True, {}))
        self.assertIsNone(self.q.claim('blocked'))

    def test_quarantine_survives_restart_and_resume(self):
        self.q.submit('model', '08', 'codex', {}, 'paper', priority=10)
        self.q.submit('same-role', '08', 'archive', {}, 'different')
        self.q.submit('same-resource', '01', 'archive', {}, 'paper')
        self.q.claim('old', lease=2)
        self.now += 3
        self.q.snapshot()
        q = Queue(self.path, clock=lambda: self.now)
        q.control('resume', '08')
        q.control('resume_all')
        self.assertIsNone(q.claim('blocked'))
        self.assertEqual([(r['agent'], r['resource'], r['task'])
                          for r in q.snapshot()['quarantines']], [('08', 'paper', 'model')])

    def test_unsuccessful_model_finish_quarantines(self):
        self.q.submit('model', '08', 'codex', {}, 'paper', priority=10)
        self.q.submit('overlap', '01', 'archive', {}, 'paper')
        old = self.q.claim('old')
        self.assertTrue(self.q.finish(old['id'], old['token'], False, {}))
        self.assertIsNone(self.q.claim('blocked'))
        self.assertEqual(self.q.snapshot()['quarantines'][0]['reason'],
                         'unsuccessful external execution')

    def test_read_only_expiry_can_retry(self):
        self.q.submit('read', '08', 'archive', {}, 'paper')
        old = self.q.claim('old', lease=2)
        self.now += 3
        self.assertIsNone(self.q.claim('wait'))
        self.now += 3
        new = self.q.claim('retry')
        self.assertNotEqual(old['token'], new['token'])
        self.assertTrue(self.q.finish(new['id'], new['token'], True, {}))

    def test_twelve_actual_processes(self):
        path = self.path.with_name('twelve.db')
        q = Queue(path, workers=12)
        for agent in ROLES:
            q.submit('role-'+agent, agent, 'archive', {}, 'scope-'+agent)
        ctx = mp.get_context('spawn')
        start, release, out = ctx.Event(), ctx.Event(), ctx.Queue()
        processes = [ctx.Process(target=claim_and_hold, args=(path, start, release, out)) for _ in ROLES]
        try:
            for p in processes:
                p.start()
            start.set()
            claims = [out.get(timeout=30) for _ in processes]
            self.assertEqual({a for a,_,_ in claims}, set(ROLES))
            self.assertEqual(len({t for _,t,_ in claims}),12)
            self.assertEqual(len({p for _,_,p in claims}),12)
            self.assertEqual(sum(r['state']=='running' for r in q.snapshot()['tasks']),12)
            self.assertIsNone(q.claim('extra'))
            release.set()
            for p in processes:
                p.join(30)
                self.assertEqual(p.exitcode,0)
            self.assertEqual(sum(r['state']=='done' for r in q.snapshot()['tasks']),12)
            self.assertEqual(q.snapshot()['reserved_cents'],0)
        finally:
            release.set()
            for p in processes:
                if p.pid is not None:
                    if p.is_alive(): p.terminate()
                    p.join(5)
            out.close()
            out.join_thread()


if __name__ == '__main__':
    unittest.main()
