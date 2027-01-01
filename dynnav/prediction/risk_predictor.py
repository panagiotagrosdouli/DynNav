"""Deterministic short-horizon prediction of dynamic risk sources."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import exp, hypot, isfinite
from typing import Protocol

from dynnav.planners.grid_map import GridCell
from dynnav.prediction.predictive_risk_map import PredictiveRiskMap


def _finite(value: float, name: str) -> float:
    value = float(value)
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


@dataclass(frozen=True)
class MovingRiskSource:
    """A risk source with constant-velocity motion in grid coordinates."""

    position: tuple[float, float]
    velocity: tuple[float, float] = (0.0, 0.0)
    risk: float = 1.0
    radius: float = 1.0

    def __post_init__(self) -> None:
        if len(self.position) != 2 or len(self.velocity) != 2:
            raise ValueError("position and velocity must be two-dimensional")
        for value, name in zip((*self.position, *self.velocity), ("x", "y", "vx", "vy"), strict=True):
            _finite(value, name)
        risk = _finite(self.risk, "risk")
        radius = _finite(self.radius, "radius")
        if not 0.0 <= risk <= 1.0:
            raise ValueError("risk must be in [0, 1]")
        if radius <= 0.0:
            raise ValueError("radius must be positive")

    def position_at(self, time_step: int) -> tuple[float, float]:
        """Return the position of the source at a time step."""
        if isinstance(time_step, bool) or not isinstance(time_step, int) or time_step < 0:
            raise ValueError("time_step must be a non-negative integer")
        return (
            self.position[0] + time_step * self.velocity[0],
            self.position[1] + time_step * self.velocity[1],
        )


class RiskPredictor(Protocol):
    """Protocol for predictors that produce a time-indexed risk map."""

    def predict(self, width: int, height: int, horizon: int) -> PredictiveRiskMap:
        """Predict the risk map for each step of the horizon."""
        ...


def _validate_shape(width: int, height: int, horizon: int) -> None:
    values = (width, height, horizon)
    if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
        raise ValueError("width, height, and horizon must be integers")
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if horizon < 0:
        raise ValueError("horizon must be non-negative")


def _risk_for_source(source: MovingRiskSource, cell: GridCell, time_step: int) -> float:
    x, y = source.position_at(time_step)
    distance = hypot(cell[0] - x, cell[1] - y)
    return source.risk * exp(-0.5 * (distance / source.radius) ** 2)


@dataclass(frozen=True)
class StaticRiskPredictor:
    """Predictor for fixed per-cell risk values."""

    risks: dict[GridCell, float]
    default_risk: float = 0.0

    def __post_init__(self) -> None:
        default = _finite(self.default_risk, "default_risk")
        if not 0.0 <= default <= 1.0:
            raise ValueError("default_risk must be in [0, 1]")
        for cell, risk in self.risks.items():
            if not isinstance(cell, tuple) or len(cell) != 2:
                raise ValueError(f"invalid grid cell: {cell!r}")
            if any(isinstance(value, bool) or not isinstance(value, int) for value in cell):
                raise ValueError(f"grid cell coordinates must be integers: {cell!r}")
            risk = _finite(risk, "risk")
            if not 0.0 <= risk <= 1.0:
                raise ValueError("risk must be in [0, 1]")

    def predict(self, width: int, height: int, horizon: int) -> PredictiveRiskMap:
        """Predict the risk map for each step of the horizon."""
        _validate_shape(width, height, horizon)
        layers = {
            time_step: {
                cell: risk
                for cell, risk in self.risks.items()
                if 0 <= cell[0] < width and 0 <= cell[1] < height
            }
            for time_step in range(horizon + 1)
        }
        return PredictiveRiskMap(width, height, horizon, layers, self.default_risk)


@dataclass(frozen=True)
class ConstantVelocityRiskPredictor:
    """Predict Gaussian-shaped risk around moving constant-velocity sources."""

    sources: Sequence[MovingRiskSource]
    default_risk: float = 0.0

    def __post_init__(self) -> None:
        default = _finite(self.default_risk, "default_risk")
        if not 0.0 <= default <= 1.0:
            raise ValueError("default_risk must be in [0, 1]")
        for source in self.sources:
            if not isinstance(source, MovingRiskSource):
                raise TypeError("sources must contain MovingRiskSource instances")

    def predict(self, width: int, height: int, horizon: int) -> PredictiveRiskMap:
        """Predict the risk map for each step of the horizon."""
        _validate_shape(width, height, horizon)
        layers: dict[int, dict[GridCell, float]] = {}
        for time_step in range(horizon + 1):
            layer: dict[GridCell, float] = {}
            for x in range(width):
                for y in range(height):
                    risk = max(
                        ( _risk_for_source(source, (x, y), time_step) for source in self.sources ),
                        default=self.default_risk,
                    )
                    if risk > self.default_risk:
                        layer[(x, y)] = min(1.0, risk)
            layers[time_step] = layer
        return PredictiveRiskMap(width, height, horizon, layers, self.default_risk)
