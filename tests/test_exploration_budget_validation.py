"""Regression tests for exploration risk accounting."""

import pytest

from dynnav.risk_budget_learning import ExplorationRiskBudget


@pytest.mark.parametrize("count", [-1, True, 1.5, float("nan"), float("inf")])
def test_invalid_exposure_count(count):
    with pytest.raises(ValueError):
        ExplorationRiskBudget(total=1.0, exploratory_exposures=count).validate()


@pytest.mark.parametrize("amount", [-0.1, float("nan"), float("inf"), 0.6])
def test_invalid_charge(amount):
    budget = ExplorationRiskBudget(total=1.0, spent=0.5)
    with pytest.raises(ValueError):
        budget.charge(amount)


def test_charge_preserves_original_budget():
    budget = ExplorationRiskBudget(total=1.0)
    updated = budget.charge(0.25).charge(0.75)
    assert updated.remaining == pytest.approx(0.0)
    assert updated.exploratory_exposures == 2
    assert budget.spent == 0.0
    assert budget.exploratory_exposures == 0
    with pytest.raises(ValueError):
        updated.charge(0.01)


def test_accumulated_charge_overflow():
    budget = ExplorationRiskBudget(total=1e308, spent=1e308)
    with pytest.raises(ValueError):
        budget.charge(1e308)
