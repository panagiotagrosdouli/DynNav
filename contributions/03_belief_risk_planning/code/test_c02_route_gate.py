import json
import platform
import resource
import time
import unittest
from dataclasses import replace

from c02_route_gate import Candidate, Packet, choose

P = Packet(True, .1, 10., 1., True)
C = [Candidate('short', 1., .25, (.1,.8)), Candidate('wide', 2., .6, (.2,.3))]
K = dict(now_s=10.05, horizon_s=1., max_age_s=.1, footprint_m=.2, radius_cap_m=.3, lambda_value=1.)

class Tests(unittest.TestCase):
    def test_select(self): self.assertEqual(choose(P,C,**K)['metrics']['method'],'wide')
    def test_zero_radius(self): self.assertEqual(choose(replace(P,radius_m=0),C,**K)['metrics']['method'],'short')
    def test_abstain(self): self.assertEqual(choose(replace(P,issued=False),C,**K)['action'],'HOLD')
    def test_null(self): self.assertEqual(choose(replace(P,radius_m=None),C,**K)['action'],'HOLD')
    def test_bad_quality(self): self.assertEqual(choose(replace(P,quality_ok=False),C,**K)['action'],'HOLD')
    def test_stale(self): self.assertEqual(choose(replace(P,timestamp_s=9),C,**K)['action'],'HOLD')
    def test_future(self): self.assertEqual(choose(replace(P,timestamp_s=11),C,**K)['action'],'HOLD')
    def test_wrong_horizon(self): self.assertEqual(choose(replace(P,horizon_s=3),C,**K)['action'],'HOLD')
    def test_radius(self):
        for r in [-1, float('nan'), float('inf'), .4]:
            self.assertEqual(choose(replace(P,radius_m=r),C,**K)['action'],'HOLD')
    def test_no_candidate(self): self.assertEqual(choose(P,C[:1],**K)['action'],'HOLD')
    def test_bad_risk(self): self.assertEqual(choose(P,[replace(C[0],risk_samples=(float('nan'),))],**K)['action'],'HOLD')
    def test_bad_config(self):
        with self.assertRaises(ValueError): choose(P,C,**dict(K,max_age_s=-1))


def benchmark():
    for _ in range(100): choose(P,C,**K)
    samples=[]
    for _ in range(2000):
        t=time.perf_counter_ns(); choose(P,C,**K); samples.append((time.perf_counter_ns()-t)/1e6)
    samples.sort()
    return dict(scope='synthetic two-candidate C03 gate, not neural inference, planner search or ROS2',
                n=len(samples), warmup=100, p50_ms=samples[999], p95_ms=samples[1899], p99_ms=samples[1979],
                max_ms=samples[-1], process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                python=platform.python_version(), machine=platform.machine(), platform=platform.system())

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    print(json.dumps(benchmark(),indent=2))
