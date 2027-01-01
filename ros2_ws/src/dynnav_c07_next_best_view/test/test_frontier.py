import numpy as np
import pytest
from frontier_core import distances, evaluate


def test_unknown_not_traversable():
    g = np.array([[0, -1, 0], [0, -1, 0], [0, -1, 0]])
    d = distances(g == 0, (0, 0))
    assert d[2, 0] == 2 and d[0, 2] == -1
    assert evaluate(g, (0, 0), (0, 2), 1)["reason"] == "base_disconnected"


def test_budget_and_flags():
    g = np.full((7, 7), -1, dtype=int)
    g[1:6, 1:6] = 0
    d = evaluate(g, (3, 3), (3, 3), 1, max_return_m=2)
    assert d["status"] == "PROPOSAL"
    assert d["safe"]["return_m"] <= 2
    assert sum(x["selected_by_safe"] for x in d["candidates"]) == 1
    assert evaluate(g, (3, 3), (3, 3), 1, max_return_m=1)["reason"] == "return_budget_exhausted"


def test_no_frontier_and_invalid_base():
    g = np.zeros((4, 4), dtype=int)
    assert evaluate(g, (1, 1), (1, 1), 1)["reason"] == "no_reachable_frontier"
    g[0, 0] = 100
    assert evaluate(g, (1, 1), (0, 0), 1)["reason"] == "current_or_base_not_observed_free"


@pytest.mark.parametrize("bad", [np.array([[101]]), np.array([[0.5]]), np.array([0]), np.array([[-2]])])
def test_invalid_grid(bad):
    with pytest.raises(ValueError):
        evaluate(bad, (0, 0), (0, 0), 1)


def test_ranking_and_pool_deterministic():
    g = np.full((5, 5), -1, dtype=int)
    g[1:4, 1:4] = 0
    a = evaluate(g, (2, 2), (2, 2), 0.25, max_candidates=2)
    b = evaluate(g, (2, 2), (2, 2), 0.25, max_candidates=2)
    assert a == b and a["candidate_pool_size"] == 2
    assert a["connectivity_measured"] is False
