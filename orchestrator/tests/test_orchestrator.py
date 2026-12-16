import concurrent.futures
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from orchestrator.store import Store
from orchestrator.runtime import load_config, scheduler
from orchestrator.dashboard import server
from orchestrator.github import inspect, merge, REPO

ROOT=Path(__file__).resolve().parents[1]
SHA='a'*40


def task(id='one',agent='03',paths=None,**kwargs):
    s=dict(id=id,agent=agent,sha=SHA,kind='check',paths=paths or ['ros2_ws'],test_dir='tests',pattern='test_*.py',prompt='Check pinned revision '+id,depends=[],timeout=30,priority=50,max_attempts=2,api_cost_cents=0)
    s.update(kwargs); return s


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.cfg=load_config(ROOT/'config.json'); self.now=1766000000.
        self.db=Path(self.tmp.name)/'state.db'; self.s=Store(self.db,self.cfg,lambda:self.now)

    def test_registration(self): self.assertEqual(len(self.s.status()['agents']),12)

    def test_idempotency_and_duplicate(self):
        t=task(); self.assertTrue(self.s.enqueue(t)); self.assertFalse(self.s.enqueue(t))
        with self.assertRaises(ValueError): self.s.enqueue(dict(t,id='two'))
        with self.assertRaises(ValueError): self.s.enqueue(dict(t,prompt='changed'))

    def test_atomic_claim_across_connections(self):
        self.s.enqueue(task())
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            claims=list(pool.map(lambda _:Store(self.db,self.cfg,lambda:self.now).claim(),range(20)))
        self.assertEqual(sum(c is not None for c in claims),1)

    def test_overlapping_paths_and_parallel_independent_roles(self):
        self.s.enqueue(task('one',priority=100)); self.s.enqueue(task('two','11',['ros2_ws/src'],priority=90))
        self.s.enqueue(task('three','07',['tests'],priority=80)); self.s.enqueue(task('four','12',['orchestrator'],priority=70))
        self.assertEqual(self.s.claim()[0]['id'],'one'); self.assertEqual(self.s.claim()[0]['id'],'three'); self.assertIsNone(self.s.claim())

    def test_dependency_and_priority(self):
        self.s.enqueue(task('parent',priority=1)); self.s.enqueue(task('child','07',['tests'],depends=['parent'],priority=100))
        with self.assertRaises(ValueError): self.s.enqueue(task('bad',depends=['absent']))
        t,token,_=self.s.claim(); self.assertEqual(t['id'],'parent'); self.assertIsNone(self.s.claim())
        self.assertTrue(self.s.finish('parent',token,True,{})); self.assertEqual(self.s.claim()[0]['id'],'child')

    def test_heartbeat_and_recovery(self):
        self.s.enqueue(task()); _,token,_=self.s.claim(); self.now+=20
        self.assertTrue(self.s.heartbeat('one',token,{'stage':'actual'})); self.now+=20
        self.assertEqual(self.s.status()['tasks'][0]['state'],'running'); self.now+=11
        recovered=Store(self.db,self.cfg,lambda:self.now); self.assertIsNone(recovered.claim())
        self.assertEqual(recovered.status()['tasks'][0]['state'],'orphaned'); self.assertFalse(recovered.finish('one',token,True,{}))
        with self.assertRaises(ValueError): recovered.control('recover','one','unverified')
        recovered.control('recover','one','verified-process-exited'); _,new,attempt=recovered.claim()
        self.assertNotEqual(token,new); self.assertEqual(attempt,2); self.assertFalse(recovered.heartbeat('one',token,{}))

    def test_bounded_retry(self):
        self.s.enqueue(task()); _,token,_=self.s.claim(); self.s.finish('one',token,False,{'failed':True})
        self.assertIsNone(self.s.claim()); self.now+=2; _,token,_=self.s.claim(); self.s.finish('one',token,False,{})
        self.assertEqual(self.s.status()['tasks'][0]['state'],'failed'); self.now+=100; self.assertIsNone(self.s.claim())
        with self.assertRaises(ValueError): self.s.control('retry','one')

    def test_budget_and_paid_backend(self):
        self.cfg['agents']['03']['daily_seconds']=30; self.s.enqueue(task()); _,token,_=self.s.claim(); self.s.finish('one',token,True,{})
        self.s.enqueue(task('two')); self.assertIsNone(self.s.claim())
        with self.assertRaises(ValueError): self.s.enqueue(task('paid',api_cost_cents=1))
        with self.assertRaises(ValueError): self.s.enqueue(task('llm',kind='codex-local'))
        self.now+=86400; self.assertEqual(self.s.claim()[0]['id'],'two')

    def test_monthly_budget(self):
        self.cfg['agents']['03']['monthly_seconds']=30
        self.s.enqueue(task()); _,token,_=self.s.claim(); self.s.finish('one',token,True,{})
        self.s.enqueue(task('two')); self.now+=86400; self.assertIsNone(self.s.claim())

    def test_out_of_scope(self):
        for p in ('../etc','/etc','ros2_ws/../docs','docs','.git','ros2_ws/.git','ros2_ws\\evil'):
            with self.subTest(p=p), self.assertRaises(ValueError): self.s.enqueue(task(paths=[p]))

    def test_stop_latched_even_after_resume(self):
        self.s.enqueue(task()); _,token,_=self.s.claim(); self.s.control('stop'); self.assertIsNone(self.s.claim())
        self.s.control('resume-all'); self.assertFalse(self.s.heartbeat('one',token,{})); self.s.finish('one',token,True,{})
        self.assertEqual(self.s.status()['tasks'][0]['state'],'failed'); self.s.control('retry','one'); self.assertIsNotNone(self.s.claim())

    def test_pause_resume_and_priority(self):
        self.s.enqueue(task()); self.s.enqueue(task('two','07',['tests'],priority=1)); self.s.control('pause','03')
        self.s.control('priority','two',99); self.assertEqual(self.s.claim()[0]['id'],'two'); self.s.control('resume','03'); self.assertEqual(self.s.claim()[0]['id'],'one')

    def test_dashboard_actual_state_and_auth(self):
        self.s.enqueue(task()); self.s.record_monitor({'observed_at':self.now,'congestion':{'queued':7}})
        token='x'*40; h=server(self.s,0,token); thread=threading.Thread(target=h.serve_forever,daemon=True); thread.start()
        self.addCleanup(h.server_close); self.addCleanup(h.shutdown)
        base=f'http://127.0.0.1:{h.server_port}'
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(base+'/status')
        self.assertEqual(e.exception.code,401)
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
        with urllib.request.urlopen(urllib.request.Request(base+'/status',headers=headers)) as r: s=json.load(r)
        self.assertEqual(s['tasks'][0]['id'],'one'); self.assertEqual(s['github']['congestion']['queued'],7)
        with self.assertRaises(urllib.error.HTTPError): urllib.request.urlopen(urllib.request.Request(base+'/control',data=b'{"action":"stop"}'))
        self.assertFalse(self.s.status()['stopped'])
        urllib.request.urlopen(urllib.request.Request(base+'/control',data=b'{"action":"stop"}',headers=headers)).close()
        self.assertTrue(self.s.status()['stopped'])


class FakeGitHub:
    def __init__(self):
        self.head='a'*40; self.base='b'*40; self.merge_sha='c'*40; self.main=self.base; self.puts=[]
        self.diff=b'diff --git a/a b/a\n@@ -1 +1 @@\n-x\n+y\n'
        self.pr={'state':'open','draft':False,'merged':False,'mergeable':True,'mergeable_state':'clean','changed_files':1,
                 'base':{'sha':self.base,'ref':'main','repo':{'full_name':REPO}},'head':{'sha':self.head,'ref':'ultimate/agent-03-test','repo':{'full_name':REPO}},'user':{'login':'author'}}
        self.protection={'required_status_checks':{'strict':True,'checks':[{'context':'CI','app_id':42}]},'enforce_admins':{'enabled':True},'required_pull_request_reviews':{'required_approving_review_count':1}}
        self.checks=[{'head_sha':self.head,'name':'CI','app':{'id':42},'status':'completed','conclusion':'success'}]
        self.reviews=[{'id':1,'user':{'login':'reviewer'},'state':'APPROVED','commit_id':self.head}]
        self.receipt={'pr':1,'head':self.head,'base':self.base,'diff_sha256':hashlib.sha256(self.diff).hexdigest(),'acceptance_verified':True,'reviewer':'reviewer'}
        self.policy={'enable_merge':True,'non_bypass_credential_confirmed':True,'max_active_ci':20,'trusted_reviewers':['reviewer'],'required_checks':{'CI':42}}
    def request(self,path,method='GET',body=None,diff=False):
        if method=='PUT': self.puts.append(body); self.main=self.merge_sha; return {'merged':True,'sha':self.merge_sha}
        if path=='/pulls/1': return self.diff if diff else self.pr
        if path=='/git/ref/heads/main': return {'object':{'sha':self.main}}
        if path.startswith('/compare/'): return {'behind_by':0}
        if path=='/branches/main/protection': return self.protection
        if path=='/rules/branches/main': return []
        raise AssertionError(path)
    def pages(self,path,key=None):
        if path.endswith('/files'): return [{'filename':'a','patch':'@@ -1 +1 @@'}]
        if path.endswith('/reviews'): return self.reviews
        if '/check-runs' in path: return self.checks
        if path.endswith('/statuses'): return []
        raise AssertionError(path)
    def congestion(self): return {'queued':0,'in_progress':0}


class MergeTests(unittest.TestCase):
    def test_exact_head_merge_and_verify_mock(self):
        api=FakeGitHub(); self.assertTrue(inspect(api,1,api.receipt,api.policy)['eligible'])
        self.assertTrue(merge(api,1,api.receipt,api.policy)['main_verified']); self.assertEqual(api.puts,[{'sha':api.head,'merge_method':'merge'}])
    def test_stale_review_or_receipt(self):
        for mutate in (lambda a:a.receipt.update(head='d'*40),lambda a:a.reviews[0].update(commit_id='d'*40),lambda a:a.receipt.update(diff_sha256='0'*64)):
            api=FakeGitHub(); mutate(api); self.assertFalse(merge(api,1,api.receipt,api.policy)['eligible']); self.assertFalse(api.puts)
    def test_pending_missing_wrong_source_checks(self):
        for mutate in (lambda a:a.checks.clear(),lambda a:a.checks[0].update(status='queued'),lambda a:a.checks[0]['app'].update(id=7)):
            api=FakeGitHub(); mutate(api); self.assertFalse(merge(api,1,api.receipt,api.policy)['eligible']); self.assertFalse(api.puts)
    def test_protection_or_base_missing(self):
        for mutate in (lambda a:a.protection['required_status_checks'].update(strict=False),lambda a:setattr(a,'main','d'*40),lambda a:a.pr.update(draft=True)):
            api=FakeGitHub(); mutate(api); self.assertFalse(merge(api,1,api.receipt,api.policy)['eligible']); self.assertFalse(api.puts)
    def test_disabled_or_congested(self):
        api=FakeGitHub(); api.policy['enable_merge']=False
        with self.assertRaises(RuntimeError): merge(api,1,api.receipt,api.policy)
        api.policy['enable_merge']=True; api.congestion=lambda:{'queued':100}
        with self.assertRaises(RuntimeError): merge(api,1,api.receipt,api.policy)
        self.assertFalse(api.puts)


class RuntimeTests(unittest.TestCase):
    def test_bounded_parallel_local_checkout_and_actual_tests(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); repo=root/'source'; repo.mkdir(); (repo/'tests').mkdir()
            (repo/'tests/test_fixture.py').write_text('import unittest\nclass T(unittest.TestCase):\n def test_actual(self): self.assertEqual(2+2,4)\n')
            def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.STDOUT,text=True).strip()
            git('init','-q'); git('add','.'); git('-c','user.name=fixture','-c','user.email=fixture@invalid','commit','-qm','fixture'); sha=git('rev-parse','HEAD')
            cfg=load_config(ROOT/'config.json'); cfg['poll_seconds']=1; s=Store(root/'state.db',cfg)
            s.enqueue(task(sha=sha)); s.enqueue(task('two','07',['tests'],sha=sha)); scheduler(s,repo,root/'work',once=True)
            st=s.status(); self.assertEqual([x['state'] for x in st['tasks']],['succeeded','succeeded'])
            self.assertLess(max(x['started'] for x in st['runs']),min(x['ended'] for x in st['runs']))
            for t in st['tasks']:
                self.assertEqual(t['result']['commit'],sha); self.assertIn('executed_tests= 1',Path(t['result']['log']).read_text())
            self.assertNotEqual(st['tasks'][0]['result']['branch'],st['tasks'][1]['result']['branch'])

    def test_emergency_stop_terminates_running_test_process(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); repo=root/'source'; repo.mkdir(); (repo/'tests').mkdir()
            (repo/'tests/test_slow.py').write_text('import time,unittest\nclass T(unittest.TestCase):\n def test_slow(self): time.sleep(60)\n')
            def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.STDOUT,text=True).strip()
            git('init','-q'); git('add','.'); git('-c','user.name=fixture','-c','user.email=fixture@invalid','commit','-qm','fixture'); sha=git('rev-parse','HEAD')
            cfg=load_config(ROOT/'config.json'); cfg['poll_seconds']=1; s=Store(root/'state.db',cfg)
            s.enqueue(task(sha=sha,timeout=25)); seen=[]
            def stop_running():
                deadline=time.monotonic()+10
                while time.monotonic()<deadline:
                    r=s.status()['tasks'][0]
                    if (r['checkpoint'] or {}).get('stage')=='tests':
                        seen.append(True); s.control('stop'); return
                    time.sleep(.05)
                s.control('stop')
            thread=threading.Thread(target=stop_running); thread.start(); start=time.monotonic()
            scheduler(s,repo,root/'work',once=True); thread.join()
            self.assertTrue(seen); self.assertLess(time.monotonic()-start,15)
            r=s.status()['tasks'][0]; self.assertEqual(r['state'],'failed'); self.assertFalse(r['result']['tests_passed']); self.assertIn('stop requested',r['result']['error'])


if __name__=='__main__': unittest.main()
