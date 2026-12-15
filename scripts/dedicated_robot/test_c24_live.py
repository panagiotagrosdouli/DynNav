"""C24 ray split and optional small training smoke test, no ROS required."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
import numpy as np
from build import ROOT, registry

path = ROOT / registry("C24")[0]["directory"] / "robot/research.py"
spec = importlib.util.spec_from_file_location("local_c24",path)
c24 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c24)


class RadianceTest(unittest.TestCase):
    def fixture(self):
        cal = c24.collector.calibration(path.parent/"model.sdf")
        h,w = cal["depth"]["height"],cal["depth"]["width"]
        rgb = np.zeros((h,w,3),np.uint8)
        rgb[:,:,0] = np.arange(w,dtype=np.uint8)[None,:]
        depth = np.full((h,w),2,np.float32)
        return rgb,depth,cal

    def test_disjoint_rgb_pixels(self):
        rays=c24.split_rays(*self.fixture())
        a,b=rays["train"],rays["test"]
        uv=rays["uv"]
        self.assertEqual(len(set(map(tuple,uv))),len(uv))
        self.assertFalse(set(map(tuple,uv[a])) & set(map(tuple,uv[b])))
        np.testing.assert_allclose(rays["origin"]+rays["directions"]*rays["depth"][:,None],rays["points"])
        self.assertTrue(np.allclose(rays["directions"][:,0],1))
        self.assertEqual(len(a),2048)
        self.assertEqual(len(b),1024)

    def test_undefined_correlation(self):
        self.assertIsNone(c24.correlation(np.ones(4),np.arange(4)))
        self.assertAlmostEqual(c24.correlation(np.arange(4),np.arange(4)),1.)

    @unittest.skipUnless(importlib.util.find_spec("torch"),"optional CPU torch")
    def test_two_seed_training_smoke(self):
        with tempfile.TemporaryDirectory() as d:
            report, arrays=c24.evaluate(*self.fixture(),Path(d),steps=2)
            self.assertTrue(report["passed"])
            self.assertFalse(report["uncertainty_calibrated"])
            self.assertEqual(len(report["seeds"]),2)
            for s in report["seeds"]:
                self.assertGreater(s["parameter_delta_l2"],0)
                self.assertTrue((Path(d)/s["checkpoint"]).is_file())
                im=arrays[f"dropout_image_{s['seed']}"]
                self.assertEqual(np.isfinite(im).sum(),report["test_rays"])
                self.assertTrue(np.isnan(im).any())
