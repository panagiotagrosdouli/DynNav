import numpy as np
import pandas as pd
import pytest

from core.multiobj_planner import compute_multiobjective_scores, approximate_pareto_front


def test_empty_candidates():
    grid = np.ones((3, 4))
    scores = compute_multiobjective_scores(grid, grid, pd.DataFrame(columns=["x", "y"]))
    assert scores.empty
    assert "score" in scores
    assert approximate_pareto_front(scores).empty


@pytest.mark.parametrize("x", [-1, 4, np.nan])
def test_invalid_centroid(x):
    grid = np.ones((3, 4))
    with pytest.raises(ValueError):
        compute_multiobjective_scores(grid, grid, pd.DataFrame({"x": [x], "y": [1]}))


def test_mismatched_maps():
    with pytest.raises(ValueError):
        compute_multiobjective_scores(np.ones((3, 4)), np.ones((4, 3)), pd.DataFrame())


def test_pareto_dominance():
    scores = pd.DataFrame({
        "entropy_gain": [2, 1, 3, 2],
        "uncertainty_gain": [2, 1, 1, 2],
        "distance": [1, 2, 1, 1],
        "id": ["a", "b", "c", "d"],
    })
    assert list(approximate_pareto_front(scores)["id"]) == ["a", "c", "d"]


def test_invalid_pareto_objective():
    scores = pd.DataFrame({"entropy_gain": [np.nan], "uncertainty_gain": [1], "distance": [1]})
    with pytest.raises(ValueError):
        approximate_pareto_front(scores)
