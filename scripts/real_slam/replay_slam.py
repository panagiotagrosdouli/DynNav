"""Run installed ROS 2 SLAM Toolbox on recorded physical Dingo measurements.

The original ROS1 source lacks odom->base_link TF. A bounded causal
zero-order-hold adapter reconstructs that edge from actual Odometry, and
re-stamps the latest eligible recorded base->laser transform at scan time.
No GT input to the mapper, no simulated sensor, no motion command.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from bisect import bisect_right
from collections import Counter
from pathlib import Path

import numpy as np
import rclpy
import yaml
from geometry_msgs.msg import PoseWithCovarianceStamped, TransformStamped
from lifecycle_msgs.srv import GetState
from nav_msgs.msg import OccupancyGrid
from nav_msgs.srv import GetMap
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rosbags.highlevel import AnyReader
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage

ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT,ROOT/"experiments/c00_recorded_history",
          ROOT/"scripts/dedicated_robot",ROOT/"ros2_ws/src/dynnav_bringup/scripts"):
    sys.path.insert(0,str(p))
from causal_history import CausalHistory
from occupancy_export import save
from record_mission import stop_process
from scripts.audit_recorded_dingo_header_tf import stamp_ns
from scripts.project_dingo_lidar_odom_offline import rotate

from experiments.c00_recorded_history.evaluate import acquire, read_poses

STRIDE=5
ODOM_NS=100_000_000
TF_HEADER_NS=100_000_000
TF_BAG_NS=200_000_000


def xyz(v):
    return tuple(float(getattr(v,k)) for k in ("x","y","z"))


def quat(v):
    a=tuple(float(getattr(v,k)) for k in ("x","y","z","w"))
    n=math.sqrt(sum(x*x for x in a))
    if not math.isfinite(n) or not .99<=n<=1.01:
        raise ValueError("invalid measured quaternion")
    return tuple(x/n for x in a)


def packets(path):
    counts=Counter()
    odom_history=CausalHistory(ODOM_NS,TF_BAG_NS)
    laser_history=CausalHistory(TF_HEADER_NS,TF_BAG_NS)
    last=-1
    out=[]
    with AnyReader([path]) as reader:
        selected=[c for c in reader.connections if c.topic in
            ("/laser_scan_front/scan","/dingo_velocity_controller/odom","/tf")]
        for c,bag_ns,raw in reader.messages(connections=selected):
            msg=reader.deserialize(raw,c.msgtype)
            if c.topic=="/dingo_velocity_controller/odom":
                if (msg.header.frame_id.lstrip("/"),msg.child_frame_id.lstrip("/"))!=("odom","base_link"):
                    counts["wrong_odom_frame"]+=1
                    continue
                ns=stamp_ns(msg.header.stamp)
                if ns is not None:
                    p=xyz(msg.pose.pose.position)
                    q=quat(msg.pose.pose.orientation)
                    if all(math.isfinite(x) for x in p):
                        odom_history.add((int(bag_ns),ns,p,q))
                counts["odom_messages"]+=1
            elif c.topic=="/tf":
                for tf in msg.transforms:
                    if (tf.header.frame_id.lstrip("/"),tf.child_frame_id.lstrip("/"))!=("base_link","scan_front_link"):
                        continue
                    ns=stamp_ns(tf.header.stamp)
                    if ns is not None:
                        p=xyz(tf.transform.translation)
                        q=quat(tf.transform.rotation)
                        if all(math.isfinite(x) for x in p):
                            laser_history.add((int(bag_ns),ns,p,q))
                            counts["laser_tf_records"]+=1
            else:
                i=counts["all_scans"]
                counts["all_scans"]+=1
                if i%STRIDE:
                    continue
                counts["selected"]+=1
                ns=stamp_ns(msg.header.stamp)
                if ns is None or ns<=last or msg.header.frame_id.lstrip("/")!="scan_front_link":
                    counts["invalid_stamp_or_frame"]+=1
                    continue
                last=ns
                odom,reason=odom_history.select(int(bag_ns),ns)
                if odom is None:
                    counts["missing_prior_odom"]+=1
                    counts["odom_"+reason]+=1
                    continue
                laser,reason=laser_history.select(int(bag_ns),ns)
                if laser is None:
                    counts["missing_prior_laser_tf"]+=1
                    counts["laser_tf_"+reason]+=1
                    continue
                if rotate(rotate((0.,0.,1.),laser[3]),odom[3])[2]<math.cos(math.radians(5)):
                    counts["tilt_rejected"]+=1
                    continue
                vals=(msg.angle_min,msg.angle_increment,msg.angle_max,msg.range_min,msg.range_max)
                if (not all(math.isfinite(v) for v in vals) or msg.angle_increment<=0
                        or not 0<=msg.range_min<msg.range_max
                        or not any(math.isfinite(v) and msg.range_min<=v<=msg.range_max for v in msg.ranges)):
                    counts["invalid_scan"]+=1
                    continue
                out.append((ns,bag_ns,msg,odom,laser))
                counts["accepted"]+=1
    return out,dict(counts)


def set_stamp(stamp,ns):
    stamp.sec,stamp.nanosec=divmod(int(ns),10**9)


def transform(parent,child,ns,pose):
    msg=TransformStamped()
    msg.header.frame_id=parent
    msg.child_frame_id=child
    set_stamp(msg.header.stamp,ns)
    for k,v in zip(("x","y","z"),pose[2], strict=False):
        setattr(msg.transform.translation,k,v)
    for k,v in zip(("x","y","z","w"),pose[3], strict=False):
        setattr(msg.transform.rotation,k,v)
    return msg


class Replay(Node):
    def __init__(self):
        super().__init__("dynnav_recorded_slam_replay")
        self.clock=self.create_publisher(Clock,"/clock",qos_profile_sensor_data)
        self.tf=self.create_publisher(TFMessage,"/tf",100)
        self.scan=self.create_publisher(LaserScan,"/scan",qos_profile_sensor_data)
        self.maps=[]
        self.latest=None
        self.poses={}
        self.map_tf_count=0
        self.create_subscription(OccupancyGrid,"/map",self.on_map,
            QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                       durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(PoseWithCovarianceStamped,"/pose",self.on_pose,qos_profile_sensor_data)
        self.create_subscription(TFMessage,"/tf",self.on_tf,qos_profile_sensor_data)
        self.state=self.create_client(GetState,"/slam_toolbox/get_state")
        self.map_service=self.create_client(GetMap,"/slam_toolbox/dynamic_map")

    def on_map(self,msg):
        if msg.header.frame_id!="map" or len(msg.data)!=msg.info.width*msg.info.height or not msg.data:
            return
        a=np.asarray(msg.data)
        if not np.isin(a,(-1,0,100)).all() or not (np.any(a==0) and np.any(a==100)):
            return
        self.latest=msg
        self.maps.append(dict(stamp_ns=int(stamp_ns(msg.header.stamp) or 0),
            width=int(msg.info.width),height=int(msg.info.height),
            free=int((a==0).sum()),occupied=int((a==100).sum()),unknown=int((a==-1).sum()),
            sha256=hashlib.sha256(a.astype(np.int8).tobytes()).hexdigest()))

    def on_pose(self,msg):
        p=msg.pose.pose.position
        ns=stamp_ns(msg.header.stamp)
        if msg.header.frame_id=="map" and ns is not None and math.isfinite(p.x) and math.isfinite(p.y):
            self.poses[int(ns)]=(float(p.x),float(p.y))

    def on_tf(self,msg):
        self.map_tf_count+=sum(t.header.frame_id=="map" and t.child_frame_id=="odom" for t in msg.transforms)

    def spin_for(self,seconds):
        end=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<end:
            rclpy.spin_once(self,timeout_sec=min(.02,max(0.,end-time.monotonic())))

    def wait_ready(self,child,ns):
        deadline=time.monotonic()+40
        future=None
        while time.monotonic()<deadline and child.poll() is None:
            self.publish_clock(ns)
            if self.state.service_is_ready() and future is None:
                future=self.state.call_async(GetState.Request())
            self.spin_for(.1)
            if future is not None and future.done():
                active=future.result().current_state.label=="active"
                future=None
                if active and self.scan.get_subscription_count()>0 and self.tf.get_subscription_count()>1:
                    return
        raise RuntimeError("SLAM lifecycle/scan/TF readiness timeout")

    def publish_clock(self,ns):
        msg=Clock()
        set_stamp(msg.clock,ns)
        self.clock.publish(msg)

    def publish_packet(self,row):
        ns,_,old,odom,laser=row
        self.publish_clock(ns)
        self.tf.publish(TFMessage(transforms=[transform("odom","base_link",ns,odom),
                        transform("base_link","scan_front_link",ns,laser)]))
        self.spin_for(.025)
        msg=LaserScan()
        msg.header.frame_id="scan_front_link"
        set_stamp(msg.header.stamp,ns)
        for k in ("angle_min","angle_max","angle_increment","time_increment","scan_time","range_min","range_max"):
            setattr(msg,k,float(getattr(old,k)))
        msg.ranges=list(map(float,old.ranges))
        msg.intensities=list(map(float,old.intensities))
        self.scan.publish(msg)
        self.spin_for(.075)


def fit_se2(x,y):
    a=x-x.mean(0)
    b=y-y.mean(0)
    u,_,vt=np.linalg.svd(a.T@b)
    d=np.eye(2)
    d[-1,-1]=np.linalg.det(u@vt)
    r=u@d@vt
    return r,y.mean(0)-x.mean(0)@r


def evaluate_poses(rows,poses,gt_path):
    # GT is first parsed AFTER the SLAM process has exited.
    gt=read_poses(gt_path)
    times=[round(t*1e9) for t,_,_ in gt]
    by_stamp={r[0]:r[3][2][:2] for r in rows}
    pairs=[]
    last=-1
    for ns,xy in sorted(poses.items()):
        if ns not in by_stamp:
            continue
        i=bisect_right(times,ns)
        candidates=[j for j in (i-1,i) if last<j<len(times) and j>=0]
        if not candidates:
            continue
        j=min(candidates,key=lambda k:abs(times[k]-ns))
        if abs(times[j]-ns)>100_000_000:
            continue
        pairs.append(dict(stamp_ns=ns,gt_stamp_ns=times[j],slam_xy=list(xy),
                          odom_xy=list(by_stamp[ns]),gt_xy=list(gt[j][1][:2])))
        last=j
    if len(pairs)<20:
        return dict(status="insufficient_exact_scan_stamp_pose_pairs",paired_count=len(pairs),pairs=pairs)
    n=max(5,len(pairs)//5)
    y=np.asarray([p["gt_xy"] for p in pairs])
    if np.linalg.norm(np.ptp(y[:n],axis=0))<.10:
        return dict(status="insufficient_alignment_motion",paired_count=len(pairs),pairs=pairs)
    metrics={}
    for name in ("slam","odom"):
        x=np.asarray([p[name+"_xy"] for p in pairs])
        r,t=fit_se2(x[:n],y[:n])
        error=np.linalg.norm(x@r+t-y,axis=1)
        metrics[name]=dict(fit_rmse_m=float(np.sqrt(np.mean(error[:n]**2))),
            later_rmse_m=float(np.sqrt(np.mean(error[n:]**2))),
            later_median_m=float(np.median(error[n:])),rotation=r.tolist(),translation_m=t.tolist())
    return dict(status="evaluated",paired_count=len(pairs),alignment_count=n,later_count=len(pairs)-n,
                metrics=metrics,pairs=pairs,scope="separate prefix-only SE2 alignment, paired later pose error, not certified extrinsics")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequence",required=True,choices=("dynamics_0","lt_changes_0"))
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated replay only")
    args.out.mkdir(parents=True,exist_ok=False)
    report=dict(passed=False,sequence=args.sequence,physical_dynnav_trials=0,
        actual_ros2_runtime=False,slam_process_started=False,simulator_used=False,ground_truth_fed_to_mapper=False,
        scope="installed SLAM Toolbox on causally paired measurements from original physical robot ROS1 bag, republished as actual ROS2 messages",
        scan_stride=STRIDE,max_prior_odom_header_ms=100,max_prior_laser_header_ms=100,
        max_prior_bag_ms=200,clock_sync_validated=False,extrinsics_validated=False,
        tf_policy="recorded odometry and laser transform zero-order held at original scan header stamp")
    child=node=None
    rows=[]
    try:
        paths,sources,license_id=acquire(args.data)
        report.update(sources=sources,source_license=license_id)
        rows,counts=packets(paths[args.sequence+"_bag"])
        report["counts"]=counts
        if len(rows)<50:
            raise ValueError("insufficient causally paired recorded scans: "+str(counts))
        # Distro defaults are recorded alongside the exact overrides.
        share=subprocess.check_output(["ros2","pkg","prefix","--share","slam_toolbox"],text=True).strip()
        cfg=yaml.safe_load((Path(share)/"config/mapper_params_online_sync.yaml").read_text())
        cfg["slam_toolbox"]["ros__parameters"].update(dict(use_sim_time=True,mode="mapping",
            odom_frame="odom",map_frame="map",base_frame="base_link",scan_topic="/scan",
            resolution=.05,minimum_travel_distance=.08,minimum_travel_heading=.08,
            minimum_time_interval=.05,map_update_interval=2.,tf_buffer_duration=120.,
            transform_timeout=.2,transform_publish_period=.05,throttle_scans=1,
            min_laser_range=.08,max_laser_range=8.,enable_interactive_mode=False))
        config=args.out/"slam_params.yaml"
        config.write_text(yaml.safe_dump(cfg))
        rclpy.init()
        node=Replay()
        with (args.out/"slam.log").open("w") as log:
            child=subprocess.Popen(["ros2","launch","slam_toolbox","online_sync_launch.py",
                "slam_params_file:="+str(config.resolve()),"use_sim_time:=true","autostart:=true"],
                stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            report["slam_process_started"]=True
            node.wait_ready(child,rows[0][0])
            report["actual_ros2_runtime"]=True
            sent=0
            for row in rows:
                if child.poll() is not None:
                    raise RuntimeError("SLAM exited during replay")
                node.publish_packet(row)
                sent+=1
            report["published_scans"]=sent
            # Explicit clock-only flush, not fabricated sensor data.
            for i in range(1,51):
                node.publish_clock(rows[-1][0]+i*100_000_000)
                node.spin_for(.1)
            node.spin_for(3.)
            if node.map_service.service_is_ready():
                future=node.map_service.call_async(GetMap.Request())
                end=time.monotonic()+20
                while not future.done() and time.monotonic()<end:
                    node.spin_for(.1)
                if future.done() and future.result() is not None:
                    node.on_map(future.result().map)
            report["maps"]=node.maps
            report["slam_pose_count"]=len(node.poses)
            report["map_to_odom_messages"]=node.map_tf_count
            if node.latest is not None:
                save(node.latest,args.out)
            report["slam_process_alive_after_replay"]=child.poll() is None
            report["shutdown"]=stop_process(child)
            child=None
        # Offline only: GT never enters any ROS publisher or SLAM parameter.
        report["pose_evaluation"]=evaluate_poses(rows,node.poses,paths[args.sequence+"_gt"])
        report["passed"]=(report["published_scans"]==len(rows) and len(node.maps)>=2
            and len({m["sha256"] for m in node.maps})>=2 and node.map_tf_count>0
            and len(node.poses)>=20 and report["slam_process_alive_after_replay"]
            and report["pose_evaluation"]["status"]=="evaluated")
    except (OSError,ValueError,RuntimeError,KeyError,subprocess.SubprocessError) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        if child is not None:
            report["shutdown"]=stop_process(child)
        if node is not None:
            (args.out/"slam_poses.json").write_text(json.dumps(node.poses,allow_nan=False)+"\n")
            report.setdefault("maps",node.maps)
            report.setdefault("slam_pose_count",len(node.poses))
            report.setdefault("map_to_odom_messages",node.map_tf_count)
            node.destroy_node()
            rclpy.try_shutdown()
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("maps","pose_evaluation")}),flush=True)
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
