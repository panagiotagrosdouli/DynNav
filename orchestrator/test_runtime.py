import concurrent.futures
import hashlib
import json
import os
import subprocess
import sys
from unittest.mock import patch
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from orchestrator.runtime import Queue, audit, execute, REPO
from orchestrator.control_plane import server, eligibility, GitHub

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.q=Queue(self.root/'state.db')
        self.raw=b'{"scope":"test"}'; (self.root/'input.json').write_bytes(self.raw)
        self.payload={'path':'input.json','sha256':hashlib.sha256(self.raw).hexdigest(),'kind':'json'}
    def add(self,k,a='06',p=0,r=None,dep=None): self.q.add(k,a,p,r or k,self.payload,dep)
    def test_registration(self): self.assertEqual(len(self.q.snapshot()['agents']),12)
    def test_priority_dependency(self):
        self.add('low','01'); self.add('high','02',10,dep='low'); self.add('middle','03',5)
        t=self.q.claim(); self.assertEqual(t['id'],'middle'); execute(self.q,t,self.root)
        t=self.q.claim(); self.assertEqual(t['id'],'low'); execute(self.q,t,self.root)
        self.assertEqual(self.q.claim()['id'],'high')
    def test_concurrent_claim_and_cap(self):
        for i in range(12): self.add('task'+str(i),f'{i+1:02}')
        with concurrent.futures.ThreadPoolExecutor(12) as pool: claimed=list(pool.map(lambda _:self.q.claim(),range(12)))
        ids=[t['id'] for t in claimed if t]; self.assertEqual(len(ids),2); self.assertEqual(len(set(ids)),2)
    def test_role_and_resource_exclusion(self):
        self.add('a','06',10,'shared'); self.add('b','06',9); self.add('c','07',8,'shared'); self.add('d','08',7)
        self.assertEqual(self.q.claim()['id'],'a'); self.assertEqual(self.q.claim()['id'],'d'); self.assertIsNone(self.q.claim())
    def test_cross_process_claim(self):
        for i in range(5): self.add('p'+str(i),f'{i+1:02}')
        code='import json,sys; from orchestrator.runtime import Queue; print(json.dumps(Queue(sys.argv[1]).claim()))'
        ps=[subprocess.Popen([sys.executable,'-c',code,str(self.root/'state.db')],stdout=subprocess.PIPE,text=True) for _ in range(5)]
        claims=[json.loads(p.communicate(timeout=10)[0]) for p in ps]
        self.assertTrue(all(p.returncode==0 for p in ps)); self.assertEqual(len({t['id'] for t in claims if t}),2); self.assertEqual(sum(t is not None for t in claims),2)
    def test_duplicate_task(self):
        self.add('a')
        with self.assertRaises(Exception): self.add('a')
    def test_recovery_and_fencing(self):
        self.add('a'); t=self.q.claim(lease=1,now=time.time()-2); self.assertIsNone(self.q.claim()); self.assertFalse(self.q.heartbeat('a',t['token'])); self.assertFalse(self.q.finish('a',t['token'],True,{}))
        with self.assertRaises(ValueError): self.q.control('recover','a')
        self.q.control('recover','a','confirmed-dead'); new=self.q.claim(); self.assertNotEqual(t['token'],new['token']); self.assertFalse(self.q.finish('a',t['token'],True,{})); execute(self.q,new,self.root); self.assertEqual(Queue(self.root/'state.db').snapshot()['tasks'][0]['state'],'done')
    def test_stop_pause_and_resume(self):
        self.add('a'); self.q.control('pause','06'); self.assertIsNone(self.q.claim()); self.q.control('resume','06'); t=self.q.claim(); self.q.control('stop'); self.assertFalse(self.q.heartbeat('a',t['token'])); self.assertIsNone(self.q.claim()); execute(self.q,t,self.root); self.assertEqual(self.q.snapshot()['tasks'][0]['state'],'failed'); self.q.control('start'); self.q.control('retry','a'); self.assertIsNotNone(self.q.claim())
    def test_budget_and_input_validation(self):
        with self.assertRaises(ValueError): self.q.add('paid','01',1,'x',self.payload|{'kind':'codex'})
        with self.assertRaises(ValueError): audit(self.root,self.payload|{'sha256':'0'*64},lambda:True)
        with self.assertRaises(ValueError): audit(self.root,self.payload|{'path':'/etc/passwd'},lambda:True)
        self.assertEqual(audit(self.root,self.payload,lambda:True)['cost_microusd'],0)
        self.assertEqual(self.q.snapshot()['control'][0]['day_cost'],0)
    def test_retry_backoff(self):
        self.add('a'); t=self.q.claim(); self.q.finish('a',t['token'],False,{'error':'fixture'}); self.assertIsNone(self.q.claim()); t=self.q.claim(now=time.time()+10); self.assertEqual(t['attempt'],2); self.q.finish('a',t['token'],False,{}); t=self.q.claim(now=time.time()+10); self.assertEqual(t['attempt'],3); self.q.finish('a',t['token'],False,{}); self.assertEqual(self.q.snapshot()['tasks'][0]['state'],'failed')
    def test_dashboard(self):
        self.add('a'); token='x'*32; srv=server(self.q,token,0); th=threading.Thread(target=srv.serve_forever); th.start()
        try:
            base='http://127.0.0.1:'+str(srv.server_port)
            with urllib.request.urlopen(base+'/') as r: self.assertIn(b'DynNav worker control',r.read())
            with self.assertRaises(urllib.error.HTTPError) as err: urllib.request.urlopen(base+'/status')
            self.assertEqual(err.exception.code,401)
            headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
            with urllib.request.urlopen(urllib.request.Request(base+'/status',headers=headers)) as r: self.assertEqual(json.load(r)['tasks'][0]['id'],'a')
            with urllib.request.urlopen(urllib.request.Request(base+'/control',headers=headers,data=b'{"action":"stop"}')) as r: self.assertTrue(json.load(r)['ok'])
            self.assertIsNone(self.q.claim())
        finally: srv.shutdown(); th.join(); srv.server_close()

class MergeTests(unittest.TestCase):
    def fixture(self):
        pr={'number':1,'state':'open','draft':False,'mergeable':True,'mergeable_state':'clean','head':{'sha':'a'*40,'repo':{'full_name':REPO}},'base':{'ref':'main','repo':{'full_name':REPO}}}
        checks={'total_count':1,'check_runs':[{'name':'CI','status':'completed','conclusion':'success','head_sha':'a'*40}]}
        statuses={'total_count':0,'statuses':[]}; protection={'enforce_admins':{'enabled':True},'required_status_checks':{'strict':True,'contexts':['CI']},'required_pull_request_reviews':{'required_approving_review_count':1}}; receipt={'head':'a'*40,'diff_sha256':'b'*64,'number':1,'reviewed':True}
        return pr,'b'*64,checks,statuses,protection,receipt,[{'user':{'login':'qa'},'state':'APPROVED','commit_id':'a'*40,'submitted_at':'2026-01-01'}]
    def test_eligible(self): self.assertEqual(eligibility(*self.fixture()),[])
    def test_pending_and_stale(self):
        f=self.fixture(); f[2]['check_runs'][0]['status']='queued'; f[5]['head']='c'*40; self.assertGreaterEqual(len(eligibility(*f)),2)
    def test_missing_current_review(self):
        f=self.fixture(); f[6][0]['commit_id']='c'*40; self.assertTrue(eligibility(*f))
    def test_missing_protection(self):
        f=list(self.fixture()); f[4]={}; self.assertTrue(eligibility(*f))
    def test_no_merge_by_default_and_sha_guard(self):
        f=self.fixture(); calls=[]
        class Fake(GitHub):
            def __init__(self): pass
            def inspect(self,n): return f[:4]
            def request(self,path,method='GET',data=None,diff=False):
                calls.append((path,method,data))
                if path.endswith('/protection'): return f[4]
                if '/reviews?' in path: return f[6]
                if path.endswith('/merge'): return {'merged':True,'sha':'c'*40}
                if path=='/branches/main': return {'commit':{'sha':'c'*40}}
                if path.startswith('/compare/'): return {'status':'identical'}
                raise AssertionError(path)
        g=Fake(); self.assertFalse(g.merge(1,f[5])['merged']); self.assertTrue(all(c[1]=='GET' for c in calls))
        with patch.dict(os.environ,{'DYNNAV_NON_BYPASS_CREDENTIAL_CONFIRMED':'no'}): self.assertFalse(g.merge(1,f[5],True)['merged'])
        with patch.dict(os.environ,{'DYNNAV_NON_BYPASS_CREDENTIAL_CONFIRMED':'yes'}): self.assertTrue(g.merge(1,f[5],True)['verified_on_main'])
        self.assertEqual([x[2]['sha'] for x in calls if x[1]=='PUT'],['a'*40])

if __name__=='__main__': unittest.main()
