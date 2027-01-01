from copy import deepcopy

import pytest
from dynnav_bringup.planner_config import C01_GLOBAL_INFLATION_RADIUS_M, configure_planner, configure_stationary_mapping


def test_planner_overlay_preserves_stack_and_bt_id():
    base = {"planner_server": {"ros__parameters": {
        "planner_plugins": ["GridBased"], "GridBased": {"plugin": "NavFn"},
    }}, "controller_server": {"test": 123}, "slam_toolbox": {"test": 456}}
    overlay = {"planner_server": {"ros__parameters": {"DynNav": {"plugin": "DynNav"}}}}
    original = deepcopy(base)
    assert configure_planner(base, overlay, "baseline") == original
    result = configure_planner(base, overlay, "dynnav")
    assert result["planner_server"]["ros__parameters"]["planner_plugins"] == ["GridBased"]
    assert result["planner_server"]["ros__parameters"]["GridBased"]["plugin"] == "DynNav"
    assert result["controller_server"] == base["controller_server"]
    assert result["slam_toolbox"] == base["slam_toolbox"]
    assert base == original
    with pytest.raises(ValueError):
        configure_planner(base, overlay, "invalid")


@pytest.mark.parametrize("mode,learned", [("c01_ergo", True), ("c01_manhattan", False)])
def test_c01_simulation_modes(mode, learned):
    base = {"planner_server": {"ros__parameters": {
        "planner_plugins": ["GridBased"], "GridBased": {"plugin": "original"},
    }}, "controller_server": {"ros__parameters": {"preserved": True}}, "global_costmap": {"global_costmap": {
        "ros__parameters": {"inflation_layer": {"inflation_radius": .7, "cost_scaling_factor": 3.}}}}}
    original = deepcopy(base)
    output = configure_planner(base, {}, mode)
    p = output["planner_server"]["ros__parameters"]
    assert p["planner_plugins"] == ["GridBased"]
    assert p["GridBased"] == {"plugin": "dynnav_nav2_cpp::C01ErgoPlanner", "learned": learned}
    assert output["controller_server"] == base["controller_server"]
    layer = output["global_costmap"]["global_costmap"]["ros__parameters"]["inflation_layer"]
    assert layer == {"inflation_radius": C01_GLOBAL_INFLATION_RADIUS_M, "cost_scaling_factor": 3.}
    # Hard clearance stays above the robot radius plus one cell diagonal.
    assert C01_GLOBAL_INFLATION_RADIUS_M > .22 + .05 * 2 ** .5
    assert base == original


def test_c01_keeps_mppi_on_the_path_without_touching_the_goal_checker():
    critics = ("PathAlignCritic", "PathFollowCritic", "PathAngleCritic", "GoalAngleCritic")
    base = {"planner_server": {"ros__parameters": {"planner_plugins": ["GridBased"], "GridBased": {}}},
            "global_costmap": {"global_costmap": {"ros__parameters": {"inflation_layer": {}}}},
            "controller_server": {"ros__parameters": {
                "general_goal_checker": {"xy_goal_tolerance": .25},
                "FollowPath": {"plugin": "nav2_mppi_controller::MPPIController", "vx_max": .5,
                               **{name: {"threshold_to_consider": .5, "cost_weight": 3.} for name in critics}}}}}
    result = configure_planner(base, {}, "c01_ergo")["controller_server"]["ros__parameters"]
    assert result["general_goal_checker"] == {"xy_goal_tolerance": .25}
    assert result["FollowPath"]["vx_max"] == .2
    assert all(result["FollowPath"][name] == {"threshold_to_consider": .15, "cost_weight": 3.} for name in critics)
    assert configure_planner(base, {}, "baseline") == base


def test_stationary_mapping_changes_only_scan_admission():
    defaults = {"slam_toolbox": {"ros__parameters": {
        "minimum_travel_distance": .5, "minimum_travel_heading": .5, "min_pass_through": 2,
        "occupancy_threshold": .1, "minimum_time_interval": .5, "map_update_interval": 5.}}}
    original = deepcopy(defaults)
    result = configure_stationary_mapping(defaults)["slam_toolbox"]["ros__parameters"]
    assert result["minimum_travel_distance"] == result["minimum_travel_heading"] == 0.
    assert result["min_pass_through"] == 2 and result["occupancy_threshold"] == .1
    assert defaults == original


def test_c01_shadow_keeps_default_and_refuses_duplicate_id():
    base = {"planner_server": {"ros__parameters": {
        "planner_plugins": ["GridBased"], "GridBased": {"plugin": "original"},
    }}}
    p = configure_planner(base, {}, "c01_shadow")["planner_server"]["ros__parameters"]
    assert p["GridBased"] == {"plugin": "original"}
    assert p["planner_plugins"] == ["GridBased", "C01", "C01Manhattan"]
    assert p["C01"]["learned"] is True and p["C01Manhattan"]["learned"] is False
    assert base["planner_server"]["ros__parameters"]["planner_plugins"] == ["GridBased"]
    with pytest.raises(ValueError):
        configure_planner({"planner_server": {"ros__parameters": p}}, {}, "c01_shadow")
