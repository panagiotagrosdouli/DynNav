import unittest
import numpy as np
from recorded_odom_gps_fusion import align,local_enu,evaluate

class FusionContracts(unittest.TestCase):
    def test_alignment(self):
        x=np.array([[0.,0.],[1.,0.],[2.,1.]])
        y=x@np.array([[0.,1.],[-1.,0.]])+[3.,5.]
        r,t=align(x,y)
        np.testing.assert_allclose(x@r+t,y,atol=1e-10)
    def test_future_reference_does_not_change_current_prediction(self):
        t=np.arange(100,dtype=float)
        o=np.column_stack((t-.1,t,np.zeros(100)))
        # Need >100 odometry observations and valid prefix movement.
        o=np.column_stack((np.arange(200)*.5-.1,np.arange(200)*.5,np.zeros(200)))
        g=np.column_stack((t,np.full(100,45.),10.+t/78800.))
        a=evaluate(o,g)
        g[40,2]+=.0001
        b=evaluate(o,g)
        self.assertEqual(a["rows"][0]["fused_prior_xy_m"],b["rows"][0]["fused_prior_xy_m"])
        self.assertNotEqual(a["rows"][0]["fused_posterior_xy_m"],b["rows"][0]["fused_posterior_xy_m"])
