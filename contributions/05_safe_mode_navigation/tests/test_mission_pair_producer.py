"""Synthetic integration with actual C03 candidate gate and C04 return graph."""
from dataclasses import replace
from importlib import import_module

import pytest

m = import_module("contributions.05_safe_mode_navigation.code.mission_pair_producer")


def make():
    return m.MissionPairProducer(m.Config("session", "map"))


def snapshot(i=1, t=10.0, **changes):
    p = m.route.Packet(True, 0.1, t, 1.0, True)
    a = m.route.Candidate("short", 1.0, 0.2, (0.1,))
    b = m.route.Candidate("eligible", 2.0, 0.5, (0.1, 0.4))
    s = m.Snapshot("session", "map", i, i, t, t, p, (a, b), 5, 1,
                   [True]*5, [0.0]*5, (0, 0), (0, 4))
    return replace(s, **changes)


def test_real_route_and_return_outputs():
    d = make().process(snapshot(), 10.1)
    assert d.route_result["metrics"]["method"] == "eligible"
    assert d.pair.risk_valid and d.pair.risk_proxy == 0.4
    assert d.pair.return_valid and d.pair.return_cost == 4


def test_closed_corridor():
    d = make().process(snapshot(free_mask=[True, True, False, True, True]), 10.1)
    assert d.pair.return_valid and d.pair.return_cost == d.pair.unreachable_cost


def test_uncertainty_hold_not_zero_risk():
    s = snapshot()
    s = replace(s, uncertainty=replace(s.uncertainty, issued=False))
    d = make().process(s, 10.1)
    assert d.route_result["action"] == "HOLD" and not d.pair.risk_valid
    assert d.pair.return_valid


@pytest.mark.parametrize("changes", [dict(free_mask=[1]*5), dict(current=(-1, 4)),
    dict(irreversibility=[0, 0, float("nan"), 0, 0]), dict(width=6)])
def test_invalid_grid(changes):
    d = make().process(snapshot(**changes), 10.1)
    assert not d.pair.return_valid and d.pair.risk_valid


@pytest.mark.parametrize("changes,now", [(dict(risk_time_s=8), 10.1),
    (dict(return_time_s=10.2), 10.1), (dict(return_time_s=9.4), 10.1),
    (dict(), float("nan"))])
def test_invalid_source_clocks(changes, now):
    d = make().process(snapshot(**changes), now)
    assert not d.pair.risk_valid and not d.pair.return_valid


def test_duplicate_and_partial_ids_not_republished():
    producer = make()
    producer.process(snapshot(), 10.1)
    assert producer.process(snapshot(), 10.2).pair is None
    assert producer.process(snapshot(2, 10.2, return_sequence=1), 10.3).pair is None
    assert producer.process(snapshot(2, 10.2), 10.3).pair.risk_valid


def test_new_ids_do_not_refresh_old_source_times():
    producer = make()
    producer.process(snapshot(), 10.1)
    d = producer.process(snapshot(2), 10.2)
    assert d.reason == "nonadvancing_source_time" and not d.pair.risk_valid
    assert producer.process(snapshot(2, 10.2), 10.3).pair is None
    assert producer.process(snapshot(3, 10.3), 10.4).pair.risk_valid


def test_context_or_frame_mismatch():
    producer = make()
    assert producer.process(snapshot(frame_id="odom"), 10.1).pair is None
    assert producer.process(snapshot(), 10.1).pair.risk_valid


def test_duplicate_candidate_names_hold():
    s = snapshot()
    d = make().process(replace(s, candidates=(s.candidates[0], s.candidates[0])), 10.1)
    assert not d.pair.risk_valid and d.pair.return_valid
