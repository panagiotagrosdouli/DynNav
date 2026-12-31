from pathlib import Path
from xml.etree import ElementTree

from dynnav_nav2_benchmark.analysis import Pose2D, balanced_trial_order, load_suite
from dynnav_nav2_benchmark.configuration import (
    CORRELATED_HISTORY_PLANNER_IDS,
    HISTORY_PLANNER_IDS,
    PLANNER_IDS,
    freeze_global_costmap_for_planner_comparison,
    inject_correlated_history_planner_parameters,
    inject_history_planner_parameters,
    inject_planner_parameters,
    planner_parameter_overrides,
)
from dynnav_nav2_benchmark.dynamic_analysis import (
    SafeRegion,
    assess_recovery_reachability,
    load_dynamic_suite,
    planner_behavior_tree,
    reset_costmap_problem,
)
from dynnav_nav2_benchmark.history_execution import (
    classify_observed_cells,
    deterministic_event_draw,
    load_history_execution_suite,
    sampling_gap_can_hide_transition,
    trigger_decision,
)
from dynnav_nav2_benchmark.history_runtime import HistoryRuntimeState

PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def test_scenario_and_runtime_planner_contracts_match() -> None:
    suite = load_suite(PACKAGE_ROOT / "config" / "sandbox_static_queries.yaml")
    assert tuple(planner.planner_id for planner in suite.planners) == PLANNER_IDS
    configured = planner_parameter_overrides()
    for planner in suite.planners:
        if planner.family == "dynnav_ablation":
            assert configured[planner.planner_id]["risk_weight"] == planner.risk_weight
            assert configured[planner.planner_id]["irreversibility_weight"] == planner.irreversibility_weight


def test_complete_blocks_are_reproducible() -> None:
    schedule = balanced_trial_order(PLANNER_IDS, repetitions=10, seed=20260811)
    assert schedule == balanced_trial_order(PLANNER_IDS, repetitions=10, seed=20260811)
    assert all(set(block) == set(PLANNER_IDS) for block in schedule)
    for planner in PLANNER_IDS:
        position_counts = [
            sum(block[position] == planner for block in schedule) for position in range(len(PLANNER_IDS))
        ]
        assert max(position_counts) - min(position_counts) <= 1


def test_parameter_injection_preserves_unrelated_nav2_settings() -> None:
    base = {
        "planner_server": {
            "ros__parameters": {
                "expected_planner_frequency": 20.0,
                "planner_plugins": ["GridBased"],
                "GridBased": {"plugin": "default"},
            }
        }
    }
    merged = inject_planner_parameters(base)
    parameters = merged["planner_server"]["ros__parameters"]
    assert parameters["expected_planner_frequency"] == 20.0
    assert parameters["planner_plugins"] == list(PLANNER_IDS)
    assert "GridBased" not in parameters
    assert base["planner_server"]["ros__parameters"]["planner_plugins"] == ["GridBased"]


def test_history_parameter_injection_isolates_history_representation() -> None:
    base = {
        "planner_server": {
            "ros__parameters": {
                "expected_planner_frequency": 20.0,
                "planner_plugins": ["GridBased"],
                "GridBased": {"plugin": "default"},
            }
        }
    }
    merged = inject_history_planner_parameters(
        base,
        safe_cell=(160, 190),
        trigger=((174, 189), (175, 189)),
        closure_cell=(181, 191),
        closure_probability=0.8,
        recoverability_weight=4.0,
    )
    parameters = merged["planner_server"]["ros__parameters"]
    assert parameters["planner_plugins"] == list(HISTORY_PLANNER_IDS)
    shortest = parameters["DynNavShortest"]
    history = parameters["DynNavHistory"]
    assert shortest["plugin"] == history["plugin"] == "dynnav_nav2_cpp::DynNavGlobalPlanner"
    assert not shortest.get("history_aware", False)
    assert history["history_aware"] is True
    assert history["history_safe_cells"] == "160:190"
    assert history["history_hazards"] == "174:189>175:189@181:191@0.80000000000000004"
    assert history["history_recoverability_weight"] == 4.0
    assert parameters["expected_planner_frequency"] == 20.0



def test_frozen_global_costmap_removes_scan_history_from_planner_comparison() -> None:
    base = {
        "global_costmap": {
            "global_costmap": {
                "ros__parameters": {
                    "plugins": [
                        "static_layer",
                        "obstacle_layer",
                        "inflation_layer",
                    ],
                    "static_layer": {
                        "plugin": "nav2_costmap_2d::StaticLayer",
                    },
                    "obstacle_layer": {
                        "plugin": "nav2_costmap_2d::ObstacleLayer",
                    },
                    "inflation_layer": {
                        "plugin": "nav2_costmap_2d::InflationLayer",
                    },
                    "resolution": 0.05,
                }
            }
        },
        "local_costmap": {
            "local_costmap": {
                "ros__parameters": {
                    "plugins": ["voxel_layer", "inflation_layer"],
                }
            }
        },
    }

    frozen = freeze_global_costmap_for_planner_comparison(base)
    global_params = frozen["global_costmap"]["global_costmap"]["ros__parameters"]
    assert global_params["plugins"] == ["static_layer", "inflation_layer"]
    assert "obstacle_layer" not in global_params
    assert "voxel_layer" not in global_params
    assert global_params["resolution"] == 0.05
    assert global_params["static_layer"]["map_subscribe_transient_local"] is True

    assert frozen["local_costmap"] == base["local_costmap"]
    assert base["global_costmap"]["global_costmap"]["ros__parameters"]["plugins"] == [
        "static_layer",
        "obstacle_layer",
        "inflation_layer",
    ]


def test_correlated_history_parameter_injection_isolates_dependence_model() -> None:
    base = {
        "planner_server": {
            "ros__parameters": {
                "expected_planner_frequency": 20.0,
                "planner_plugins": ["GridBased"],
                "GridBased": {"plugin": "default"},
            }
        }
    }
    merged = inject_correlated_history_planner_parameters(
        base,
        safe_cell=(160, 190),
        hazards=(
            (((174, 189), (175, 189)), (181, 191), 0.5),
            (((175, 189), (176, 189)), (181, 187), 0.5),
        ),
        recoverability_weight=12.0,
        pairwise_joint_lower=0.0,
        pairwise_joint_upper=0.5,
    )
    parameters = merged["planner_server"]["ros__parameters"]
    assert parameters["planner_plugins"] == list(CORRELATED_HISTORY_PLANNER_IDS)

    shortest = parameters["DynNavShortest"]
    history = parameters["DynNavHistory"]
    robust = parameters["DynNavRobustHistory"]
    assert shortest["plugin"] == history["plugin"] == robust["plugin"]
    assert not shortest.get("history_aware", False)
    assert history["history_aware"] is True
    assert not history.get("history_robust_pairwise_dependence", False)
    assert robust["history_aware"] is True
    assert robust["history_robust_pairwise_dependence"] is True
    assert robust["history_pairwise_joint_lower"] == 0.0
    assert robust["history_pairwise_joint_upper"] == 0.5
    assert robust["history_hazards"] == (
        "174:189>175:189@181:191@0.5;"
        "175:189>176:189@181:187@0.5"
    )


def test_correlated_history_encodes_multi_cell_closure_footprints() -> None:
    base = {
        "planner_server": {
            "ros__parameters": {
                "planner_plugins": ["GridBased"],
                "GridBased": {"plugin": "default"},
            }
        }
    }
    merged = inject_correlated_history_planner_parameters(
        base,
        safe_cell=(1, 1),
        hazards=(
            (((2, 2), (3, 2)), ((4, 1), (4, 2), (4, 3)), 0.5),
            (((3, 2), (4, 2)), ((5, 1), (5, 2), (5, 3)), 0.5),
        ),
        recoverability_weight=12.0,
        pairwise_joint_lower=0.0,
        pairwise_joint_upper=0.5,
    )
    encoded = merged["planner_server"]["ros__parameters"]["DynNavRobustHistory"][
        "history_hazards"
    ]
    assert encoded == (
        "2:2>3:2@4:1+4:2+4:3@0.5;"
        "3:2>4:2@5:1+5:2+5:3@0.5"
    )


def test_dynamic_suite_uses_configured_planners_and_frozen_events() -> None:
    suite = load_dynamic_suite(PACKAGE_ROOT / "config" / "sandbox_dynamic_events.yaml")
    assert {planner.planner_id for planner in suite.planners} <= set(PLANNER_IDS)
    configured = planner_parameter_overrides()
    for planner in suite.planners:
        if planner.family == "dynnav_ablation":
            assert configured[planner.planner_id]["risk_weight"] == planner.risk_weight
            assert configured[planner.planner_id]["irreversibility_weight"] == planner.irreversibility_weight
    assert len(suite.scenarios) == 2
    assert all(scenario.event.trigger_elapsed_s > 0.0 for scenario in suite.scenarios)
    requirements = {
        scenario.name: scenario.event.require_forward_path_invalidation
        for scenario in suite.scenarios
    }
    assert requirements == {
        "return_gate_closure": False,
        "forward_closure_negative_control": True,
    }
    model = ElementTree.parse(PACKAGE_ROOT / "models" / "dynamic_blocker.sdf")
    size_text = model.findtext(".//collision/geometry/box/size")
    assert size_text is not None
    assert tuple(float(value) for value in size_text.split()) == (
        suite.blocker_size.x,
        suite.blocker_size.y,
        suite.blocker_size.z,
    )


def test_history_positive_control_uses_high_rate_tf_observation() -> None:
    suite = load_history_execution_suite(
        PACKAGE_ROOT / "config" / "sandbox_history_return_cut_positive_control.yaml"
    )
    assert suite.scenario.observation_frame == "base_link"
    assert suite.scenario.observation_poll_period_s == 0.01


def test_frozen_history_scenario_is_pre_outcome_and_cell_consistent() -> None:
    text = (PACKAGE_ROOT / "config" / "sandbox_history_triggered_events.yaml").read_text(encoding="utf-8")
    assert "(174,189) -> (175,189)" in text
    assert "closure_probability: 0.8" in text
    assert "DynNavHistory" in text


def test_execution_observations_never_interpolate_sampling_gaps() -> None:
    same = classify_observed_cells((174, 189), (174, 189))
    adjacent = classify_observed_cells((174, 189), (175, 189))
    diagonal = classify_observed_cells((174, 189), (175, 190))
    gap = classify_observed_cells((174, 189), (176, 189))
    assert same.kind == "same_cell" and same.transition is None
    assert adjacent.kind == "adjacent_transition"
    assert adjacent.transition == ((174, 189), (175, 189))
    assert diagonal.kind == "sampling_gap" and diagonal.transition is None
    assert gap.kind == "sampling_gap" and gap.transition is None


def test_sampling_gap_validity_is_specific_to_the_configured_trigger() -> None:
    trigger = ((174, 189), (175, 189))

    # A diagonal skip elsewhere is retained as a sampling gap but cannot hide
    # the configured directed trigger.
    assert not sampling_gap_can_hide_transition(
        (159, 189),
        (160, 190),
        trigger,
    )

    # A two-cell axial skip across the configured edge can hide the trigger and
    # must remain invalid rather than being interpolated.
    assert sampling_gap_can_hide_transition(
        (173, 189),
        (176, 189),
        trigger,
    )


def test_runtime_records_irrelevant_gaps_without_invalidating_trigger_label() -> None:
    trigger = ((174, 189), (175, 189))
    state = HistoryRuntimeState(
        trigger=trigger,
        latent_draw=0.2,
        closure_probability=0.8,
    )
    state.observe((159, 189))
    state.observe((160, 190))

    assert state.sampling_gaps == [((159, 189), (160, 190))]
    assert state.ambiguous_trigger_gaps == []
    assert state.observation_valid


def test_runtime_rejects_gap_that_can_hide_trigger() -> None:
    trigger = ((174, 189), (175, 189))
    state = HistoryRuntimeState(
        trigger=trigger,
        latent_draw=0.2,
        closure_probability=0.8,
    )
    state.observe((173, 189))
    state.observe((176, 189))

    assert state.ambiguous_trigger_gaps == [((173, 189), (176, 189))]
    assert not state.observation_valid


def test_trigger_requires_observed_directed_transition() -> None:
    trigger = ((174, 189), (175, 189))
    hit = trigger_decision(observed=trigger, trigger=trigger, latent_draw=0.2, closure_probability=0.8)
    reverse = trigger_decision(
        observed=((175, 189), (174, 189)),
        trigger=trigger,
        latent_draw=0.2,
        closure_probability=0.8,
    )
    no_closure = trigger_decision(observed=trigger, trigger=trigger, latent_draw=0.9, closure_probability=0.8)
    assert hit.event_should_apply
    assert hit.outcome == "closure_should_apply"
    assert not reverse.trigger_observed
    assert reverse.outcome == "trigger_avoided"
    assert no_closure.trigger_observed
    assert not no_closure.event_should_apply
    assert no_closure.outcome == "trigger_observed_no_closure"


def test_runtime_state_exposes_frozen_event_outcome() -> None:
    trigger = ((174, 189), (175, 189))
    state = HistoryRuntimeState(
        trigger=trigger,
        latent_draw=0.2,
        closure_probability=0.8,
    )
    assert state.closure_realized
    assert state.event_outcome == "trigger_avoided"

    state.observe(trigger[0])
    state.observe(trigger[1])
    assert state.trigger_observed
    assert state.closure_requested
    assert state.event_outcome == "closure_should_apply"


def test_runtime_state_reports_observed_trigger_without_closure() -> None:
    trigger = ((174, 189), (175, 189))
    state = HistoryRuntimeState(
        trigger=trigger,
        latent_draw=0.9,
        closure_probability=0.8,
    )
    state.observe(trigger[0])
    state.observe(trigger[1])
    assert not state.closure_realized
    assert state.trigger_observed
    assert not state.closure_requested
    assert state.event_outcome == "trigger_observed_no_closure"


def test_common_random_draw_is_planner_independent() -> None:
    first = deterministic_event_draw(20260914, "return_gate", 3, "return_gate_0")
    second = deterministic_event_draw(20260914, "return_gate", 3, "return_gate_0")
    other_repetition = deterministic_event_draw(20260914, "return_gate", 4, "return_gate_0")
    assert first == second
    assert first != other_repetition


def test_recovery_oracle_rejects_sealed_safe_region() -> None:
    costs = [0] * 25
    for y in range(5):
        costs[y * 5 + 2] = 254
    result = assess_recovery_reachability(
        costs=costs,
        width=5,
        height=5,
        resolution=1.0,
        origin_x=0.0,
        origin_y=0.0,
        start=Pose2D(0.5, 2.5),
        safe_region=SafeRegion(Pose2D(4.5, 2.5), radius_m=0.49),
        budget_m=10.0,
    )
    assert not result.reachable
    assert result.reason == "no_recovery_path"


def test_dynamic_behavior_tree_pins_planner_id() -> None:
    tree = planner_behavior_tree("DynNavJoint")
    assert 'planner_id="DynNavJoint"' in tree


def test_trial_starts_only_on_a_clean_reset_costmap() -> None:
    def problem(marked=(), goal=(8.5, 8.5), cells=4, limit=None):
        costs = [0] * 100
        for column, row in marked:
            costs[row * 10 + column] = 254
        return reset_costmap_problem(
            costs=costs, width=10, height=10, resolution=1.0, origin_x=0.0, origin_y=0.0,
            start=Pose2D(1.5, 1.5), goal=Pose2D(*goal), footprint_cells=cells, footprint_limit=limit,
        )

    assert problem() is None
    assert problem([(2, 7)], cells=6, limit=6) is None
    assert problem([(1, 1)]) == "start is not free in the global costmap"
    assert problem([(8, 8)]) == "goal is not free in the global costmap"
    assert problem(goal=(20.0, 1.0)) == "goal is outside the global costmap"
    assert problem(cells=7, limit=6).startswith("blocker footprint still has 7")
