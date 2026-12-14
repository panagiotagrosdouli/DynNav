import pytest
from dynnav_c06_resources.telemetry import DischargeIntegrator, valid_rssi


def test_constant_discharge():
    x = DischargeIntegrator()
    assert x.update(1, 12, -2) == 24
    x.update(2, 12, -2)
    assert x.summary()['observed_discharge_wh'] == pytest.approx(24/3600)
    assert x.covered_s == 1


def test_trapezoid():
    x = DischargeIntegrator()
    x.update(1, 10, -1)
    x.update(2, 10, -3)
    assert x.joules == 20


def test_charging_not_discharge():
    x = DischargeIntegrator()
    assert x.update(1, 12, 2) == 0
    x.update(2, 12, 2)
    assert x.joules == 0


@pytest.mark.parametrize('bad', [(2, 0, -1, True), (2, 12, float('nan'), True),
    (2, 12, -1, False), (0, 12, -1, True)])
def test_invalid_breaks_interval(bad):
    x = DischargeIntegrator()
    x.update(1, 12, -1)
    assert x.update(*bad) is None
    x.update(3, 12, -1)
    assert x.joules == 0
    assert x.rejected_samples == 1


def test_gap_and_reordered_samples():
    x = DischargeIntegrator()
    x.update(1, 12, -1)
    x.update(5, 12, -1)
    assert x.gaps == 1 and x.joules == 0
    assert x.update(4, 12, -1) is None
    assert x.update(5, 12, -1) is None
    x.update(6, 12, -1)
    x.update(7, 12, -1)
    assert x.joules == 12


@pytest.mark.parametrize('bad', [-151, 1, None, float('nan'), float('inf')])
def test_invalid_rssi(bad):
    assert valid_rssi(bad) is None


def test_rssi():
    assert valid_rssi(-65) == -65
