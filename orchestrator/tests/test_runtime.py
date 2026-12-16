import concurrent.futures
import json
from pathlib import Path
import tempfile
import time
import unittest
from orchestrator.runtime import Queue, execute, run

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.q=Queue(self.root/'state.db')
    def add(self,id,agent='09',scope='write',deps=(),priority=10):
        self.q.submit(id,agent,'sha256',{'text':'DynNav'},priority,scope,deps)
    def test_registration(self): self.assertEqual(len(self.q.snapshot()['agents']),12)
    def test_priority_and_deps(self):
        self.add('first',priority=20); self.add('second',deps=['first'],priority=1)
        a=self.q.claim(); self.assertEqual(a['id'],'first'); self.assertTrue(execute(self.q,a,self.root/'work'))
        self.assertEqual(self.q.claim()['id'],'second')
    def test_atomic_claim(self):
        self.add('a'); self.add('b',agent='08')
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            rows=list(pool.map(lambda _:self.q.claim(max_workers=8),range(16)))
        self.assertEqual(sum(r is not None for r in rows),1)
    def test_parallel_and_agent_lock(self):
        self.add('a',scope='a'); self.add('b',scope='b'); self.add('c',agent='08',scope='c')
        a=self.q.claim(); c=self.q.claim(); self.assertEqual({a['id'],c['id']},{'a','c'}); self.assertIsNone(self.q.claim())
    def test_expiry_fences_and_quarantines(self):
        self.add('a'); a=self.q.claim(lease=.01); time.sleep(.03)
        self.assertIsNone(self.q.claim()); self.assertFalse(self.q.finish('a',a['token'],True,{})); self.assertFalse(self.q.heartbeat('a',a['token']))
        with self.assertRaises(ValueError): self.q.recover('a')
        self.q.recover('a',True); b=self.q.claim(); self.assertNotEqual(a['token'],b['token']); self.assertFalse(self.q.finish('a',a['token'],True,{}))
    def test_stop_and_pause(self):
        self.add('a'); self.q.pause('09'); self.assertIsNone(self.q.claim()); self.q.pause('09',False); a=self.q.claim(); self.q.stop(); self.assertFalse(self.q.heartbeat('a',a['token'])); self.assertIsNone(self.q.claim()); self.q.stop(False); self.assertIsNone(self.q.claim())
    def test_duplicate_and_invalid(self):
        self.add('a');
        with self.assertRaises(Exception): self.add('a')
        with self.assertRaises(ValueError): self.q.submit('x','09','shell',{})
        with self.assertRaises(Exception): self.add('b',deps=['missing'])
    def test_persistence(self):
        self.add('a'); a=self.q.claim(); self.assertTrue(self.q.heartbeat('a',a['token'],'checkpoint'))
        self.assertEqual(Queue(self.q.path).snapshot()['tasks'][0]['checkpoint'],'checkpoint')
    def test_retry(self):
        self.add('a'); a=self.q.claim(); self.assertTrue(self.q.finish('a',a['token'],False,{})); self.assertIsNone(self.q.claim());
        with self.q.tx() as db: db.execute('UPDATE tasks SET available=0')
        b=self.q.claim(); self.assertTrue(self.q.finish('a',b['token'],False,{})); self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'failed')
    def test_zero_budget_and_e2e(self):
        self.add('a',scope='read-a'); self.q.submit('b','04','manifest_audit',{'paths':['robots/a','docs/b']},scope='read-b')
        run(self.q,self.root/'work',once=True); s=self.q.snapshot(); self.assertEqual([r['status'] for r in s['tasks']],['done','done']); self.assertEqual(s['incremental_api_cost_usd'],0); self.assertEqual(len(list((self.root/'work').rglob('result.json'))),2)

if __name__=='__main__': unittest.main()
