"""Time-indexed predictive risk maps."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite

from dynnav.planners.grid_map import GridCell


def _integer(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _risk(value: object, name: str) -> float:
    value = float(value)
    if not isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return value


@dataclass(frozen=True)
class PredictiveRiskMap:
    """Risk field indexed by discrete future time.

    risk_layers[t][cell] stores predicted risk at a cell and future step t.
    Missing values fall back to default_risk.
    """

    width: int
    height: int
    horizon: int
    risk_layers: dict[int, dict[GridCell, float]] = field(default_factory=dict)
    default_risk: float = 0.0

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Raise ``ValueError`` when a value is invalid."""
        width = _integer(self.width, "width")
        height = _integer(self.height, "height")
        horizon = _integer(self.horizon, "horizon")
        if width <= 0 or height <= 0:
            raise ValueError("width and height must be positive")
        if horizon < 0:
            raise ValueError("horizon must be non-negative")
        _risk(self.default_risk, "default_risk")
        for time_step, layer in self.risk_layers.items():
            time_step = _integer(time_step, "time index")
            if time_step < 0 or time_step > horizon:
                raise ValueError(
                    f"time index must be in [0, {horizon}], got {time_step}"
                )
            if not isinstance(layer, dict):
                raise ValueError("each risk layer must be a dictionary")
            for cell, risk in layer.items():
                if (
                    not isinstance(cell, tuple)
                    or len(cell) != 2
                    or any(isinstance(value, bool) or not isinstance(value, int) for value in cell)
                ):
                    raise ValueError(f"grid cell coordinates must be integer pairs: {cell!r}")
                if not self.in_bounds(cell):
                    raise ValueError(f"risk cell outside map: {cell}")
                _risk(risk, "risk")

    def in_bounds(self, cell: GridCell) -> bool:
        """Tell whether a cell lies inside the map."""
        if not isinstance(cell, tuple) or len(cell) != 2:
            return False
        x, y = cell
        return (
            not isinstance(x, bool)
            and not isinstance(y, bool)
            and isinstance(x, int)
            and isinstance(y, int)
            and 0 <= x < self.width
            and 0 <= y < self.height
        )

    def _validate_time(self, time_step: int) -> int:
        time_step = _integer(time_step, "time_step")
        if time_step < 0:
            raise ValueError("time_step must be non-negative")
        return time_step

    def risk_at(self, cell: GridCell, time_step: int) -> float:
        """Return predicted risk at a cell and future time step."""
        time_step = self._validate_time(time_step)
        if not self.in_bounds(cell):
            return 1.0
        capped_time = min(time_step, self.horizon)
        return self.risk_layers.get(capped_time, {}).get(cell, self.default_risk)

    def max_risk_along(self, path: list[GridCell], start_time: int = 0) -> float:
        """Return maximum predicted risk along a timed path."""
        start_time = self._validate_time(start_time)
        if not path:
            return 0.0
        return max(self.risk_at(cell, start_time + offset) for offset, cell in enumerate(path))

    def mean_risk_along(self, path: list[GridCell], start_time: int = 0) -> float:
        """Return mean predicted risk along a timed path."""
        start_time = self._validate_time(start_time)
        if not path:
            return 0.0
        values = [self.risk_at(cell, start_time + offset) for offset, cell in enumerate(path)]
        return sum(values) / len(values)

    def with_risk(self, cell: GridCell, time_step: int, risk: float) -> PredictiveRiskMap:
        """Return a new map with one risk value updated."""
        time_step = self._validate_time(time_step)
        if not self.in_bounds(cell):
            raise ValueError(f"cell outside map: {cell}")
        _risk(risk, "risk")
        layers = {t: dict(layer) for t, layer in self.risk_layers.items()}
        layers.setdefault(time_step, {})[cell] = risk
        return PredictiveRiskMap(
            width=self.width,
            height=self.height,
            horizon=max(self.horizon, time_step),
            risk_layers=layers,
            default_risk=self.default_risk,
        )
