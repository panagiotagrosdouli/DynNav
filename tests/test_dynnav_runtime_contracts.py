import math

import numpy as np
import pytest

from dynnav.config import DynNavConfig
from dynnav.core import GridMap, Pose, Trajectory
from dynnav.monitoring import RuntimeMonitor


def _trajectory(risk=0.1, recoverability=0.9, cost=1.0):
    return Trajectory((Pose(0, 0),), cost, risk, recoverability)


def test_config_rejects_cvar_alpha_zero():
    with pytest.raises(ValueError):
        DynNavConfig(cvar_alpha=0.0)


@pytest.mark.parametrize("field", ["max_risk", "min_recoverability", "max_local_occupancy"])
def test_monitor_rejects_invalid_thresholds(field):
    with pytest.raises(ValueError):
        RuntimeMonitor(**{field: math.nan})


def test_monitor_sanitizes_invalid_trajectory_metrics():
    monitor = RuntimeMonitor()
    state = monitor.evaluate(
        GridMap(np.zeros((2, 2))),
        Pose(0, 0),
        _trajectory(risk=math.nan),
    )
    assert state.reason == "invalid_trajectory"
    assert state.risk == 1.0
    assert state.recoverability == 0.9
