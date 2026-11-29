"""Exact safe-return oracle for explicitly correlated topology closures.

This reference model is deliberately separate from the independent Bernoulli
oracle. A finite joint distribution assigns probability mass to complete
closure realizations, preserving correlations during connectivity evaluation.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from dynnav.planners.grid_map import GridCell, GridMap
from dynnav.recoverability_belief import _can_reach_safe_region

_NORMALIZATION_TOLERANCE = 1e-12


@dataclass(frozen=True)
class JointTopologyHazardBelief:
    """Finite joint distribution over a fixed set of future closure cells.

    realization_probability maps each realized closure set to its mass.
    Omitted realizations have probability zero. closure_cells defines the
    model's complete event universe, including cells that have zero marginal
    probability in a particular distribution.
    """

    closure_cells: frozenset[GridCell]
    realization_probability: Mapping[frozenset[GridCell], float]

    def validate(self, grid: GridMap) -> None:
        """Raise ValueError when the event universe or distribution is invalid."""

        for cell in self.closure_cells:
            if not grid.in_bounds(cell):
                raise ValueError(f"hazard cell outside grid: {cell}")
            if cell in grid.obstacles:
                raise ValueError(f"hazard cell is already a known obstacle: {cell}")

        if not self.realization_probability:
            raise ValueError("joint realization distribution cannot be empty")

        total_probability = 0.0
        for realized_cells, probability in self.realization_probability.items():
            if not isinstance(realized_cells, frozenset):
                raise ValueError("realized closure sets must be frozensets")
            unknown_cells = realized_cells - self.closure_cells
            if unknown_cells:
                raise ValueError(
                    f"realization contains undeclared hazard cells: {sorted(unknown_cells)}"
                )
            mass = float(probability)
            if not math.isfinite(mass) or mass < 0.0:
                raise ValueError("realization probabilities must be finite and non-negative")
            total_probability += mass

        if not math.isclose(
            total_probability,
            1.0,
            rel_tol=0.0,
            abs_tol=_NORMALIZATION_TOLERANCE,
        ):
            raise ValueError(
                "joint realization probabilities must sum to 1 "
                f"(got {total_probability!r})"
            )

    def marginals(self) -> dict[GridCell, float]:
        """Return the closure probability of every declared event cell."""

        return {
            cell: sum(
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

    The current robot cell is conditioned open at the evaluation instant. For a
    correlated model this means conditioning the joint distribution on the
    current-cell event being open, then renormalizing the remaining outcomes.
    A zero-probability conditioning event is rejected as a model/state conflict.
    """

    grid.validate()
    hazard.validate(grid)
    if max_hazard_cells < 0:
        raise ValueError("max_hazard_cells must be non-negative")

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

    normalization = sum(conditioned_mass.values())
    if normalization <= 0.0:
        raise ValueError(
            "cannot condition current cell as usable: joint model assigns it zero probability"
        )

    probability_of_return = 0.0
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
            probability_of_return += conditional_probability

    return min(1.0, max(0.0, probability_of_return))
