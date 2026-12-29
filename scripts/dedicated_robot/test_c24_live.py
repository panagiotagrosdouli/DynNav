"""Pure C24 ray split fixtures, not recorded evidence."""
import importlib.util
import unittest

import numpy as np
from build import ROOT, registry

path=ROOT/registry("C24")[0]["directory"]/"robot/research.py"
spec=importlib.util.spec_from_file_location("local_c24",path)
c24=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c24)


class RadianceTest(unittest.TestCase):
    def test_ray_split(self):
        cal=c24.geometry.calibration(path.with_name("model.sdf"))
        rgb=np.full((cal["rgb"]["height"],cal["rgb"]["width"],3),128,np.uint8)
        depth=np.full((cal["depth"]["height"],cal["depth"]["width"]),2,np.float32)
        train,test=c24.split_rays(rgb,depth,cal)
        for part in (train,test):
            self.assertGreaterEqual(len(part["depth"]),128)
            np.testing.assert_allclose(part["origin"]+part["directions"]*part["depth"][:,None],part["points"])
        self.assertFalse(set(map(tuple,train["pixels"])) & set(map(tuple,test["pixels"])))
        self.assertTrue(np.all(test["pixels"][:,0]%5==0))
        self.assertTrue(np.all(train["pixels"][:,0]%5!=0))
        with self.assertRaises(ValueError):
            c24.split_rays(rgb,np.full_like(depth,np.nan),cal)
