"""Configuration interlock for fleet simulation commands, not a safety system."""


def require_simulation(simulation_only, env):
    """Reject missing explicit simulation intent or remote ROS discovery.

    This cannot establish that the local graph contains no physical hardware.
    The operator must use an isolated simulation host with no hardware drivers.
    """
    if simulation_only is not True:
        raise ValueError("explicit --simulation-only required")
    if env.get("ROS_DOMAIN_ID") not in {"43", "45"}:
        raise ValueError("fleet simulation requires ROS_DOMAIN_ID 43 or 45")
    if env.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        raise ValueError("fleet simulation requires LOCALHOST ROS discovery")
    if env.get("ROS_STATIC_PEERS", "").strip() or env.get("ROS_DISCOVERY_SERVER", "").strip():
        raise ValueError("remote ROS peers or discovery servers are not permitted")
