import numpy as np
import pytest

from core.ukf_state_estimator import UKFStateEstimator


def make_estimator(dt=0.1, noise=0.1):
    return UKFStateEstimator(
        dt,
        dict(pos=noise, theta=0.1, v=0.1, omega=0.1),
        dict(x=0.1, y=0.1, theta=0.1),
        dict(theta=0.1, omega=0.1),
        dict(v=0.1, omega=0.1),
    )


@pytest.mark.parametrize("noise", [-1.0, np.nan, np.inf, 1e200])
def test_invalid_noise_rejected(noise):
    with pytest.raises(ValueError):
        make_estimator(noise=noise)


def test_zero_duration_prediction_preserves_state_and_covariance():
    estimator = make_estimator(dt=0)
    x, p = estimator.x.copy(), estimator.P.copy()
    estimator.predict()
    np.testing.assert_array_equal(estimator.x, x)
    np.testing.assert_array_equal(estimator.P, p)


def test_mutated_invalid_dt_rejected():
    estimator = make_estimator()
    estimator.dt = -1
    with pytest.raises(ValueError):
        estimator.predict()
