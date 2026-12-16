import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import urllib.error

from orchestrator.github import GitHub
from orchestrator.publish import publish, local_git


class FakeRemote:
    def __init__(self,source,base_tree,final_tree):
        self.source,self.base_tree,self.final_tree=source,base_tree,final_tree
        self.refs={'main':source}; self.commits={source:{'tree':{'sha':base_tree},'parents':[]}}
        self.posts=[]; self.prs=[]; self.remote_sha='f'*40; self.wrong_tree=False
    def congestion(self): return {'queued':0,'in_progress':0}
    def pages(self,path): return self.prs.copy()
    def request(self,path,method='GET',body=None):
        if method=='GET':
            if path.startswith('/git/ref/heads/'):
                ref=path.removeprefix('/git/ref/heads/')
                if ref not in self.refs: raise urllib.error.HTTPError(path,404,'missing',{},None)
                return {'object':{'sha':self.refs[ref]}}
            if path.startswith('/git/commits/'): return self.commits[path.rsplit('/',1)[1]]
            raise AssertionError(path)
        self.posts.append((path,body))
        if path=='/git/blobs':
            data=base64.b64decode(body['content']); return {'sha':hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()}
        if path=='/git/trees': return {'sha':'d'*40 if self.wrong_tree else self.final_tree}
        if path=='/git/commits':
            self.commits[self.remote_sha]={'tree':{'sha':body['tree']},'parents':[{'sha':p} for p in body['parents']]}; return {'sha':self.remote_sha}
        if path=='/git/refs':
            ref=body['ref'].removeprefix('refs/heads/'); assert ref not in self.refs; self.refs[ref]=body['sha']; return {}
        if path=='/pulls':
            assert body['draft'] is True; p={'number':1,'html_url':'https://github.com/panagiotagrosdouli/DynNav/pull/1','head':{'sha':self.refs[body['head']]}}; self.prs.append(p); return p
        raise AssertionError(path)


class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        self.repo=self.root/'checkout'; self.repo.mkdir(); (self.repo/'ros2_ws').mkdir(); (self.repo/'ros2_ws/a.py').write_text('x=1\n'); (self.repo/'ros2_ws/old.py').write_text('old=1\n')
        self.branch='ultimate/runtime/agent-03/candidate-abcdefabcdef'
        self.git('init','-q'); self.git('checkout','-qb',self.branch); self.git('add','.'); self.commit('base'); self.source=self.git('rev-parse','HEAD'); base_tree=self.git('show','-s','--format=%T','HEAD')
        (self.repo/'ros2_ws/a.py').write_text('x=2\n'); (self.repo/'ros2_ws/old.py').unlink(); (self.repo/'ros2_ws/b.py').write_text('y=3\n')
        self.git('add','-A'); self.commit('candidate'); self.candidate=self.git('rev-parse','HEAD'); final_tree=self.git('show','-s','--format=%T','HEAD')
        diff=local_git(self.repo,'diff','--no-ext-diff','--no-textconv','--binary','--full-index',self.source,self.candidate)
        self.task={'spec':{'id':'candidate','agent':'03','kind':'codex-local','paths':['ros2_ws'],'sha':self.source},'result':{'commit':self.candidate,'branch':self.branch,'tests_passed':True},'checkpoint':{'workspace':str(self.repo)}}
        self.receipt={'task':'candidate','source':self.source,'candidate':self.candidate,'diff_sha256':hashlib.sha256(diff).hexdigest(),'approved':True,'reviewer':'reviewer','base_ref':'main'}
        self.policy={'enable_publish':True,'trusted_reviewers':['reviewer'],'max_active_ci':20}; self.remote=FakeRemote(self.source,base_tree,final_tree)
    def git(self,*args): return subprocess.check_output(['git','-C',str(self.repo),*args],stderr=subprocess.DEVNULL,text=True).strip()
    def commit(self,msg): self.git('-c','user.name=fixture','-c','user.email=fixture@invalid','commit','-qm',msg)
    def run_publish(self): return publish(self.remote,self.task,self.receipt,self.policy,self.root,'ultimate/agent-03-robotics-integration')
    def test_exact_tree_and_idempotent_draft_pr(self):
        a=self.run_publish(); self.assertEqual(a['local_commit'],self.candidate); self.assertEqual(a['remote_commit'],self.remote.remote_sha)
        before=len(self.remote.posts); b=self.run_publish(); self.assertEqual(a,b); self.assertEqual(len(self.remote.posts),before)
        tree=next(body for path,body in self.remote.posts if path=='/git/trees'); self.assertEqual(len(tree['tree']),3)
        self.assertIn({'path':'ros2_ws/old.py','mode':'100644','type':'blob','sha':None},tree['tree'])
    def test_out_of_scope_no_remote_writes(self):
        self.task['spec']['paths']=['ros2_ws/a.py']
        with self.assertRaises(ValueError): self.run_publish()
        self.assertFalse(self.remote.posts)
    def test_wrong_receipt_and_moved_base(self):
        self.receipt['approved']=False
        with self.assertRaises(ValueError): self.run_publish()
        self.receipt['approved']=True; self.remote.refs['main']='a'*40
        with self.assertRaises(RuntimeError): self.run_publish()
        self.assertFalse(self.remote.posts)
    def test_tree_mismatch_never_creates_branch(self):
        self.remote.wrong_tree=True
        with self.assertRaises(RuntimeError): self.run_publish()
        self.assertNotIn(self.branch,self.remote.refs); self.assertFalse(self.remote.prs)
    def test_read_only_task_cannot_publish(self):
        self.task['spec']['kind']='check'
        with self.assertRaises(ValueError): self.run_publish()
        self.assertFalse(self.remote.posts)


class RequestTests(unittest.TestCase):
    def test_compare_endpoint_and_path_traversal(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self,n): return b'{"behind_by":0}'
        class Opener:
            def open(self,request,timeout): self.url=request.full_url; return Response()
        a=GitHub('fake-token'); a.opener=Opener(); self.assertEqual(a.request('/compare/'+'a'*40+'...'+'b'*40),{'behind_by':0})
        for p in ('//evil.test','/../escape','/%2e%2e/escape','https://evil.test','/a#fragment'):
            with self.assertRaises(ValueError): a.request(p)


if __name__=='__main__': unittest.main()
