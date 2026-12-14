"""Synthetic timing controls against the actual C05 controller."""
import importlib
from pathlib import Path
import sys

import pytest

# Use package modules in the repository or exact copied files offline.
code = Path(__file__).resolve().parents[1] / 'code'
if code.is_dir():
    sys.path.insert(0, str(code))
supervisor = importlib.import_module('paired_supervisor')
c05 = importlib.import_module('safe_mode_controller')


def make():
    return supervisor.PairedSupervisor(c05.SafeModeController(), max_age=2)


def send(s, t, risk=0.1, cost=3, return_time=None, now=None):
    return s.observe(risk, cost, 100, now=t if now is None else now,
                     risk_time=t, return_time=t if return_time is None else return_time)


def test_duplicate_never_recovers():
    s = make()
    first = send(s, 1)
    assert first.output.emergency_stop and first.output.recovery_counter == 1
    for _ in range(100):
        d = send(s, 1, now=1.5)
        assert not d.consumed_pair and d.output == first.output
    assert send(s, 2).output.emergency_stop
    assert send(s, 3).output.state == c05.SafeModeState.SAFE_MODE


def test_poll_never_recovers_and_timeout_stops():
    s = make()
    for t in range(1, 7):
        d = send(s, t)
    assert d.output.state == c05.SafeModeState.NORMAL
    assert s.poll(6.5).output == d.output
    assert s.poll(8).output.emergency_stop


@pytest.mark.parametrize('bad', ['partial', 'regressed', 'conflict', 'future', 'stale', 'nan_clock'])
def test_bad_pair_stops(bad):
    s = make()
    for t in range(1, 7):
        send(s, t)
    cases = dict(partial=lambda: send(s, 6.1, return_time=6),
                 regressed=lambda: send(s, 5.9, now=6.1),
                 conflict=lambda: send(s, 6, risk=0.2),
                 future=lambda: send(s, 7, now=6.1),
                 stale=lambda: send(s, 6, now=8),
                 nan_clock=lambda: send(s, 7, now=float('nan')))
    d = cases[bad]()
    assert not d.consumed_pair and d.output.emergency_stop and d.output.speed_scale == 0


def test_unreachable_and_recovery():
    s = make()
    for t in range(1, 7):
        send(s, t)
    assert send(s, 7, cost=100).output.emergency_stop
    assert send(s, 8).output.emergency_stop
    assert send(s, 9).output.emergency_stop
    assert send(s, 10).output.state == c05.SafeModeState.SAFE_MODE


def test_invalid_pair_cannot_be_corrected_in_place():
    s = make()
    assert send(s, 1, risk=None).output.emergency_stop
    d = send(s, 1)
    assert d.reason == 'conflicting_duplicate' and d.output.recovery_counter == 0


def test_clock_rollback_not_accepted():
    s = make()
    send(s, 5)
    assert s.poll(4).reason == 'invalid_or_regressed_clock'
    assert s.poll(4.5).output.emergency_stop
    assert send(s, 5.1).output.recovery_counter == 1


def test_startup_is_fail_closed():
    s = make()
    assert s.poll(0).output.emergency_stop


def test_late_observe_resets_before_counting_recovery():
    s = make()
    send(s, 1)
    assert send(s, 2).output.recovery_counter == 2
    d = send(s, 4)
    assert d.reason.startswith('previous_pair_expired/')
    assert d.output.emergency_stop and d.output.recovery_counter == 1
