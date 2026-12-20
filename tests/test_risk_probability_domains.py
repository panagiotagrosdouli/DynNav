"""Probability-domain and uncertainty propagation regression tests."""

import numpy as np
import pytest

from dynnav.risk import entropy, propagate_uncertainty


def test_entropy_endpoints_and_maximum():
    np.testing.assert_allclose(entropy(np.array([0., .5, 1.])), [0., np.log(2), 0.])


@pytest.mark.parametrize("value", [-0.1, 1.1, np.nan, np.inf])
def test_invalid_probabilities(value):
    with pytest.raises(ValueError):
        entropy(np.array([value]))
    with pytest.raises(ValueError):
        propagate_uncertainty(np.array([value]))


@pytest.mark.parametrize("noise", [-0.1, 1.1, np.nan, np.inf])
def test_invalid_process_noise(noise):
    with pytest.raises(ValueError):
        propagate_uncertainty(np.array([0.2]), noise)


@pytest.mark.parametrize("noise", [0., .2, 1.])
def test_uncertainty_moves_toward_half(noise):
    grid = np.array([0., .2, .5, .8, 1.])
    result = propagate_uncertainty(grid, noise)
    np.testing.assert_allclose(result - .5, (1 - noise) * (grid - .5), atol=1e-15)
