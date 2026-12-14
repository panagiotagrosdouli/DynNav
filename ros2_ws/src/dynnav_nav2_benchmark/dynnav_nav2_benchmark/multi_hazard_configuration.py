"""Generate information-matched Nav2 configurations from one joint law."""
from __future__ import annotations

import copy
import math
from typing import Any

from dynnav_nav2_benchmark.configuration import _planner_server, planner_parameter_overrides
from dynnav_nav2_benchmark.multi_hazard_runtime import JointExecutionModel

MULTI_HAZARD_PLANNERS = ("DynNavShortest", "DynNavIndependent", "DynNavCorrelated")


def inject_multi_hazard_parameters(
    payload: dict[str, Any],
    *,
    model: JointExecutionModel,
    safe_cells: tuple[tuple[int, int], ...],
    recoverability_weight: float,
    hard_floor: float = -1.,
) -> dict[str, Any]:
    model.validate()
    if not safe_cells or len(set(safe_cells)) != len(safe_cells):
        raise ValueError("unique safe anchors required")
    if any(len(c) != 2 or any(type(v) is not int or v < 0 for v in c) for c in safe_cells):
        raise ValueError("invalid safe anchors")
    if not math.isfinite(recoverability_weight) or recoverability_weight < 0:
        raise ValueError("invalid recoverability weight")
    if not math.isfinite(hard_floor) or not (hard_floor == -1 or 0 <= hard_floor <= 1):
        raise ValueError("invalid hard floor")

    def cell(c):
        return f"{c[0]}:{c[1]}"

    marginals = model.marginals()
    hazards = ";".join(
        f"{cell(t.transition[0])}>{cell(t.transition[1])}@{cell(t.closure_cell)}@{marginals[t.closure_cell]:.17g}"
        for t in model.triggers
    )
    outcomes = ";".join(
        f"{','.join(cell(c) for c in sorted(o.closed_cells)) or 'none'}@{o.probability:.17g}"
        for o in model.outcomes
    )
    merged = copy.deepcopy(payload)
    params = _planner_server(merged)
    params.pop("GridBased", None)
    params["planner_plugins"] = list(MULTI_HAZARD_PLANNERS)
    shortest = planner_parameter_overrides()["DynNavShortest"]
    params["DynNavShortest"] = shortest
    common = {
        **shortest,
        "history_aware": True,
        "history_safe_cells": ",".join(cell(c) for c in safe_cells),
        "history_hazards": hazards,
        "history_recoverability_weight": recoverability_weight,
        "history_minimum_return_probability": hard_floor,
        "history_max_hazard_cells": 16,
    }
    params["DynNavIndependent"] = {**common, "history_joint_outcomes": ""}
    params["DynNavCorrelated"] = {**common, "history_joint_outcomes": outcomes}
    return merged
