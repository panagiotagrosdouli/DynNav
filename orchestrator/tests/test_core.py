import asyncio
import concurrent.futures
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
from orchestrator.core import Queue
from orchestrator.dashboard import handler
from orchestrator.scheduler import run
from orchestrator.worker import audit, merge_eligibility, monitor


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.q=Queue(self.root/'queue.db')
        (self.root/'a.py').write_text('x=1\n')

    def add(self,id,agent='01',resource=None,**kw):
        self.q.add(id,agent,'audit',{'paths':['a.py']},resource or id,**kw)

    def test_registration(self): self.assertEqual(len(self.q.snapshot()['agents']),12)
    def test_duplicate(self):
        self.add('x')
        with self.assertRaises(Exception): self.add('x')
    def test_dependency_priority(self):
        self.add('a',priority=3); self.add('b','02',priority=1,deps=['a']); self.add('c','03',priority=2)
        j=self.q.claim(); self.assertEqual(j['id'],'c'); self.q.finish('c',j['token'],True,{})
        j=self.q.claim(); self.assertEqual(j['id'],'a'); self.q.finish('a',j['token'],True,{})
        self.assertEqual(self.q.claim()['id'],'b')
    def test_concurrent_claim_and_resource(self):
        for i in range(12): self.add(str(i),f'{i+1:02}',resource='shared')
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            jobs=list(pool.map(lambda _:self.q.claim(workers=12),range(12)))
        self.assertEqual(sum(j is not None for j in jobs),1)
    def test_concurrent_distinct_workers(self):
        for i in range(6): self.add(str(i),f'{i+1:02}')
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            jobs=list(pool.map(lambda _:self.q.claim(workers=2),range(6)))
        self.assertEqual(sum(j is not None for j in jobs),2)
    def test_one_agent(self):
        self.add('a'); self.add('b'); self.q.claim(); self.assertIsNone(self.q.claim(workers=12))
    def test_budget(self):
        self.add('a',cost=10); self.add('b','02',cost=10)
        self.assertIsNone(self.q.claim())
        j=self.q.claim(daily=10,monthly=20); self.q.finish(j['id'],j['token'],True,{})
        self.assertIsNone(self.q.claim(daily=10,monthly=20)); self.assertIsNone(self.q.claim(daily=20,monthly=10))
    def test_recovery_and_fencing(self):
        self.add('a'); j=self.q.claim(now=100,lease=1); self.assertIsNone(self.q.claim(now=102))
        self.assertFalse(self.q.finish('a',j['token'],True,{},now=102))
        with self.assertRaises(ValueError): self.q.recover('a')
        self.assertTrue(self.q.recover('a',worker_confirmed_stopped=True)); k=self.q.claim(now=103)
        self.assertNotEqual(j['token'],k['token']); self.assertFalse(self.q.finish('a',j['token'],True,{},now=103))
    def test_heartbeat(self):
        self.add('a'); j=self.q.claim(); self.assertTrue(self.q.heartbeat('a',j['token'],checkpoint='step 1'))
        self.assertEqual(self.q.snapshot()['tasks'][0]['checkpoint'],'step 1')
    def test_retry(self):
        self.add('a',max_attempts=2); j=self.q.claim(now=100); self.q.finish('a',j['token'],False,{},now=100)
        self.assertIsNone(self.q.claim(now=101)); j=self.q.claim(now=102); self.q.finish('a',j['token'],False,{},now=102)
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'failed')
    def test_stop_pause_priority(self):
        self.add('a'); self.add('b','02'); self.q.control('pause','01'); self.q.control('stop'); self.assertIsNone(self.q.claim())
        self.q.control('resume-all'); self.assertEqual(self.q.claim()['id'],'b')
        self.q.control('resume','01'); self.q.control('priority',task='a',priority=0); self.assertEqual(self.q.claim()['id'],'a')
    def test_periodic_deduplication(self):
        self.assertTrue(self.q.schedule_monitor(300,now=1000))
        self.assertFalse(self.q.schedule_monitor(300,now=1600))
        j=self.q.claim(now=1000); self.q.finish(j['id'],j['token'],True,{},now=1000)
        self.assertFalse(self.q.schedule_monitor(300,now=1001))
        self.assertTrue(self.q.schedule_monitor(300,now=1300))
    def test_github_rate_limit(self):
        self.assertTrue(self.q.schedule_monitor(300,now=1000))
        j=self.q.claim(now=1000); self.q.finish(j['id'],j['token'],True,{},now=1000)
        self.q.add('manual','12','github',{},'github-monitor')
        self.assertIsNone(self.q.claim(now=1001))
        self.assertEqual(self.q.claim(now=1300)['id'],'manual')
    def test_audit_paths(self):
        self.assertTrue(audit(self.root,{'paths':['a.py']})['files'][0]['python_syntax'])
        with self.assertRaises(ValueError): audit(self.root,{'paths':['../outside']})
    def test_worker_end_to_end(self):
        self.add('a'); self.add('b','02',deps=['a'])
        asyncio.run(run(self.q,self.root,self.root/'work',once=True))
        self.assertEqual([x['status'] for x in self.q.snapshot()['tasks']],['done','done'])
        self.assertEqual(len(list((self.root/'work').glob('*/result.json'))),2)
    def test_dashboard(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.q,'t'*32)); thread=threading.Thread(target=server.serve_forever); thread.start()
        try:
            url='http://127.0.0.1:'+str(server.server_port)
            with self.assertRaises(urllib.error.HTTPError) as err: urllib.request.urlopen(url+'/status')
            self.assertEqual(err.exception.code,401)
            req=urllib.request.Request(url+'/control',data=b'{"action":"stop"}',headers={'Authorization':'Bearer '+'t'*32,'Content-Type':'application/json'})
            with urllib.request.urlopen(req) as r: self.assertTrue(json.load(r)['stopped'])
            self.assertTrue(self.q.snapshot()['stopped'])
        finally: server.shutdown(); thread.join(); server.server_close()
    def test_github_monitor_fixture(self):
        data={'/branches/main':{'commit':{'sha':'a'}},'/pulls?state=open&per_page=100':[], '/actions/runs?per_page=50':{'workflow_runs':[]}}
        self.assertEqual(monitor(data.__getitem__)['main'],'a')
    def test_merge_gate(self):
        pr={'state':'open','draft':False,'mergeable_state':'clean','head':{'sha':'h'},'base':{'ref':'main','sha':'b'}}
        receipt=dict(head='h',base='b',**{k:True for k in ('diff_reviewed','science_reviewed','security_reviewed','approvals_verified','protection_verified','current_main_tested')})
        check=dict(name='CI',sha='h',status='completed',conclusion='success')
        self.assertEqual(merge_eligibility(pr,'b',receipt,[check],['CI']),[])
        for bad in (dict(check,sha='old'),dict(check,conclusion='failure'),dict(check,status='queued')):
            self.assertTrue(merge_eligibility(pr,'b',receipt,[bad],['CI']))
        self.assertTrue(merge_eligibility(pr,'b',dict(receipt,security_reviewed=False),[check],['CI']))
        self.assertTrue(merge_eligibility(pr,'b',receipt,[check],[]))


if __name__=='__main__': unittest.main()
