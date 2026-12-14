"""Generate full Nav2 configuration while preserving default BT planner ID."""
from copy import deepcopy


def configure_planner(base, overlay, planner):
    if planner not in ("baseline", "dynnav"):
        raise ValueError(f"Unknown planner: {planner}")
    result = deepcopy(base)
    params = result["planner_server"]["ros__parameters"]
    if planner == "dynnav":
        # The default Nav2 behavior tree requests GridBased.
        params["planner_plugins"] = ["GridBased"]
        params["GridBased"] = deepcopy(
            overlay["planner_server"]["ros__parameters"]["DynNav"]
        )
    return result
