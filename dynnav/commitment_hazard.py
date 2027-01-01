"""History-conditioned route-closure hazards for commitment analysis.

This module represents hazards that become active only after a directed
transition is taken. It is deliberately small and deterministic so we can test
whether a state-only recoverability model loses information about how the robot
arrived at the same geometric state.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from dynnav.planners.grid_map import GridCell, GridMap
from dynnav.recoverability_belief import (
    TopologyHazardBelief,
    exact_safe_return_probability,
)
from dynnav.recoverability_joint import (
    JointTopologyHazardBelief,
    exact_joint_safe_return_probability,
)

DirectedTransition = tuple[GridCell, GridCell]


@dataclass(frozen=True)
class CommitmentClosure:
    """A closure event activated by traversing one directed transition."""

    trigger: DirectedTransition
    closure_cell: GridCell
    closure_probability: float

    def validate(self, grid: GridMap) -> None:
        """Raise ``ValueError`` when a value is invalid or does not fit the grid."""
        source, target = self.trigger
        if not grid.passable(source) or not grid.passable(target) or target not in grid.neighbors4(source):
            raise ValueError(f"trigger is not a traversable grid edge: {self.trigger}")
        if not grid.in_bounds(self.closure_cell) or not grid.passable(self.closure_cell):
            raise ValueError(f"closure cell must be currently free: {self.closure_cell}")
        if (
            isinstance(self.closure_probability, bool)
            or not isinstance(self.closure_probability, int | float)
            or not math.isfinite(self.closure_probability)
            or not 0.0 <= self.closure_probability <= 1.0
        ):
            raise ValueError("closure_probability must be finite and in [0, 1]")


@dataclass(frozen=True)
class CommitmentHazardModel:
    """Directed activations with optional shared closure-event distribution.

    Triggers that name the same closure cell activate one shared event. Their
    declared marginal probabilities must agree; they are not repeated draws.
    """

    closures: tuple[CommitmentClosure, ...]
    joint_realization_probability: Mapping[frozenset[GridCell], float] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "closures", tuple(self.closures))
        if self.joint_realization_probability is not None:
            if not isinstance(self.joint_realization_probability, Mapping):
                raise ValueError("joint_realization_probability must be a mapping")
            object.__setattr__(
                self,
                "joint_realization_probability",
                MappingProxyType(dict(self.joint_realization_probability)),
            )

    def _full_joint_belief(self) -> JointTopologyHazardBelief:
        if self.joint_realization_probability is None:
            raise ValueError("joint realization distribution is not configured")
        event_cells = frozenset(closure.closure_cell for closure in self.closures)
        return JointTopologyHazardBelief(event_cells, self.joint_realization_probability)

    def to_dict(self) -> dict[str, object]:
        """Return a deterministic JSON/YAML-safe model representation.

        Joint realization keys are encoded as lists of grid cells rather than
        mapping keys, since JSON cannot represent frozenset keys.
        """

        closures = []
        for closure in self.closures:
            source, target = closure.trigger
            closures.append(
                {
                    "source": list(source),
                    "target": list(target),
                    "closure_cell": list(closure.closure_cell),
                    "closure_probability": closure.closure_probability,
                }
            )
        joint = None
        if self.joint_realization_probability is not None:
            raw_belief = self._full_joint_belief()
            raw_belief.validate_distribution()
            marginals = raw_belief.marginals()
            seen_triggers: set[DirectedTransition] = set()
            cell_probabilities: dict[GridCell, float] = {}
            for closure in self.closures:
                if closure.trigger in seen_triggers:
                    raise ValueError(f"duplicate trigger: {closure.trigger}")
                seen_triggers.add(closure.trigger)
                probability = closure.closure_probability
                if (
                    isinstance(probability, bool)
                    or not isinstance(probability, int | float)
                    or not math.isfinite(float(probability))
                    or not 0.0 <= float(probability) <= 1.0
                ):
                    raise ValueError("closure_probability must be finite and in [0, 1]")
                existing = cell_probabilities.get(closure.closure_cell)
                if existing is not None and existing != probability:
                    raise ValueError(
                        "triggers mapped to the same closure cell must use one probability: "
                        f"{closure.closure_cell}"
                    )
                cell_probabilities[closure.closure_cell] = float(probability)
                if not math.isclose(
                    marginals[closure.closure_cell],
                    float(probability),
                    rel_tol=0.0,
                    abs_tol=1e-12,
                ):
                    raise ValueError(
                        "joint closure marginals must match closure_probability "
                        f"for closure cell {closure.closure_cell}"
                    )
            joint = [
                {
                    "realized_cells": [list(cell) for cell in sorted(realized_cells)],
                    "probability": float(probability),
                }
                for realized_cells, probability in sorted(
                    self.joint_realization_probability.items(),
                    key=lambda item: tuple(sorted(item[0])),
                )
            ]
        return {
            "closures": closures,
            "joint_realization_probability": joint,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> CommitmentHazardModel:
        """Load the explicit JSON/YAML-safe representation and validate it."""

        if not isinstance(payload, Mapping):
            raise ValueError("hazard model configuration must be a mapping")

        def cell(value: object, label: str) -> GridCell:
            if (
                not isinstance(value, list | tuple)
                or len(value) != 2
                or any(not isinstance(part, int) or isinstance(part, bool) for part in value)
            ):
                raise ValueError(f"{label} must be a pair of integer grid coordinates")
            return (value[0], value[1])

        raw_closures = payload.get("closures")
        if not isinstance(raw_closures, list):
            raise ValueError("closures must be a list")
        closures = []
        for row in raw_closures:
            if not isinstance(row, Mapping):
                raise ValueError("closure entries must be mappings")
            closure_probability = row.get("closure_probability")
            if (
                isinstance(closure_probability, bool)
                or not isinstance(closure_probability, int | float)
                or not math.isfinite(float(closure_probability))
                or not 0.0 <= float(closure_probability) <= 1.0
            ):
                raise ValueError("closure_probability must be finite and in [0, 1]")
            closures.append(
                CommitmentClosure(
                    (
                        cell(row.get("source"), "trigger source"),
                        cell(row.get("target"), "trigger target"),
                    ),
                    cell(row.get("closure_cell"), "closure_cell"),
                    float(closure_probability),
                )
            )

        seen_triggers: set[DirectedTransition] = set()
        cell_probabilities: dict[GridCell, float] = {}
        for closure in closures:
            if closure.trigger in seen_triggers:
                raise ValueError(f"duplicate trigger: {closure.trigger}")
            seen_triggers.add(closure.trigger)
            existing = cell_probabilities.get(closure.closure_cell)
            if existing is not None and existing != closure.closure_probability:
                raise ValueError(
                    "triggers mapped to the same closure cell must use one probability: "
                    f"{closure.closure_cell}"
                )
            cell_probabilities[closure.closure_cell] = closure.closure_probability

        raw_joint = payload.get("joint_realization_probability")
        joint: dict[frozenset[GridCell], float] | None = None
        if raw_joint is not None:
            if not isinstance(raw_joint, list):
                raise ValueError("joint_realization_probability must be a list")
            joint = {}
            for row in raw_joint:
                if not isinstance(row, Mapping):
                    raise ValueError("joint realization entries must be mappings")
                raw_cells = row.get("realized_cells")
                if not isinstance(raw_cells, list):
                    raise ValueError("realized_cells must be a list")
                realized_cells = frozenset(
                    cell(item, "realized closure cell") for item in raw_cells
                )
                if realized_cells in joint:
                    raise ValueError("duplicate realized closure set in configuration")
                probability = row.get("probability")
                if isinstance(probability, bool) or not isinstance(probability, int | float):
                    raise ValueError("realization probabilities must be real numbers")
                joint[realized_cells] = float(probability)

        model = cls(tuple(closures), joint)
        if joint is not None:
            raw_belief = model._full_joint_belief()
            raw_belief.validate_distribution()
            for closure in model.closures:
                closure_cell = closure.closure_cell
                closure_probability = closure.closure_probability
                if not math.isclose(
                    raw_belief.marginals()[closure_cell],
                    closure_probability,
                    rel_tol=0.0,
                    abs_tol=1e-12,
                ):
                    raise ValueError(
                        "joint closure marginals must match closure_probability "
                        f"for closure cell {closure_cell}"
                    )
        return model

    def require_independent_hazards(self, consumer: str) -> None:
        """Reject use by consumers that only implement independent closures."""

        if self.joint_realization_probability is not None:
            raise ValueError(f"{consumer} does not support correlated joint closure distributions")

    def joint_belief_for_active_closures(
        self,
        active: frozenset[int],
    ) -> JointTopologyHazardBelief:
        """Return the joint closure distribution restricted to the activated events."""
        invalid = sorted(index for index in active if index < 0 or index >= len(self.closures))
        if invalid:
            raise ValueError(f"active hazard indices are out of range: {invalid}")
        raw_joint = self._full_joint_belief()
        raw_joint.validate_distribution()
        active_cells = frozenset(self.closures[index].closure_cell for index in active)
        projected: dict[frozenset[GridCell], float] = defaultdict(float)
        for realized_cells, probability in raw_joint.realization_probability.items():
            projected[frozenset(realized_cells & active_cells)] += float(probability)
        return JointTopologyHazardBelief(active_cells, dict(projected))

    def validate(self, grid: GridMap) -> None:
        """Raise ``ValueError`` when a value is invalid or does not fit the grid."""
        seen: set[DirectedTransition] = set()
        cell_probabilities: dict[GridCell, float] = {}
        for closure in self.closures:
            closure.validate(grid)
            if closure.trigger in seen:
                raise ValueError(f"duplicate trigger: {closure.trigger}")
            seen.add(closure.trigger)
            existing = cell_probabilities.get(closure.closure_cell)
            if existing is not None and existing != closure.closure_probability:
                raise ValueError(
                    "triggers mapped to the same closure cell must use one "
                    f"probability: {closure.closure_cell}"
                )
            cell_probabilities[closure.closure_cell] = closure.closure_probability

        if self.joint_realization_probability is not None:
            raw_joint = self._full_joint_belief()
            raw_joint.validate(grid)
            marginals = raw_joint.marginals()
            for cell, probability in cell_probabilities.items():
                if not math.isclose(
                    marginals[cell],
                    probability,
                    rel_tol=0.0,
                    abs_tol=1e-12,
                ):
                    raise ValueError(
                        "joint closure marginals must match closure_probability "
                        f"for closure cell {cell}: {marginals[cell]} != {probability}"
                    )

    def activated_hazard_for_path(
        self,
        grid: GridMap,
        path: tuple[GridCell, ...] | list[GridCell],
    ) -> TopologyHazardBelief | JointTopologyHazardBelief:
        """Return the hazard belief activated by the transitions in ``path``."""

        self.validate(grid)
        if not path:
            raise ValueError("path cannot be empty")
        for cell in path:
            if not grid.in_bounds(cell) or not grid.passable(cell):
                raise ValueError(f"path contains invalid cell: {cell}")
        for source, target in zip(path, path[1:], strict=False):
            if target not in grid.neighbors4(source):
                raise ValueError(f"path contains non-traversable transition: {(source, target)}")

        traversed = set(zip(path, path[1:], strict=False))
        if self.joint_realization_probability is not None:
            active = frozenset(
                index for index, closure in enumerate(self.closures) if closure.trigger in traversed
            )
            return self.joint_belief_for_active_closures(active)

        probabilities: dict[GridCell, float] = {}
        for closure in self.closures:
            if closure.trigger not in traversed:
                continue
            existing = probabilities.get(closure.closure_cell)
            if existing is not None and existing != closure.closure_probability:
                raise ValueError(
                    "multiple activated triggers assign different probabilities "
                    f"to closure cell {closure.closure_cell}"
                )
            probabilities[closure.closure_cell] = closure.closure_probability
        return TopologyHazardBelief(probabilities)


def exact_history_conditioned_return_probability(
    grid: GridMap,
    path: tuple[GridCell, ...] | list[GridCell],
    safe_cells: set[GridCell],
    model: CommitmentHazardModel,
    *,
    max_hazard_cells: int = 16,
) -> float:
    """Evaluate exact return reliability at the path endpoint after commitment.

    Unlike a state-only recoverability function, this quantity depends on the
    transitions used to reach the current state because those transitions may
    activate different future closure events.
    """

    if not path:
        raise ValueError("path cannot be empty")
    hazard = model.activated_hazard_for_path(grid, path)
    current = path[-1]
    # If a trigger activates a future closure at the robot's current cell, that
    # closure cannot have occurred before the robot occupies the cell. Condition
    # the current cell usable and retain all other activated hazards.
    if isinstance(hazard, JointTopologyHazardBelief):
        return exact_joint_safe_return_probability(
            grid,
            current,
            safe_cells,
            hazard,
            max_hazard_cells=max_hazard_cells,
        )

    conditioned = TopologyHazardBelief(
        {
            cell: probability
            for cell, probability in hazard.closure_probability.items()
            if cell != current
        }
    )
    return exact_safe_return_probability(
        grid,
        current,
        safe_cells,
        conditioned,
        max_hazard_cells=max_hazard_cells,
    )
