import math

import pytest

from dynnav.planners.dynamic_self_aware_astar import (
    DynamicSelfAwareAStarConfig,
    dynamic_self_aware_astar,
)
from dynnav.planners.grid_map import GridMap


def test_dynamic_config_rejects_non_numeric_threshold():
    with pytest.raises(ValueError):
        DynamicSelfAwareAStarConfig(risk_replan_threshold="high").validate()


def test_dynamic_replanning_rejects_invalid_map_update_return():
    grid = GridMap(2, 2)
    with pytest.raises(TypeError):
        dynamic_self_aware_astar(
            grid,
            (0, 0),
            (1, 1),
            lambda step, current_grid, current: None,
        )


def test_dynamic_config_rejects_nan_threshold():
    with pytest.raises(ValueError):
        DynamicSelfAwareAStarConfig(risk_replan_threshold=math.nan).validate()
