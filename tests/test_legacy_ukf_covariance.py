import numpy as np
import pytest

from core.ukf_state_estimator import UKFStateEstimator, _covariance_psd


def estimator():
    return UKFStateEstimator(
        0.1, dict(pos=0.1, theta=0.1, v=0.1, omega=0.1),
        dict(x=0.1, y=0.1, theta=0.1),
        dict(theta=0.1, omega=0.1), dict(v=0.1, omega=0.1),
    )


def test_singular_sigma_points_reconstruct_covariance():
    ukf = estimator()
    p = np.diag([0.0, 0.1, 0.0, 0.2, 0.3])
    points = ukf._sigma_points(ukf.x, p)
    np.testing.assert_allclose(points.T @ (ukf.Wc[:, None] * points), p, atol=1e-12)


def test_roundoff_repaired():
    p = _covariance_psd(np.diag([1.0, -1e-15]))
    assert np.linalg.eigvalsh(p).min() >= 0


@pytest.mark.parametrize("bad", [-0.1, np.nan, np.inf])
def test_invalid_covariance_rejected(bad):
    with pytest.raises(ValueError):
        _covariance_psd(np.diag([1.0, bad]))


def test_repeated_prediction_and_updates():
    ukf = estimator()
    ukf.P[:] = 0
    for _ in range(50):
        ukf.predict()
        ukf.update_vo([0, 0, 0])
        ukf.update_imu([0, 0])
        ukf.update_odom([0, 0])
        np.testing.assert_allclose(ukf.P, ukf.P.T, atol=1e-14)
        assert np.linalg.eigvalsh(ukf.P).min() >= -1e-14
