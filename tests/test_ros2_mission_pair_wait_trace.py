"""Synthetic wait-phase diagnostics tests; no native ROS runtime claim."""
import json
from pathlib import Path
import runpy
import sys
from types import ModuleType, SimpleNamespace

import pytest

SCRIPT = (Path(__file__).resolve().parents[1] / "contributions" /
          "05_safe_mode_navigation/experiments/ros2_mission_pair_roundtrip.py")


def run_roundtrip(monkeypatch, tmp_path, failure=None, grid_source=False):
    """Drive the real CLI with deterministic fake middleware and a virtual clock."""
    callbacks = {}
    events = []
    clock = [0.0]

    def publish(msg):
        snapshot = msg.snapshot if grid_source else msg
        seq = snapshot.risk_sequence
        closed = seq == 4
        pair = SimpleNamespace(risk_sequence=seq,
                               risk_valid=not (seq == 5 or (closed and grid_source)),
                               risk_proxy=0.0 if grid_source else 0.4,
                               return_valid=True, return_cost=99.0 if closed else 4.0,
                               unreachable_cost=99.0)
        if failure != "pair":
            events.append(("/dynnav/risk_return_pair", pair))
        if failure != "consumer_diagnostic":
            diagnostic = dict(input_sequences=[seq, seq], consumed_pair=True,
                              actuation_commanded=False, state="SAFE_MODE",
                              emergency_stop=seq >= 4)
            events.append(("/dynnav/paired_diagnostics",
                           SimpleNamespace(data=json.dumps(diagnostic))))

    def subscribe(_type, topic, callback, _qos):
        callbacks[topic] = callback
        return SimpleNamespace(get_publisher_count=lambda: 1)

    node = SimpleNamespace(
        create_publisher=lambda *_: SimpleNamespace(
            get_subscription_count=lambda: int(failure != "discovery"), publish=publish),
        create_subscription=subscribe,
        get_clock=lambda: SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=1000000000)),
        destroy_node=lambda: None)
    if failure not in ("discovery", "startup_diagnostic", "spin_exception"):
        events.append(("/dynnav/paired_diagnostics", SimpleNamespace(data=json.dumps(
            dict(policy_reason="missing_pair", emergency_stop=True)))))

    def spin(_node, timeout_sec):
        assert timeout_sec == 0.05
        clock[0] += timeout_sec
        if failure == "spin_exception":
            raise OSError("synthetic middleware exception")
        if events:
            topic, msg = events.pop(0)
            callbacks[topic](msg)

    modules = {
        "rclpy": dict(init=lambda: None, create_node=lambda _: node, ok=lambda: True,
                      spin_once=spin, try_shutdown=lambda: None),
        "rclpy.qos": dict(DurabilityPolicy=SimpleNamespace(TRANSIENT_LOCAL=1),
                          QoSProfile=lambda **_: None),
        "std_msgs": {}, "std_msgs.msg": dict(String=SimpleNamespace),
        "dynnav_research_interfaces": {},
        "dynnav_research_interfaces.msg": dict.fromkeys(
            ("GridMissionSnapshot", "MissionSnapshot", "RouteCandidate", "RiskReturnPair"),
            SimpleNamespace),
    }
    for name, attrs in modules.items():
        module = ModuleType(name)
        module.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, module)
    main = runpy.run_path(str(SCRIPT))["main"]
    monkeypatch.setitem(main.__globals__, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    output = tmp_path / "report.json"
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--out", str(output)] +
                        (["--grid-source"] if grid_source else []))
    return main(), json.loads(output.read_text())


@pytest.mark.parametrize("phase, sequence", [("discovery", None),
    ("startup_diagnostic", None), ("pair", 1), ("consumer_diagnostic", 1)])
def test_timeout_identifies_phase_without_relaxing_deadline(monkeypatch, tmp_path, phase, sequence):
    code, report = run_roundtrip(monkeypatch, tmp_path, phase, grid_source=True)
    assert code == 1 and not report["passed"] and not report["rows"]
    assert phase in report["failure"]
    last = report["wait_trace"][-1]
    assert (last["phase"], last["sequence"], last["status"]) == (phase, sequence, "not_observed")
    assert last["timeout_s"] == 8
    assert 8 <= last["elapsed_s"] <= 8.051
    assert all(r["status"] == "observed" for r in report["wait_trace"][:-1])
    if phase == "consumer_diagnostic":
        assert last["received_pairs"] == 1
    if phase == "pair":
        assert last["received_pairs"] == 0


@pytest.mark.parametrize("grid_source", [False, True])
def test_successful_roundtrip_retains_all_five_asserted_rows(monkeypatch, tmp_path, grid_source):
    code, report = run_roundtrip(monkeypatch, tmp_path, grid_source=grid_source)
    assert code == 0 and report["passed"]
    assert [r["sequence"] for r in report["rows"]] == list(range(1, 6))
    trace = report["wait_trace"]
    assert [r["phase"] for r in trace] == ["discovery", "startup_diagnostic"] + ["pair", "consumer_diagnostic"] * 5
    assert all(r["status"] == "observed" for r in trace)
    assert trace[-1]["received_pairs"] == 5 and trace[-1]["received_diagnostics"] == 6


def test_spin_exception_preserves_failure_and_phase(monkeypatch, tmp_path):
    code, report = run_roundtrip(monkeypatch, tmp_path, "spin_exception")
    assert code == 1 and not report["passed"]
    assert "synthetic middleware exception" in report["failure"]
    assert report["wait_trace"][-1]["status"] == "interrupted"
    assert report["wait_trace"][-1]["phase"] == "discovery"
