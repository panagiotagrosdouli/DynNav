"""C23 pure geometry contracts. Synthetic fixtures are not empirical evidence."""
import importlib.util
import unittest

import numpy as np
from build import ROOT, registry

path = ROOT / registry("C23")[0]["directory"] / "robot/research.py"
spec = importlib.util.spec_from_file_location("local_c23", path)
c23 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c23)


class SplatTest(unittest.TestCase):
    def test_depth_stride_endian(self):
        raw = b"".join(np.array(row,dtype=">u2").tobytes()+b"xx" for row in ([1000,2000],[3000,4000]))
        np.testing.assert_allclose(c23.depth_array(raw,2,2,6,"16UC1",True),[[1,2],[3,4]])
        with self.assertRaises(ValueError):
            c23.depth_array(raw,2,2,3,"16UC1")
        with self.assertRaises(ValueError):
            c23.depth_array(raw,2,2,6,"rgb8")

    def test_calibration_and_reprojection(self):
        cal = c23.calibration()
        self.assertAlmostEqual(abs(cal["rgb"]["position"][1]-cal["depth"]["position"][1]),.11)
        h,w=cal["depth"]["height"],cal["depth"]["width"]
        d=np.full((h,w),np.nan,dtype=np.float32)
        d[60,80]=2
        rgb=np.zeros((h,w,3),dtype=np.uint8)
        dep,col=cal["depth"],cal["rgb"]
        y=dep["position"][1]-(80-dep["cx"])*2/dep["fx"]
        xpix=int(round(col["cx"]-col["fx"]*(y-col["position"][1])/2))
        rgb[60,xpix]=[255,0,0]
        pts,colors,pixels=c23.colored_points(rgb,d,cal)
        np.testing.assert_allclose(colors,[[1,0,0]])
        self.assertAlmostEqual(pts[0,0],2+dep["position"][0])
        np.testing.assert_array_equal(pixels,[[80,60]])

    def test_split_and_covariance(self):
        cal=c23.calibration()
        h,w=cal["depth"]["height"],cal["depth"]["width"]
        report,arrays=c23.evaluate(np.full((h,w,3),128,np.uint8),np.full((h,w),2,np.float32),cal)
        self.assertTrue(report["passed"])
        self.assertFalse(report["trained_renderer"])
        self.assertFalse(report["novel_view_validation"])
        self.assertEqual(report["train_points"],320)
        self.assertEqual(report["test_points"],640)
        self.assertTrue(np.all(np.linalg.eigvalsh(arrays["gaussian_cov"])>0))
        self.assertFalse(set(map(tuple,arrays["train_pixels"])) & set(map(tuple,arrays["test_pixels"])))

    def test_synchronization(self):
        self.assertIsNotNone(c23.align([dict(stamp_ns=1000000000)],[dict(stamp_ns=1050000000)]))
        self.assertIsNone(c23.align([dict(stamp_ns=1000000000)],[dict(stamp_ns=1300000000)]))
