import tempfile
import unittest
from pathlib import Path
from orchestrator.workspace import prepare,git,ORIGIN


class WorkspaceTests(unittest.TestCase):
    def test_isolated_git_worktrees(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d)/'repo'; repo.mkdir(); state=Path(d)/'state'
            git(repo,'init','-b','main'); git(repo,'config','user.name','Local fixture'); git(repo,'config','user.email','fixture@example.invalid'); git(repo,'remote','add','origin',ORIGIN)
            (repo/'file.txt').write_text('baseline'); git(repo,'add','file.txt'); git(repo,'commit','-m','fixture'); sha=git(repo,'rev-parse','HEAD')
            a=prepare(repo,state,'01','math',sha,'Synthetic fixture'); b=prepare(repo,state,'02','ai',sha,'Synthetic fixture')
            (Path(a['workspace'])/'file.txt').write_text('change')
            self.assertEqual((Path(b['workspace'])/'file.txt').read_text(),'baseline'); self.assertEqual((repo/'file.txt').read_text(),'baseline')
            self.assertEqual(git(repo,'branch','--show-current'),'main')
            with self.assertRaises(FileExistsError): prepare(repo,state,'01','math',sha,'Duplicate')
            with self.assertRaises(ValueError): prepare(repo,state,'01','../escape',sha,'Bad')


if __name__=='__main__': unittest.main()
