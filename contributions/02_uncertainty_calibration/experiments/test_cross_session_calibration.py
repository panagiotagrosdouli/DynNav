"""Synthetic unit fixtures, not scientific evidence."""
import unittest

import numpy as np
from eval_cross_session_calibration import evaluate


class CalibrationTests(unittest.TestCase):
    def test_test_labels_never_change_predicted_radii(self):
        rows=np.zeros((100,7))
        rows[:,0]=np.arange(100)*2
        rows[:,1]=np.linspace(.1,1.,100)
        rows[:,4]=.005+.02*rows[:,1]
        a,p=evaluate(rows,rows.copy())
        test=rows.copy()
        test[:,4]*=10
        b,q=evaluate(rows,test)
        self.assertEqual(a["global_scale"],b["global_scale"])
        self.assertEqual(a["bin_scales"],b["bin_scales"])
        for name in p:
            np.testing.assert_array_equal(p[name],q[name])
        self.assertEqual(a["test_count"],100)
        self.assertLess(b["methods"]["fixed_radius"]["0.95"]["coverage"],a["methods"]["fixed_radius"]["0.95"]["coverage"])

    def test_bad_windows_fail_closed(self):
        with self.assertRaises(ValueError):
            evaluate(np.zeros((10,7)),np.zeros((10,7)))


if __name__=="__main__":
    unittest.main()
