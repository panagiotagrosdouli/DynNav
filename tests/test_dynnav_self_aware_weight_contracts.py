import math

import pytest

from dynnav.planners import GridMap
from dynnav.planners.self_aware_astar import SelfAwareAStarWeights, self_aware_astar


@pytest.mark.parametrize("field", ["step_cost", "risk_cost", "heuristic_cost"])
def test_self_aware_weights_reject_invalid_values(field):
    with pytest.raises(ValueError):
        SelfAwareAStarWeights(**{field: math.nan}).validate()
    with pytest.raises(ValueError):
        SelfAwareAStarWeights(**{field: True}).validate()


def test_self_aware_astar_still_finds_basic_path():
    result = self_aware_astar(GridMap(3, 3), (0, 0), (2, 2))
    assert result.success
    assert result.path[0] == (0, 0)
    assert result.path[-1] == (2, 2)
