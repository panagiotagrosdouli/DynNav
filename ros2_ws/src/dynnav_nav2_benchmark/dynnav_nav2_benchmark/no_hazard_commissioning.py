"""No-hazard commissioning: real NavigateToPose, never a planning-only proxy."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import rclpy
import yaml
from nav2_simple_commander.robot_navigator import BasicNavigator
from rclpy.time import Time
from ros_gz_interfaces.srv import SetEntityPose
from tf2_ros import Buffer, TransformException, TransformListener

from dynnav_nav2_benchmark.analysis import Pose2D, balanced_trial_order
from dynnav_nav2_benchmark.dynamic_analysis import Pose3D
from dynnav_nav2_benchmark.dynamic_runner import (
    _atomic_json,
    _pose_message,
    _result_details,
    _set_entity_pose,
    _wait_after_cancel,
    _wait_for_service,
    _write_behavior_trees,
)
from dynnav_nav2_benchmark.reset_settling import ResetSettlingGate


def pose(raw):
    return Pose2D(float(raw["x"]), float(raw["y"]), float(raw.get("yaw", 0.)))


def observe(buffer, p):
    tf = buffer.lookup_transform(p["frame_id"], p["observation_frame"], Time())
    t = tf.transform.translation
    stamp = tf.header.stamp
    return float(t.x), float(t.y), int(stamp.sec)*10**9+int(stamp.nanosec)


def settle(nav, buffer, p, reset_stamp):
    start = pose(p["start"])
    gate = ResetSettlingGate(start.x, start.y, p["reset_tolerance_m"], reset_stamp,
                            stable_duration_ns=int(p["settling_duration_s"]*1e9),
                            max_motion_m=p["settling_radius_m"], max_age_ns=int(p["tf_max_age_s"]*1e9))
    deadline = time.monotonic()+20.
    while time.monotonic() < deadline:
        rclpy.spin_once(nav, timeout_sec=.03)
        try:
            x,y,stamp = observe(buffer,p)
        except TransformException:
            continue
        if gate.observe(x,y,stamp,nav.get_clock().now().nanoseconds):
            return x,y,stamp
    raise RuntimeError("fresh stationary reset pose not observed")


def trial(nav, buffer, set_pose, p, query, planner, repetition, bt):
    start,goal = pose(p["start"]),pose(query["goal"])
    row = {"query":query["id"],"planner":planner,"repetition":repetition,
           "navigation_success":False,"action_success":False,"valid_trial":False,
           "invalid_reason":None,"tf_samples":0,"tf_lookup_failures":0,"stale_samples":0,
           "preflight_path_poses":None,"goal_error_m":None,"observed_distance_m":0.,
           "terminal_reason":None,"trace":[]}
    running = False
    try:
        _set_entity_pose(nav,set_pose,p["robot_entity"],Pose3D(start.x,start.y,.01,start.yaw))
        stamp = nav.get_clock().now().nanoseconds
        nav.setInitialPose(_pose_message(nav,start,p["frame_id"]))
        nav.clearAllCostmaps()
        settle(nav,buffer,p,stamp)
        plan = nav.getPath(_pose_message(nav,start,p["frame_id"]),
                           _pose_message(nav,goal,p["frame_id"]),planner_id=planner,use_start=True)
        row["preflight_path_poses"] = len(plan.poses) if plan is not None else 0
        # A failed preflight is diagnostic; still issue the real navigation action.
        x,y,last_stamp = settle(nav,buffer,p,stamp)
        row["trace"].append([last_stamp,x,y])
        row["tf_samples"] = 1
        last = (x,y)
        nav.feedback = None
        accepted = nav.goToPose(_pose_message(nav,goal,p["frame_id"]),behavior_tree=str(bt))
        if not accepted:
            raise RuntimeError("NavigateToPose goal rejected")
        running = True
        t0 = time.monotonic()
        while nav.result_future is not None and not nav.result_future.done():
            rclpy.spin_once(nav,timeout_sec=.01)
            if time.monotonic()-t0 >= p["wall_timeout_s"]:
                row["terminal_reason"] = "wall_timeout"
                break
            feedback = nav.getFeedback()
            if feedback is not None:
                elapsed = feedback.navigation_time.sec+feedback.navigation_time.nanosec/1e9
                if elapsed >= p["execution_timeout_s"]:
                    row["terminal_reason"] = "simulation_timeout"
                    break
            try:
                x,y,current_stamp = observe(buffer,p)
            except TransformException:
                row["tf_lookup_failures"] += 1
                continue
            age = nav.get_clock().now().nanoseconds-current_stamp
            if current_stamp <= last_stamp or not 0 <= age <= p["tf_max_age_s"]*1e9:
                row["stale_samples"] += 1
                continue
            row["tf_samples"] += 1
            row["observed_distance_m"] += math.hypot(x-last[0],y-last[1])
            last = (x,y)
            last_stamp = current_stamp
            # Keep sampled trace, with all fresh sample count/distance separately.
            if row["tf_samples"] % 10 == 0:
                row["trace"].append([current_stamp,x,y])
        if row["terminal_reason"] is not None:
            nav.cancelTask()
            _wait_after_cancel(nav)
        if nav.result_future is None or not nav.result_future.done():
            raise RuntimeError("navigation action did not terminate")
        running = False
        success,code,message = _result_details(nav)
        row.update(action_success=success,action_status=int(nav.result_future.result().status),
                   navigation_error_code=code,navigation_error_message=message,
                   wall_duration_s=time.monotonic()-t0)
        # Fresh terminal pose, independent of action success. No interpolation.
        deadline = time.monotonic()+5.
        terminal = None
        while time.monotonic()<deadline:
            rclpy.spin_once(nav,timeout_sec=.05)
            try:
                x,y,current_stamp = observe(buffer,p)
            except TransformException:
                continue
            age = nav.get_clock().now().nanoseconds-current_stamp
            if current_stamp>last_stamp and 0<=age<=p["tf_max_age_s"]*1e9:
                terminal = (x,y,current_stamp)
                break
        if terminal is None:
            raise RuntimeError("fresh terminal TF unavailable")
        x,y,current_stamp = terminal
        row["trace"].append([current_stamp,x,y])
        row["goal_error_m"] = math.hypot(x-goal.x,y-goal.y)
        row["valid_trial"] = True
        row["navigation_success"] = bool(success and row["goal_error_m"]<=p["goal_tolerance_m"])
        row["terminal_reason"] = row["terminal_reason"] or (
            "goal_reached" if row["navigation_success"] else "action_failed_or_goal_error")
    except Exception as exc:
        row["invalid_reason"] = f"{type(exc).__name__}:{exc}"
    finally:
        if running:
            nav.cancelTask()
            _wait_after_cancel(nav)
    return row


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args,ros_args=parser.parse_known_args(argv)
    p=yaml.safe_load(args.scenario.read_text())
    args.output.mkdir(parents=True,exist_ok=True)
    rclpy.init(args=ros_args)
    nav=BasicNavigator(node_name="dynnav_no_hazard_commissioning")
    buffer=Buffer(node=nav)
    listener=TransformListener(buffer,nav,spin_thread=False)
    set_pose=nav.create_client(SetEntityPose,f"/world/{p['world_name']}/set_pose")
    trials=[]
    payload={"schema_version":1,"evidence_class":"no_hazard_gazebo_commissioning",
             "scenario_sha256":hashlib.sha256(args.scenario.read_bytes()).hexdigest(),
             "physical_robot_trials":0,"blockers_spawned":0,"trials":trials}
    try:
        _wait_for_service(set_pose,"set pose")
        nav.setInitialPose(_pose_message(nav,pose(p["start"]),p["frame_id"]))
        nav.waitUntilNav2Active()
        trees=_write_behavior_trees(args.output,tuple(p["planners"]))
        for index,query in enumerate(p["queries"]):
            for rep,order in enumerate(balanced_trial_order(tuple(p["planners"]),p["repetitions"],p["seed"]+index)):
                for planner in order:
                    row=trial(nav,buffer,set_pose,p,query,planner,rep,trees[planner])
                    trials.append(row)
                    _atomic_json(args.output/"results.json",payload)
                    # Chunk trace records to survive log size limits.
                    print("COMMISSION_ROW "+json.dumps({k:v for k,v in row.items() if k!="trace"}),flush=True)
                    for i in range(0,len(row["trace"]),40):
                        print("COMMISSION_TRACE "+json.dumps([query["id"],planner,rep,i,row["trace"][i:i+40]]),
                              flush=True)
        return 0 if all(r["valid_trial"] and r["navigation_success"] for r in trials) else 2
    finally:
        del listener
        nav.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    raise SystemExit(main())
