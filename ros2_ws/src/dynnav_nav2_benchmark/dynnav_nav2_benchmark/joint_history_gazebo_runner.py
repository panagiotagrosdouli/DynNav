"""Exploratory paired multi-event Gazebo/Nav2 execution, not a safety claim."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from pathlib import Path
from types import SimpleNamespace

import rclpy
from nav2_simple_commander.robot_navigator import BasicNavigator
from rclpy.duration import Duration
from rclpy.time import Time
from ros_gz_interfaces.srv import SetEntityPose, SpawnEntity
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

from dynnav_nav2_benchmark.analysis import Pose2D, balanced_trial_order
from dynnav_nav2_benchmark.dynamic_analysis import (
    BoxSize,
    Pose3D,
    SafeRegion,
    assess_recovery_reachability,
    count_costs_in_oriented_box,
)
from dynnav_nav2_benchmark.dynamic_runner import (
    _atomic_json,
    _pose_message,
    _result_details,
    _set_entity_pose,
    _spawn_blocker,
    _wait_after_cancel,
    _wait_for_service,
    _write_behavior_trees,
)
from dynnav_nav2_benchmark.history_execution import world_to_cell
from dynnav_nav2_benchmark.joint_history_runtime import (
    JointRuntime,
    compile_model,
    load_pilot,
    paired_draw,
    sample_outcome,
)


def pose2(raw):
    return Pose2D(float(raw["x"]),float(raw["y"]),float(raw.get("yaw",0.)))


def pose3(raw):
    return Pose3D(float(raw["x"]),float(raw["y"]),float(raw["z"]),float(raw.get("yaw",0.)))


def geometry(costmap):
    md=costmap.metadata
    return (float(md.origin.position.x),float(md.origin.position.y),
            float(md.resolution),int(md.size_x),int(md.size_y))


def same_geometry(actual,expected):
    # Costmap resolution is serialized as float32; do not mistake normal
    # representation rounding for changed map geometry.
    return actual[3:]==expected[3:] and all(
        math.isclose(a,b,rel_tol=0.,abs_tol=1e-8)
        for a,b in zip(actual[:3],expected[:3],strict=True))


def observation(buffer,p):
    transform=buffer.lookup_transform(p["frame_id"],p["observation_frame"],Time())
    t=transform.transform.translation
    stamp=transform.header.stamp
    return Pose2D(float(t.x),float(t.y)),int(stamp.sec)*10**9+int(stamp.nanosec)


def footprint_count(cm, center, size):
    ox,oy,res,w,h=geometry(cm)
    # Unknown (255) is not evidence that a physical obstacle was observed.
    costs=[0 if v==255 else v for v in cm.data]
    return count_costs_in_oriented_box(costs=costs,width=w,height=h,resolution=res,
                                       origin_x=ox,origin_y=oy,center=center,size=size)


def observe_reset(nav,buffer,p,deadline):
    start=pose2(p["start"])
    while time.monotonic()<deadline:
        rclpy.spin_once(nav,timeout_sec=.05)
        try:
            actual,stamp=observation(buffer,p)
        except TransformException:
            continue
        if stamp>0 and math.hypot(actual.x-start.x,actual.y-start.y)<=p["reset_pose_tolerance_m"]:
            return actual,stamp
    raise RuntimeError("reset pose not observed")


def trial(nav,buffer,set_pose,p,planner,rep,bt,expected_geometry,draw,latent):
    events,outcomes,_=compile_model(p,*expected_geometry)
    if latent!=sample_outcome(events,outcomes,draw):
        raise ValueError("latent law mismatch")
    raw={e["id"]:e for e in p["events"]}
    state=JointRuntime(events,latent)
    start=pose2(p["start"])
    goal=pose2(p["goal"])
    size=BoxSize(**{k:float(v)+2*p["observation_margin_m"] if k in ("x","y") else float(v)
                   for k,v in p["blocker_size"].items()})
    for e in events:
        _set_entity_pose(nav,set_pose,e.entity,pose3(raw[e.name]["parking"]))
    _set_entity_pose(nav,set_pose,p["robot_entity"],Pose3D(start.x,start.y,.01,start.yaw))
    nav.setInitialPose(_pose_message(nav,start,p["frame_id"]))
    nav.clearAllCostmaps()
    time.sleep(p["observation_settle_s"])
    current,stamp=observe_reset(nav,buffer,p,time.monotonic()+15.)
    baseline=nav.getGlobalCostmap()
    if not same_geometry(geometry(baseline),expected_geometry):
        raise RuntimeError("costmap geometry differs from frozen launch geometry")
    counts={e.name:footprint_count(baseline,pose3(raw[e.name]["closure"]),size) for e in events}
    post_counts={}
    injection={}
    initial_cell=world_to_cell(current,origin_x=expected_geometry[0],
                               origin_y=expected_geometry[1],resolution=expected_geometry[2])
    if not (0<=initial_cell[0]<expected_geometry[3] and 0<=initial_cell[1]<expected_geometry[4]):
        raise RuntimeError("reset cell outside map")
    state.observe(initial_cell,stamp)
    publisher=nav.create_publisher(String,"dynnav/executed_transition",50)
    reset=nav.create_publisher(String,"dynnav/reset_history",10)
    failure=None
    transform_failures=0
    success=False
    code=None
    message=""
    running=False
    t0=time.monotonic()
    try:
        deadline=time.monotonic()+10.
        while (reset.get_subscription_count()<2 or publisher.get_subscription_count()<2) and time.monotonic()<deadline:
            rclpy.spin_once(nav,timeout_sec=.05)
        if reset.get_subscription_count()<2 or publisher.get_subscription_count()<2:
            raise RuntimeError("history subscribers unavailable")
        reset.publish(String(data=f"paired pilot {rep} {planner}"))
        if not reset.wait_for_all_acked(Duration(seconds=3.)):
            raise RuntimeError("reset DDS acknowledgement missing")
        time.sleep(.5)
        nav.feedback=None
        accepted=nav.goToPose(_pose_message(nav,goal,p["frame_id"]),behavior_tree=str(bt))
        if not accepted:
            raise RuntimeError("navigation goal rejected")
        running=True
        t0=time.monotonic()
        while nav.result_future is not None and not nav.result_future.done():
            rclpy.spin_once(nav,timeout_sec=p["observation_poll_period_s"])
            if time.monotonic()-t0>=p["wall_timeout_s"]:
                failure="navigation_wall_timeout"
                break
            try:
                current,stamp=observation(buffer,p)
            except TransformException:
                transform_failures+=1
                continue
            cell=world_to_cell(current,origin_x=expected_geometry[0],
                               origin_y=expected_geometry[1],resolution=expected_geometry[2])
            if not (0<=cell[0]<expected_geometry[3] and 0<=cell[1]<expected_geometry[4]):
                failure="observed_cell_outside_map"
                break
            fresh=state.last_stamp_ns is None or stamp>state.last_stamp_ns
            transition=state.observe(cell,stamp)
            if state.gaps:
                failure="nonadjacent_observation_gap"
                break
            if transition is not None:
                publisher.publish(String(data=transition))
            # The pose used for injection must be freshly accepted, not a
            # stale transform cached by TF. Check clearance independently.
            if fresh and 0 <= nav.get_clock().now().nanoseconds-stamp <= 250_000_000:
                for e in events:
                    if e.name not in state.pending:
                        continue
                    target=pose3(raw[e.name]["closure"])
                    clearance=math.hypot(current.x-target.x,current.y-target.y)
                    if clearance>=p["minimum_injection_clearance_m"]:
                        _set_entity_pose(nav,set_pose,e.entity,target)
                        state.acknowledge(e.name)
                        injection[e.name]={"stamp_ns":stamp,"clearance_m":clearance}
                        break  # reacquire pose before any second injection
            feedback=nav.getFeedback()
            if feedback is not None:
                elapsed=feedback.navigation_time.sec+feedback.navigation_time.nanosec/1e9
                if elapsed>=p["execution_timeout_s"]:
                    failure="navigation_sim_timeout"
                    break
            if time.monotonic()-t0>=p["wall_timeout_s"]:
                failure="navigation_wall_timeout"
                break
        if failure is not None:
            nav.cancelTask()
            _wait_after_cancel(nav)
        running=False
        success,code,message=_result_details(nav)
    except Exception as exc:
        failure=f"{type(exc).__name__}:{exc}"
    finally:
        if running:
            nav.cancelTask()
            _wait_after_cancel(nav)
        nav.destroy_publisher(publisher)
        nav.destroy_publisher(reset)
    # Confirm actual costmap response independently of service acknowledgement.
    # This is not a measured physical return drive.
    time.sleep(p["observation_settle_s"])
    final=nav.getGlobalCostmap()
    if not same_geometry(geometry(final),expected_geometry):
        failure=failure or "final_costmap_geometry_changed"
    else:
        for e in events:
            post_counts[e.name]=footprint_count(final,pose3(raw[e.name]["closure"]),size)
            if e.name in state.applied and post_counts[e.name]-counts[e.name]>=p["minimum_lethal_cell_increase"]:
                state.confirm_costmap(e.name)
    try:
        current,_=observation(buffer,p)
        ox,oy,res,w,h=geometry(final)
        recovery=assess_recovery_reachability(costs=final.data,width=w,height=h,
            resolution=res,origin_x=ox,origin_y=oy,start=current,
            safe_region=SafeRegion(pose2(p["safe_region"]["center"]),p["safe_region"]["radius_m"]),
            budget_m=p["recovery_budget_m"]).to_dict()
    except TransformException:
        recovery=None
        failure=failure or "terminal_pose_unavailable"
    if state.accepted_samples<2:
        failure=failure or "insufficient_fresh_tf_samples"
    if state.pending:
        failure=failure or "required_closure_not_applied"
    if state.applied!=state.observed:
        failure=failure or "applied_closure_not_observed"
    valid=failure is None and state.valid and recovery is not None
    return {"planner":planner,"repetition":rep,"latent_draw":draw,
            "latent_events":sorted(latent),"activated":sorted(state.activated),
            "applied":sorted(state.applied),"costmap_confirmed":sorted(state.observed),
            "injection":injection,"baseline_lethal_counts":counts,"final_lethal_counts":post_counts,
            "accepted_samples":state.accepted_samples,"stale_samples":state.stale_count,
            "sampling_gaps":state.gaps,"tf_lookup_failures":transform_failures,
            "observed_transition_trace":state.trace,"navigation_success":success,
            "navigation_error_code":code,"navigation_error_message":message,
            "valid_trial":valid,"invalid_reason":failure,"recovery_assessment":recovery,
            "wall_duration_s":time.monotonic()-t0}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario",type=Path,required=True)
    parser.add_argument("--blocker-sdf",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--geometry",required=True)
    args,ros_args=parser.parse_known_args(argv)
    p=load_pilot(args.scenario)
    values=json.loads(args.geometry)
    expected_geometry=tuple(values)
    events,outcomes,_=compile_model(p,*expected_geometry)
    args.output.mkdir(parents=True,exist_ok=True)
    rclpy.init(args=ros_args)
    nav=BasicNavigator(node_name="dynnav_correlated_gazebo_pilot")
    buffer=Buffer(node=nav)
    listener=TransformListener(buffer,nav,spin_thread=False)
    spawn=nav.create_client(SpawnEntity,f"/world/{p['world_name']}/create")
    set_pose=nav.create_client(SetEntityPose,f"/world/{p['world_name']}/set_pose")
    trials=[]
    payload={"schema_version":1,"evidence_class":"exploratory_multi_event_gazebo_pilot",
             "scenario_sha256":hashlib.sha256(args.scenario.read_bytes()).hexdigest(),
             "physical_robot_trials":0,"trials":trials}
    try:
        _wait_for_service(spawn,"spawn blocker")
        _wait_for_service(set_pose,"set pose")
        for raw in p["events"]:
            _spawn_blocker(nav,spawn,SimpleNamespace(blocker_entity=raw["entity"],
                           blocker_parking_pose=pose3(raw["parking"])),args.blocker_sdf)
        nav.waitUntilNav2Active()
        bts=_write_behavior_trees(args.output,tuple(p["planners"]))
        for rep,order in enumerate(balanced_trial_order(tuple(p["planners"]),p["repetitions"],p["seed"])):
            draw=paired_draw(p["seed"],rep)
            latent=sample_outcome(events,outcomes,draw)
            for planner in order:
                try:
                    row=trial(nav,buffer,set_pose,p,planner,rep,bts[planner],expected_geometry,draw,latent)
                except Exception as exc:
                    row={"planner":planner,"repetition":rep,"latent_draw":draw,
                         "latent_events":sorted(latent),"valid_trial":False,
                         "invalid_reason":f"{type(exc).__name__}:{exc}"}
                trials.append(row)
                _atomic_json(args.output/"results.json",payload)
                print("JOINT_GAZEBO_TRIAL "+json.dumps(row,sort_keys=True),flush=True)
        return 0 if all(row["valid_trial"] for row in trials) else 2
    finally:
        del listener
        nav.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    raise SystemExit(main())
