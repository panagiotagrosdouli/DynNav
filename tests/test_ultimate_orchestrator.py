import hashlib
import json
import multiprocessing as mp
import os
import subprocess
import time
from unittest.mock import patch
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from orchestrator.config import ROLES,REPO
from orchestrator.dashboard import server
from orchestrator.github import eligibility,merge_if_eligible,monitor_once,controller_lock
from orchestrator.queue import Queue
from orchestrator.worker import run_one,codex_command,codex_audit,git_audit


def competing_claim(path,gate,out):
    q=Queue(path)
    gate.wait(10)
    t=q.claim(str(mp.current_process().pid))
    out.put(None if t is None else t['id'])



def claim_role_and_hold(path, start, release, out):
    """Actual process claims a durable role lease; no model or external write."""
    q = Queue(path, workers=12)
    if not start.wait(30):
        raise RuntimeError("Start gate timed out")
    task = q.claim(str(os.getpid()), lease=120)
    if task is None:
        raise RuntimeError("No eligible role")
    out.put((task["id"], task["agent"], task["token"], os.getpid()))
    if not release.wait(60):
        raise RuntimeError("Release gate timed out")
    if not q.finish(task["id"], task["token"], True, {"validation": "queue fixture"}):
        raise RuntimeError("Role lease lost")

def crash_claim(path):
    q=Queue(path);q.claim("crashed",lease=30);os._exit(7)


class Runtime(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.db=self.root/'queue.db';self.q=Queue(self.db)
    def task(self,id='one',agent='08',resource='paper',**kwargs):
        return self.q.submit(id,agent,'archive',{'path':'x','sha256':'bad'},resource,**kwargs)
    def test_controller_singleton(self):
        with controller_lock(self.db):
            with self.assertRaisesRegex(ValueError,'Another GitHub controller'):
                with controller_lock(self.db): pass
        with controller_lock(self.db): pass
    def test_role_registry(self):
        self.assertEqual(len(ROLES),12);self.assertEqual(len({r.branch for r in ROLES.values()}),12)
        self.assertTrue(all(r.acceptance and r.prompt and r.budget_cents==0 for r in ROLES.values()))
    def test_duplicate_identity(self):
        self.assertTrue(self.task());self.assertFalse(self.task())
        with self.assertRaises(ValueError): self.task(resource='different')
    def test_priority_and_dependencies(self):
        self.task('parent');self.task('child','06','experiment',priority=100,deps=['parent']);self.task('other','07','tests',priority=2)
        a=self.q.claim('A');self.assertEqual(a['id'],'other');self.q.finish(a['id'],a['token'],True,{})
        a=self.q.claim('A');self.assertEqual(a['id'],'parent');self.q.finish(a['id'],a['token'],True,{})
        self.assertEqual(self.q.claim('B')['id'],'child')
    def test_agent_and_resource_exclusion(self):
        self.task('a');self.task('b','08','other');self.task('c','06','paper');self.task('d','07','test')
        self.assertEqual(self.q.claim('A')['id'],'a');self.assertEqual(self.q.claim('B')['id'],'d');self.assertIsNone(self.q.claim('C'))
    def test_process_claim(self):
        self.task();ctx=mp.get_context('spawn');gate=ctx.Event();out=ctx.Queue()
        pp=[ctx.Process(target=competing_claim,args=(str(self.db),gate,out)) for _ in range(6)]
        for p in pp: p.start()
        gate.set();values=[out.get(timeout=15) for _ in pp]
        for p in pp: p.join(15);self.assertEqual(p.exitcode,0)
        self.assertEqual(values.count('one'),1)

    def test_twelve_role_concurrent_process_claims(self):
        # A separate database avoids changing the default two-worker policy.
        path = self.root / "twelve.db"
        q = Queue(path, workers=12)
        for agent in ROLES:
            q.submit("role-" + agent, agent, "archive", {}, "scope-" + agent)
        # Extra task remains queued while role 01 is leased.
        q.submit("extra", "01", "archive", {}, "extra-scope", priority=-1)
        ctx = mp.get_context("spawn")
        start, release, out = ctx.Event(), ctx.Event(), ctx.Queue()
        workers = [ctx.Process(target=claim_role_and_hold,
                               args=(str(path), start, release, out))
                   for _ in range(12)]
        launched = []
        try:
            for worker in workers:
                worker.start()
                launched.append(worker)
            start.set()
            claims = [out.get(timeout=30) for _ in launched]
            self.assertEqual({agent for _, agent, _, _ in claims}, set(ROLES))
            self.assertEqual({task for task, _, _, _ in claims},
                             {"role-" + agent for agent in ROLES})
            self.assertEqual(len({token for _, _, token, _ in claims}), 12)
            self.assertEqual(len({pid for _, _, _, pid in claims}), 12)
            self.assertEqual(sum(row["state"] == "running"
                                 for row in q.snapshot()["tasks"]), 12)
            self.assertIsNone(q.claim("thirteenth"))
            release.set()
            for worker in launched:
                worker.join(30)
                self.assertEqual(worker.exitcode, 0)
            self.assertEqual(sum(row["state"] == "done"
                                 for row in q.snapshot()["tasks"]), 12)
            extra = q.claim("remaining")
            self.assertEqual(extra["id"], "extra")
            self.assertTrue(q.finish(extra["id"], extra["token"], True, {}))
            self.assertEqual(q.snapshot()["reserved_cents"], 0)
        finally:
            release.set()
            for worker in launched:
                if worker.is_alive():
                    worker.terminate()
                worker.join(5)
            out.close()
            out.join_thread()

    def test_fenced_recovery(self):
        now=[1000];q=Queue(self.root/'recovery.db',clock=lambda:now[0]);q.submit('a','08','archive',{},'paper')
        a=q.claim('old',lease=2);now[0]+=3;self.assertIsNone(q.claim('new'));now[0]+=3
        b=q.claim('new');self.assertNotEqual(a['token'],b['token']);self.assertFalse(q.finish('a',a['token'],True,{}));self.assertTrue(q.finish('a',b['token'],True,{}))
    def test_failure_blocks_dependents(self):
        self.task('a',attempts=1);self.task('b','06','other',deps=['a']);a=self.q.claim('A');self.q.finish('a',a['token'],False,{})
        self.assertIsNone(self.q.claim('B'));self.assertEqual(self.q.snapshot()['tasks'][1]['state'],'blocked')
    def test_budget_and_policy(self):
        self.task(cost_cents=1);self.assertIsNone(self.q.claim('A'))
        with self.assertRaises(ValueError): Queue(self.db,workers=3)
    def test_pause_resume_and_stop_fence(self):
        self.task();a=self.q.claim('A');self.q.control('stop');self.q.control('resume_all')
        self.assertFalse(self.q.heartbeat('one',a['token']));self.q.finish('one',a['token'],True,{})
        self.assertNotEqual(self.q.snapshot()['tasks'][0]['state'],'done')
        self.q.control('pause','08');self.assertIsNone(self.q.claim('B'))
    def test_archive_process_and_dashboard(self):
        path=self.root/'a.zip'
        with zipfile.ZipFile(path,'w') as z:z.writestr('evidence.txt','retained')
        self.q.submit('a','08','archive',{'path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},'paper')
        self.assertTrue(run_one(self.q,'w',self.root,self.root/'work'))
        self.assertEqual(self.q.snapshot()['tasks'][0]['state'],'done')
        token='test-token-long-enough-1234567';http=server(self.q,token,0);thread=threading.Thread(target=http.serve_forever);thread.start()
        try:
            base='http://127.0.0.1:'+str(http.server_port)
            with self.assertRaises(urllib.error.HTTPError) as err: urllib.request.urlopen(base+'/api/status')
            self.assertEqual(err.exception.code,401)
            headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
            with urllib.request.urlopen(urllib.request.Request(base+'/api/status',headers=headers)) as r: s=json.load(r)
            self.assertEqual(s['tasks'][0]['state'],'done');self.assertEqual(len(s['agents']),12);self.assertIsNone(s['actual_provider_cost_cents'])
            with urllib.request.urlopen(urllib.request.Request(base+'/api/control',headers=headers,data=b'{"action":"stop"}')) as r:self.assertTrue(json.load(r)['ok'])
            self.assertTrue(self.q.snapshot()['stopped'])
        finally:http.shutdown();http.server_close();thread.join()
    def test_archive_tamper_and_traversal(self):
        for i,path in enumerate(('missing.zip','../outside.zip')):
            self.q.submit(str(i),'08','archive',{'path':path,'sha256':'bad'},'paper',attempts=1)
            self.assertTrue(run_one(self.q,'w',self.root,self.root/'work'))
        self.assertTrue(all(t['state']=='failed' for t in self.q.snapshot()['tasks']))
    def test_real_process_crash_and_recovery(self):
        self.task();ctx=mp.get_context('spawn');p=ctx.Process(target=crash_claim,args=(str(self.db),));p.start();p.join(15)
        self.assertEqual(p.exitcode,7);now=[time.time()+40];q=Queue(self.db,clock=lambda:now[0])
        self.assertIsNone(q.claim('recovery'));now[0]+=3
        self.assertEqual(q.claim('recovery')['attempts'],2)
    def test_rolling_budget_reservations(self):
        now=[10000000];q=Queue(self.root/'budget.db',daily_cents=2,monthly_cents=4,agent_budgets={'08':2,'06':2},clock=lambda:now[0])
        for id,agent in [('a','08'),('b','08'),('c','06')]:q.submit(id,agent,'archive',{},id,cost_cents=2)
        a=q.claim('w');q.finish('a',a['token'],True,{});self.assertIsNone(q.claim('w'));now[0]+=86401
        self.assertEqual(q.claim('w')['id'],'c');self.assertEqual(q.snapshot()['reserved_cents'],4)
    def test_emergency_terminates_spawned_worker(self):
        self.task();self.assertTrue(run_one(self.q,'w',self.root,self.root/'work',stop=lambda:True))
        self.assertNotEqual(self.q.snapshot()['tasks'][0]['state'],'done')
        self.assertFalse(any(t['state']=='running' for t in self.q.snapshot()['tasks']))
    def fixture_repo(self):
        repo=self.root/'repo';repo.mkdir()
        def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL,text=True).strip()
        git('init');(repo/'owned.txt').write_text('base\n');git('add','owned.txt');git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','fixture');git('remote','add','origin','https://github.com/'+REPO+'.git')
        return repo,git('rev-parse','HEAD')
    def test_actual_git_read(self):
        repo,sha=self.fixture_repo();self.assertTrue(git_audit(self.root,{'path':'repo','sha':sha})['clean']);(repo/'owned.txt').write_text('modified');self.assertFalse(git_audit(self.root,{'path':'repo','sha':sha})['clean'])
    def test_codex_adapter_local_fake_executable_only(self):
        repo,sha=self.fixture_repo();home=self.root/'codex-home';home.mkdir();bin=self.root/'bin';bin.mkdir();fake=bin/'codex'
        fake.write_text("#!/usr/bin/env python3\nfrom pathlib import Path\nimport json\nPath('owned.txt').write_text('candidate\\n')\nprint(json.dumps({'type':'turn.completed','usage':{'input_tokens':7}}))\n");fake.chmod(0o700)
        env={'OPENAI_API_KEY':'','DYNNAV_CODEX_EXECUTION':'approved-included-only','DYNNAV_CODEX_BUDGET_ATTESTATION':'verified-zero-incremental-spend','DYNNAV_CODEX_ISOLATION':'verified-dedicated-host','DYNNAV_CODEX_HOME':str(home),'PATH':str(bin)+os.pathsep+os.environ['PATH']}
        workspace=self.root/'candidate';workspace.mkdir()
        with patch.dict(os.environ,env):
            result=codex_audit({'agent':'08','cost_cents':0,'timeout':30},self.root,workspace,{'path':'repo','sha':sha,'instruction':'fixture','paths':['owned.txt']})
            self.assertEqual(result['changed_paths'],['owned.txt']);self.assertTrue((workspace/'candidate.patch').is_file());self.assertEqual((repo/'owned.txt').read_text(),'base\n')
            bad=self.root/'bad';bad.mkdir()
            with self.assertRaisesRegex(ValueError,'unauthorized paths'):codex_audit({'agent':'08','cost_cents':0,'timeout':30},self.root,bad,{'path':'repo','sha':sha,'instruction':'fixture','paths':['not-owned.txt']})
    def test_codex_disabled(self):
        self.assertEqual(codex_command('08','review')[:5],['codex','exec','--sandbox','workspace-write','--ask-for-approval'])
        self.q.submit('codex','08','codex',{},'paper',attempts=1);run_one(self.q,'w',self.root,self.root/'work');self.assertEqual(self.q.snapshot()['tasks'][0]['state'],'failed')


def merge_fixture():
    sha='a'*40;base='b'*40;repo={'full_name':REPO}
    s={'pr':{'number':1,'state':'open','draft':False,'merged':False,'mergeable':True,'mergeable_state':'clean','head':{'sha':sha,'ref':ROLES['08'].branch,'repo':repo},'base':{'sha':base,'ref':'main','repo':repo},'user':{'login':'author'}},'base':{'protected':True,'commit':{'sha':base}},'checks':[{'name':'CI','head_sha':sha,'status':'completed','conclusion':'success'}],'protection':{'required_status_checks':{'strict':True,'contexts':['CI'],'checks':[{'context':'CI','app_id':-1}]},'required_pull_request_reviews':{'required_approving_review_count':1,'dismiss_stale_reviews':True,'bypass_pull_request_allowances':{'users':[],'teams':[],'apps':[]}},'enforce_admins':{'enabled':True}},'statuses':[],'reviews':[{'id':1,'state':'APPROVED','user':{'login':'reviewer'},'commit_id':sha}],'diff_sha256':'abc'}
    r={'number':1,'head':sha,'base':base,'diff_sha256':'abc','approved':True,'reviewer':'reviewer'}
    return s,r


class MergeGate(unittest.TestCase):
    def test_eligible(self):
        s,r=merge_fixture();self.assertEqual(eligibility(s,r,['CI']),[])
    def test_reject_stale_pending_unknown_and_self_approval(self):
        for edit in ('head','pending','protection','self','wrong_diff','empty_required','unknown_rules','wrong_app','omitted_required'):
            s,r=merge_fixture();required=['CI']
            if edit=='head':r['head']='c'*40
            elif edit=='pending':s['checks'][0]['status']='queued'
            elif edit=='protection':s['base']['protected']=False
            elif edit=='self':r['reviewer']='author'
            elif edit=='wrong_diff':r['diff_sha256']='bad'
            elif edit=='unknown_rules':s['protection']=None
            elif edit=='wrong_app':s['protection']['required_status_checks']['checks'][0]['app_id']=123
            elif edit=='omitted_required':s['protection']['required_status_checks']['contexts'].append('other')
            else:required=[]
            self.assertTrue(eligibility(s,r,required),edit)
    def test_review_bypass_policy_blocks_authorized_merge(self):
        for allowances in (None, {}, {'users': [], 'teams': []},
                           {'users': [{'login':'example'}], 'teams': [], 'apps': []},
                           {'users': [], 'teams': [{'slug':'example'}], 'apps': []},
                           {'users': [], 'teams': [], 'apps': [{'slug':'example'}]},
                           {'users': [], 'teams': [], 'apps': None},
                           {'users': [], 'teams': [], 'apps': [], 'unknown': []}):
            with self.subTest(allowances=allowances):
                s,r=merge_fixture()
                policy=s['protection']['required_pull_request_reviews']
                if allowances is None:
                    del policy['bypass_pull_request_allowances']
                else:
                    policy['bypass_pull_request_allowances']=allowances
                self.assertIn('Explicit empty review bypass allowances not verified',eligibility(s,r,['CI']))
                class Client:
                    def inspect(self,n):return s
                    def repo(self,*a,**k):raise AssertionError('unexpected merge transport')
                self.assertFalse(merge_if_eligible(Client(),1,r,['CI'],authorized=True)['merged'])
    def test_no_live_mutation_by_default(self):
        s,r=merge_fixture()
        class Client:
            def inspect(self,n):return s
            def repo(self,*a,**k):raise AssertionError('unexpected write')
        self.assertFalse(merge_if_eligible(Client(),1,r,['CI'])['merged'])
    def test_emergency_stop_blocks_merge(self):
        s,r=merge_fixture()
        class Client:
            def inspect(self,n):return s
            def repo(self,*a,**k):raise AssertionError('unexpected write')
        self.assertFalse(merge_if_eligible(Client(),1,r,['CI'],authorized=True,stop=lambda:True)['merged'])
    def test_monitor_records_real_inputs_not_invented_activity(self):
        s,r=merge_fixture();p=s['pr']
        with tempfile.TemporaryDirectory() as d:
            q=Queue(Path(d)/'q.db')
            class Client:
                requests=0
                def discover(self):self.requests+=1;return [p]
                def repo(self,path):
                    self.requests+=1
                    if path=='/branches/main':return s['base']
                    return {'workflow_runs':[{'id':2,'event':'pull_request','status':'queued','pull_requests':[{'number':1,'head':{'sha':'z'*40}}],'head_sha':'z'*40}]}
                def pages(self,*a):self.requests+=1;return s['checks']
            monitor_once(Client(),q,d,['CI']);snap=q.snapshot()
            self.assertEqual(snap['github_requests_recorded'],4)
            self.assertEqual(snap['pulls'][0]['body']['checks'][0]['conclusion'],'success')
            self.assertEqual(next(o['body'] for o in snap['observations'] if o['name']=='github_ci')['obsolete_candidates_not_cancelled'],[2])
    def test_protection_changed_after_inspection_blocks_merge(self):
        from copy import deepcopy
        for change in ('review_bypass', 'checks', 'unknown'):
            with self.subTest(change=change):
                s,r=merge_fixture()
                protection=deepcopy(s['protection'])
                if change=='review_bypass':
                    protection['required_pull_request_reviews']['bypass_pull_request_allowances']['users']=[{'login':'new'}]
                elif change=='checks':
                    protection['required_status_checks']['strict']=False
                else:
                    protection=None
                class Client:
                    def inspect(self,n):return s
                    def repo(self,path,**kwargs):
                        if path=='/branches/main':return s['base']
                        if path=='/branches/main/protection':return protection
                        raise AssertionError('merge transport must not run with changed policy')
                self.assertFalse(merge_if_eligible(Client(),1,r,['CI'],authorized=True)['merged'])
    def test_emergency_stop_after_policy_read_blocks_merge(self):
        s,r=merge_fixture()
        class Client:
            policy_read=False
            def inspect(self,n):return s
            def repo(self,path,**kwargs):
                if path=='/branches/main/protection':self.policy_read=True;return s['protection']
                if path=='/branches/main':return s['base']
                raise AssertionError('unexpected merge after stop')
        client=Client()
        self.assertFalse(merge_if_eligible(client,1,r,['CI'],authorized=True,stop=lambda:client.policy_read)['merged'])
    def test_exact_head_merge_and_verify_mock_transport(self):
        s,r=merge_fixture();merged='c'*40
        class Client:
            did_merge=False
            def inspect(self,n):return s
            def repo(self,path,**kwargs):
                if path=='/branches/main/protection':return s['protection']
                if path.endswith('/merge'):
                    assert kwargs['body']['sha']==r['head'];self.did_merge=True;return {'merged':True,'sha':merged}
                return {'merged':True} if path.startswith('/pulls/') else {'protected':True,'commit':{'sha':merged if self.did_merge else r['base']}}
        self.assertTrue(merge_if_eligible(Client(),1,r,['CI'],authorized=True)['verified_current_main'])

if __name__=='__main__':unittest.main()
