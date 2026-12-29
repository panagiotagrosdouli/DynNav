"""C19 strict validation of proposed missions against an approved directed zone graph.

This module does not execute plans, grant actuation permission, verify geometry,
or replace an independent navigation/safety supervisor. A separate caller must
establish the approved graph, current zone, freshness and physical feasibility.
"""
from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import AbstractSet


@dataclass(frozen=True)
class ValidatedStep:
    label: str
    priority: int
    action: str
    duration_s: float


@dataclass(frozen=True)
class MissionReceipt:
    steps: tuple[ValidatedStep, ...]
    proposed_confidence: float
    dwell_budget_s: float
    final_zone: str
    actuation_authorized: bool = False


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _number(value):
    if type(value) not in (float, int):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_proposal(raw: str, *, approved_graph: Mapping[str, AbstractSet[str]],
                      start_zone: str, min_confidence: float = .5,
                      max_steps: int = 20, max_dwell_s: float = 120.) -> MissionReceipt:
    """Reject unknown fields, actions, transitions, order and resource overruns.

    Edges are direct approved transitions, not a promise of collision-free motion.
    Inspection may follow a transition to its named zone. Waiting is permitted
    only at the current zone. Dwell budget excludes navigation travel time.
    """
    if not isinstance(raw, str) or len(raw) > 32768:
        raise ValueError("Invalid or oversized mission proposal")
    if (not _number(min_confidence) or not 0 <= min_confidence <= 1
            or type(max_steps) is not int or not 1 <= max_steps <= 100
            or not _number(max_dwell_s) or max_dwell_s < 0):
        raise ValueError("Invalid validation configuration")
    if (not isinstance(approved_graph, Mapping) or not isinstance(start_zone, str)
            or start_zone not in approved_graph or any(
                not isinstance(zone, str) or not zone or not isinstance(edges, set | frozenset)
                or any(not isinstance(edge, str) or edge not in approved_graph for edge in edges)
                for zone, edges in approved_graph.items())):
        raise ValueError("Invalid approved graph or initial zone")
    def reject_constant(value):
        raise ValueError(f"Nonfinite JSON constant: {value}")
    data = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=reject_constant)
    if type(data) is not dict or set(data) != {"confidence", "waypoints"}:
        raise ValueError("Unexpected mission schema")
    confidence, items = data["confidence"], data["waypoints"]
    if not _number(confidence) or not min_confidence <= confidence <= 1:
        raise ValueError("Invalid or insufficient proposed confidence")
    if type(items) is not list or not 1 <= len(items) <= max_steps:
        raise ValueError("Invalid mission step count")
    result = []
    current = start_zone
    dwell = 0.
    for i, item in enumerate(items, 1):
        if type(item) is not dict or set(item) != {"label", "priority", "action", "duration_s"}:
            raise ValueError("Unexpected waypoint schema")
        label, priority, action, duration = (item[k] for k in ("label", "priority", "action", "duration_s"))
        if not isinstance(label, str) or label not in approved_graph:
            raise ValueError("Unknown zone")
        if type(priority) is not int or priority != i:
            raise ValueError("Waypoint ordering must be explicit and consecutive")
        if action not in ("navigate", "inspect", "wait") or not _number(duration) or duration < 0:
            raise ValueError("Invalid action or dwell time")
        if action == "wait" and (label != current or duration <= 0):
            raise ValueError("Wait requires positive dwell at current zone")
        if action == "navigate" and duration != 0:
            raise ValueError("Navigate cannot specify a dwell time")
        if label != current and label not in approved_graph[current]:
            raise ValueError("Transition not in approved directed graph")
        dwell += duration
        if dwell > max_dwell_s:
            raise ValueError("Dwell budget exceeded")
        current = label
        result.append(ValidatedStep(label, priority, action, float(duration)))
    return MissionReceipt(tuple(result), float(confidence), dwell, current)
