from copy import deepcopy
import pytest
from dynnav_bringup.planner_config import configure_planner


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
    }}, "controller_server": {"preserved": True}}
    original = deepcopy(base)
    output = configure_planner(base, {}, mode)
    p = output["planner_server"]["ros__parameters"]
    assert p["planner_plugins"] == ["GridBased"]
    assert p["GridBased"] == {"plugin": "dynnav_nav2_cpp::C01ErgoPlanner", "learned": learned}
    assert output["controller_server"] == base["controller_server"]
    assert base == original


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
