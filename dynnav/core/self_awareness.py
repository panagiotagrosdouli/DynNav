"""Self-awareness scoring for navigation under uncertainty."""

from __future__ import annotations

import math
from dataclasses import dataclass

from dynnav.core.navigation_state import NavigationState


def _clip01(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass(frozen=True)
class SelfAwarenessScore:
    """Interpretable confidence summary used by higher-level planners."""

    trust: float
    uncertainty_pressure: float
    risk_pressure: float
    recoverability_pressure: float
    recommended_mode: str

    def __post_init__(self) -> None:
        for name in (
            "trust",
            "uncertainty_pressure",
            "risk_pressure",
            "recoverability_pressure",
        ):
            value = getattr(self, name)
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(float(value))
                or not 0.0 <= float(value) <= 1.0
            ):
                raise ValueError(f"{name} must be finite and in [0, 1]")
        if self.recommended_mode not in {"NOMINAL", "CAUTIOUS", "ACTIVE_SENSE", "SAFE_STOP"}:
            raise ValueError(f"unsupported recommended_mode: {self.recommended_mode!r}")


def estimate_self_awareness(state: NavigationState) -> SelfAwarenessScore:
    """Estimate whether the robot should trust, slow down, or gather information."""
    state.validate()

    uncertainty_pressure = _clip01(
        0.55 * state.localization_uncertainty + 0.45 * state.map_uncertainty
    )
    sensor_trust = _clip01(
        0.50 * state.perception_confidence + 0.50 * state.planner_confidence
    )
    risk_pressure = _clip01(state.risk_estimate)
    recoverability_pressure = _clip01(1.0 - state.recoverability)

    trust = _clip01(
        0.40 * sensor_trust
        + 0.25 * (1.0 - uncertainty_pressure)
        + 0.20 * (1.0 - risk_pressure)
        + 0.15 * state.recoverability
    )

    if risk_pressure > 0.85 or (trust < 0.25 and state.recoverability < 0.35):
        mode = "SAFE_STOP"
    elif uncertainty_pressure > 0.60 and sensor_trust < 0.65:
        mode = "ACTIVE_SENSE"
    elif trust < 0.60 or risk_pressure > 0.50 or recoverability_pressure > 0.50:
        mode = "CAUTIOUS"
    else:
        mode = "NOMINAL"

    return SelfAwarenessScore(
        trust=trust,
        uncertainty_pressure=uncertainty_pressure,
        risk_pressure=risk_pressure,
        recoverability_pressure=recoverability_pressure,
        recommended_mode=mode,
    )
