"""Regression tests for the baseline risk planner."""

import pytest

from core.simple_risk_planner import SimpleRiskPlanner


@pytest.mark.parametrize("weight", [-1.0, float("nan"), float("inf")])
def test_invalid_weight(weight):
    with pytest.raises(ValueError):
        SimpleRiskPlanner(weight)


@pytest.mark.parametrize("length,risk", [(-1, 0), (1, -1), (float("nan"), 0), (1, float("inf"))])
def test_invalid_path_cost(length, risk):
    with pytest.raises(ValueError):
        SimpleRiskPlanner().evaluate_path_cost(length, risk)


def test_valid_path_cost():
    assert SimpleRiskPlanner(2).evaluate_path_cost(3, 0.5) == 4
