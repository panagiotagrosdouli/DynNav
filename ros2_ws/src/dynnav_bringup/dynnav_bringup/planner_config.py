"""Generate full Nav2 configuration while preserving default BT planner ID."""
from copy import deepcopy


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
    elif planner == "c01_shadow":
        # Retain the normal BT planner; explicit ComputePathToPose IDs only.
        ids = params["planner_plugins"]
        for name, learned in (("C01", True), ("C01Manhattan", False)):
            if name in ids or name in params:
                raise ValueError(f"C01 planner ID already defined: {name}")
            ids.append(name)
            params[name] = {"plugin": "dynnav_nav2_cpp::C01ErgoPlanner", "learned": learned}
    return result
