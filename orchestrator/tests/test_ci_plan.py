import unittest
from orchestrator.ci_plan import candidates
from orchestrator.worker import REPO


class CIPlanTests(unittest.TestCase):
    def setUp(self):
        self.prs=[dict(number=1,state='open',head={'sha':'new','repo':{'full_name':REPO}})]
        self.old=dict(id=10,event='pull_request',status='queued',head_sha='old',workflow_id=3,path='.github/workflows/ci.yml',pull_requests=[{'number':1}],head_repository={'full_name':REPO})
        self.new=dict(self.old,id=11,head_sha='new')
    def test_only_demonstrably_superseded(self):
        self.assertEqual(candidates(self.prs,[self.old,self.new])[0]['obsolete_run'],10)
    def test_no_manual_running_or_experimental_cancellation(self):
        for variant in (dict(self.old,event='workflow_dispatch'),dict(self.old,status='in_progress'),dict(self.old,path='.github/workflows/experiment.yml'),dict(self.old,pull_requests=[])):
            self.assertEqual(candidates(self.prs,[variant,self.new]),[])
    def test_no_current_replacement(self):
        self.assertEqual(candidates(self.prs,[self.old,dict(self.new,head_sha='other')]),[])
        self.assertEqual(candidates(self.prs,[self.old,dict(self.new,status='completed',conclusion='failure')]),[])


if __name__=='__main__': unittest.main()
