"""Grid map representation for DynNav planners."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from numbers import Integral, Real

GridCell = tuple[int, int]


def _valid_cell(cell: object) -> bool:
    return (
        isinstance(cell, tuple)
        and len(cell) == 2
        and all(isinstance(value, Integral) and not isinstance(value, bool) for value in cell)
    )


@dataclass(frozen=True)
class GridMap:
    """Small dependency-free grid map with risk and uncertainty layers."""

    width: int
    height: int
    obstacles: frozenset[GridCell] = field(default_factory=frozenset)
    risk: dict[GridCell, float] = field(default_factory=dict)
    uncertainty: dict[GridCell, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.validate()

    @classmethod
    def from_obstacles(
        cls,
        width: int,
        height: int,
        obstacles: Iterable[GridCell] = (),
        risk: dict[GridCell, float] | None = None,
        uncertainty: dict[GridCell, float] | None = None,
    ) -> GridMap:
        """Build a validated grid from obstacles and optional risk and uncertainty layers."""
        return cls(
            width=width,
            height=height,
            obstacles=frozenset(obstacles),
            risk=dict(risk or {}),
            uncertainty=dict(uncertainty or {}),
        )

    def validate(self) -> None:
        """Raise ``ValueError`` when a value is invalid."""
        if any(
            isinstance(value, bool) or not isinstance(value, Integral) or value <= 0
            for value in (self.width, self.height)
        ):
            raise ValueError("width and height must be positive integers")
        for cell in self.obstacles:
            if not _valid_cell(cell):
                raise ValueError(f"grid cell must be an integer pair: {cell!r}")
            if not self.in_bounds(cell):
                raise ValueError(f"obstacle outside grid: {cell}")
        for layer_name, layer in (("risk", self.risk), ("uncertainty", self.uncertainty)):
            if not isinstance(layer, dict):
                raise ValueError(f"{layer_name} must be a dictionary")
            for cell, value in layer.items():
                if not _valid_cell(cell):
                    raise ValueError(f"{layer_name} cell must be an integer pair: {cell!r}")
                if not self.in_bounds(cell):
                    raise ValueError(f"{layer_name} cell outside grid: {cell}")
                if (
                    isinstance(value, bool)
                    or not isinstance(value, Real)
                    or not math.isfinite(float(value))
                    or not 0.0 <= float(value) <= 1.0
                ):
                    raise ValueError(f"{layer_name} value must be finite and in [0, 1], got {value!r}")

    def in_bounds(self, cell: GridCell) -> bool:
        """Tell whether a cell lies inside the map."""
        if not _valid_cell(cell):
            return False
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def passable(self, cell: GridCell) -> bool:
        """Tell whether a cell lies inside the map and is free."""
        return self.in_bounds(cell) and cell not in self.obstacles

    def neighbors4(self, cell: GridCell) -> list[GridCell]:
        """Return the free cells above, below, left and right."""
        if not self.passable(cell):
            return []
        x, y = map(int, cell)
        candidates = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        return [candidate for candidate in candidates if self.in_bounds(candidate) and self.passable(candidate)]

    def cell_risk(self, cell: GridCell) -> float:
        """Return the risk of a cell, 0 if none is set."""
        if not self.in_bounds(cell):
            return 1.0
        return float(self.risk.get(cell, 0.0))

    def cell_uncertainty(self, cell: GridCell) -> float:
        """Return the uncertainty of a cell, 0 if none is set."""
        if not self.in_bounds(cell):
            return 1.0
        return float(self.uncertainty.get(cell, 0.0))

    def occupancy_belief(self) -> dict[GridCell, float]:
        """Return occupancy probabilities for information-gain scoring."""
        belief: dict[GridCell, float] = {}
        for x in range(self.width):
            for y in range(self.height):
                cell = (x, y)
                if cell in self.obstacles:
                    belief[cell] = 1.0
                else:
                    belief[cell] = 0.1 + 0.4 * self.cell_uncertainty(cell)
        return belief


def manhattan(a: GridCell, b: GridCell) -> int:
    """Return the Manhattan distance between two cells."""
    if not _valid_cell(a) or not _valid_cell(b):
        raise ValueError("manhattan cells must be integer coordinate pairs")
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
