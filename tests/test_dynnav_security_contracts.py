import numpy as np
import pytest
from dynnav.security import DetectorConfig, TrustConfig, StateMachineConfig, SecurityStateMachine, SecurityAlert, validate_covariance, chi_square_quantile_fallback


@pytest.mark.parametrize("kwargs", [{"alpha": float("nan")}, {"n": 0}, {"k": 11}, {"ewma_threshold": 0}, {"warmup": -1}])
def test_detector_config(kwargs):
    with pytest.raises(ValueError):
        DetectorConfig(**kwargs)


def test_covariance_repair():
    stable, info = validate_covariance(np.diag([-1e-11, 1.0]), 2, regularization=1e-12)
    assert info.regularized
    assert np.linalg.eigvalsh(stable).min() > 0


def test_small_alpha():
    assert np.isfinite(chi_square_quantile_fallback(1e-20, 2))


def test_invalid_trust():
    with pytest.raises(ValueError):
        TrustConfig(initial_trust=0.1, minimum_trust=0.2)


def test_invalid_threshold_order():
    with pytest.raises(ValueError):
        StateMachineConfig(degraded_trust=0.9)


def test_timestamp_order():
    machine = SecurityStateMachine()
    kwargs = dict(triggered=False, trust=1.0, attribution_confidence=0.0)
    machine.update(timestamp=2.0, **kwargs)
    with pytest.raises(ValueError):
        machine.update(timestamp=1.0, **kwargs)


def test_invalid_alert():
    with pytest.raises(ValueError):
        SecurityAlert("imu", "anomaly", float("nan"), 0.5, 0.5)
