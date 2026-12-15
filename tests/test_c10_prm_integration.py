import importlib

import numpy as np
import pytest

from modules.graph_planning.prm_planner import PRMPlanner

Wrapper = importlib.import_module("contributions.10_human_language_ethics.code.human_aware_real_planner").HumanAwarePlannerWrapper


def test_prm_can_connect_goal_and_respects_risk():
    def edge_risk(a,b):
        return 10.0 if np.allclose(a[1],0) and np.allclose(b[1],0) else 0.0
    planner = PRMPlanner(n_samples=1,k=2,bounds=(0,3,0,3),assume_free_space=True,edge_risk=edge_risk)
    planner.sample_points = lambda: np.array([[1.,1.]])
    fast = planner.plan((0,0),(2,0),lambda_weight=0)
    careful = planner.plan((0,0),(2,0),lambda_weight=1)
    assert len(fast) == 2 and len(careful) == 3
    assert np.allclose(careful[-1], [2,0])


def test_prm_refuses_unchecked_edges_and_missing_risk_model():
    with pytest.raises(ValueError):
        PRMPlanner(n_samples=0).plan((0,0),(2,0))
    with pytest.raises(ValueError):
        PRMPlanner(n_samples=0,assume_free_space=True).plan((0,0),(2,0),lambda_weight=1)
    assert PRMPlanner(n_samples=0,segment_is_free=lambda a,b:False).plan((0,0),(2,0)) is None


def test_wrapper_does_not_swallow_internal_typeerror():
    class Broken:
        calls = 0
        def plan(self, *, lambda_weight):
            self.calls += 1
            raise TypeError("internal defect")
    broken = Broken()
    wrapper = Wrapper(broken, "safe", 1)
    with pytest.raises(TypeError,match="internal defect"):
        wrapper.plan_with_human_lambda(1)
    assert broken.calls == 1


def test_wrapper_rejects_unweighted_planner():
    class Unweighted:
        def plan(self):
            return "route"
    with pytest.raises(TypeError,match="risk-weight"):
        Wrapper(Unweighted(),"safe",1).plan_with_human_lambda(1)
