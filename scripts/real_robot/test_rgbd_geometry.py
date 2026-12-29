import unittest

import numpy as np
from rgbd_geometry import backproject, cloud, relative_error


class GeometryTest(unittest.TestCase):
    def test_pinhole_and_units(self):
        np.testing.assert_allclose(backproject(319.5,239.5,2.),[0,0,2])
        np.testing.assert_allclose(backproject(844.5,239.5,2.),[2,0,2])
        d=np.zeros((480,640),dtype=np.uint16)
        d[0,0]=5000
        self.assertEqual(cloud(d).shape,(1,3))
        self.assertEqual(cloud(d)[0,2],1.)
        with self.assertRaises(ValueError):
            cloud(d.astype(float))

    def test_relative_reference(self):
        a=[0,0,0,0,0,0,1];b=[1,0,0,0,0,0,1]
        est={"current_from_previous_R":np.eye(3),"current_from_previous_t_m":[-1,0,0]}
        self.assertEqual(relative_error(est,a,b),{"translation_error_m":0.,"rotation_error_deg":0.})
