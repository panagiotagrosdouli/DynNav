import math
import numpy as np
import pytest

from core.risk_weighted_planner import astar_risk_weighted
from core.ekf_fusion import EKF2D
from core.abstract_planner import AbstractPlanner
from core.adaptive_risk_policy import AdaptiveRiskPolicy
from core.adaptive_tau_policy import AdaptiveTauConfig, compute_self_trust
from core.adaptive_belief_risk_planner import run_belief_risk_planner
from core.world_templates import world_bottleneck, world_culdesac
from core.multi_planners_grid import bfs, dijkstra, greedy, astar
from core.path_smoothing import shortcut_smoothing


def test_max_risk_counts_once_and_sum_counts_all_cells():
    risk = np.array([[0.5, 0.5, 0.5]])
    for agg, expected in (("max", 3.0), ("sum", 5.0)):
        result = astar_risk_weighted(np.ones_like(risk, dtype=bool), risk, (0, 0), (0, 2), 2, risk_agg=agg)
        assert result.success and result.cost == pytest.approx(expected)


def test_max_risk_prefers_longer_low_risk_route():
    risk = np.array([[0., 1., 0.], [0., 0., 0.]])
    result = astar_risk_weighted(np.ones_like(risk, dtype=bool), risk, (0, 0), (0, 2), 5, risk_agg="max")
    assert result.cost == 4 and (0, 1) not in result.path


def test_ekf_wrap_and_covariance():
    f = EKF2D()
    f.x[2, 0] = math.pi - .01
    f.update_imu_yaw(-math.pi + .01)
    assert abs(abs(f.x[2, 0]) - math.pi) < .03
    f.predict(1., .3, .2)
    f.update_vo(0., 0., -math.pi + .01)
    assert np.allclose(f.P, f.P.T)
    assert np.linalg.eigvalsh(f.P).min() >= -1e-12


@pytest.mark.parametrize("planner", [bfs, dijkstra, greedy, astar])
def test_invalid_endpoints(planner):
    assert planner(np.array([[1, 0]]), (0, 0), (0, 1)) == (None, 0)


def test_small_worlds():
    for fn in (world_bottleneck, world_culdesac):
        result, _ = fn(np.zeros((1, 1), dtype=int))
        assert result.shape == (1, 1) and result.dtype.kind == "f"


def test_invalid_policy_inputs():
    with pytest.raises(ValueError):
        AbstractPlanner().update_parameters(0, 1, 1, False)
    with pytest.raises(ValueError):
        AdaptiveRiskPolicy().update(float("nan"))
    with pytest.raises(ValueError):
        compute_self_trust(np.zeros((2, 2)), (-1, 0), AdaptiveTauConfig())


def test_recorded_sweep_uses_retained_length():
    result = run_belief_risk_planner(0., 0)
    assert result["success"] and result["geom_length"] == 70.


def test_smoothing_no_unchecked_shortcut():
    path = np.array([[0., 0.], [0., 1.], [1., 1.]])
    assert np.array_equal(shortcut_smoothing(path), path)
    assert np.array_equal(shortcut_smoothing(path, segment_is_free=lambda a, b: False), path)


def test_adaptive_filter_wraps_yaw_and_uses_current_noise():
    from core.ukf_fusion import UKF

    f = UKF()
    f.x[2] = math.pi - .01
    f.update_imu(-math.pi + .01)
    assert abs(abs(f.x[2]) - math.pi) < .03
    f.update_vo([100., 0., f.x[2]])
    assert f.vo_scale_last > 1
    assert f.x[0] < 100 * .1 / (.1 + .05)
    assert np.allclose(f.P, f.P.T)
