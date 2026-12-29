import copy
import os
import tempfile
import unittest
from pathlib import Path

from audit import c11, c19, c27, read

ROOT=Path(os.environ.get("DYNNAV_ARTIFACT_ROOT", "."))
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=read(ROOT,'c11-real-photo'); cls.b=read(ROOT,'c27-session')['c27_session_revisit.json']; cls.c=read(ROOT,'c19-qwen')['qwen_r2r.json']
    def test_actual_c11(self): self.assertEqual(c11(self.a)['top1_correct'],45)
    def test_actual_c27(self): self.assertEqual(c27(self.b)['refit_metrics']['motion_history']['max_probability_delta'],0)
    def test_actual_c19(self): self.assertEqual(c19(self.c)['missing_required_waypoints_array'],22)
    def test_bad_image_rank(self):
        a=copy.deepcopy(self.a);a['c11_coco.json']['predictions'][0]['target_rank']=1;a['partial_predictions.json'][0]['target_rank']=1
        with self.assertRaisesRegex(ValueError,'rank mismatch'):c11(a)
    def test_duplicate_image(self):
        a=copy.deepcopy(self.a);a['c11_coco.json']['predictions'][1]['image_id']=a['c11_coco.json']['predictions'][0]['image_id'];a['partial_predictions.json'][1]['image_id']=a['partial_predictions.json'][0]['image_id']
        with self.assertRaisesRegex(ValueError,'image count/duplicate'):c11(a)
    def test_bad_label(self):
        b=copy.deepcopy(self.b);b['cases'][0][0]['label']^=1
        with self.assertRaisesRegex(ValueError,'label mismatch'):c27(b)
    def test_bad_metric(self):
        b=copy.deepcopy(self.b);b['metrics']['motion_history']['brier']+=.01
        with self.assertRaisesRegex(ValueError,'metric mismatch'):c27(b)
    def test_bad_exclusion(self):
        b=copy.deepcopy(self.b);b['case_diagnostics'][0]['excluded_gap']+=1
        with self.assertRaisesRegex(ValueError,'exclusion mismatch'):c27(b)
    def test_bad_count(self):
        c=copy.deepcopy(self.c);c['accepted']=1
        with self.assertRaisesRegex(ValueError,'count mismatch'):c19(c)
    def test_corrupted_archive(self):
        with tempfile.TemporaryDirectory() as d:
            name='agent06-c11-real-photo.zip';(Path(d)/name).write_bytes((ROOT/name).read_bytes()+b'x')
            with self.assertRaisesRegex(ValueError,'archive digest mismatch'):read(Path(d),'c11-real-photo')
if __name__=='__main__':unittest.main()
