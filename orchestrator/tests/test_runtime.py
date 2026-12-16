import concurrent.futures
import json
import os
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer

from orchestrator.runtime import Queue, supervise, run_task
from orchestrator.monitor import handler
from orchestrator.github_gate import evaluate, inspect, execute_merge, REPO
from orchestrator.codex_plan import plan
import hashlib


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.q = Queue(self.root / 'queue.sqlite3')

    def enable(self, *agents):
        self.q.control('start')
        for a in agents:
            self.q.control('resume',a)

    def test_initial_state(self):
        self.assertEqual(len(self.q.snapshot()['agents']),12)
        self.assertTrue(all(a['paused'] for a in self.q.snapshot()['agents']))
        self.q.add('t','10','job','s')
        self.assertIsNone(self.q.claim())

    def test_dependency_and_priority(self):
        self.enable('10','07','12')
        self.q.add('a','10','job','a',priority=20)
        self.q.add('b','07','job','b',priority=10,deps=['a'])
        self.q.add('c','12','job','c',priority=30)
        self.assertEqual(self.q.claim()['id'],'a')
        with self.assertRaises(ValueError):
            self.q.add('d','10','job','d',deps=['missing'])
        with self.assertRaises(sqlite3.IntegrityError):
            self.q.add('a','10','job','a')

    def test_parallel_claims(self):
        self.enable('10','07','12')
        self.q.add('one','10','job','shared',priority=1)
        self.q.add('two','07','job','shared',priority=2)
        self.q.add('three','10','job','different',priority=3)
        self.q.add('four','12','job','other',priority=4)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            claimed=list(pool.map(lambda _:Queue(self.q.path).claim(workers=12),range(8)))
        self.assertEqual({r['id'] for r in claimed if r},{'one','four'})
        self.assertEqual(sum(r is not None for r in claimed),2)

    def test_lease_fence(self):
        self.enable('10','07')
        self.q.add('first','10','job','scope')
        self.q.add('next','07','job','scope')
        t=self.q.claim(lease=1)
        with self.q.tx() as c:
            c.execute('UPDATE tasks SET expires=0 WHERE id=?',(t['id'],))
        self.assertFalse(self.q.heartbeat(t))
        self.assertFalse(self.q.finish(t,True,{}))
        self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'uncertain')
        self.q.control('reconcile-failed','first')
        self.assertEqual(self.q.claim()['id'],'next')

    def test_budget_is_atomic(self):
        self.enable('10','07')
        self.q.add('a','10','job','a',reserve=9)
        self.q.add('b','07','job','b',reserve=9)
        self.assertIsNone(self.q.claim())
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.q.claim(daily=10,monthly=10),range(2)))
        self.assertEqual(sum(r is not None for r in results),1)
        self.assertEqual(self.q.snapshot()['reserved_microdollars'][0]['amount'],9)

    def test_retry_and_checkpoint(self):
        self.enable('10')
        self.q.add('a','10','job','s',attempts=2)
        t=self.q.claim()
        self.assertTrue(self.q.heartbeat(t,checkpoint='evidence'))
        self.assertTrue(self.q.finish(t,False,{'exit':1}))
        self.assertIsNone(self.q.claim())
        with self.q.tx() as c:
            c.execute('UPDATE tasks SET available=0')
        u=self.q.claim()
        self.assertNotEqual(t['token'],u['token'])
        self.assertFalse(self.q.finish(t,True,{}))
        self.assertTrue(self.q.finish(u,False,{'exit':1}))
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'failed')
        self.q.control('retry','a')
        self.assertIsNotNone(self.q.claim())

    def test_persistent_real_workers(self):
        self.enable('10','07','12')
        for tid,agent,deps in [('a','10',[]),('b','07',[]),('c','12',['a','b'])]:
            self.q.add(tid,agent,tid,tid,deps=deps)
        catalog={tid:{'agent':a,'argv':[sys.executable,'-c','print(42)'],'replay_safe':True} for tid,a in [('a','10'),('b','07'),('c','12')]}
        supervise(self.q,catalog,self.root/'work',once=True)
        snapshot=Queue(self.q.path).snapshot()
        self.assertTrue(all(t['status']=='done' for t in snapshot['tasks']))
        self.assertTrue(all(Path(json.loads(t['result'])['log']).read_text().strip()=='42' for t in snapshot['tasks']))
        events=snapshot['events'][::-1]
        claimed={e['task']:e['seq'] for e in events if e['event']=='claimed'}
        done={e['task']:e['seq'] for e in events if e['event']=='done'}
        self.assertGreater(claimed['c'],max(done['a'],done['b']))

    def test_timeout_quarantine(self):
        self.enable('10')
        self.q.add('a','10','job','s')
        task=self.q.claim()
        run_task(self.q,task,{'job':{'agent':'10','argv':[sys.executable,'-c','import time; time.sleep(20)'],'timeout':.1,'replay_safe':True}},self.root/'work')
        row=self.q.snapshot()['tasks'][0]
        self.assertEqual(row['status'],'uncertain')
        self.assertEqual(json.loads(row['result'])['reason'],'timeout')

    def test_catalog_and_stop(self):
        self.enable('10')
        self.q.add('a','10','job','s')
        t=self.q.claim()
        self.q.control('stop')
        run_task(self.q,t,{'job':{'agent':'10','argv':[sys.executable,'-c','raise SystemExit(99)'],'replay_safe':True}},self.root/'work')
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'uncertain')

    def test_authenticated_monitor(self):
        secret='x'*40
        self.q.add('a','10','job','s')
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.q,secret))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base='http://127.0.0.1:'+str(server.server_port)
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(base+'/status')
        self.assertEqual(err.exception.code,401)
        def request(path,body=None):
            data=None if body is None else json.dumps(body).encode()
            return urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json'}))
        with request('/status') as res:
            d=json.load(res)
        self.assertNotIn('token',d['tasks'][0])
        self.assertEqual(len(d['roles']),12)
        with request('/control',{'action':'start'}) as res:
            self.assertTrue(json.load(res)['ok'])
        with self.assertRaises(urllib.error.HTTPError) as err:
            request('/control',{'action':'reconcile-failed','target':'a'})
        self.assertEqual(err.exception.code,400)
        with request('/') as res:
            self.assertIn(b'DynNav orchestration',res.read())


class GateTests(unittest.TestCase):
    def test_read_only_exact_head_gate(self):
        h='a'*40
        main='b'*40
        diff=b'diff --git a/test.py b/test.py\n'
        pr={'state':'open','draft':False,'mergeable_state':'clean','head':{'sha':h,'repo':{'full_name':REPO}},'base':{'ref':'main','sha':main},'user':{'login':'writer'}}
        reviews=[{'id':1,'state':'APPROVED','commit_id':h,'user':{'login':'reviewer'}}]
        checks=[{'name':'tests','head_sha':h,'status':'completed','conclusion':'success'}]
        policy={'reviewed_head':h,'reviewed_diff_sha256':hashlib.sha256(diff).hexdigest(),'required_checks':['tests'],'protection_verified':True,'trusted_reviewers':['reviewer'],'scientific_gates_verified':True}
        out=evaluate(pr,main,reviews,checks,policy,diff)
        self.assertTrue(out['eligible_for_coordinator_review'])
        self.assertFalse(out['automatic_merge_enabled'])
        self.assertFalse(evaluate(pr,main,reviews,checks,policy,diff+b'x')['eligible_for_coordinator_review'])
        self.assertFalse(evaluate(pr,main,reviews,[],policy,diff)['eligible_for_coordinator_review'])
        self.assertFalse(evaluate(pr,main,[],checks,policy,diff)['eligible_for_coordinator_review'])
        self.assertFalse(evaluate(pr,main,reviews,checks,{**policy,'protection_verified':False},diff)['eligible_for_coordinator_review'])
        self.assertFalse(evaluate(pr,'c'*40,reviews,checks,policy,diff)['eligible_for_coordinator_review'])


    def test_unprotected_repo_cannot_merge(self):
        h='a'*40
        main='b'*40
        diff=b'diff --git a/test.py b/test.py\n'
        pr={'state':'open','draft':False,'mergeable_state':'clean','head':{'sha':h,'repo':{'full_name':REPO}},'base':{'ref':'main','sha':main},'user':{'login':'writer'}}
        reviews=[{'id':1,'state':'APPROVED','commit_id':h,'user':{'login':'reviewer'}}]
        checks=[{'name':'tests','head_sha':h,'status':'completed','conclusion':'success'}]
        policy={'allow_merge':True,'pr_number':7,'expected_head':h,'reviewed_head':h,'reviewed_diff_sha256':hashlib.sha256(diff).hexdigest(),'required_checks':['tests'],'protection_verified':True,'trusted_reviewers':['reviewer'],'scientific_gates_verified':True}
        requests=[]
        def fake(path,token,accept='application/vnd.github+json',**kwargs):
            requests.append((path,kwargs))
            self.assertFalse(kwargs,'a write was attempted against unprotected main')
            if accept=='application/vnd.github.diff':
                return diff
            data={'/pulls/7':pr,'/branches/main':{'protected':False,'commit':{'sha':main}},'/pulls/7/reviews?per_page=100':reviews,f'/commits/{h}/check-runs?per_page=100':{'total_count':1,'check_runs':checks}}[path]
            return json.dumps(data).encode()
        with patch('orchestrator.github_gate.request',side_effect=fake),patch.dict(os.environ,{'DYNNAV_ENABLE_MERGE':'1'}):
            self.assertFalse(inspect(7,policy,'test')['eligible_for_coordinator_review'])
            with self.assertRaises(PermissionError):
                execute_merge(7,policy,'test')
        self.assertTrue(requests)

    def test_merge_requires_authorization_and_verifies_head(self):
        h='a'*40
        merge='c'*40
        policy={'allow_merge':True,'pr_number':7,'expected_head':h}
        with patch.dict(os.environ,{'DYNNAV_ENABLE_MERGE':'0'}),patch('orchestrator.github_gate.request') as api:
            with self.assertRaises(PermissionError):
                execute_merge(7,policy,'test')
            api.assert_not_called()
        with patch.dict(os.environ,{'DYNNAV_ENABLE_MERGE':'1'}),patch('orchestrator.github_gate.inspect',return_value={'eligible_for_coordinator_review':True,'head':h}),patch('orchestrator.github_gate.request',side_effect=[json.dumps({'merged':True,'sha':merge}).encode(),json.dumps({'merged':True,'merge_commit_sha':merge}).encode(),json.dumps({'status':'ahead'}).encode()]) as api:
            self.assertTrue(execute_merge(7,policy,'test')['merged'])
            api.assert_any_call('/pulls/7/merge','test',merge_body={'sha':h,'merge_method':'merge'})

    def test_all_twelve_codex_plans_are_disabled(self):
        for n in range(1,13):
            role=f'{n:02}'
            result=plan(role,'a'*40,'Review an operator-approved task')
            self.assertFalse(result['execution_enabled'])
            self.assertEqual(result['agent'],role)
            self.assertEqual(result['argv'][:5],['codex','exec','--json','--sandbox','workspace-write'])
        with self.assertRaises(ValueError):
            plan('99','a'*40,'test')


if __name__=='__main__':
    unittest.main()
