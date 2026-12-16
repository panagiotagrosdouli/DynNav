import json
import unittest
from orchestrator.github_read import GitHub

class Fake(GitHub):
    def __init__(self,changed=False): self.changed=changed; self.count=0
    def get(self,path,accept='application/vnd.github+json'):
        if accept.endswith('.diff'): return b'diff --git a/a b/a\n'
        if '/check-runs' in path: return b'{"total_count":1,"check_runs":[{"conclusion":"success"}]}'
        if '/status' in path: return b'{"state":"success"}'
        self.count+=1
        return json.dumps({'head':{'sha':('b' if self.changed and self.count>1 else 'a')*40},'base':{'sha':'c'*40}}).encode()

class Tests(unittest.TestCase):
    def test_exact_head_snapshot_denies_merge(self):
        r=Fake().inspect(520); self.assertTrue(r['head_stable']); self.assertFalse(r['merge_authorized']); self.assertEqual(len(r['diff_sha256']),64)
    def test_head_changed(self): self.assertFalse(Fake(True).inspect(520)['head_stable'])
    def test_bad_number(self):
        with self.assertRaises(ValueError): Fake().inspect(True)
    def test_budget(self):
        g=GitHub(requests=1); g.remaining=0
        with self.assertRaises(RuntimeError): g.get('/pulls')
    def test_path(self):
        with self.assertRaises(ValueError): GitHub().get('//evil.example')
