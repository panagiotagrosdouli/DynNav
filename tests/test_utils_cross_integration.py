import importlib

import numpy as np
import pytest

from utils.sequential_ids import nis_from_innovation, CUSUMDetector, CUSUMConfig
from utils.self_trust_manager import SelfTrustManager
from utils.failure_memory_map import FailureMemoryMap
from utils.adaptive_tau_minimax import MinimaxTauConfig, find_min_feasible_tau
from utils.trajectory_math import moving_average
from utils.vla_risk_profiles import get_planner_profile
from utils.results_logger import ResultsLogger
from utils.add_uncertainty_column import add_uncertainty


def test_nis_rejects_singular_and_indefinite():
    assert nis_from_innovation([2,0],np.eye(2)) == pytest.approx(4)
    for cov in (np.zeros((2,2)),np.diag([-1,1]),np.array([[1,2],[0,1]])):
        with pytest.raises(ValueError):
            nis_from_innovation([1,0],cov)


def test_c08_invalid_measurement_does_not_update_detector():
    mod = importlib.import_module("contributions.08_security_ids.code.security_monitor_cusum")
    monitor = mod.SecurityMonitorCUSUM()
    with pytest.raises(ValueError):
        monitor.update_from_innovation("vo",[1,0],np.zeros((2,2)))
    assert monitor.detectors["vo"]["cusum"].g == 0


def test_bad_trust_fails_closed():
    manager = SelfTrustManager()
    assert manager.update(1,float("nan"),0,0) == (0.,True)
    manager.register_robot(1)
    assert manager.get_state(1).safe_mode


def test_memory_row_col_and_atomic_validation():
    memory = FailureMemoryMap((2,4),decay=.5)
    memory.update_episode([(1,3),(1,3)],True)
    assert memory.M[1,3] == 2
    old = memory.M.copy()
    with pytest.raises(ValueError):
        memory.update_episode([(0,0),(-1,0)],True)
    assert np.array_equal(old,memory.M)
    memory.update_episode([],False)
    assert memory.M[1,3] == 1


def test_c09_memory_planner_rejects_occupied_start():
    mod = importlib.import_module("contributions.09_multi_robot.code.memory_aware_planner")
    occ = np.array([[1,0],[0,0]])
    planner = mod.MemoryAwareAStar(occ,np.zeros_like(occ),FailureMemoryMap(occ.shape),(0,0),(1,1),mod.MemoryWeights())
    assert not planner.plan()[1]["success"]


def test_c04_minimax_never_exceeds_configured_upper_bound():
    risk = np.array([[.2,.6,.2]])
    result = find_min_feasible_tau(np.ones_like(risk,dtype=bool),risk,(0,0),(0,2),MinimaxTauConfig(tau_hi=.7,margin=.3))
    assert result.feasible and .6 <= result.tau_star <= .605
    assert result.tau_request == .7


def test_smoothing_short_and_constant_tracks():
    assert np.array_equal(moving_average([1,2],31),[1,2])
    assert np.allclose(moving_average([5]*5,31),[5]*5)
    result = moving_average([1,2,7,3,9],31)
    assert len(result)==5 and result[0]==1 and result[-1]==9


def test_profile_is_independent():
    profile = get_planner_profile("fast_navigation")
    profile.risk_weight = 999
    assert get_planner_profile("fast_navigation").risk_weight == .4


def test_csv_header_integrity(tmp_path):
    path = tmp_path/"nested"/"logs.csv"
    ResultsLogger(path)._init_file()
    assert path.read_text().startswith("step,drift,")
    path.write_text("wrong,header\n")
    with pytest.raises(ValueError):
        ResultsLogger(path)._init_file()


def test_uncertainty_proxy_rejects_missing_coverage(tmp_path):
    source = tmp_path/"input.csv"
    source.write_text("covered\nNaN\n")
    with pytest.raises(ValueError):
        add_uncertainty(source,tmp_path/"output.csv")
    assert not (tmp_path/"output.csv").exists()


def test_trajectory_rmse():
    from utils.ukf_fusion_vo import rmse, compute_yaw_from_xy
    assert rmse([0,2],[0,0]) == pytest.approx(np.sqrt(2))
    assert np.allclose(compute_yaw_from_xy([0,-1,-2],[0,.01,0]), [np.pi-.01,np.pi-.01,np.pi+.01], atol=.001)
