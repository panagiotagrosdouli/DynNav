"""Synthetic mathematical controls, never recorded-data evidence."""

from itertools import product

import numpy as np
import pytest

from experiments.recorded_observation_bounds import observed_cells, paired_fraction_bounds


def test_identical_unknown_routes_cancel():
    path = [(0, 0), (1, 0), (2, 0)]
    result = paired_fraction_bounds(path, path, np.full((1, 3), -1))
    assert result["delta_lower"] == result["delta_upper"] == 0
    assert result["shared_unknown_cells"] == 2
    assert result["direction"] == "equal"


def test_bounds_equal_exhaustive_shared_label_assignments():
    candidate = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)]
    baseline = [(0, 0), (1, 0), (2, 0)]
    later = np.array([[0, -1, -1], [1, -1, 0]])
    result = paired_fraction_bounds(candidate, baseline, later)
    unknown = np.argwhere(later == -1)
    deltas = []
    for labels in product((0, 1), repeat=len(unknown)):
        filled = later.copy()
        for (y, x), v in zip(unknown, labels, strict=False):
            filled[y, x] = v

        def frac(path, _filled=filled):
            return np.mean([_filled[y, x] for x, y in path[1:]])

        deltas.append(frac(candidate) - frac(baseline))
    assert result["delta_lower"] == pytest.approx(min(deltas))
    assert result["delta_upper"] == pytest.approx(max(deltas))


@pytest.mark.parametrize(
    "later,path",
    [
        (np.array([[0, 0.5]]), [(0, 0), (1, 0)]),
        (np.array([[0, np.nan]]), [(0, 0), (1, 0)]),
        (np.zeros((1, 2)), [(0, 0), (-1, 0)]),
        (np.zeros((1, 3)), [(0, 0), (2, 0)]),
    ],
)
def test_bad_observations(later, path):
    with pytest.raises(ValueError):
        observed_cells(path, later)


def test_different_queries_cannot_be_paired():
    with pytest.raises(ValueError, match="endpoints"):
        paired_fraction_bounds([(0, 0), (1, 0)], [(1, 0), (2, 0)], np.zeros((1, 3)))
