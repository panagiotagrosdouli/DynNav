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
