import pytest
from dynnav.safety.supervisor import supervisor_state


@pytest.mark.parametrize("risk", [None, "0.2", True, float("nan"), float("inf"), -0.1])
def test_invalid_risk_stops(risk):
    assert supervisor_state(risk, 0.1, 0.9) == "STOP"


def test_invalid_blocked_flag():
    assert supervisor_state(0.1, 0.1, 0.9, "false") == "STOP"


@pytest.mark.parametrize("risk,expected", [(0.55, "NORMAL"), (0.56, "CAUTION"),
    (0.71, "SLOW_DOWN"), (0.87, "REROUTE")])
def test_thresholds(risk, expected):
    assert supervisor_state(risk, 0.1, 0.9) == expected
