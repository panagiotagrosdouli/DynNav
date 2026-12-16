import concurrent.futures
import copy
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
from runtime import Queue, supervise
from dashboard import handler
from github_gate import REPO, eligibility, merge, main_checks
from host_cycle import assign_audits
from publish import publish

SHA='a'*40

def task(id,agent=1,priority=1,kind='audit',seconds=10,deps=()):
    s=dict(id=id,agent=agent,priority=priority,kind=kind,seconds=seconds,sha=SHA,deps=list(deps))
    if kind=='test': s['commands']=[[sys.executable,'-c','print(42)']]
    return s

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.q=Queue(self.root/'state.db')

    def test_registration(self): self.assertEqual(len(self.q.snapshot()['agents']),12)
    def test_duplicate_and_dependency_validation(self):
        self.q.add(task('a'))
        with self.assertRaises(sqlite3.IntegrityError): self.q.add(task('a'))
        with self.assertRaises(ValueError): self.q.add(task('b',deps=['missing']))
        with self.assertRaises(ValueError): self.q.add(task('../escape'))

    def test_priority_and_dependencies(self):
        self.q.add(task('a',priority=3)); self.q.add(task('b',2,0,deps=['a'])); self.q.add(task('c',3,2))
        t=self.q.claim(); self.assertEqual(t['id'],'c'); self.q.finish(t,True,{},1)
        t=self.q.claim(); self.assertEqual(t['id'],'a'); self.q.finish(t,True,{},1)
        self.assertEqual(self.q.claim()['id'],'b')

    def test_concurrent_claim_and_agent_exclusion(self):
        for i in range(12): self.q.add(task(str(i),agent=1+i//3))
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            claims=[t for t in pool.map(lambda _:self.q.claim(workers=4),range(24)) if t]
        self.assertEqual(len(claims),4); self.assertEqual(len({t['id'] for t in claims}),4)
        self.assertEqual(len({t['agent'] for t in claims}),4)

    def test_budget_atomic(self):
        for i in range(6): self.q.add(task(str(i),i+1,seconds=10))
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            claimed=[t for t in pool.map(lambda _:self.q.claim(daily=25,monthly=100),range(6)) if t]
        self.assertEqual(len(claimed),2); self.assertEqual(sum(r['seconds'] for r in self.q.snapshot()['usage']),20)
        self.assertIsNone(self.q.claim(daily=100,monthly=20))

    def test_expiry_quarantine_and_fencing(self):
        self.q.add(task('a')); self.q.add(task('b')); self.q.add(task('c',2))
        a=self.q.claim(lease_seconds=.01); time.sleep(.025); c=self.q.claim()
        self.assertEqual(c['id'],'c'); self.assertFalse(self.q.pulse(a))
        with self.assertRaises(RuntimeError): self.q.finish(a,True,{},1)
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'recovery')
        with self.assertRaises(ValueError): self.q.control('retry','a')
        self.q.control('reconcile','a'); self.q.control('retry','a')
        self.q.finish(c,True,{},1)
        again=self.q.claim(); self.assertNotEqual(a['token'],again['token'])
        self.assertFalse(self.q.pulse(a))

    def test_stop_pause_and_retry(self):
        self.q.add(task('a',kind='test')); self.q.add(task('b',2))
        self.q.control('pause',1); b=self.q.claim(); self.assertEqual(b['id'],'b')
        self.q.control('stop'); self.assertIsNone(self.q.claim()); self.assertFalse(self.q.pulse(b))
        with self.assertRaises(RuntimeError): self.q.finish(b,False,{},1)
        self.q.control('reconcile','b'); self.q.control('resume-all'); self.q.control('resume',1)
        for i in range(3):
            a=self.q.claim(); self.assertEqual(a['id'],'a'); self.q.finish(a,False,{},1)
            if i<2: self.q.control('retry','a')
        with self.assertRaises(ValueError): self.q.control('retry','a')

    def test_invalid_leases_and_limits_are_rejected(self):
        self.q.add(task('a'))
        for bad in (float('nan'), float('inf'), -1, 0, True, 3601, '30', 10**400):
            with self.subTest(lease=bad), self.assertRaises(ValueError):
                self.q.claim(lease_seconds=bad)
        for bad in (True, 1.5, 0, 13, float('nan')):
            with self.subTest(workers=bad), self.assertRaises(ValueError):
                self.q.claim(workers=bad)
        for bad in (True, -1, float('nan'), 20.5):
            with self.subTest(budget=bad), self.assertRaises(ValueError):
                self.q.claim(daily=bad)
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'queued')
        t=self.q.claim()
        for bad in (float('nan'), float('inf'), -1, 0, True):
            with self.subTest(pulse=bad), self.assertRaises(ValueError):
                self.q.pulse(t,lease_seconds=bad)
        self.assertTrue(self.q.pulse(t))

    def test_stop_resume_cannot_revive_old_lease(self):
        self.q.add(task('a',kind='test'))
        a=self.q.claim()
        self.q.control('stop'); self.q.control('resume-all')
        self.assertFalse(self.q.pulse(a))
        with self.assertRaises(RuntimeError): self.q.finish(a,True,{},1)
        self.assertIsNone(self.q.claim())
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'recovery')
        self.q.control('reconcile','a'); self.q.control('retry','a')
        b=self.q.claim()
        self.assertNotEqual(a['token'],b['token'])
        self.assertFalse(self.q.pulse(a))
        self.q.finish(b,True,{},1)

    def test_quarantined_attempt_occupies_worker_capacity(self):
        for i in range(3): self.q.add(task(str(i),agent=i+1))
        a=self.q.claim(lease_seconds=.001,workers=2); time.sleep(.025)
        b=self.q.claim(workers=2)
        self.assertIsNotNone(b)
        self.assertIsNone(self.q.claim(workers=2))
        self.assertEqual([x['status'] for x in self.q.snapshot()['tasks']],['recovery','running','queued'])
        self.q.finish(b,True,{},1)
        self.assertEqual(self.q.claim(workers=2)['id'],'2')

    def test_transactional_global_worker_capacity(self):
        for i in range(12): self.q.add(task(str(i),agent=i+1))
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            claims=[t for t in pool.map(lambda _:self.q.claim(workers=2),range(24)) if t]
        self.assertEqual(len(claims),2)

    def test_auto_retry_only_audit(self):
        self.q.add(task('a')); a=self.q.claim(); self.q.finish(a,False,{},1)
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'queued'); self.assertIsNone(self.q.claim())

    def test_real_git_parallel_and_restart(self):
        repo=self.root/'source'; repo.mkdir(); subprocess.run(['git','init','-q',str(repo)],check=True)
        (repo/'value.txt').write_text('DynNav fixture\n'); subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        subprocess.run(['git','-C',str(repo),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture'],check=True)
        sha=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
        for i in range(2):
            s=task(str(i),i+1,kind='test',seconds=15); s['sha']=sha; s['commands']=[[sys.executable,'-c',"from pathlib import Path; assert Path('value.txt').read_text()=='DynNav fixture\\n'"]]; self.q.add(s)
        supervise(self.q,repo,self.root/'work',once=True)
        rows=Queue(self.q.path).snapshot()['tasks']; self.assertEqual([x['status'] for x in rows],['done','done'])
        results=[json.loads(x['result']) for x in rows]; self.assertEqual(len({r['workspace'] for r in results}),2)
        self.assertTrue(all(r['sha']==sha and r['exit']==0 for r in results))
        self.assertEqual(subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(),sha)

    def test_emergency_stop_running_process(self):
        repo=self.root/'source'; repo.mkdir(); subprocess.run(['git','init','-q',str(repo)],check=True)
        (repo/'value.txt').write_text('fixture'); subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        subprocess.run(['git','-C',str(repo),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture'],check=True)
        sha=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
        s=task('stop-me',kind='test',seconds=30); s['sha']=sha
        s['commands']=[[sys.executable,'-c',"import time; from pathlib import Path; Path('started').touch(); time.sleep(20); Path('completed').touch()"]]; self.q.add(s)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            f=pool.submit(supervise,self.q,repo,self.root/'work',2,3600,36000,True)
            deadline=time.monotonic()+12
            while not list((self.root/'work').glob('*/repo/started')) and time.monotonic()<deadline: time.sleep(.1)
            self.assertTrue(list((self.root/'work').glob('*/repo/started')))
            self.q.control('stop'); f.result(timeout=8)
        self.assertFalse(list((self.root/'work').glob('*/repo/completed')))
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'recovery')

    def test_audit_assignment_deduplicates(self):
        repo=self.root/'source'; repo.mkdir(); subprocess.run(['git','init','-q',str(repo)],check=True)
        subprocess.run(['git','-C',str(repo),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-qm','fixture'],check=True)
        sha=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
        state={'agents':[{'agent':1,'head':sha},{'agent':2,'head':'f'*40}]}
        self.assertEqual([x['status'] for x in assign_audits(self.q,state,repo)],['queued','source_missing'])
        self.assertEqual(assign_audits(self.q,state,repo)[0]['status'],'already_registered')

    def test_publish_checkpoint_exact_tree_and_duplicate(self):
        repo=self.root/'work'/'repo'; repo.mkdir(parents=True); subprocess.run(['git','init','-q',str(repo)],check=True)
        def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
        (repo/'a.txt').write_text('old'); git('add','.'); git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','base'); base=git('rev-parse','HEAD'); base_tree=git('rev-parse','HEAD^{tree}')
        s=task('pub',kind='codex'); s.update(sha=base,objective='fixture',acceptance='fixture',paths=['a.txt'],commands=[[sys.executable,'-c','print(1)']]); self.q.add(s)
        t=self.q.claim(codex=True); branch='runtime/agent-01/pub-'+t['token'][:8]
        (repo/'a.txt').write_text('new'); git('add','.'); git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','candidate'); commit=git('rev-parse','HEAD'); tree=git('rev-parse','HEAD^{tree}'); blob=git('rev-parse','HEAD:a.txt')
        self.q.finish(t,True,dict(workspace=str(repo),branch=branch,commit=commit,exit=0),1)
        class Fake:
            def call(self,path,method='GET',data=None):
                if path=='/git/blobs': return {'sha':blob}
                if path=='/git/commits/'+base: return {'tree':{'sha':base_tree}}
                if path=='/git/trees': return {'sha':tree}
                if path=='/git/commits': return {'sha':'c'*40}
                if path=='/git/refs':
                    assert data['ref']=='refs/heads/'+branch; return {}
                if path=='/pulls':
                    assert data['draft'] and data['base']=='main'; return {'number':1,'html_url':'https://github.com/example/repo/pull/1'}
                raise AssertionError(path)
        self.assertEqual(publish(Fake(),self.q,'pub',self.root/'work')['pr'],1)
        with self.assertRaises(sqlite3.IntegrityError): publish(Fake(),self.q,'pub',self.root/'work')
        self.assertEqual(self.q.snapshot()['publications'][0]['status'],'published')

    def test_dashboard_actual_state_and_auth(self):
        self.q.add(task('a')); token='x'*40
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.q,token)); thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        url=f'http://127.0.0.1:{server.server_port}'
        def request(path,auth=False,body=None):
            headers={'Authorization':'Bearer '+token} if auth else {}
            return urllib.request.urlopen(urllib.request.Request(url+path,headers=headers,data=None if body is None else json.dumps(body).encode()),timeout=3)
        with self.assertRaises(urllib.error.HTTPError) as err: request('/status')
        self.assertEqual(err.exception.code,401)
        with self.assertRaises(urllib.error.HTTPError): request('/control',body={'action':'stop'})
        with request('/status',True) as r: self.assertEqual(json.load(r)['tasks'][0]['id'],'a')
        with request('/control',True,{'action':'stop'}) as r: self.assertTrue(json.load(r)['ok'])
        self.assertIsNone(self.q.claim())


def packet():
    return dict(pr=dict(number=1,state='open',draft=False,base=dict(ref='main',sha='b'*40),head=dict(repo=dict(full_name=REPO)),mergeable=True,user=dict(login='author')),head=SHA,main='b'*40,diff_sha256='digest',behind=0,reviews=[dict(id=1,state='APPROVED',commit_id=SHA,user=dict(login='qa'))],runs=[dict(workflow_id=1,run_number=1,run_attempt=1,head_sha=SHA,status='completed',conclusion='success')],checks=[dict(name='CI',app=dict(id=1),id=1,head_sha=SHA,status='completed',conclusion='success')],statuses=[])

def receipt(p): return dict(pr=1,head=p['head'],main=p['main'],diff_sha256=p['diff_sha256'],semantic_review='pass',scientific_review='pass',security_review='pass',evidence_review='pass',regression_review='pass')

class MergeTests(unittest.TestCase):
    def test_valid_and_fail_closed(self):
        p=packet(); r=receipt(p); self.assertEqual(eligibility(p,r,['CI'],['qa']),[])
        for mutate in [lambda p:p.update(behind=1),lambda p:p['pr'].update(draft=True),lambda p:p['runs'][0].update(conclusion='failure'),lambda p:p['checks'][0].update(status='queued'),lambda p:p['reviews'][0].update(commit_id='c'*40),lambda p:p['reviews'][0]['user'].update(login='author'),lambda p:p.update(diff_sha256='other')]:
            bad=copy.deepcopy(p); mutate(bad); self.assertTrue(eligibility(bad,r,['CI'],['qa']))
        self.assertTrue(eligibility(p,r,['missing'],['qa'])); self.assertTrue(eligibility(p,{},['CI'],['qa']))

    def test_main_checks_exact_head(self):
        class Fake:
            def pages(self,*args): return [dict(name='CI',run_number=1,run_attempt=1,head_sha=SHA,status='completed',conclusion='success')]
        self.assertTrue(main_checks(Fake(),SHA,['CI']))
        self.assertFalse(main_checks(Fake(),'b'*40,['CI']))
        self.assertFalse(main_checks(Fake(),SHA,['missing']))

    def test_dry_run_and_unprotected_main(self):
        p=packet()
        class Fake:
            def packet(self,n): return p
            def call(self,path,*a):
                if path=='/branches/main': return {'commit':{'sha':p['main']},'protected':False}
                if path=='/rules/branches/main': return []
                raise AssertionError('write must not occur')
        self.assertTrue(merge(Fake(),1,receipt(p),['CI'],['qa'])['eligible'])
        with self.assertRaises(ValueError): merge(Fake(),1,receipt(p),['CI'],['qa'],True)

    def test_mock_merge_verify_and_expected_head(self):
        p=packet(); new='c'*40
        class Fake:
            done=False
            def packet(self,n): return p
            def call(self,path,method='GET',data=None):
                if path=='/branches/main': return {'commit':{'sha':new if self.done else p['main']},'protected':True}
                if path=='/rules/branches/main': return [{'type':'required_status_checks'},{'type':'pull_request'}]
                if path=='/pulls/1': return {'head':{'sha':p['head']},'merged':self.done,'merge_commit_sha':new}
                if path=='/pulls/1/merge' and method=='PUT' and data['sha']==p['head']:
                    self.done=True; return {'merged':True,'sha':new}
                raise AssertionError(path)
        self.assertEqual(merge(Fake(),1,receipt(p),['CI'],['qa'],True)['sha'],new)

if __name__=='__main__': unittest.main()
