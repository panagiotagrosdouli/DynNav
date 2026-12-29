"""Run native SLAM Toolbox on the original pinned Dingo physical sensor recording.

Only observation, clock and TF topics are published in an isolated DDS graph.
Original LaserScan/Odometry payloads are copied, with ROS1 frame slash
normalization. odom->base_link is explicitly derived from the recorded
Odometry pose; base_link->scan_front_link uses only recorded TF.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts/dedicated_robot"))
from dynnav.recorded_dingo_adapter import ODOM_TOPIC, SCAN_TOPIC
from record_mission import stop_process
from replay_native_sensors import convert, field_digest
from scripts.real_robot.native_slam_sources import SEQUENCES, source_spec, verify_bag

EDGE=("base_link","scan_front_link")


def frame(s):
    v=str(s).lstrip("/")
    if not v or v!=v.strip() or any(c.isspace() for c in v):
        raise ValueError("invalid recorded frame")
    return v


def validate_map(data,width,height,resolution):
    a=np.asarray(data,dtype=np.int16)
    if width<=0 or height<=0 or width*height>4_000_000 or a.size!=width*height:
        raise ValueError("invalid occupancy dimensions")
    if not math.isfinite(resolution) or resolution<=0 or not np.isin(a,np.arange(-1,101)).all():
        raise ValueError("invalid occupancy values")
    return a.reshape(height,width)


def transform_values(t,q):
    xyz=[float(getattr(t,k)) for k in "xyz"]
    quat=[float(getattr(q,k)) for k in "xyzw"]
    if not np.isfinite(xyz+quat).all() or abs(sum(x*x for x in quat)-1.)>.02:
        raise ValueError("invalid recorded pose/TF")
    return xyz,quat


def copy_transform(parent,child,stamp,translation,rotation):
    from geometry_msgs.msg import TransformStamped
    t=TransformStamped()
    t.header.frame_id=parent;t.child_frame_id=child
    t.header.stamp.sec,t.header.stamp.nanosec=divmod(stamp,10**9)
    xyz,q=transform_values(translation,rotation)
    for k,v in zip("xyz",xyz, strict=False):setattr(t.transform.translation,k,v)
    for k,v in zip("xyzw",q, strict=False):setattr(t.transform.rotation,k,v)
    return t


def stamp_ns(s):
    sec=int(getattr(s,"sec",getattr(s,"secs",-1)))
    nano=int(getattr(s,"nanosec",getattr(s,"nsecs",-1)))
    if not 0<=sec<2**31 or not 0<=nano<10**9:
        raise ValueError("invalid source stamp")
    return sec*10**9+nano


def run(bag,out,report,source=None):
    source=source_spec() if source is None else source
    import rclpy
    from nav_msgs.msg import OccupancyGrid, Odometry
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
    from rosbags.highlevel import AnyReader
    from rosgraph_msgs.msg import Clock
    from sensor_msgs.msg import LaserScan
    from tf2_msgs.msg import TFMessage

    rclpy.init()
    node=Node("dynnav_recorded_slam_source")
    reliable=QoSProfile(depth=100,reliability=ReliabilityPolicy.RELIABLE)
    static_qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                          durability=DurabilityPolicy.TRANSIENT_LOCAL)
    map_qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                       durability=DurabilityPolicy.TRANSIENT_LOCAL)
    pubs={"scan":node.create_publisher(LaserScan,"/scan",reliable),
          "odom":node.create_publisher(Odometry,"/odom",reliable),
          "tf":node.create_publisher(TFMessage,"/tf",reliable),
          "tf_static":node.create_publisher(TFMessage,"/tf_static",static_qos),
          "clock":node.create_publisher(Clock,"/clock",10)}
    counts=Counter()
    maps=[]
    latest=None
    map_errors=[]
    slam=None
    clock_last=None
    def map_callback(m):
        nonlocal latest
        try:
            if m.header.frame_id!="map":
                raise ValueError("unexpected SLAM map frame")
            a=validate_map(m.data,m.info.width,m.info.height,m.info.resolution)
            p,q=transform_values(m.info.origin.position,m.info.origin.orientation)
            row=dict(stamp_ns=stamp_ns(m.header.stamp),shape=list(a.shape),
                     resolution_m=m.info.resolution,origin_xyz_m=p,origin_quaternion_xyzw=q,
                     known_cells=int(np.count_nonzero(a>=0)),
                     free_cells=int(np.count_nonzero(a==0)),
                     occupied_cells=int(np.count_nonzero(a>=65)),
                     grid_sha256=hashlib.sha256(a.astype("<i2").tobytes()).hexdigest())
            maps.append(row);latest=a.copy()
        except ValueError as exc:
            map_errors.append(str(exc))
    node.create_subscription(OccupancyGrid,"/map",map_callback,map_qos)
    def clock(ns):
        nonlocal clock_last
        if clock_last is not None and ns<clock_last:raise ValueError("backward bag clock")
        msg=Clock();msg.clock.sec,msg.clock.nanosec=divmod(ns,10**9)
        pubs["clock"].publish(msg);clock_last=ns
    def pump_until(deadline):
        while time.monotonic()<deadline:
            if slam.poll() is not None:raise RuntimeError("SLAM Toolbox exited")
            rclpy.spin_once(node,timeout_sec=min(.01,max(0.,deadline-time.monotonic())))
    def lifecycle(command):
        p=subprocess.run(["ros2","lifecycle",*command,"/slam_toolbox"] if command==["get"]
                         else ["ros2","lifecycle","set","/slam_toolbox",command[0]],
                         capture_output=True,text=True,timeout=20)
        counts["lifecycle_calls"]+=1
        with (out/"lifecycle.log").open("a") as f:f.write(str(command)+"\n"+p.stdout+p.stderr)
        if p.returncode!=0:raise RuntimeError("SLAM lifecycle command failed")
        return p.stdout
    try:
        # Use the actual installed package's parameter file, not a simulated map.
        prefix=Path(subprocess.check_output(["ros2","pkg","prefix","slam_toolbox"],text=True).strip())
        template=prefix/"share/slam_toolbox/config/mapper_params_online_async.yaml"
        cfg=yaml.safe_load(template.read_text())
        params=cfg["slam_toolbox"]["ros__parameters"]
        params.update(use_sim_time=True,odom_frame="odom",map_frame="map",base_frame="base_link",
                      scan_topic="/scan",mode="mapping",map_update_interval=1.0,
                      transform_publish_period=.05,minimum_time_interval=.10,
                      throttle_scans=1,tf_buffer_duration=30.0)
        config=out/"slam.yaml";config.write_text(yaml.safe_dump(cfg))
        with (out/"slam.log").open("w") as log:
            slam=subprocess.Popen(["ros2","run","slam_toolbox","async_slam_toolbox_node",
                    "--ros-args","--params-file",str(config.resolve())],stdout=log,
                    stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
            with AnyReader([bag]) as reader:
                selected={}
                for c in reader.connections:
                    if c.topic==SCAN_TOPIC and c.msgtype.endswith("/LaserScan"):kind="scan"
                    elif c.topic==ODOM_TOPIC and c.msgtype.endswith("/Odometry"):kind="odom"
                    elif c.topic in ("/tf","/tf_static") and c.msgtype.endswith("/TFMessage"):kind=c.topic[1:]
                    else:continue
                    selected[c.id]=kind
                if list(selected.values()).count("scan")!=1 or list(selected.values()).count("odom")!=1 or "tf" not in selected.values():
                    raise ValueError("required original stream missing")
                connections=[c for c in reader.connections if c.id in selected]
                it=iter(reader.messages(connections=connections))
                first=next(it);start_ns=int(first[1]);clock(start_ns)
                # Jazzy deployments may start unconfigured; do not assume activation.
                deadline=time.monotonic()+35
                state=""
                while time.monotonic()<deadline:
                    if slam.poll() is not None:raise RuntimeError("SLAM startup failed")
                    try:state=lifecycle(["get"]).lower();break
                    except (RuntimeError,subprocess.TimeoutExpired):pump_until(time.monotonic()+.5)
                if "unconfigured" in state:lifecycle(["configure"]);state=lifecycle(["get"]).lower()
                if "inactive" in state:lifecycle(["activate"]);state=lifecycle(["get"]).lower()
                if "active" not in state or "inactive" in state:raise RuntimeError("SLAM not active")
                deadline=time.monotonic()+15
                while pubs["scan"].get_subscription_count()<1 and time.monotonic()<deadline:
                    pump_until(time.monotonic()+.1)
                if pubs["scan"].get_subscription_count()<1:raise RuntimeError("SLAM scan subscriber absent")
                import itertools
                start_wall=time.monotonic()
                last=start_ns
                for c,bag_ns,raw in itertools.chain([first],it):
                    bag_ns=int(bag_ns)
                    if bag_ns<last or bag_ns-start_ns>source['max_duration_s']*10**9:
                        raise ValueError("invalid or unbounded original replay duration")
                    # Replay real bag-record time at 1x, preserving sensor-header times.
                    pump_until(start_wall+(bag_ns-start_ns)/1e9)
                    clock(bag_ns);last=bag_ns
                    kind=selected[c.id]
                    m=reader.deserialize(raw,c.msgtype)
                    counts["source_"+kind]+=1
                    if kind in ("scan","odom"):
                        dst=convert(kind,m,LaserScan if kind=="scan" else Odometry)
                        if field_digest(kind,dst)!=field_digest(kind,m):
                            raise ValueError("source payload conversion mismatch")
                        dst.header.frame_id=frame(dst.header.frame_id)
                        if kind=="scan":
                            if dst.header.frame_id!=EDGE[1]:raise ValueError("unexpected scan frame")
                        else:
                            dst.child_frame_id=frame(dst.child_frame_id)
                            if (dst.header.frame_id,dst.child_frame_id)!=("odom","base_link"):
                                raise ValueError("unexpected recorded odometry frames")
                            t=copy_transform("odom","base_link",stamp_ns(dst.header.stamp),
                                             dst.pose.pose.position,dst.pose.pose.orientation)
                            pubs["tf"].publish(TFMessage(transforms=[t]))
                            counts["derived_odom_tf"]+=1
                        pubs[kind].publish(dst);counts["published_"+kind]+=1
                    else:
                        for tr in m.transforms:
                            parent,child=frame(tr.header.frame_id),frame(tr.child_frame_id)
                            if (parent,child)!=EDGE:continue
                            t=copy_transform(parent,child,stamp_ns(tr.header.stamp),
                                             tr.transform.translation,tr.transform.rotation)
                            pubs[kind].publish(TFMessage(transforms=[t]))
                            counts["recorded_extrinsic_"+kind]+=1
                    rclpy.spin_once(node,timeout_sec=0.)
                pump_until(time.monotonic()+5.)
                report["source_duration_s"]=(last-start_ns)/1e9
        if counts["published_scan"]!=source['scan_count'] or counts["published_odom"]!=source['odom_count']:
            raise ValueError("incomplete original streams")
        if not counts["recorded_extrinsic_tf"]+counts["recorded_extrinsic_tf_static"]:
            raise ValueError("no original sensor extrinsic available")
        if latest is None:raise RuntimeError("SLAM produced no valid occupancy map")
        np.savez_compressed(out/"slam_map.npz",occupancy=latest,
                            resolution_m=maps[-1]["resolution_m"],
                            origin_xyz_m=maps[-1]["origin_xyz_m"],
                            origin_quaternion_xyzw=maps[-1]["origin_quaternion_xyzw"])
        checks=dict(all_original_messages_published=True,
                    recorded_extrinsic_available=True,map_valid=not map_errors,
                    map_has_free_and_occupied=maps[-1]["free_cells"]>0 and maps[-1]["occupied_cells"]>0)
        report.update(checks=checks,passed=all(checks.values()))
    finally:
        if slam is not None:report["slam_stop"]=stop_process(slam)
        report.update(counts=dict(counts),map_updates=maps,map_errors=map_errors)
        node.destroy_node();rclpy.try_shutdown()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequence",choices=tuple(SEQUENCES),default="dynamics_0")
    parser.add_argument("--bag",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="179" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated recorded replay only")
    args.out.mkdir(parents=True,exist_ok=True)
    source=source_spec(args.sequence)
    report=dict(passed=False,sequence=args.sequence,source=source['source'],source_sha256=None,
        source_license=source['license'],expected_scan_count=source['scan_count'],
        expected_odom_count=source['odom_count'],max_source_duration_s=source['max_duration_s'],physical_dynnav_trials=0,
        actuation_commanded=False,clock_alignment_validated=False,extrinsics_calibrated=False,
        scope="actual native SLAM Toolbox mapping from original LiDAR and odometry, recorded extrinsic TF; odom TF explicitly derived from original pose; no absolute localization accuracy, map ground-truth alignment or physical deployment claim")
    try:
        report["source_sha256"]=verify_bag(args.bag,source)
        run(args.bag,args.out,report,source)
    except Exception as exc:report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="map_updates"},indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
