"""Synthetic integration of the actual C04 cost map and C05 controller."""
from importlib import import_module

import numpy as np

c04 = import_module("contributions.04_irreversibility_returnability.code.returnability_map")
c05 = import_module("contributions.05_safe_mode_navigation.code.safe_mode_controller")
gate = import_module("contributions.05_safe_mode_navigation.code.returnability_gate")


def test_closure_and_recovery_with_real_modules():
    cfg = c04.ReturnabilityConfig(tau=0.85)
    scores = np.zeros((1, 5))
    free = np.ones((1, 5), dtype=bool)
    controller = c05.SafeModeController()
    clock = dict(now=5, risk_time=4.5, return_time=4.5, max_age=1)

    def evaluate():
        cost = c04.compute_return_cost_grid(free, scores, (0, 0), cfg)
        return gate.supervise(controller, 0.1, cost[0, 4], cfg.unreachable_cost, **clock)

    # Farthest reachable cell has a near-zero normalized score, not a closure.
    cost = c04.compute_return_cost_grid(free, scores, (0, 0), cfg)
    assert c04.normalize_returnability(cost, cfg.unreachable_cost)[0, 4] < 1e-8
    decision, output = evaluate()
    assert decision.reason == "return_reachable"
    assert output.state == c05.SafeModeState.NORMAL

    free[0, 2] = False
    decision, output = evaluate()
    assert decision.reason == "return_unreachable"
    assert output.emergency_stop and output.speed_scale == 0

    free[0, 2] = True
    for _ in range(controller.cfg.recovery_steps_required - 1):
        assert evaluate()[1].emergency_stop
    assert evaluate()[1].state == c05.SafeModeState.SAFE_MODE

    clock["return_time"] = 4
    decision, output = evaluate()
    assert decision.reason == "return_time_invalid_or_stale"
    assert output.emergency_stop and output.speed_scale == 0
