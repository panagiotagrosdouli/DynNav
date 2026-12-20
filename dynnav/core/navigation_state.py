"""Navigation state containers for self-aware planning.

These dataclasses deliberately avoid ROS-specific types. They represent the
planner-facing quantities that a robot should reason about when deciding
whether to exploit a current route or gather more information first.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Integral

GridCell = tuple[int, int]


def _validate_cell(cell: GridCell, name: str) -> None:
    try:
        values = tuple(cell)
    except TypeError as exc:
        raise ValueError(f"{name} must be an integer coordinate pair, got {cell!r}") from exc
    if len(values) != 2 or any(isinstance(value, bool) or not isinstance(value, Integral) for value in values):
        raise ValueError(f"{name} must be an integer coordinate pair, got {cell!r}")


def _validate_unit_interval(value: float, name: str) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite value in [0, 1], got {value!r}")
    if not math.isfinite(float(value)) or not 0.0 <= float(value) <= 1.0:
        raise ValueError(f"{name} must be a finite value in [0, 1], got {value!r}")


@dataclass(frozen=True)
class NavigationState:
    """Planner-facing state with uncertainty and risk signals."""

    pose: GridCell
    goal: GridCell
    localization_uncertainty: float
    map_uncertainty: float
    perception_confidence: float
    planner_confidence: float
    risk_estimate: float
    recoverability: float

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Raise ValueError if the state is not well-formed."""
        _validate_cell(self.pose, "pose")
        _validate_cell(self.goal, "goal")
        for name in (
            "localization_uncertainty",
            "map_uncertainty",
            "perception_confidence",
            "planner_confidence",
            "risk_estimate",
            "recoverability",
        ):
            _validate_unit_interval(getattr(self, name), name)


@dataclass(frozen=True)
class PathEvaluation:
    """Summary metrics for a candidate path."""

    path: Sequence[GridCell]
    path_length: float
    expected_collision_risk: float
    cvar_tail_risk: float
    localization_uncertainty: float
    map_uncertainty: float
    information_gain: float
    recoverability: float
    compute_time_ms: float = 0.0

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Raise ValueError for invalid path or normalized metric values."""
        if not isinstance(self.path, Sequence):
            raise ValueError("path must be a sequence of grid cells")
        for index, cell in enumerate(self.path):
            _validate_cell(cell, f"path[{index}]")
        normalized_fields = (
            "expected_collision_risk",
            "cvar_tail_risk",
            "localization_uncertainty",
            "map_uncertainty",
            "information_gain",
            "recoverability",
        )
        for name in normalized_fields:
            _validate_unit_interval(getattr(self, name), name)
        for name in ("path_length", "compute_time_ms"):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"{name} must be finite and non-negative")
            if not math.isfinite(float(value)) or float(value) < 0.0:
                raise ValueError(f"{name} must be finite and non-negative")
