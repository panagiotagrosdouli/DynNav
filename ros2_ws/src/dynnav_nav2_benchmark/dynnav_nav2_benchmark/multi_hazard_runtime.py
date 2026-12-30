"""Correlated execution contracts for multi-blocker simulation.

This module does not drive a robot or mutate a Gazebo world. The simulation
adapter must supply observed cells, clearance measurements and service/sensor
acknowledgements. Latent draws are private to the experiment, never planner
inputs. Grid closure cells are event identities, not physical collision models.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

from dynnav_nav2_benchmark.history_execution import (
    DirectedTransition,
    GridCell,
    classify_observed_cells,
    transition_text,
)


def _valid_cell(cell: GridCell) -> bool:
    return (
        isinstance(cell, tuple)
        and len(cell) == 2
        and all(type(value) is int and value >= 0 for value in cell)
    )


@dataclass(frozen=True, slots=True)
class ClosureEvent:
    cell: GridCell
    entity: str
    minimum_clearance_m: float

    def validate(self) -> None:
        if not _valid_cell(self.cell) or not self.entity.strip():
            raise ValueError("invalid closure cell or blocker entity")
        if not math.isfinite(self.minimum_clearance_m) or self.minimum_clearance_m <= 0:
            raise ValueError("minimum clearance must be finite and positive")


@dataclass(frozen=True, slots=True)
class Trigger:
    transition: DirectedTransition
    closure_cell: GridCell

    def validate(self) -> None:
        a, b = self.transition
        if not _valid_cell(a) or not _valid_cell(b) or not _valid_cell(self.closure_cell):
            raise ValueError("invalid trigger coordinates")
        if classify_observed_cells(a, b).kind != "adjacent_transition":
            raise ValueError("trigger must be a directed adjacent transition")


@dataclass(frozen=True, slots=True)
class JointOutcome:
    closed_cells: frozenset[GridCell]
    probability: float


@dataclass(frozen=True, slots=True)
class JointExecutionModel:
    events: tuple[ClosureEvent, ...]
    triggers: tuple[Trigger, ...]
    outcomes: tuple[JointOutcome, ...]

    def validate(self) -> None:
        if not self.events or not self.triggers or not self.outcomes:
            raise ValueError("events, triggers and outcomes must be nonempty")
        if len(self.triggers) > 16:
            raise ValueError("at most 16 trigger indices supported by the default Nav2 model")
        for event in self.events:
            event.validate()
        cells = {event.cell for event in self.events}
        if len(cells) != len(self.events) or len({event.entity for event in self.events}) != len(self.events):
            raise ValueError("one unique blocker entity per closure cell required")
        seen = set()
        for trigger in self.triggers:
            trigger.validate()
            if trigger.transition in seen or trigger.closure_cell not in cells:
                raise ValueError("duplicate trigger or undeclared closure cell")
            seen.add(trigger.transition)
        if {trigger.closure_cell for trigger in self.triggers} != cells:
            raise ValueError("all closure cells must have a trigger")
        supports = set()
        for outcome in self.outcomes:
            if not isinstance(outcome.closed_cells, frozenset) or not outcome.closed_cells <= cells:
                raise ValueError("outcome contains undeclared closure cell")
            if outcome.closed_cells in supports:
                raise ValueError("duplicate joint outcome")
            supports.add(outcome.closed_cells)
            if not math.isfinite(outcome.probability) or not 0 <= outcome.probability <= 1:
                raise ValueError("invalid joint probability")
        if not math.isclose(math.fsum(o.probability for o in self.outcomes), 1., rel_tol=0., abs_tol=1e-12):
            raise ValueError("joint probability mass must sum to one")

    def marginals(self) -> dict[GridCell, float]:
        self.validate()
        return {
            e.cell: math.fsum(o.probability for o in self.outcomes if e.cell in o.closed_cells)
            for e in self.events
        }

    def sample(self, uniform: float) -> JointOutcome:
        self.validate()
        if not math.isfinite(uniform) or not 0 <= uniform < 1:
            raise ValueError("uniform must be in [0,1)")
        cumulative = 0.
        last = None
        total = math.fsum(o.probability for o in self.outcomes)
        for outcome in self.outcomes:
            if outcome.probability == 0:
                continue
            last = outcome
            cumulative += outcome.probability / total
            if uniform < cumulative:
                return outcome
        # A rounding residue at the upper boundary is not a new event.
        assert last is not None
        return last


def paired_uniform(seed: int, scenario: str, repetition: int) -> float:
    """One reproducible draw per trial, independent of planner ID and triggers."""
    if type(seed) is not int or type(repetition) is not int or repetition < 0 or not scenario:
        raise ValueError("invalid paired trial identity")
    # Length-prefixed scenario prevents separator collisions; 53 bits prevents
    # rounding the largest digest to exactly one.
    raw = f"{seed}|{len(scenario)}:{scenario}|{repetition}".encode()
    value = int.from_bytes(hashlib.sha256(raw).digest()[:8], "big") >> 11
    return value / (1 << 53)


@dataclass(frozen=True, slots=True)
class UnobservedMotionBound:
    """Decide whether motion between two samples could have crossed a trigger.

    Observations skip a cell when the robot crosses a cell corner, when a sample is
    lost or when localization corrects the pose. The bound asks one question: could
    the robot have gone from the first pose over a trigger edge to the second pose
    in the elapsed time? Only if that is impossible is the gap harmless.
    """

    max_speed_mps: float
    localization_allowance_m: float
    max_interval_s: float
    origin_x: float
    origin_y: float
    resolution_m: float

    def __post_init__(self) -> None:
        if not all(math.isfinite(v) for v in (self.origin_x, self.origin_y)) or not all(
            math.isfinite(v) and v > 0
            for v in (self.max_speed_mps, self.localization_allowance_m, self.max_interval_s, self.resolution_m)
        ):
            raise ValueError("unobserved motion bound must be finite and positive")

    def excludes(self, trigger: DirectedTransition, elapsed_ns: int,
                 a_xy: tuple[float, float], b_xy: tuple[float, float]) -> bool:
        """True if no path short enough for the interval touches the trigger edge."""
        reach = self.max_speed_mps * elapsed_ns / 1e9 + self.localization_allowance_m
        if not 0 < elapsed_ns / 1e9 <= self.max_interval_s or math.dist(a_xy, b_xy) > reach:
            return False
        (x0, y0), (x1, y1) = trigger
        middle = (self.origin_x + ((x0 + x1) / 2 + .5) * self.resolution_m,
                  self.origin_y + ((y0 + y1) / 2 + .5) * self.resolution_m)
        # Any point of the shared edge lies within half a cell of its midpoint.
        return math.dist(a_xy, middle) + math.dist(middle, b_xy) - self.resolution_m > reach


@dataclass(slots=True)
class MultiHazardRuntime:
    model: JointExecutionModel
    uniform: float
    motion_bound: UnobservedMotionBound | None = None
    previous_xy: tuple[float, float] | None = field(default=None, init=False)
    harmless_gaps: list[DirectedTransition] = field(default_factory=list, init=False)
    previous_cell: GridCell | None = field(default=None, init=False)
    previous_stamp_ns: int | None = field(default=None, init=False)
    active_mask: int = field(default=0, init=False)
    accepted_transitions: list[str] = field(default_factory=list, init=False)
    gaps: list[DirectedTransition] = field(default_factory=list, init=False)
    commanded: set[GridCell] = field(default_factory=set, init=False)
    applied: set[GridCell] = field(default_factory=set, init=False)
    observed_blockers: set[GridCell] = field(default_factory=set, init=False)
    failures: list[str] = field(default_factory=list, init=False)
    _realization: JointOutcome = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._realization = self.model.sample(self.uniform)

    @property
    def latent_cells(self) -> frozenset[GridCell]:
        """Evaluator-only latent outcome; never serialize to a planner message."""
        return self._realization.closed_cells

    @property
    def active_cells(self) -> frozenset[GridCell]:
        return frozenset(
            trigger.closure_cell for i, trigger in enumerate(self.model.triggers)
            if self.active_mask & (1 << i)
        )

    @property
    def required_blockers(self) -> frozenset[GridCell]:
        return self.active_cells & self.latent_cells

    def _harmless(self, elapsed_ns: int, a_xy: tuple[float, float] | None, b_xy: tuple[float, float] | None) -> bool:
        if self.motion_bound is None or a_xy is None or b_xy is None:
            return False
        return all(self.motion_bound.excludes(t.transition, elapsed_ns, a_xy, b_xy) for t in self.model.triggers)

    def observe(self, cell: GridCell, stamp_ns: int, xy: tuple[float, float] | None = None) -> str | None:
        """Consume quantized observations, never a path predicted by the planner."""
        if not _valid_cell(cell) or type(stamp_ns) is not int or stamp_ns < 0:
            self.failures.append("invalid_observation")
            return None
        if self.previous_stamp_ns is not None:
            if stamp_ns < self.previous_stamp_ns:
                self.failures.append("nonmonotonic_observation")
                return None
            if stamp_ns == self.previous_stamp_ns:
                if cell != self.previous_cell:
                    self.failures.append("conflicting_observation_stamp")
                return None
        previous = self.previous_cell
        previous_xy = self.previous_xy
        elapsed_ns = 0 if self.previous_stamp_ns is None else stamp_ns - self.previous_stamp_ns
        self.previous_xy = xy
        self.previous_stamp_ns = stamp_ns
        self.previous_cell = cell
        if previous is None:
            return None
        observed = classify_observed_cells(previous, cell)
        if observed.kind == "sampling_gap" and self._harmless(elapsed_ns, previous_xy, xy):
            # Record it; no intermediate cell is inferred and nothing is activated.
            self.harmless_gaps.append((previous, cell))
            return None
        if observed.kind == "sampling_gap":
            self.gaps.append((previous, cell))
            # Conservative: without a motion bound even a non-shortest hidden
            # route could contain a trigger. Never infer any missing edge.
            self.failures.append("sampling_gap")
            return None
        if observed.transition is None:
            return None
        if self.failures:
            return None
        for i, trigger in enumerate(self.model.triggers):
            if observed.transition == trigger.transition:
                self.active_mask |= 1 << i
        message = transition_text(observed.transition)
        self.accepted_transitions.append(message)
        return message

    def ready(self, clearance_m: dict[GridCell, float]) -> tuple[ClosureEvent, ...]:
        """Return newly eligible blockers; does not itself issue a command."""
        if self.failures:
            return ()
        result = []
        for event in self.model.events:
            if event.cell not in self.required_blockers or event.cell in self.commanded:
                continue
            clearance = clearance_m.get(event.cell)
            if clearance is None or not math.isfinite(clearance) or clearance < 0:
                self.failures.append("missing_or_invalid_clearance")
                return ()
            if clearance >= event.minimum_clearance_m:
                result.append(event)
        return tuple(result)

    def begin_command(self, cell: GridCell, clearance_m: float) -> None:
        if self.failures or cell not in self.required_blockers or cell in self.commanded:
            raise ValueError("unexpected or repeated blocker command")
        event = next(e for e in self.model.events if e.cell == cell)
        if not math.isfinite(clearance_m) or clearance_m < event.minimum_clearance_m:
            raise ValueError("insufficient measured blocker clearance")
        self.commanded.add(cell)

    def acknowledge_command(self, cell: GridCell, success: bool) -> None:
        if cell not in self.commanded or cell in self.applied:
            raise ValueError("unexpected or repeated command acknowledgement")
        if type(success) is not bool:
            raise ValueError("command acknowledgement must be boolean")
        if success:
            self.applied.add(cell)
        else:
            self.failures.append(f"blocker_command_failed:{cell}")

    def acknowledge_observation(self, cell: GridCell, lethal_increase: int, minimum_increase: int) -> None:
        if cell not in self.applied or cell in self.observed_blockers:
            raise ValueError("unexpected or repeated costmap acknowledgement")
        if type(minimum_increase) is not int or minimum_increase <= 0:
            raise ValueError("minimum lethal-cell increase must be a positive integer")
        if type(lethal_increase) is not int or lethal_increase < minimum_increase:
            self.failures.append(f"blocker_not_observed:{cell}")
        else:
            self.observed_blockers.add(cell)

    def report(self) -> dict:
        """A terminal audit, including unapplied and unobserved required events."""
        required = self.required_blockers
        missing = required - self.applied
        unobserved = required - self.observed_blockers
        return {
            "valid_trial": not self.failures and self.previous_cell is not None and not missing and not unobserved,
            "latent_uniform": self.uniform,
            "latent_cells": sorted(self.latent_cells),
            "active_mask": self.active_mask,
            "active_cells": sorted(self.active_cells),
            "required_blockers": sorted(required),
            "commanded": sorted(self.commanded),
            "applied": sorted(self.applied),
            "observed_blockers": sorted(self.observed_blockers),
            "missing_blockers": sorted(missing),
            "unobserved_blockers": sorted(unobserved),
            "accepted_transitions": list(self.accepted_transitions),
            "sampling_gaps": list(self.gaps),
            "harmless_gaps": list(self.harmless_gaps),
            "failures": list(self.failures),
        }
