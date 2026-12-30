"""Map the named exploratory scenario onto the canonical multi-hazard model."""
from __future__ import annotations

import math
from pathlib import Path

import yaml

from dynnav_nav2_benchmark.analysis import Pose2D
from dynnav_nav2_benchmark.history_execution import world_to_cell
from dynnav_nav2_benchmark.multi_hazard_configuration import inject_multi_hazard_parameters
from dynnav_nav2_benchmark.multi_hazard_runtime import (
    ClosureEvent,
    JointExecutionModel,
    JointOutcome,
    Trigger,
)


def load_pilot(path):
    payload = yaml.safe_load(Path(path).read_text())
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ValueError("invalid pilot schema")
    return payload


def compile_model(payload, origin_x, origin_y, resolution, width, height):
    def cell(p):
        point = Pose2D(float(p["x"]), float(p["y"]))
        point.validate()
        result = world_to_cell(point, origin_x=origin_x, origin_y=origin_y, resolution=resolution)
        if not (0 <= result[0] < width and 0 <= result[1] < height):
            raise ValueError("event cell outside map")
        return result

    events = []
    triggers = []
    names = {}
    for raw in payload["events"]:
        name = raw["id"]
        if not name or name in names:
            raise ValueError("duplicate or empty event name")
        closure = cell(raw["closure"])
        names[name] = closure
        events.append(ClosureEvent(closure, raw["entity"], float(payload["minimum_injection_clearance_m"])))
        triggers.append(Trigger((cell(raw["source"]), cell(raw["target"])), closure))
    outcomes = []
    for row in payload["joint_outcomes"]:
        if len(set(row["closed"])) != len(row["closed"]) or not set(row["closed"]) <= names.keys():
            raise ValueError("duplicate or unknown outcome event")
        outcomes.append(JointOutcome(frozenset(names[n] for n in row["closed"]), float(row["probability"])))
    model = JointExecutionModel(tuple(events), tuple(triggers), tuple(outcomes))
    model.validate()
    marginals = model.marginals()
    for raw in payload["events"]:
        if not math.isclose(marginals[names[raw["id"]]], float(raw["marginal"]), rel_tol=0, abs_tol=1e-12):
            raise ValueError("declared marginal disagrees with joint law")
    return model, names, cell(payload["safe_region"]["center"])


def inject_parameters(payload, model, safe, weight, scenario=None):
    params = inject_multi_hazard_parameters(payload, model=model, safe_cells=(safe,),
                                            recoverability_weight=weight)
    for name in params["planner_server"]["ros__parameters"]["planner_plugins"]:
        params["planner_server"]["ros__parameters"][name]["allow_unknown"] = False
    limit = (scenario or {}).get("global_raytrace_max_range_m")
    if limit is not None:
        scan = params["global_costmap"]["global_costmap"]["ros__parameters"]["obstacle_layer"]["scan"]
        if not 0 < float(limit) < float(scan["obstacle_max_range"]):
            raise ValueError("clearing range must stay below the obstacle marking range")
        scan["raytrace_max_range"] = float(limit)
    return params
