"""Reject noninteger persistence and cooldown configurations."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from safe_mode_controller import SafeModeConfig, SafeModeController, SafeModeState  # noqa: E402


@pytest.mark.parametrize("name", ["activation_steps_required", "recovery_steps_required", "cooldown_steps"])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -float("inf"), 2.5, 2.0, True, False, None, "2", -1])
def test_invalid_step_count(name, bad):
    with pytest.raises(ValueError, match=name):
        SafeModeConfig(**{name: bad})


@pytest.mark.parametrize("name", ["activation_steps_required", "recovery_steps_required"])
def test_persistence_requires_positive_count(name):
    with pytest.raises(ValueError, match=name):
        SafeModeConfig(**{name: 0})


@pytest.mark.parametrize("count", [1, 2, 5])
def test_integer_persistence_and_critical_override(count):
    c = SafeModeController(SafeModeConfig(activation_steps_required=count,
                                          recovery_steps_required=count,
                                          cooldown_steps=0))
    for _ in range(count - 1):
        assert c.update(.8).state == SafeModeState.NORMAL
    assert c.update(.8).state == SafeModeState.SAFE_MODE
    for _ in range(count - 1):
        assert c.update(.2).state == SafeModeState.SAFE_MODE
    assert c.update(.2).state == SafeModeState.NORMAL
    assert c.update(.95).state == SafeModeState.EMERGENCY_STOP
    for _ in range(count - 1):
        assert c.update(.2).state == SafeModeState.EMERGENCY_STOP
    assert c.update(.2).state == SafeModeState.SAFE_MODE


def test_critical_risk_bypasses_cooldown():
    c = SafeModeController(SafeModeConfig(activation_steps_required=1,
                                          recovery_steps_required=1, cooldown_steps=5))
    assert c.update(.8).state == SafeModeState.SAFE_MODE
    assert c.update(.2).state == SafeModeState.NORMAL
    assert c.update(.8).state == SafeModeState.NORMAL
    out = c.update(.95)
    assert out.emergency_stop and out.speed_scale == 0
