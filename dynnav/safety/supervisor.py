from __future__ import annotations

from numbers import Real

import numpy as np

SAFETY_STATES = ("NORMAL", "CAUTION", "REROUTE", "SLOW_DOWN", "STOP", "MISSION_ABORT")


def supervisor_state(risk: float, uncertainty: float, recoverability: float, path_blocked: bool = False) -> str:
    """Classify normalized heuristic scores; invalid inputs request STOP.

    This stateless classifier does not execute braking or certify safety.
    """
    if not isinstance(path_blocked, bool | np.bool_):
        return "STOP"
    if not all(
        isinstance(value, Real)
        and not isinstance(value, bool | np.bool_)
        and 0.0 <= value <= 1.0
        for value in (risk, uncertainty, recoverability)
    ):
        return "STOP"
    if path_blocked or risk > 0.86 or recoverability < 0.08:
        return "REROUTE"
    if risk > 0.70:
        return "SLOW_DOWN"
    if risk > 0.55 or uncertainty > 0.65 or recoverability < 0.25:
        return "CAUTION"
    return "NORMAL"


__all__ = ["SAFETY_STATES", "supervisor_state"]
