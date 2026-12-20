"""Geometry and shortcut smoothing regression tests."""

import numpy as np
import pytest

from core.path_smoothing import path_length, shortcut_smoothing


@pytest.mark.parametrize("points", [[1, 2], [[1, 2, 3]], [[0, float("nan")]]])
def test_invalid_geometry(points):
    with pytest.raises(ValueError):
        path_length(points)
    with pytest.raises(ValueError):
        shortcut_smoothing(points)


@pytest.mark.parametrize("iterations", [-1, 1.5, True])
def test_invalid_iterations(iterations):
    with pytest.raises(ValueError):
        shortcut_smoothing([[0, 0], [1, 1]], iterations=iterations)


def test_shortcut_requires_collision_model():
    points = np.array([[0, 0], [1, 2], [2, 0]])
    np.testing.assert_array_equal(shortcut_smoothing(points), points)
    np.testing.assert_array_equal(shortcut_smoothing(points, segment_is_free=lambda a, b: False), points)


def test_free_space_shortcut_preserves_endpoints():
    points = np.array([[0, 0], [1, 2], [2, 0]])
    result = shortcut_smoothing(points, assume_free_space=True)
    np.testing.assert_array_equal(result[[0, -1]], points[[0, -1]])
    assert path_length(result) == pytest.approx(2.0)
