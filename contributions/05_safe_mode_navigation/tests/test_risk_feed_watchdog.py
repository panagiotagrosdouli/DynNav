"""Clock-controlled C05 startup, timeout and recovery regressions."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from risk_feed_watchdog import RiskFeedWatchdog
from safe_mode_controller import SafeModeState


def assert_stop(diagnostic, reason):
    assert diagnostic.input_status == reason
    assert diagnostic.output.state == SafeModeState.EMERGENCY_STOP
    assert diagnostic.output.speed_scale == 0
    assert diagnostic.output.recovery_counter == 0


def test_startup_is_fail_closed_and_latched():
    watchdog = RiskFeedWatchdog(1.0)
    assert_stop(watchdog.poll(10.0), "missing_at_startup")
    assert watchdog.poll(100.0) is None
    outputs = [watchdog.receive(0.2, 100 + i / 10)[0].output for i in range(6)]
    assert [o.state.value for o in outputs] == [
        "EMERGENCY_STOP", "EMERGENCY_STOP", "SAFE_MODE",
        "SAFE_MODE", "SAFE_MODE", "NORMAL",
    ]


def test_timeout_at_boundary_and_one_stop_per_gap():
    watchdog = RiskFeedWatchdog(1.0)
    watchdog.poll(0.0)
    for i in range(6):
        watchdog.receive(0.2, i / 8)
    assert watchdog.poll(1.5) is None
    assert_stop(watchdog.poll(1.625), "arrival_timeout")
    assert watchdog.poll(2.0) is None
    assert watchdog.receive(0.2, 2.0)[0].output.recovery_counter == 1
    assert_stop(watchdog.poll(3.0), "arrival_timeout")


def test_late_callback_cannot_skip_expired_feed_or_finish_old_recovery():
    watchdog = RiskFeedWatchdog(1.0)
    watchdog.receive(0.2, 0.0)
    watchdog.receive(0.2, 0.1)
    stop, fresh = watchdog.receive(0.2, 1.2)
    assert_stop(stop, "arrival_timeout")
    assert fresh.output.state == SafeModeState.EMERGENCY_STOP
    assert fresh.output.recovery_counter == 1


def test_late_callback_from_normal_stops_before_new_observation():
    watchdog = RiskFeedWatchdog(1.0)
    for i in range(6):
        last = watchdog.receive(0.2, i / 8)[-1]
    assert last.output.state == SafeModeState.NORMAL
    stop, fresh = watchdog.receive(0.2, 2.0)
    assert_stop(stop, "arrival_timeout")
    assert fresh.output.state == SafeModeState.EMERGENCY_STOP


def test_invalid_observation_does_not_count_as_recovery():
    watchdog = RiskFeedWatchdog(1.0)
    watchdog.receive(0.2, 0.0)
    bad = watchdog.receive(float("nan"), 0.1)[0]
    assert_stop(bad, "observation")
    assert watchdog.receive(0.2, 0.2)[0].output.recovery_counter == 1


@pytest.mark.parametrize("timeout", [0.0, -1.0, float("inf"), float("nan")])
def test_invalid_timeout(timeout):
    with pytest.raises(ValueError):
        RiskFeedWatchdog(timeout)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0])
def test_bad_clock_does_not_consume_observation(bad):
    watchdog = RiskFeedWatchdog(1.0)
    watchdog.receive(.2, 0.)
    assert_stop(watchdog.receive(.2, bad)[0], "invalid_clock")
    assert watchdog.last_received == 0.
    assert watchdog.receive(.2, .1)[0].output.recovery_counter == 1


def test_backward_poll_resets_recovery():
    watchdog = RiskFeedWatchdog(1.0)
    watchdog.receive(.2, 10.)
    watchdog.receive(.2, 10.1)
    assert_stop(watchdog.poll(10.05), "invalid_clock")
    assert watchdog.receive(.2, 10.2)[0].output.recovery_counter == 1
