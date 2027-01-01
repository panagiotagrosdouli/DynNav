"""ROS runner for frozen action-triggered history trials."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import rclpy
from nav2_simple_commander.robot_navigator import BasicNavigator
from rclpy.time import Time
from rclpy.utilities import remove_ros_args
from ros_gz_interfaces.srv import SetEntityPose, SpawnEntity
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

from dynnav_nav2_benchmark.analysis import Pose2D, balanced_trial_order
from dynnav_nav2_benchmark.correlated_history_execution import with_blocker
from dynnav_nav2_benchmark.dynamic_analysis import (
    Pose3D,
    assess_recovery_reachability,
)
from dynnav_nav2_benchmark.dynamic_runner import (
    _pose_message,
    _result_details,
    _set_entity_pose,
    _spawn_blocker,
    _wait_after_cancel,
    _wait_for_service,
    _write_behavior_trees,
)
from dynnav_nav2_benchmark.history_execution import (
    deterministic_event_draw,
    load_history_execution_suite,
    transition_from_world_trigger,
    world_to_cell,
)
from dynnav_nav2_benchmark.history_runtime import HistoryRuntimeState


def _trial(
    navigator,
    set_pose_client,
    suite,
    planner_id,
    repetition,
    order_index,
    bt,
    reset_s,
    tf_buffer,
):
    scenario = suite.scenario
    _set_entity_pose(
        navigator,
        set_pose_client,
        suite.blocker_entity,
        suite.blocker_parking_pose,
    )
    _set_entity_pose(
        navigator,
        set_pose_client,
        suite.robot_entity,
        Pose3D(scenario.start.x, scenario.start.y, 0.01, scenario.start.yaw),
    )
    navigator.setInitialPose(
        _pose_message(navigator, scenario.start, scenario.frame_id)
    )
    navigator.clearAllCostmaps()
    time.sleep(reset_s)
    costmap = navigator.getGlobalCostmap()
    meta = costmap.metadata
    origin_x = float(meta.origin.position.x)
    origin_y = float(meta.origin.position.y)
    resolution = float(meta.resolution)
    trigger = transition_from_world_trigger(
        scenario.trigger,
        origin_x=origin_x,
        origin_y=origin_y,
        resolution=resolution,
    )
    latent = deterministic_event_draw(
        suite.seed,
        scenario.name,
        repetition,
        scenario.trigger.hazard_id,
    )
    state = HistoryRuntimeState(
        trigger,
        latent,
        scenario.trigger.closure_probability,
    )
    publisher = navigator.create_publisher(
        String,
        "dynnav/executed_transition",
        10,
    )
    reset_publisher = navigator.create_publisher(
        String,
        "dynnav/reset_history",
        10,
    )
    reset_deadline = time.monotonic() + 2.0
    while (
        reset_publisher.get_subscription_count() < 1
        and time.monotonic() < reset_deadline
    ):
        rclpy.spin_once(navigator, timeout_sec=0.05)
    if reset_publisher.get_subscription_count() < 1:
        navigator.destroy_publisher(publisher)
        navigator.destroy_publisher(reset_publisher)
        return {
            "planner_id": planner_id,
            "repetition": repetition,
            "order_index": order_index,
            "valid_trial": False,
            "invalid_reason": "history_reset_subscriber_unavailable",
        }
    reset_publisher.publish(
        String(data=f"trial={repetition} planner={planner_id}")
    )
    rclpy.spin_once(navigator, timeout_sec=0.1)
    time.sleep(0.1)
    navigator.feedback = None
    accepted = navigator.goToPose(
        _pose_message(navigator, scenario.goal, scenario.frame_id),
        behavior_tree=str(bt),
    )
    if not accepted:
        navigator.destroy_publisher(publisher)
        navigator.destroy_publisher(reset_publisher)
        return {
            "planner_id": planner_id,
            "repetition": repetition,
            "order_index": order_index,
            "valid_trial": False,
            "invalid_reason": "navigation_goal_rejected",
        }

    start_wall = time.monotonic()
    closure_applied = False
    injection_error = None
    injection_clearance_m = None
    maximum_pending_clearance_m = None
    last_feedback = None
    last_execution_pose = None
    execution_observation_count = 0
    execution_transform_failures = 0
    while navigator.result_future is not None and not navigator.result_future.done():
        rclpy.spin_once(
            navigator,
            timeout_sec=scenario.observation_poll_period_s,
        )

        try:
            transform = tf_buffer.lookup_transform(
                scenario.frame_id,
                scenario.observation_frame,
                Time(),
            )
        except TransformException:
            execution_transform_failures += 1
        else:
            translation = transform.transform.translation
            current_pose = Pose2D(
                float(translation.x),
                float(translation.y),
            )
            last_execution_pose = current_pose
            execution_observation_count += 1
            cell = world_to_cell(
                current_pose,
                origin_x=origin_x,
                origin_y=origin_y,
                resolution=resolution,
            )
            text = state.observe(cell)
            if text is not None and planner_id == "DynNavHistory":
                publisher.publish(String(data=text))
            if state.closure_requested and not closure_applied:
                clearance = math.hypot(
                    current_pose.x - scenario.blocker_pose.x,
                    current_pose.y - scenario.blocker_pose.y,
                )
                maximum_pending_clearance_m = max(
                    clearance,
                    maximum_pending_clearance_m or 0.0,
                )
                if clearance >= scenario.minimum_injection_clearance_m:
                    try:
                        _set_entity_pose(
                            navigator,
                            set_pose_client,
                            suite.blocker_entity,
                            scenario.blocker_pose,
                        )
                    except Exception as exc:
                        injection_error = (
                            "event_injection_failed:"
                            f"{type(exc).__name__}:{exc}"
                        )
                    else:
                        closure_applied = True
                        injection_clearance_m = clearance

        feedback = navigator.getFeedback()
        if feedback is not None:
            last_feedback = feedback
            nav_s = float(feedback.navigation_time.sec) + (
                float(feedback.navigation_time.nanosec) / 1e9
            )
            if nav_s >= scenario.execution_timeout_s:
                navigator.cancelTask()
                _wait_after_cancel(navigator)
                break

        if injection_error is not None:
            navigator.cancelTask()
            _wait_after_cancel(navigator)
            break
        if time.monotonic() - start_wall >= scenario.wall_timeout_s:
            navigator.cancelTask()
            _wait_after_cancel(navigator)
            break

    success, error_code, error_message = _result_details(navigator)
    recovery = None
    sensed_recovery = None
    current = last_execution_pose
    if current is None and last_feedback is not None:
        pose = last_feedback.current_pose.pose.position
        current = Pose2D(float(pose.x), float(pose.y))
    if current is not None:
        cm = navigator.getGlobalCostmap()
        md = cm.metadata
        geometry = {
            "width": int(md.size_x),
            "height": int(md.size_y),
            "resolution": float(md.resolution),
            "origin_x": float(md.origin.position.x),
            "origin_y": float(md.origin.position.y),
        }
        task = {
            "start": current,
            "safe_region": scenario.safe_region,
            "budget_m": scenario.recovery_budget_m,
        }
        sensed_recovery = assess_recovery_reachability(
            costs=cm.data, **geometry, **task
        ).to_dict()
        # The sensed costmap often no longer contains the blocker once the robot
        # is at the goal, and then reports a return through it. Add its known
        # footprint, and keep the sensed result separately.
        costs = (
            with_blocker(
                cm.data,
                center=scenario.blocker_pose,
                size_xy=(suite.blocker_size[0], suite.blocker_size[1]),
                **geometry,
            )
            if closure_applied
            else cm.data
        )
        recovery = assess_recovery_reachability(
            costs=costs, **geometry, **task
        ).to_dict()
    navigator.destroy_publisher(publisher)
    navigator.destroy_publisher(reset_publisher)
    if execution_observation_count == 0 and injection_error is None:
        injection_error = "execution_pose_unavailable"
    if (
        injection_error is None
        and state.closure_requested
        and not closure_applied
    ):
        injection_error = "closure_not_safely_applied"
    valid = state.observation_valid and injection_error is None
    recovery_feasible = (
        None if recovery is None else bool(recovery["within_budget"])
    )
    return {
        "planner_id": planner_id,
        "repetition": repetition,
        "order_index": order_index,
        "valid_trial": valid,
        "invalid_reason": injection_error
        or (
            "trigger_ambiguous_sampling_gap"
            if not state.observation_valid
            else None
        ),
        "navigation_success": success,
        "result_error_code": error_code,
        "result_error_message": error_message,
        "latent_draw": latent,
        "closure_probability": scenario.trigger.closure_probability,
        "trigger_observed": state.trigger_observed,
        "closure_realized": state.closure_realized,
        "closure_applied": closure_applied,
        "injection_clearance_m": injection_clearance_m,
        "maximum_pending_clearance_m": maximum_pending_clearance_m,
        "event_outcome": state.event_outcome,
        "execution_observation_source": (
            f"tf:{scenario.frame_id}->{scenario.observation_frame}"
        ),
        "execution_observation_count": execution_observation_count,
        "execution_transform_failures": execution_transform_failures,
        "observation_poll_period_s": scenario.observation_poll_period_s,
        "accepted_transitions": state.accepted_transitions,
        "sampling_gaps": state.sampling_gaps,
        "ambiguous_trigger_gaps": state.ambiguous_trigger_gaps,
        "recovery_assessment": recovery,
        "sensed_recovery_assessment": sensed_recovery,
        "recovery_feasible": recovery_feasible,
        "operational_irreversible_failure": bool(
            valid
            and not success
            and closure_applied
            and recovery_feasible is False
        ),
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--blocker-sdf", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--reset-settle-s", type=float, default=2.0)
    raw_argv = sys.argv if argv is None else argv
    return parser.parse_args(remove_ros_args(args=raw_argv)[1:])


def main(argv: list[str] | None = None) -> int:
    raw_argv = sys.argv if argv is None else [sys.argv[0], *argv]
    args = _parse_args(raw_argv)
    suite = load_history_execution_suite(args.scenario)
    args.output.mkdir(parents=True, exist_ok=True)
    rclpy.init(args=raw_argv)
    nav = BasicNavigator(node_name="dynnav_history_execution_benchmark")
    tf_buffer = Buffer(node=nav)
    tf_listener = TransformListener(tf_buffer, nav, spin_thread=False)
    spawn = nav.create_client(
        SpawnEntity,
        f"/world/{suite.world_name}/create",
    )
    set_pose = nav.create_client(
        SetEntityPose,
        f"/world/{suite.world_name}/set_pose",
    )
    try:
        _wait_for_service(spawn, "spawn blocker")
        _wait_for_service(set_pose, "set entity pose")
        try:
            _spawn_blocker(nav, spawn, suite, args.blocker_sdf)
        except RuntimeError:
            pass
        nav.waitUntilNav2Active()
        bts = _write_behavior_trees(args.output, suite.planner_ids)
        schedule = balanced_trial_order(
            suite.planner_ids,
            args.repetitions,
            suite.seed,
        )
        trials = []
        for repetition, block in enumerate(schedule):
            for order_index, planner_id in enumerate(block):
                trials.append(
                    _trial(
                        nav,
                        set_pose,
                        suite,
                        planner_id,
                        repetition,
                        order_index,
                        bts[planner_id],
                        args.reset_settle_s,
                        tf_buffer,
                    )
                )
        payload = {
            "schema_version": 1,
            "seed": suite.seed,
            "trials": trials,
        }
        (args.output / "results.json").write_text(
            json.dumps(payload, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return 0 if all(item["valid_trial"] for item in trials) else 2
    finally:
        del tf_listener
        nav.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
