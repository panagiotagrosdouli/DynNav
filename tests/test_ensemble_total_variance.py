"""Deterministic ensemble aggregation regression tests."""

import numpy as np
import pytest

pytest.importorskip("torch")

from neural_uncertainty.ensemble_drift_uncertainty_exp import EnsembleDriftUncertaintyAdapterExp  # noqa: E402


class Member:
    def __init__(self, mean, variance):
        self.mean = mean
        self.variance = variance
        self.calls = []

    def predict_with_uncertainty(self, x, n_samples):
        self.calls.append(n_samples)
        return np.array([[self.mean]]), np.array([[self.variance]])


def test_total_variance():
    ensemble = EnsembleDriftUncertaintyAdapterExp.__new__(EnsembleDriftUncertaintyAdapterExp)
    ensemble.members = [Member(1.0, 2.0), Member(3.0, 4.0)]
    mean, variance = ensemble.predict_with_uncertainty([0.0], n_mc=8)
    assert mean == pytest.approx([2.0])
    assert variance == pytest.approx([4.0])
    assert all(member.calls == [8] for member in ensemble.members)


@pytest.mark.parametrize("count", [0, -1, True, 1.5])
def test_invalid_member_count(count):
    with pytest.raises(ValueError):
        EnsembleDriftUncertaintyAdapterExp(count, input_dim=1)


@pytest.mark.parametrize("count", [-1, True, 1.5])
def test_invalid_mc_count(count):
    ensemble = EnsembleDriftUncertaintyAdapterExp.__new__(EnsembleDriftUncertaintyAdapterExp)
    with pytest.raises(ValueError):
        ensemble.predict_with_uncertainty([0.0], n_mc=count)
