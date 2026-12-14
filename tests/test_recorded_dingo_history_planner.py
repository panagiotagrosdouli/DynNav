"""Known-answer mechanism tests; no physical evidence."""
from dynnav.planners.grid_map import GridMap
from scripts.recorded_dingo_history_planner import compare_snapshot


def test_single_corridor_hard_rejects_and_soft_retains():
    grid = GridMap.from_obstacles(5, 1)
    result = compare_snapshot(grid, (0, 0), (4, 0))
    assert result["baseline_minimum_modeled_return"] == .5
    assert result["soft"]["success"]
    assert result["soft"]["minimum_modeled_return"] == .5
    assert not result["hard"]["success"]


def test_alternate_route_prevents_loss():
    result = compare_snapshot(GridMap.from_obstacles(5, 2), (0, 0), (4, 0))
    assert result["baseline_minimum_modeled_return"] == 1.
    assert result["hard"]["success"]
    assert result["hard"]["steps"] == 4


def test_short_or_blocked_query_not_silently_removed():
    grid = GridMap.from_obstacles(3, 1, [(2, 0)])
    assert compare_snapshot(grid, (0, 0), (1, 0))["status"] == "ineligible_baseline"
    assert not compare_snapshot(grid, (0, 0), (2, 0))["baseline_success"]


def test_cropped_coordinates_preserved():
    grid = GridMap.from_obstacles(8, 8, [(x, y) for x in range(8) for y in range(8)
                                       if not (2 <= x <= 6 and 3 <= y <= 4)])
    result = compare_snapshot(grid, (2, 3), (6, 3))
    assert result["crop_origin_cell"] == [2, 3]
    assert result["hard"]["path"][0] == (2, 3)
    assert result["hard"]["path"][-1] == (6, 3)
