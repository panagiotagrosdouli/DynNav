import unittest
from orchestrator.merge import reviewed_merge, digest_files
from orchestrator.worker import REPO


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.h='a'*40; self.b='b'*40; self.new='c'*40
        self.files=[dict(filename='a.py',patch='@@ -1 +1 @@\n-x\n+y',additions=1,deletions=1)]
        self.pr=dict(state='open',draft=False,mergeable_state='clean',changed_files=1,user={'login':'author'},head={'sha':self.h,'repo':{'full_name':REPO}},base={'ref':'main','sha':self.b,'repo':{'full_name':REPO}})
        self.receipt=dict(head=self.h,base=self.b,diff_sha256=digest_files(self.files),required_checks=['CI'],**{k:True for k in ('diff_reviewed','science_reviewed','security_reviewed','approvals_verified','protection_verified','current_main_tested')})
        self.main=self.b; self.writes=0
    def get(self,path):
        if path=='/branches/main': return {'commit':{'sha':self.main}}
        if path=='/pulls/1': return self.pr
        if path=='/pulls/1/files?per_page=100': return self.files
        if path=='/pulls/1/reviews?per_page=100': return [dict(user={'login':'reviewer'},state='APPROVED',commit_id=self.h)]
        if path=='/branches/main/protection': return dict(required_status_checks={'strict':True,'contexts':['CI']},enforce_admins={'enabled':True},required_pull_request_reviews={'required_approving_review_count':1})
        if path.startswith('/compare/'): return {'behind_by':0}
        if '/check-runs?' in path: return {'total_count':1,'check_runs':[dict(name='CI',head_sha=self.h,status='completed',conclusion='success')]}
        if '/status?' in path: return {'total_count':0,'statuses':[]}
        raise AssertionError(path)
    def put(self,n,h):
        self.assertEqual((n,h),(1,self.h)); self.writes+=1; self.main=self.new; return {'merged':True,'sha':self.new}
    def test_dry_run(self):
        self.assertTrue(reviewed_merge(1,self.receipt,get=self.get,put=self.put)['eligible']); self.assertEqual(self.writes,0)
    def test_reviewed_mock_merge(self):
        r=reviewed_merge(1,self.receipt,apply=True,get=self.get,put=self.put); self.assertTrue(r['merged']); self.assertTrue(r['main_matches_merge']); self.assertEqual(self.writes,1)
    def test_revision_and_diff(self):
        with self.assertRaises(ValueError): reviewed_merge(1,dict(self.receipt,diff_sha256='wrong'),apply=True,get=self.get,put=self.put)
        self.assertFalse(reviewed_merge(1,dict(self.receipt,head='old'),apply=True,get=self.get,put=self.put)['merged']); self.assertEqual(self.writes,0)
    def test_unprotected(self):
        with self.assertRaises(ValueError): reviewed_merge(1,self.receipt,apply=True,get=lambda p: {} if p=='/branches/main/protection' else self.get(p),put=self.put)
        self.assertEqual(self.writes,0)
    def test_missing_review(self):
        with self.assertRaises(ValueError): reviewed_merge(1,self.receipt,apply=True,get=lambda p: [] if p=='/pulls/1/reviews?per_page=100' else self.get(p),put=self.put)
        self.assertEqual(self.writes,0)
    def test_missing_patch(self):
        with self.assertRaises(ValueError): digest_files([dict(additions=2,deletions=1,patch='-x\n+y')])


if __name__=='__main__': unittest.main()
