"""Commitment hazard validation regression tests."""

import pytest

from dynnav.commitment_hazard import CommitmentClosure
from dynnav.planners.grid_map import GridMap


@pytest.mark.parametrize("source", [(-1, 0), (0, 0)])
def test_invalid_trigger_source(source):
    grid = GridMap.from_obstacles(3, 1, [(0, 0)])
    target = (source[0] + 1, 0)
    with pytest.raises(ValueError):
        CommitmentClosure((source, target), (2, 0), 0.5).validate(grid)


@pytest.mark.parametrize("probability", [True, float("nan"), float("inf"), -0.1, 1.1, "0.5"])
def test_invalid_probability(probability):
    grid = GridMap.from_obstacles(3, 1)
    with pytest.raises(ValueError):
        CommitmentClosure(((0, 0), (1, 0)), (2, 0), probability).validate(grid)


def test_valid_trigger():
    grid = GridMap.from_obstacles(3, 1)
    CommitmentClosure(((0, 0), (1, 0)), (2, 0), 0.5).validate(grid)
