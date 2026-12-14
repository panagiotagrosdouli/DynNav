import importlib.util
from pathlib import Path
import sys

import pytest

source = Path(__file__).resolve().parents[1] / "code" / "returnability_gate.py"
if not source.exists():
    source = Path(__file__).with_name("returnability_gate.py")
spec = importlib.util.spec_from_file_location("c04_c05_gate", source)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def gate(risk=0.2, cost=10, sentinel=100, **kw):
    clock = dict(now=5, risk_time=4.5, return_time=4.5, max_age=1)
    clock.update(kw)
    return module.gate_risk(risk, cost, sentinel, **clock)


@pytest.mark.parametrize("cost", [0, 10, 99.999])
def test_reachable_preserves_risk(cost):
    assert gate(cost=cost) == module.ReturnabilityGate(0.2, "return_reachable")


def test_unreachable_is_critical():
    assert gate(cost=100) == module.ReturnabilityGate(1.0, "return_unreachable")


@pytest.mark.parametrize("cost", [None, -1, 101, float("nan"), float("inf")])
def test_invalid_cost(cost):
    assert gate(cost=cost).policy_risk is None


@pytest.mark.parametrize("risk", [None, -1, 1.1, float("nan"), float("inf")])
def test_invalid_risk(risk):
    assert gate(risk=risk).policy_risk is None


@pytest.mark.parametrize("clock", [dict(now=float("nan")), dict(max_age=0),
    dict(risk_time=4), dict(return_time=4), dict(return_time=6), dict(risk_time=6)])
def test_invalid_or_stale_clock(clock):
    assert gate(**clock).policy_risk is None


def test_supervise_passes_critical_to_controller():
    class Recorder:
        def update(self, risk):
            return risk
    decision, output = module.supervise(Recorder(), 0.1, 100, 100,
        now=5, risk_time=4.5, return_time=4.5, max_age=1)
    assert decision.reason == "return_unreachable" and output == 1.0
