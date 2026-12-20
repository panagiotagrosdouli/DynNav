"""Regression tests for UKF angular state estimation."""

import numpy as np
import pytest

from core.ukf_state_estimator import UKFStateEstimator


def make_filter(dt=0.1):
    return UKFStateEstimator(dt, dict(pos=.01, theta=.01, v=.01, omega=.01),
                             dict(x=.01, y=.01, theta=.01), dict(theta=.01, omega=.01),
                             dict(v=.01, omega=.01))


def test_prediction_at_angle_boundary():
    ukf = make_filter()
    ukf.x[2, 0] = -np.pi
    ukf.predict()
    assert abs(abs(ukf.x[2, 0]) - np.pi) < 1e-6
    assert ukf.P[2, 2] < .01


@pytest.mark.parametrize("sensor", ["vo", "imu"])
def test_angular_measurement_crosses_boundary(sensor):
    ukf = make_filter()
    ukf.x[2, 0] = np.pi - .01
    if sensor == "vo":
        ukf.update_vo([0., 0., -np.pi + .01])
    else:
        ukf.update_imu([-np.pi + .01, 0.])
    assert abs(abs(ukf.x[2, 0]) - np.pi) < .02
    np.testing.assert_allclose(ukf.P, ukf.P.T, atol=1e-12)
    assert np.min(np.linalg.eigvalsh(ukf.P)) >= -1e-12


def test_invalid_measurement_rejected():
    ukf = make_filter()
    with pytest.raises(ValueError):
        ukf.update_imu([np.nan, 0.])


@pytest.mark.parametrize("dt", [-1., np.nan, np.inf])
def test_invalid_timestep(dt):
    with pytest.raises(ValueError):
        make_filter(dt)
