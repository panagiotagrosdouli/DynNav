"""Regression tests for online drift inference."""

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from neural_uncertainty.online_drift_uncertainty import OnlineDriftUncertaintyAdapter  # noqa: E402


@pytest.mark.parametrize("count", [0, 1, -1, True, 2.5])
def test_invalid_mc_sample_count(count):
    adapter = OnlineDriftUncertaintyAdapter(None, input_dim=2)
    with pytest.raises(ValueError):
        adapter.predict_with_uncertainty(np.ones(2), n_samples=count)


def test_mc_dropout_preserves_batchnorm_statistics():
    adapter = OnlineDriftUncertaintyAdapter(None, input_dim=2)
    bn = torch.nn.BatchNorm1d(2)
    adapter.model = torch.nn.Sequential(bn, torch.nn.Dropout(0.5), torch.nn.Linear(2, 1))
    before = bn.running_mean.clone()
    mean, variance = adapter.predict_with_uncertainty(np.ones((4, 2)), n_samples=8)
    assert mean.shape == variance.shape == (4, 1)
    assert np.all(variance >= 0)
    assert torch.equal(before, bn.running_mean)
    assert not any(module.training for module in adapter.model.modules())


@pytest.mark.parametrize("size", [0, -1, True, 1.5])
def test_invalid_buffer_size(size):
    with pytest.raises(ValueError):
        OnlineDriftUncertaintyAdapter(None, input_dim=2, max_buffer_size=size)


@pytest.mark.parametrize("size", [0, -1, True, 1.5])
def test_invalid_batch_size(size):
    adapter = OnlineDriftUncertaintyAdapter(None, input_dim=2)
    with pytest.raises(ValueError):
        adapter.online_update(batch_size=size)
