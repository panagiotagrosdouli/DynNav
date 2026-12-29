"""Isolate transport semantics from the policy using a recording supervisor."""
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from pair_ingress import Pair, PairIngress


class Recorder:
    def __init__(self):
        self.calls = []

    def observe(self, risk, cost, sentinel, **clock):
        self.calls.append((risk, cost, sentinel, clock))
        return self.calls[-1]

    def poll(self, now):
        self.calls.append(("poll", now))
        return self.calls[-1]


def make():
    return PairIngress(Recorder(), "mission-A")


def pair(i=1, j=1, **kw):
    return replace(Pair("mission-A", i, j, True, True, 0.1, 4.0, 100.0), **kw)


def test_fresh_pair_receipt_times():
    s = make()
    r = s.receive(pair(), 10)
    assert r.reason == "new_pair"
    assert r.decision == (0.1, 4.0, 100.0, dict(now=10, risk_time=10, return_time=10))


def test_hundred_duplicates_never_refresh():
    s = make()
    s.receive(pair(), 10)
    for _ in range(100):
        r = s.receive(pair(), 11)
        assert r.reason == "duplicate" and r.decision == ("poll", 11)
    assert s.last_receipt == 10
    assert s.receive(pair(2, 2), 12).reason == "new_pair"


@pytest.mark.parametrize("p,reason", [
    (pair(2, 1), "partial_or_regressed_sequence"),
    (pair(0, 2), "partial_or_regressed_sequence"),
    (pair(risk_proxy=0.2), "conflicting_duplicate"),
    (pair(2, 2, context_id="wrong"), "context_mismatch"),
    (pair(-1, 2), "invalid_sequence"),
    (pair(2**64, 2), "invalid_sequence"),
    (pair(True, 2), "invalid_sequence"),
])
def test_bad_packet_does_not_consume_ids(p, reason):
    s = make()
    s.receive(pair(), 10)
    r = s.receive(p, 11)
    assert r.reason == reason
    assert r.decision[:3] == (None, None, None)
    assert r.decision[3]["risk_time"] is None
    assert s.last_ids == (1, 1)


@pytest.mark.parametrize("t", [float("nan"), float("inf"), 9, -1, None])
def test_invalid_clock(t):
    s = make()
    s.receive(pair(), 10)
    assert s.receive(pair(2, 2), t).reason == "invalid_clock"
    assert s.last_ids == (1, 1)


def test_invalid_payload_consumes_ids_but_passes_none():
    s = make()
    r = s.receive(pair(risk_valid=False, return_valid=False), 10)
    assert r.reason == "new_pair" and r.decision[:3] == (None, None, 100.0)
    assert s.receive(pair(), 11).reason == "conflicting_duplicate"


def test_same_receipt_time_does_not_consume_new_pair():
    s = make()
    s.receive(pair(), 10)
    assert s.receive(pair(2, 2), 10).reason == "nonadvancing_receipt_clock"
    assert s.receive(pair(2, 2), 11).reason == "new_pair"


def test_poll_does_not_refresh():
    s = make()
    assert s.poll(1).decision == ("poll", 1)
    s.receive(pair(), 2)
    assert s.poll(9).decision == ("poll", 9)
    assert s.last_receipt == 2
    assert s.receive(pair(2, 2), 8).reason == "invalid_clock"
