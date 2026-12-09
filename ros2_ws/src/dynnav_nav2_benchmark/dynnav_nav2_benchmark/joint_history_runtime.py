"""Multi-event execution contract. No ROS dependencies or inferred transitions."""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from dynnav_nav2_benchmark.analysis import Pose2D
from dynnav_nav2_benchmark.configuration import planner_parameter_overrides
from dynnav_nav2_benchmark.history_execution import (
    classify_observed_cells,
    deterministic_event_draw,
    transition_text,
    world_to_cell,
)


@dataclass(frozen=True)
class Event:
    name: str
    entity: str
    trigger: tuple[tuple[int, int], tuple[int, int]]
    closure: tuple[int, int]
    marginal: float


def validate_law(events, outcomes):
    if not events or len(events) > 16:
        raise ValueError("one to sixteen events required")
    names = {event.name for event in events}
    if (len(names) != len(events) or len({e.entity for e in events}) != len(events)
            or len({e.trigger for e in events}) != len(events)
            or len({e.closure for e in events}) != len(events)):
        raise ValueError("event names, entities, triggers and closure cells must be unique")
    for e in events:
        a, b = e.trigger
        if not e.name or not e.entity or abs(a[0]-b[0])+abs(a[1]-b[1]) != 1:
            raise ValueError("invalid event trigger")
        if not math.isfinite(e.marginal) or not 0 <= e.marginal <= 1:
            raise ValueError("invalid marginal")
    seen = set()
    for cells, mass in outcomes:
        if cells in seen or not cells <= names:
            raise ValueError("duplicate or unknown joint outcome")
        if not math.isfinite(mass) or mass < 0:
            raise ValueError("invalid outcome mass")
        seen.add(cells)
    if not math.isclose(sum(m for _,m in outcomes), 1., rel_tol=0, abs_tol=1e-12):
        raise ValueError("joint masses must sum to one")
    for e in events:
        if not math.isclose(sum(m for cells,m in outcomes if e.name in cells),
                            e.marginal, rel_tol=0, abs_tol=1e-12):
            raise ValueError("marginal mismatch")


def sample_outcome(events, outcomes, draw):
    validate_law(events, outcomes)
    if not 0 <= draw < 1:
        raise ValueError("draw outside [0,1)")
    cumulative = 0.
    for cells, mass in outcomes:
        cumulative += mass
        if draw < cumulative:
            return cells
    # Tolerance-normalized laws may end microscopically below one.
    return next(cells for cells,mass in reversed(outcomes) if mass > 0)


def load_pilot(path):
    payload = yaml.safe_load(Path(path).read_text())
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ValueError("invalid pilot schema")
    return payload


def compile_model(payload, origin_x, origin_y, resolution, width, height):
    def cell(p):
        point = Pose2D(float(p["x"]),float(p["y"]))
        point.validate()
        result = world_to_cell(point,origin_x=origin_x,origin_y=origin_y,resolution=resolution)
        if not (0 <= result[0] < width and 0 <= result[1] < height):
            raise ValueError("event cell outside map")
        return result
    events = tuple(Event(e["id"], e["entity"],(cell(e["source"]),cell(e["target"])),
                         cell(e["closure"]),float(e["marginal"])) for e in payload["events"])
    outcomes = []
    for row in payload["joint_outcomes"]:
        if len(set(row["closed"])) != len(row["closed"]):
            raise ValueError("duplicate outcome event")
        outcomes.append((frozenset(row["closed"]),float(row["probability"])))
    outcomes = tuple(outcomes)
    validate_law(events,outcomes)
    return events,outcomes,cell(payload["safe_region"]["center"])


def inject_parameters(payload, events, outcomes, safe, weight):
    validate_law(events,outcomes)
    if not math.isfinite(weight) or weight < 0:
        raise ValueError("invalid weight")
    merged = copy.deepcopy(payload)
    params = merged["planner_server"]["ros__parameters"]
    params["planner_plugins"] = ["DynNavShortest","DynNavIndependent","DynNavCorrelated"]
    params.pop("GridBased",None)
    base = planner_parameter_overrides()["DynNavShortest"]
    params["DynNavShortest"] = {**base, "allow_unknown":False}
    def fmt(c):
        return f"{c[0]}:{c[1]}"
    history = {**base,"allow_unknown":False,"history_aware":True,
               "history_safe_cells":fmt(safe),"history_recoverability_weight":weight,
               "history_hazards":";".join(
                   f"{fmt(e.trigger[0])}>{fmt(e.trigger[1])}@{fmt(e.closure)}@{e.marginal:.17g}"
                   for e in events)}
    params["DynNavIndependent"] = dict(history)
    by_name = {e.name:e for e in events}
    encoded = ";".join(
        (",".join(fmt(by_name[n].closure) for n in sorted(cells)) or "none")+f"@{mass:.17g}"
        for cells,mass in outcomes)
    params["DynNavCorrelated"] = {**history,"history_joint_outcomes":encoded}
    return merged


@dataclass
class JointRuntime:
    events: tuple[Event,...]
    latent: frozenset[str]
    previous_cell: tuple[int,int] | None = None
    last_stamp_ns: int | None = None
    activated: set[str] = field(default_factory=set)
    applied: set[str] = field(default_factory=set)
    observed: set[str] = field(default_factory=set)
    transitions: list[str] = field(default_factory=list)
    gaps: list = field(default_factory=list)
    stale_count: int = 0
    accepted_samples: int = 0
    trace: list = field(default_factory=list)

    def __post_init__(self):
        if not self.latent <= {e.name for e in self.events}:
            raise ValueError("unknown latent event")

    @property
    def pending(self):
        return (self.activated & self.latent)-self.applied

    def observe(self, cell, stamp_ns):
        if self.last_stamp_ns is not None and stamp_ns <= self.last_stamp_ns:
            self.stale_count += 1
            return None
        self.last_stamp_ns = stamp_ns
        self.accepted_samples += 1
        previous = self.previous_cell
        self.previous_cell = cell
        if previous is None:
            self.trace.append({"stamp_ns":stamp_ns,"cell":cell,"kind":"initial"})
            return None
        event = classify_observed_cells(previous,cell)
        if event.kind == "sampling_gap":
            self.gaps.append((previous,cell))
            self.trace.append({"stamp_ns":stamp_ns,"cell":cell,"kind":"gap"})
            return None
        if event.transition is None:
            return None
        text = transition_text(event.transition)
        self.transitions.append(text)
        self.activated.update(e.name for e in self.events if e.trigger == event.transition)
        self.trace.append({"stamp_ns":stamp_ns,"cell":cell,"kind":"transition",
                           "transition":text,"activated":sorted(self.activated)})
        return text

    def acknowledge(self, name):
        if name not in self.pending:
            raise ValueError("cannot apply unrequested or repeated event")
        self.applied.add(name)

    def confirm_costmap(self, name):
        if name not in self.applied:
            raise ValueError("cannot confirm unapplied event")
        self.observed.add(name)

    @property
    def valid(self):
        return self.accepted_samples > 0 and not self.gaps and not self.pending and self.applied == self.observed


def paired_draw(seed, repetition):
    return deterministic_event_draw(seed,"sandbox_correlated_two_event_pilot",repetition,"joint_law")
