import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from .core import Store
from .worker import supervise
from .github_gate import GitHub, eligibility
from .cli import handler
from .coding import build as build_coding, check_scope


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.store=Store(self.root/'queue.db')

    def tearDown(self):
        self.tmp.cleanup()

    def spec(self,id,agent=1,paths=None,**kw):
        s=dict(id=id,agent=agent,source=str(self.root/'repo'),sha='a'*40,
               paths=paths or [f'area/{agent}'],argv=[sys.executable,'-c','print(42)'],timeout=20,max_attempts=2)
        s.update(kw); return s

    def test_registration_and_priority_dependencies(self):
        self.assertEqual(len(self.store.snapshot()['agents']),12)
        self.store.enqueue(self.spec('first'),priority=1)
        self.store.enqueue(self.spec('later',2),priority=9,dependencies=['first'])
        s,t=self.store.claim(); self.assertEqual(s['id'],'first')
        self.assertIsNone(self.store.claim())
        self.assertTrue(self.store.finish(s['id'],t,True,{}))
        self.assertEqual(self.store.claim()[0]['id'],'later')

    def test_atomic_claim_and_path_conflict(self):
        for i in range(1,13): self.store.enqueue(self.spec(f't{i}',i,['shared' if i%2 else 'shared/child']))
        with ThreadPoolExecutor(max_workers=12) as pool:
            claimed=list(pool.map(lambda _:self.store.claim(),range(24)))
        self.assertEqual(sum(x is not None for x in claimed),1)
        self.assertEqual(sum(t['state']=='running' for t in self.store.snapshot()['tasks']),1)

    def test_parallel_nonoverlap_and_agent_lock(self):
        self.store.enqueue(self.spec('a',1,['a']),priority=3)
        self.store.enqueue(self.spec('b',1,['b']),priority=2)
        self.store.enqueue(self.spec('c',2,['c']),priority=1)
        self.assertEqual(self.store.claim()[0]['id'],'a')
        self.assertEqual(self.store.claim()[0]['id'],'c')
        self.assertIsNone(self.store.claim())

    def test_lease_fencing_and_recovery(self):
        self.store.enqueue(self.spec('a'))
        s,t=self.store.claim(1)
        with sqlite3.connect(self.store.path) as c: c.execute("UPDATE tasks SET lease=0 WHERE id='a'")
        self.assertIsNone(self.store.claim())
        self.assertFalse(self.store.heartbeat('a',t))
        self.assertFalse(self.store.finish('a',t,True,{}))
        self.assertEqual(self.store.snapshot()['tasks'][0]['state'],'quarantined')
        self.store.reconcile('a')
        s,new=self.store.claim(); self.assertNotEqual(t,new)
        self.assertFalse(self.store.finish('a',t,True,{}))
        self.assertTrue(self.store.finish('a',new,True,{}))

    def test_retry_limit_duplicate_id_and_persistence(self):
        self.store.enqueue(self.spec('a'))
        with self.assertRaises(sqlite3.IntegrityError): self.store.enqueue(self.spec('a'))
        for _ in range(2):
            s,t=self.store.claim(); self.assertTrue(self.store.finish('a',t,False,{}))
            with sqlite3.connect(self.store.path) as c: c.execute('UPDATE tasks SET available=0')
        s=Store(self.store.path)
        self.assertEqual(s.snapshot()['tasks'][0]['state'],'failed')
        self.assertIsNone(s.claim())

    def test_budget_and_controls(self):
        s=Store(self.root/'limited.db',daily=20,monthly=20,agent_daily=20)
        s.enqueue(self.spec('a')); s.enqueue(self.spec('b',2))
        s.control('pause',agent=1)
        spec,t=s.claim(); self.assertEqual(spec['id'],'b')
        s.finish('b',t,True,{})
        s.control('resume',agent=1)
        self.assertIsNone(s.claim())
        with self.assertRaises(ValueError): Store(s.path)
        self.store.enqueue(self.spec('c')); spec,t=self.store.claim()
        self.store.control('stop'); self.assertFalse(self.store.heartbeat('c',t)); self.assertIsNone(self.store.claim())

    def test_input_validation(self):
        for spec in (self.spec('../bad'),self.spec('a',paths=['../escape']),self.spec('a',sha='main'),self.spec('a',timeout=0)):
            with self.assertRaises(ValueError): self.store.enqueue(spec)
        with self.assertRaises(ValueError): self.store.enqueue(self.spec('a'),dependencies=['missing'])

    def test_authenticated_http(self):
        token='t'*40
        with ThreadingHTTPServer(('127.0.0.1',0),handler(self.store,token)) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
            base='http://127.0.0.1:'+str(server.server_port)
            try:
                with self.assertRaises(HTTPError) as err: urlopen(base+'/status')
                self.assertEqual(err.exception.code,401)
                req=Request(base+'/control',data=b'{"action":"stop"}',headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
                with urlopen(req) as r: self.assertTrue(json.load(r)['stopped'])
                with self.assertRaises(HTTPError): urlopen(Request(base+'/control',data=b'{"action":"resume-all"}'))
                self.assertTrue(self.store.snapshot()['stopped'])
            finally: server.shutdown(); thread.join()

    def make_repo(self):
        repo=self.root/'repo'; repo.mkdir()
        def git(*args): return subprocess.check_output(['git',*args],cwd=repo,stderr=subprocess.DEVNULL).decode().strip()
        git('init'); (repo/'value.py').write_text('assert 6 * 7 == 42\n')
        git('add','.'); git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','fixture')
        return git('rev-parse','HEAD')

    def test_actual_subprocess_workspaces_and_failure(self):
        sha=self.make_repo()
        self.store.enqueue(self.spec('a',sha=sha,argv=[sys.executable,'value.py']))
        self.store.enqueue(self.spec('b',2,sha=sha,argv=[sys.executable,'-c','raise SystemExit(4)'],max_attempts=1))
        supervise(self.store,self.root/'work',threading.Event(),once=True)
        tasks={r['id']:r for r in self.store.snapshot()['tasks']}
        self.assertEqual(tasks['a']['state'],'succeeded'); self.assertEqual(tasks['b']['state'],'failed')
        for r in tasks.values(): self.assertIn('log_sha256',json.loads(r['result']))
        self.assertEqual(len(list((self.root/'work').glob('agent-*/*/checkout/.git'))),2)

    def test_local_coding_task_contract(self):
        spec=self.spec('code',paths=['dynnav'])
        prepared=build_coding(spec,'Implement a test','local-model',[sys.executable,'-m','unittest'],self.store.prompt(1))
        payload=json.loads(prepared['argv'][-1])
        self.assertIn('exact algorithmic references',payload['prompt'])
        self.assertEqual(payload['sha'],spec['sha'])
        for model in ('model-cloud','--bad flag'):
            with self.assertRaises(ValueError): build_coding(spec,'test',model,['test'],self.store.prompt(1))
        check_scope(['dynnav/file.py'],['dynnav'])
        for path in ('.github/workflows/ci.yml','orchestrator/core.py','dynnav2/file.py','dynnav/.env'):
            with self.assertRaises(ValueError): check_scope([path],['dynnav'])

    def test_operator_restart_preserves_failure(self):
        self.store.enqueue(self.spec('failed',max_attempts=1))
        spec,t=self.store.claim(); self.store.finish(spec['id'],t,False,{'reason':'known failure'})
        self.store.control('restart',task='failed')
        tasks=self.store.snapshot()['tasks']
        self.assertEqual(tasks[0]['state'],'failed')
        self.assertEqual(tasks[1]['state'],'queued')
        self.assertTrue(tasks[1]['id'].startswith('failed-retry-'))

    def test_active_emergency_shutdown(self):
        sha=self.make_repo()
        self.store.enqueue(self.spec('stop',sha=sha,argv=[sys.executable,'-c','import time; time.sleep(20)'],timeout=30,max_attempts=1))
        stop=threading.Event()
        thread=threading.Thread(target=supervise,args=(self.store,self.root/'work',stop))
        thread.start()
        deadline=time.monotonic()+5
        while time.monotonic()<deadline and self.store.snapshot()['tasks'][0]['state']!='running': time.sleep(.02)
        self.store.control('stop'); thread.join(6)
        self.assertFalse(thread.is_alive()); self.assertTrue(stop.is_set())
        self.assertEqual(self.store.snapshot()['tasks'][0]['state'],'failed')

    def test_timeout_and_stop(self):
        sha=self.make_repo()
        self.store.enqueue(self.spec('a',sha=sha,argv=[sys.executable,'-c','import time; time.sleep(20)'],timeout=1,max_attempts=1))
        supervise(self.store,self.root/'work',threading.Event(),once=True)
        row=self.store.snapshot()['tasks'][0]
        self.assertEqual(row['state'],'failed'); self.assertEqual(json.loads(row['result'])['reason'],'timeout')


class MergeGateTests(unittest.TestCase):
    def evidence(self):
        return dict(number=4,head='a'*40,base='b'*40,branch='ultimate/test',same_repo=True,target='main',diff_sha256='digest',
                    gate=dict(state='OPEN',isDraft=False,mergeStateStatus='CLEAN',reviewDecision='APPROVED'),
                    checks=[dict(name='ci',app={'id':12},head_sha='a'*40,conclusion='success',status='completed')],statuses=[])

    def test_exact_review_and_required_check(self):
        e=self.evidence(); receipt={k:e[k] for k in ('number','head','base','diff_sha256')}; receipt['approved']=True
        self.assertEqual(eligibility(e,receipt,[('ci',12)]),[])
        self.assertTrue(eligibility(e,receipt,[('ci',13)]))
        self.assertTrue(eligibility(e,receipt,[]))
        for key in ('head','base','diff_sha256'):
            self.assertTrue(eligibility(e,dict(receipt,**{key:'changed'}),[('ci',12)]))
        for state in ('failure','pending','cancelled'):
            e['checks'][0]['conclusion']=state; self.assertTrue(eligibility(e,receipt,[('ci',12)]))

    def test_merge_disabled_or_unverified_protection(self):
        e=self.evidence(); receipt={k:e[k] for k in ('number','head','base','diff_sha256')}; receipt['approved']=True
        class Fake(GitHub):
            def inspect(self,n): return e
            def get(self,suffix): return {}
            def request(self,*args,**kwargs): raise AssertionError('unexpected write')
        f=Fake('not-real')
        with self.assertRaises(ValueError): f.merge(4,receipt,[('ci',12)])
        with self.assertRaisesRegex(ValueError,'protection'): f.merge(4,receipt,[('ci',12)],enabled=True)

    def test_eligible_merge_exact_sha_and_confirmation_mock(self):
        e=self.evidence(); receipt={k:e[k] for k in ('number','head','base','diff_sha256')}; receipt['approved']=True
        class Fake(GitHub):
            done=False
            def inspect(self,n): return e
            def get(self,suffix):
                if suffix=='branches/main/protection':
                    return {'required_status_checks':{'strict':True,'checks':[{'context':'ci','app_id':12}],'contexts':['ci']},
                            'required_pull_request_reviews':{'required_approving_review_count':1,'dismiss_stale_reviews':True},
                            'enforce_admins':{'enabled':True}}
                if suffix=='branches/main': return {'commit':{'sha':'c'*40 if self.done else 'b'*40}}
                if suffix=='pulls/4': return {'merged':True,'merge_commit_sha':'c'*40}
                raise AssertionError(suffix)
            def request(self,method,path,body=None):
                assert method=='PUT' and path.endswith('/pulls/4/merge') and body=={'sha':'a'*40,'merge_method':'squash'}
                self.done=True; return {'merged':True,'sha':'c'*40}
        f=Fake('not-real'); result=f.merge(4,receipt,[('ci',12)],enabled=True)
        self.assertEqual(result['merge_sha'],'c'*40); self.assertEqual(result['post_merge_ci'],'not_verified')


if __name__=='__main__': unittest.main()
