"""Exact safe-return oracle for explicitly correlated topology closures.

The joint distribution is over future event realizations. It is independent of
the independent-Bernoulli reference oracle and preserves dependence exactly.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Integral, Real
from types import MappingProxyType

from dynnav.planners.grid_map import GridCell, GridMap
from dynnav.recoverability_belief import _can_reach_safe_region

_NORMALIZATION_TOLERANCE = 1e-12


def _validate_cell_shape(cell: object, label: str) -> None:
    if (
        not isinstance(cell, tuple)
        or len(cell) != 2
        or any(not isinstance(coordinate, Integral) or isinstance(coordinate, bool) for coordinate in cell)
    ):
        raise ValueError(f"{label} must be a pair of integer grid coordinates")


@dataclass(frozen=True)
class JointTopologyHazardBelief:
    """Finite joint distribution over a fixed set of future closure cells.

    realization_probability maps each realized closure set to its mass.
    Omitted realizations have probability zero. closure_cells defines the
    complete event universe, including cells with zero marginal probability.
    The supplied mapping is defensively copied and exposed read-only.
    """

    closure_cells: frozenset[GridCell]
    realization_probability: Mapping[frozenset[GridCell], float]

    def __post_init__(self) -> None:
        if not isinstance(self.realization_probability, Mapping):
            raise ValueError("realization_probability must be a mapping")
        try:
            cells = frozenset(self.closure_cells)
            copied_probability = dict(self.realization_probability)
        except (TypeError, ValueError) as error:
            raise ValueError("joint hazard cells and probabilities must be iterable") from error
        object.__setattr__(self, "closure_cells", cells)
        object.__setattr__(
            self,
            "realization_probability",
            MappingProxyType(copied_probability),
        )

    def validate_distribution(self) -> None:
        """Validate raw support and probability mass before any projection."""

        for cell in self.closure_cells:
            _validate_cell_shape(cell, "declared hazard cell")

        if not self.realization_probability:
            raise ValueError("joint realization distribution cannot be empty")

        masses: list[float] = []
        for realized_cells, probability in self.realization_probability.items():
            if not isinstance(realized_cells, frozenset):
                raise ValueError("realized closure sets must be frozensets")
            for cell in realized_cells:
                _validate_cell_shape(cell, "realized closure cell")
            unknown_cells = realized_cells - self.closure_cells
            if unknown_cells:
                raise ValueError(
                    "realization contains undeclared hazard cells: "
                    f"{sorted(unknown_cells)}"
                )
            if isinstance(probability, bool) or not isinstance(probability, Real):
                raise ValueError("realization probabilities must be real numbers")
            mass = float(probability)
            if not math.isfinite(mass) or not 0.0 <= mass <= 1.0:
                raise ValueError("realization probabilities must be finite and non-negative values in [0, 1]")
            masses.append(mass)

        total_probability = math.fsum(masses)

        if not math.isfinite(total_probability) or not math.isclose(
            total_probability,
            1.0,
            rel_tol=0.0,
            abs_tol=_NORMALIZATION_TOLERANCE,
        ):
            raise ValueError(
                "joint realization probabilities must sum to 1 "
                f"(got {total_probability!r})"
            )

    def validate(self, grid: GridMap) -> None:
        """Validate raw distribution support and its cells against the grid."""

        grid.validate()
        self.validate_distribution()
        for cell in self.closure_cells:
            if not grid.in_bounds(cell):
                raise ValueError(f"hazard cell outside grid: {cell}")
            if cell in grid.obstacles:
                raise ValueError(f"hazard cell is already a known obstacle: {cell}")

    def marginals(self) -> dict[GridCell, float]:
        """Return the closure probability of every declared event cell."""

        self.validate_distribution()
        return {
            cell: math.fsum(
                float(probability)
                for realized_cells, probability in self.realization_probability.items()
                if cell in realized_cells
            )
            for cell in self.closure_cells
        }


def exact_joint_safe_return_probability(
    grid: GridMap,
    start: GridCell,
    safe_cells: set[GridCell],
    hazard: JointTopologyHazardBelief,
    *,
    max_hazard_cells: int = 16,
) -> float:
    """Return exact safe-return probability while retaining closure dependence.

    The current cell is conditioned open because the robot observes it as
    traversable at the query time. In a correlated model this observation
    updates the distribution over the other future events. A zero-probability
    open observation is rejected as a model/state contradiction.

    This function does not accept observations of other closure events. If
    such evidence exists, the caller must supply the corresponding posterior
    joint distribution; an activated-event set alone is then insufficient.
    """

    grid.validate()
    hazard.validate(grid)
    if type(max_hazard_cells) is not int or max_hazard_cells < 0:
        raise ValueError("max_hazard_cells must be a non-negative integer")

    future_cells = hazard.closure_cells - {start}
    if len(future_cells) > max_hazard_cells:
        raise ValueError(
            f"exact enumeration limited to {max_hazard_cells} hazard cells; "
            f"got {len(future_cells)}"
        )

    conditioned_mass: dict[frozenset[GridCell], float] = defaultdict(float)
    for realized_cells, probability in hazard.realization_probability.items():
        if start in realized_cells:
            continue
        remaining_closures = realized_cells - {start}
        conditioned_mass[remaining_closures] += float(probability)

    normalization = math.fsum(conditioned_mass.values())
    if normalization <= 0.0:
        raise ValueError(
            "cannot condition current cell as usable: joint model assigns it zero probability"
        )

    return_masses: list[float] = []
    for realized_cells, mass in conditioned_mass.items():
        conditional_probability = mass / normalization
        if conditional_probability == 0.0:
            continue
        realized_grid = GridMap.from_obstacles(
            width=grid.width,
            height=grid.height,
            obstacles=set(grid.obstacles) | set(realized_cells),
            risk=grid.risk,
            uncertainty=grid.uncertainty,
        )
        if _can_reach_safe_region(realized_grid, start, safe_cells):
            return_masses.append(conditional_probability)

    return min(1.0, max(0.0, math.fsum(return_masses)))
