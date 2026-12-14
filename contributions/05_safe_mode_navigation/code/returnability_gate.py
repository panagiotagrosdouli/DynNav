"""C04 raw return-cost to C05 policy-input contract; diagnostics only."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class ReturnabilityGate:
    policy_risk: float | None
    reason: str


def gate_risk(risk, return_cost, unreachable_cost, *, now, risk_time,
              return_time, max_age):
    """Use one monotonic clock and a C04 raw cost, never a normalized score.

    Timestamps are observation receipt times, not proof of sensor/source age.
    Missing, future, stale, malformed or unreachable inputs fail closed.
    A reachable cost permits the original risk proxy, not a safety guarantee.
    """
    try:
        now, risk_time, return_time, max_age = map(
            float, (now, risk_time, return_time, max_age))
        if not all(map(math.isfinite, (now, risk_time, return_time, max_age))):
            raise ValueError
        if max_age <= 0 or min(now, risk_time, return_time) < 0:
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        return ReturnabilityGate(None, "invalid_clock")
    if not 0 <= now - risk_time < max_age:
        return ReturnabilityGate(None, "risk_time_invalid_or_stale")
    if not 0 <= now - return_time < max_age:
        return ReturnabilityGate(None, "return_time_invalid_or_stale")
    try:
        cost, sentinel = float(return_cost), float(unreachable_cost)
        if not all(map(math.isfinite, (cost, sentinel))) or not 0 <= cost <= sentinel or sentinel <= 0:
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        return ReturnabilityGate(None, "invalid_return_cost")
    if cost == sentinel:
        return ReturnabilityGate(1.0, "return_unreachable")
    try:
        risk = float(risk)
        if not math.isfinite(risk) or not 0 <= risk <= 1:
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        return ReturnabilityGate(None, "invalid_risk")
    return ReturnabilityGate(risk, "return_reachable")


def supervise(controller, risk, return_cost, unreachable_cost, **clock):
    """Feed the gate directly to the existing C05 SafeModeController.update."""
    gate = gate_risk(risk, return_cost, unreachable_cost, **clock)
    return gate, controller.update(gate.policy_risk)
