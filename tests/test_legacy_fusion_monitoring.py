import numpy as np
import pytest

from core.ukf_fusion import UKF
from core.ekf_fusion import EKF2D


@pytest.mark.parametrize("sensor", ["vo", "imu"])
def test_monitor_uses_nominal_covariance_and_rejects_trigger(sensor):
    fusion = UKF(reject_triggered=True)
    nominal = getattr(fusion, "R_" + sensor + "_nominal")
    setattr(fusion, "R_" + sensor, nominal * 50)
    monitor = getattr(fusion, "mon_" + sensor)
    expected = fusion.P + nominal if sensor == "vo" else fusion.P[2:3, 2:3] + nominal

    def update(y, s, **kwargs):
        np.testing.assert_allclose(s, expected)
        return dict(d2=100.0, thr=5.0, triggered=True)

    monitor.update = update
    x, p = fusion.x.copy(), fusion.P.copy()
    if sensor == "vo":
        fusion.update_vo([10, 0, 0])
    else:
        fusion.update_imu(2.0)
    assert fusion.security_alert
    np.testing.assert_array_equal(fusion.x, x)
    np.testing.assert_array_equal(fusion.P, p)


def test_ekf_small_rate_long_interval():
    ekf = EKF2D()
    ekf.predict(1.0, 5e-7, 1e6)
    np.testing.assert_allclose(
        ekf.get_state(), [np.sin(0.5) / 5e-7, (1 - np.cos(0.5)) / 5e-7, 0.5]
    )
