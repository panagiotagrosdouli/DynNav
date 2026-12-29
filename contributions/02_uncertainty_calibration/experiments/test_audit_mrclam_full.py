import hashlib
import tempfile
import unittest
from pathlib import Path

from audit_mrclam_full import COLUMNS, COUNTS, LEVELS, METHODS, audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.path = Path(self.tmp.name)
        blobs = [str(i) for i in range(10)]
        self.manifest = dict(source_commit='test', source_files=[dict(git_blob=b) for b in blobs])
        self.report = dict(methods=METHODS, metric_columns=COLUMNS, source_commit='test', source_git_blobs=blobs, results=[])
        self.classical = dict(source_commit='test',git_blob_sha1_verified=10,results=[])
        for h, counts in COUNTS.items():
            folds = []
            for i,n in enumerate(counts):
                ci=[(i+1)%5,(i+2)%5]; ti=[(i+3)%5,(i+4)%5]
                checkpoint=self.path/f'h{h}_robot{i+1}.pt'; checkpoint.write_bytes(b'fixture only')
                folds.append(dict(test_robot=i+1,cal_robots=[j+1 for j in ci],train_robots=[j+1 for j in ti],n_cal=[counts[j] for j in ci],n_train=sum(counts[j] for j in ti),n_test=n,seed=2026+10*h+i,checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),levels={l:[[1,1,1,n,.1,n,.1] for _ in METHODS] for l in LEVELS}))
            self.report['results'].append(dict(horizon_s=h,robot_windows=counts,folds=folds))
            self.classical['results'].append(dict(horizon_s=h,robot_windows=counts,summary=[[f'{m}_{mode}_{l}',1,1,10] for l in LEVELS for m in METHODS[:2] for mode in ('pooled','max_group')]))
    def tearDown(self): self.tmp.cleanup()
    def run_audit(self): return audit(self.report,self.classical,self.manifest,self.path)
    def test_valid(self):
        summaries=self.run_audit(); self.assertEqual(len(summaries),48)
        self.assertTrue(all(s.get('classical_summary_parity',True) for s in summaries))
    def test_parity_failure(self):
        self.classical['results'][0]['summary'][0][1]=.9
        self.assertFalse(self.run_audit()[0]['classical_summary_parity'])
    def test_bad_checkpoint(self):
        (self.path/'h1_robot1.pt').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'Checkpoint hash'): self.run_audit()
    def test_bad_split(self):
        self.report['results'][0]['folds'][0]['cal_robots']=[1,2]
        with self.assertRaisesRegex(ValueError,'Split mismatch'): self.run_audit()
    def test_bad_count(self):
        self.report['results'][0]['folds'][0]['levels']['0.95'][0][5]=0
        with self.assertRaisesRegex(ValueError,'domination'): self.run_audit()
    def test_bad_blob(self):
        self.report['source_git_blobs']=['wrong']*10
        with self.assertRaisesRegex(ValueError,'Pinned blob'): self.run_audit()
    def test_bad_float(self):
        self.report['results'][0]['folds'][0]['levels']['0.99'][0][0]=float('nan')
        with self.assertRaisesRegex(ValueError,'Invalid metrics'): self.run_audit()
if __name__=='__main__': unittest.main()
