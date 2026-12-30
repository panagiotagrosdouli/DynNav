"""Generate full Nav2 configuration while preserving default BT planner ID."""
from copy import deepcopy


# C01 plans only through zero-cost cells, so the global inflation radius is its
# hard clearance. Nav2's 0.70 m default closes every 0.80 m gap in tb3_sandbox.
# 0.35 m still exceeds the 0.22 m robot radius plus one 0.05 m cell diagonal.
C01_GLOBAL_INFLATION_RADIUS_M = 0.35


def configure_stationary_mapping(slam_defaults):
    """Let SLAM Toolbox accept repeated scans before the robot has moved.

    With its 0.5 m / 0.5 rad travel gates a stationary robot contributes a single
    scan, and cells crossed by one beam stay unknown (min_pass_through is 2).
    Only the amount of observed evidence changes, not how a cell is classified.
    """
    result = deepcopy(slam_defaults)
    result["slam_toolbox"]["ros__parameters"].update(
        minimum_travel_distance=0.0, minimum_travel_heading=0.0,
        minimum_time_interval=1.0, map_update_interval=2.0,
    )
    return result


def configure_planner(base, overlay, planner):
    if planner not in ("baseline", "dynnav", "c01_ergo", "c01_manhattan", "c01_shadow"):
        raise ValueError(f"Unknown planner: {planner}")
    result = deepcopy(base)
    params = result["planner_server"]["ros__parameters"]
    if planner == "dynnav":
        # The default Nav2 behavior tree requests GridBased.
        params["planner_plugins"] = ["GridBased"]
        params["GridBased"] = deepcopy(
            overlay["planner_server"]["ros__parameters"]["DynNav"]
        )
    if planner in ("c01_ergo", "c01_manhattan"):
        # Simulation-only unified bringup. Preserve default BT ID.
        params["planner_plugins"] = ["GridBased"]
        params["GridBased"] = {
            "plugin": "dynnav_nav2_cpp::C01ErgoPlanner",
            "learned": planner == "c01_ergo",
        }
        layer = result["global_costmap"]["global_costmap"]["ros__parameters"]["inflation_layer"]
        layer["inflation_radius"] = C01_GLOBAL_INFLATION_RADIUS_M
        # C01 cannot replan from an inflated cell, so the controller has to stay on
        # the path. By default MPPI drops its path critics 0.5 m to 1.4 m from the
        # goal. Speed and tolerances: slower approach, unchanged goal checker.
        follow = result["controller_server"]["ros__parameters"].get("FollowPath", {})
        if follow.get("plugin", "").endswith("MPPIController"):
            follow["vx_max"] = min(follow["vx_max"], 0.2)
            for critic in ("PathAlignCritic", "PathFollowCritic", "PathAngleCritic", "GoalAngleCritic"):
                follow[critic]["threshold_to_consider"] = 0.15
    elif planner == "c01_shadow":
        # Retain the normal BT planner; explicit ComputePathToPose IDs only.
        ids = params["planner_plugins"]
        for name, learned in (("C01", True), ("C01Manhattan", False)):
            if name in ids or name in params:
                raise ValueError(f"C01 planner ID already defined: {name}")
            ids.append(name)
            params[name] = {"plugin": "dynnav_nav2_cpp::C01ErgoPlanner", "learned": learned}
    return result
