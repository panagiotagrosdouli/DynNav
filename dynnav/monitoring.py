"""Runtime monitoring and safe-mode supervision."""

from __future__ import annotations

import math
from dataclasses import dataclass

from dynnav.core import GridMap, Pose, Trajectory


def _unit_interval(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{name} must be finite and in [0, 1]")
    if not math.isfinite(float(value)) or not 0.0 <= float(value) <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")


def _safe_metric(value: float, fallback: float) -> float:
    return (
        float(value)
        if isinstance(value, int | float)
        and math.isfinite(value)
        and 0.0 <= value <= 1.0
        else fallback
    )


@dataclass(frozen=True, slots=True)
class MonitorState:
    """Runtime monitor output."""

    safe: bool
    reason: str
    risk: float
    recoverability: float


@dataclass(slots=True)
class RuntimeMonitor:
    """Check trajectory risk and local obstacle probability online."""

    max_risk: float = 0.6
    min_recoverability: float = 0.35
    max_local_occupancy: float = 0.7

    def __post_init__(self) -> None:
        _unit_interval(self.max_risk, "max_risk")
        _unit_interval(self.min_recoverability, "min_recoverability")
        _unit_interval(self.max_local_occupancy, "max_local_occupancy")

    def evaluate(
        self,
        grid: GridMap,
        pose: Pose,
        trajectory: Trajectory,
    ) -> MonitorState:
        """Evaluate safety invariants at the current pose."""
        risk = _safe_metric(trajectory.risk, 1.0)
        recoverability = _safe_metric(trajectory.recoverability, 0.0)
        valid_trajectory = (
            isinstance(trajectory.cost, int | float)
            and math.isfinite(float(trajectory.cost))
            and bool(trajectory.poses)
            and risk == trajectory.risk
            and recoverability == trajectory.recoverability
        )
        if not valid_trajectory:
            return MonitorState(False, "invalid_trajectory", risk, recoverability)
        local_probability = grid.probability(pose)
        if not grid.in_bounds(pose) or not 0.0 <= local_probability <= self.max_local_occupancy:
            return MonitorState(False, "local_collision_probability", risk, recoverability)
        if risk > self.max_risk:
            return MonitorState(False, "mission_risk", risk, recoverability)
        if recoverability < self.min_recoverability:
            return MonitorState(False, "low_recoverability", risk, recoverability)
        return MonitorState(True, "nominal", risk, recoverability)


@dataclass(slots=True)
class SafeModeSupervisor:
    """Conservative supervisor that switches behavior on monitor violations."""

    monitor: RuntimeMonitor

    def mode(self, grid: GridMap, pose: Pose, trajectory: Trajectory) -> str:
        """Return nominal, slow, or stop based on monitor state."""
        state = self.monitor.evaluate(grid, pose, trajectory)
        if state.safe:
            return "nominal"
        if state.reason in {"mission_risk", "low_recoverability"}:
            return "slow"
        return "stop"
