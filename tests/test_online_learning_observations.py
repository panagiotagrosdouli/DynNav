"""Online learning observation regression tests."""

import numpy as np
import pytest

pytest.importorskip("torch")

from neural_uncertainty.online_drift_uncertainty import OnlineDriftUncertaintyAdapter  # noqa: E402
from neural_uncertainty.online_drift_uncertainty_exp import OnlineDriftUncertaintyAdapterExp  # noqa: E402


@pytest.fixture(params=[OnlineDriftUncertaintyAdapter, OnlineDriftUncertaintyAdapterExp])
def adapter_class(request):
    return request.param


@pytest.mark.parametrize(
    "features,target",
    [
        ([1], 0),
        ([[1, 2]], 0),
        ([1, float("nan")], 0),
        ([1, float("inf")], 0),
        ([1, 2], [0, 1]),
        ([1, 2], float("nan")),
        ([1, 2], float("inf")),
    ],
)
def test_invalid_observation(features, target, adapter_class):
    adapter = adapter_class(None, input_dim=2)
    with pytest.raises(ValueError):
        adapter.add_observation(features, target)
    assert not adapter._x_buffer
    assert not adapter._y_buffer


def test_valid_training_step(adapter_class):
    adapter = adapter_class(None, input_dim=2, dropout_p=0.0)
    adapter.add_observation([1, 2], 0.5)
    adapter.add_observation([2, 1], [0.2])
    loss = adapter.online_update(batch_size=2)
    assert np.isfinite(loss)
    assert loss >= 0
    assert not adapter.model.training
