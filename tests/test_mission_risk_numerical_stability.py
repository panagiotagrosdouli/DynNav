"""Regression tests for the independent-cell mission risk proxy."""

import numpy as np
import pytest

from dynnav.risk import mission_risk


def test_small_probabilities_accumulate():
    assert mission_risk([1e-18] * 100) == pytest.approx(1e-16, rel=1e-12, abs=0)


def test_numpy_vector():
    assert mission_risk(np.array([0.2, 0.3])) == pytest.approx(0.44)


def test_certain_collision():
    assert mission_risk([0.1, 1.0]) == 1.0


def test_empty_path_is_conservative():
    assert mission_risk([]) == 1.0


def test_rejects_matrix():
    with pytest.raises(ValueError, match="one-dimensional"):
        mission_risk(np.array([[0.1, 0.2]]))
