from importlib import import_module

import numpy as np

source = import_module("contributions.05_safe_mode_navigation.code.grid_candidate_source")
route = import_module("contributions.03_belief_risk_planning.code.c02_route_gate")


def test_c01_c03_handoff_with_c02_packet():
    free = np.ones((7, 9), dtype=bool)
    risk = np.zeros_like(free, dtype=float)
    risk[3, 4] = 0.9
    candidates = source.generate(free, risk, (3, 2), (3, 6), 0.25)
    config = dict(now_s=10.1, horizon_s=1, max_age_s=2,
                  footprint_m=0.2, radius_cap_m=0.5)
    packet = route.Packet(True, 0.1, 10.0, 1, True)
    distance = route.choose(packet, candidates, lambda_value=0, **config)
    cautious = route.choose(packet, candidates, lambda_value=1, **config)
    assert distance['metrics']['path_length'] == 1
    assert distance['metrics']['max_risk'] == 0.9
    assert cautious['metrics']['path_length'] == 1.5
    assert cautious['metrics']['max_risk'] == 0
    missing = route.Packet(False, None, 10.0, 1, False)
    assert route.choose(missing, candidates, lambda_value=1, **config)['action'] == 'HOLD'
