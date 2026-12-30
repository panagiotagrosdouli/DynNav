from pathlib import Path

import pytest

from dynnav_nav2_benchmark.joint_pilot_config import compile_model, inject_parameters, load_pilot


def test_pilot_configuration_uses_canonical_joint_model():
    path = Path(__file__).resolve().parents[1] / "config/sandbox_correlated_two_event_pilot.yaml"
    p = load_pilot(path)
    model, names, safe = compile_model(p, -10, -10, .05, 400, 400)
    assert model.triggers[0].transition == ((163, 189), (164, 189))
    assert model.triggers[1].transition == ((174, 189), (175, 189))
    assert model.marginals() == {c: .5 for c in names.values()}
    assert model.sample(.5).closed_cells == frozenset(names.values())
    base = {"planner_server": {"ros__parameters": {"GridBased": {"plugin": "old"}}}}
    result = inject_parameters(base, model, safe, 8.)
    assert "GridBased" in base["planner_server"]["ros__parameters"]
    params = result["planner_server"]["ros__parameters"]
    a, b = params["DynNavIndependent"], params["DynNavCorrelated"]
    assert a["history_hazards"] == b["history_hazards"]
    assert a["history_joint_outcomes"] == ""
    assert b["history_joint_outcomes"].startswith("none@0.5;")
    assert not a["allow_unknown"] and not b["allow_unknown"]


def test_pilot_rejects_marginal_mismatch():
    path = Path(__file__).resolve().parents[1] / "config/sandbox_correlated_two_event_pilot.yaml"
    p = load_pilot(path)
    p["events"][0]["marginal"] = .9
    with pytest.raises(ValueError, match="marginal"):
        compile_model(p, -10, -10, .05, 400, 400)


def nav2_params(marking=2.5):
    return {"planner_server": {"ros__parameters": {"GridBased": {"plugin": "old"}}},
            "global_costmap": {"global_costmap": {"ros__parameters": {"obstacle_layer": {
                "scan": {"raytrace_max_range": 3., "obstacle_max_range": marking}}}}}}


def test_second_protocol_differs_only_in_observation_rules():
    folder = Path(__file__).resolve().parents[1] / "config"
    first = load_pilot(folder / "sandbox_correlated_two_event_pilot.yaml")
    second = load_pilot(folder / "sandbox_correlated_two_event_pilot_v2.yaml")
    changed = {k for k in second if k not in first or first[k] != second[k]}
    assert changed == {"corner_crossing_max_speed_mps", "global_raytrace_max_range_m", "blocker_minimum_cost",
                       "minimum_lethal_cell_increase", "protocol_notes"}
    assert first.keys() <= second.keys()


def test_second_protocol_never_clears_beyond_the_marking_range():
    folder = Path(__file__).resolve().parents[1] / "config"
    for name, expected in (("", 3.), ("_v2", 2.4)):
        p = load_pilot(folder / f"sandbox_correlated_two_event_pilot{name}.yaml")
        model, _, safe = compile_model(p, -10, -10, .05, 400, 400)
        result = inject_parameters(nav2_params(), model, safe, 8., scenario=p)
        scan = result["global_costmap"]["global_costmap"]["ros__parameters"]["obstacle_layer"]["scan"]
        assert scan["raytrace_max_range"] == expected
    with pytest.raises(ValueError, match="marking range"):
        inject_parameters(nav2_params(marking=2.4), model, safe, 8., scenario=p)
