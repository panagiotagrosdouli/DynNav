import pytest
from dynnav.security import TrustState, fuse_trust, security_risk, get_sensor_profile


def state(name):
    return TrustState(name, .8, .8, .9, 1, 0., 0., "STABLE", "HEALTHY")


def test_large_bayesian_fusion():
    states = {str(i): state(str(i)) for i in range(1000)}
    assert fuse_trust(states, "bayesian_style").value == pytest.approx(1.0)


@pytest.mark.parametrize("method", ["weighted_mean", "reliability_weighted"])
def test_zero_weights(method):
    with pytest.raises(ValueError):
        fuse_trust({"a": state("a")}, method, {"a": 0.0})


def test_large_weights():
    states = {name: state(name) for name in ("a", "b")}
    assert fuse_trust(states, "weighted_mean", {"a": 1e308, "b": 1e308}).value == pytest.approx(.8)


def test_invalid_risk():
    with pytest.raises(ValueError):
        security_risk(0.1, float("nan"), 1., 0.)


def test_invalid_sensor():
    with pytest.raises(ValueError):
        get_sensor_profile(None)
