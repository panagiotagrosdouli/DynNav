from __future__ import annotations

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.planners.hazard_reliability_astar import (
    HazardReliabilityAStarConfig,
    HazardReliabilityMode,
    hazard_reliability_astar,
)
from dynnav.recoverability_belief import TopologyHazardBelief


def test_all_modes_reduce_to_shortest_length_without_hazards() -> None:
    grid = GridMap.from_obstacles(6, 4)
    start, goal = (0, 0), (5, 3)
    hazard = TopologyHazardBelief({})

    results = [
        hazard_reliability_astar(grid, start, goal, hazard=hazard, mode=mode)
        for mode in HazardReliabilityMode
    ]

    assert all(result.success for result in results)
    assert {result.geometric_length for result in results} == {8}
    assert all(result.minimum_estimated_return_probability == pytest.approx(1.0) for result in results)


def test_zero_reliability_weight_recovers_geometric_objective() -> None:
    grid = GridMap.from_obstacles(5, 3)
    hazard = TopologyHazardBelief({(2, 1): 0.8})
    config = HazardReliabilityAStarConfig(reliability_weight=0.0)

    shortest = hazard_reliability_astar(
        grid,
        (0, 1),
        (4, 1),
        hazard=hazard,
        mode=HazardReliabilityMode.SHORTEST,
        config=config,
    )
    reliability = hazard_reliability_astar(
        grid,
        (0, 1),
        (4, 1),
        hazard=hazard,
        mode=HazardReliabilityMode.REDUNDANT_RETURN,
        config=config,
    )

    assert shortest.success and reliability.success
    assert shortest.geometric_length == reliability.geometric_length
    assert shortest.cost == pytest.approx(reliability.cost)


def test_reliability_metrics_are_bounded_on_success() -> None:
    grid = GridMap.from_obstacles(6, 6, obstacles={(2, 2), (3, 2), (2, 3)})
    hazard = TopologyHazardBelief({(1, 3): 0.4, (4, 3): 0.6, (3, 4): 0.2})

    result = hazard_reliability_astar(
        grid,
        (0, 0),
        (5, 5),
        hazard=hazard,
        mode=HazardReliabilityMode.REDUNDANT_RETURN,
    )

    assert result.success
    assert 0.0 <= result.minimum_estimated_return_probability <= 1.0
    assert result.cumulative_return_fragility >= 0.0
    assert result.planning_time_ms >= 0.0


def test_invalid_weights_are_rejected() -> None:
    with pytest.raises(ValueError, match="reliability_weight"):
        HazardReliabilityAStarConfig(reliability_weight=-1.0).validate()


def test_exact_return_mode_uses_connectivity_not_single_best_path() -> None:
    # Two independent return corridors survive with probability
    # 1 - p1*p2 = 0.96, whereas the best single path survives with 0.8.
    grid = GridMap.from_obstacles(
        3,
        3,
        obstacles={(1, 1)},
    )
    start, goal = (2, 1), (2, 1)
    safe = {(0, 1)}
    hazard = TopologyHazardBelief({(1, 0): 0.2, (1, 2): 0.2})

    single = hazard_reliability_astar(
        grid,
        start,
        goal,
        safe_cells=safe,
        hazard=hazard,
        mode=HazardReliabilityMode.SINGLE_RETURN,
    )
    exact = hazard_reliability_astar(
        grid,
        start,
        goal,
        safe_cells=safe,
        hazard=hazard,
        mode=HazardReliabilityMode.EXACT_RETURN,
    )

    assert single.success and exact.success
    assert single.minimum_estimated_return_probability == pytest.approx(0.8)
    assert exact.minimum_estimated_return_probability == pytest.approx(0.96)


def test_negative_max_hazard_cells_is_rejected() -> None:
    with pytest.raises(ValueError, match="max_hazard_cells"):
        HazardReliabilityAStarConfig(max_hazard_cells=-1).validate()


@pytest.mark.parametrize('field', ['step_cost', 'reliability_weight', 'heuristic_weight'])
@pytest.mark.parametrize('value', [float('nan'), float('inf'), -float('inf')])
def test_nonfinite_config_rejected(field, value):
    with pytest.raises(ValueError, match=field):
        HazardReliabilityAStarConfig(**{field: value}).validate()


@pytest.mark.parametrize('value', [True, 1.5, float('nan'), float('inf')])
def test_noninteger_hazard_limit_rejected(value):
    with pytest.raises(ValueError, match='max_hazard_cells'):
        HazardReliabilityAStarConfig(max_hazard_cells=value).validate()


def test_explicit_empty_safe_set_is_preserved():
    grid = GridMap.from_obstacles(2, 1)
    result = hazard_reliability_astar(grid, (0, 0), (1, 0), safe_cells=set(), mode=HazardReliabilityMode.EXACT_RETURN)
    assert result.success
    assert result.minimum_estimated_return_probability == 0.0
    assert result.cumulative_return_fragility == 1.0
