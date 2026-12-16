"""Adapter boundary tests: a fake executable, not an actual AI model."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from orchestrator.local_codex import run_candidate
from orchestrator.agent_config import configuration

class LocalCandidateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.base=Path(tmp.name)
        self.repo=self.base/'repo'; self.repo.mkdir(); self.ws=self.base/'work'; self.bin=self.base/'bin'; self.bin.mkdir()
        def git(*args): return subprocess.check_output(['git','-C',str(self.repo),*args],stderr=subprocess.STDOUT).decode().strip()
        git('init'); git('config','user.email','fixture@example.invalid'); git('config','user.name','fixture'); git('remote','add','origin','https://github.com/panagiotagrosdouli/DynNav.git'); (self.repo/'evidence').mkdir(); (self.repo/'evidence/a.txt').write_text('before\n'); git('add','.'); git('commit','-m','fixture'); self.pin=git('rev-parse','HEAD')
        env={'DYNNAV_LOCAL_CODEX_ENABLED':'yes','DYNNAV_LOCAL_CODEX_OFFLINE_CONFIRMED':'yes','PATH':str(self.bin)+':'+os.environ['PATH']}; self.env=patch.dict(os.environ,env); self.env.start(); self.addCleanup(self.env.stop)
    def fake(self,body):
        p=self.bin/'codex'; p.write_text('#!/bin/sh\nset -eu\n'+body+'\n'); p.chmod(0o700)
    def run_job(self): return run_candidate(self.repo,self.ws,'06','task',self.pin,'fixture-model','test',['evidence'],timeout=3)
    def test_isolated_candidate(self):
        self.fake('test -z "${OPENAI_API_KEY:-}"\ntest -z "${GITHUB_TOKEN:-}"\necho changed > evidence/a.txt\necho "{}"')
        r=self.run_job(); self.assertEqual(r['paths'],['evidence/a.txt']); self.assertEqual((self.repo/'evidence/a.txt').read_text(),'before\n'); self.assertEqual(r['status'],'candidate_requires_independent_review'); self.assertEqual(len(configuration()),12)
    def test_scope_violation(self):
        self.fake('echo forbidden > forbidden.txt')
        with self.assertRaisesRegex(RuntimeError,'out-of-scope'): self.run_job()
    def test_disabled(self):
        self.fake('exit 1')
        with patch.dict(os.environ,{'DYNNAV_LOCAL_CODEX_OFFLINE_CONFIRMED':'no'}):
            with self.assertRaises(ValueError): self.run_job()

if __name__=='__main__': unittest.main()
