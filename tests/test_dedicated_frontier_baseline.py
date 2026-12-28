"""Unit contracts for the shared frontier baseline."""
from scripts.dedicated_robot.frontier_baseline import select_goal
import pytest


def test_reachable_frontier():
    grid = [[0, 0, 0, -1], [0, 0, 0, -1], [0, 0, 0, -1]]
    assert select_goal(grid, (0, 1), 1, 0) == (2, 1)


def test_unknown_is_not_traversable():
    assert select_goal([[0, -1, 0, -1]], (0, 0), 1, 0) is None


def test_wall_blocks_frontier():
    assert select_goal([[0, 100, 0, -1]], (0, 0), 1, 0) is None


def test_clearance_and_exclusion():
    grid = [[0]*6 + [-1] for _ in range(5)]
    goal = select_goal(grid, (2, 2), 1, 1)
    assert goal == (4, 2)
    assert select_goal(grid, (2, 2), 1, 1, [goal]) in [(4, 1), (4, 3)]
    assert select_goal(grid, (0, 0), 1, 1) is None


def test_invalid_resolution():
    with pytest.raises(ValueError):
        select_goal([[0]], (0, 0), 0, 0)
