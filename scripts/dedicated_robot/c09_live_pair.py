"""Two distinct Gazebo models, common-world evaluation-only pose forecasts."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from record_mission import stop_process

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"ros2_ws/src/dynnav_c09_multi_robot"))
from proximity_core import forecast, latest_prior  # noqa: E402


class Collector(Node):
    def __init__(self):
        super().__init__("c09_evaluation_only")
        self.rows={"c09":[],"c09_peer":[]}
        self.subs=[]
        for name in self.rows:
            self.subs.append(self.create_subscription(Odometry,
                "/c09/evaluation/"+name,lambda msg,n=name:self.receive(n,msg),qos_profile_sensor_data))

    def receive(self,name,msg):
        p=msg.pose.pose.position
        t=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9
        rows=self.rows[name]
        if (msg.header.frame_id!="world" or msg.child_frame_id!=name+"/truth"
                or not all(math.isfinite(v) for v in (t,p.x,p.y)) or t<=0
                or (rows and t<=rows[-1][0])):
            return
        rows.append((t,p.x,p.y))

    def until(self,condition,seconds):
        deadline=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<deadline:
            if condition():
                return
            rclpy.spin_once(self,timeout_sec=.05)
        if not condition():
            raise RuntimeError("C09 phase deadline")


def evaluate(rows):
    a,b=rows["c09"],rows["c09_peer"]
    if min(len(a),len(b))<60:
        raise ValueError("not enough separate agent samples")
    first=math.ceil(2*max(a[0][0],b[0][0]))
    last=math.floor(2*min(a[-1][0],b[-1][0]))
    epochs={}
    for tick in range(first,last+1):
        p=latest_prior(a,tick/2,max_age=.075)
        q=latest_prior(b,tick/2,max_age=.075)
        if p is not None and q is not None:
            epochs[tick]=(p,q)
    comparisons=[]
    for tick in sorted(epochs):
        if tick-1 not in epochs or tick+2 not in epochs:
            continue
        pa,pb=epochs[tick-1]
        ca,cb=epochs[tick]
        fa,fb=epochs[tick+2]
        row=forecast(pa,pb,ca,cb)
        actual=math.dist(fa,fb)
        comparisons.append(dict(epoch_s=tick/2,actual_future_separation_m=actual,**row,
            persistence_absolute_error_m=abs(row["persistence_m"]-actual),
            velocity_absolute_error_m=abs(row["velocity_m"]-actual)))
    if len(comparisons)<4:
        raise ValueError("insufficient consecutive aligned forecast epochs")
    return dict(forecasts=comparisons,count=len(comparisons),
        persistence_mae_m=sum(r["persistence_absolute_error_m"] for r in comparisons)/len(comparisons),
        velocity_mae_m=sum(r["velocity_absolute_error_m"] for r in comparisons)/len(comparisons),
        primary_displacement_m=math.dist(a[0][1:],a[-1][1:]),
        peer_displacement_m=math.dist(b[0][1:],b[-1][1:]),
        initial_separation_m=math.dist(a[0][1:],b[0][1:]),
        scope="common simulated world pose, half-second latest-prior alignment; one moving agent and one passive peer")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--clearance",required=True,type=float)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance<.25:
        parser.error("invalid clearance")
    args.out.mkdir(parents=True,exist_ok=True)
    config=args.out/"evaluation_bridge.json"
    config.write_text(json.dumps([dict(ros_topic_name="/c09/evaluation/"+name,
        gz_topic_name="/model/"+name+"/ground_truth",ros_type_name="nav_msgs/msg/Odometry",
        gz_type_name="gz.msgs.Odometry",direction="GZ_TO_ROS")
        for name in ("c09","c09_peer")],indent=2))
    report=dict(passed=False,physical_robot_trials=0,ground_truth_used_for_navigation=False,
                coordination_control_established=False,planner="primary baseline Nav2")
    bridge=mission=None
    rclpy.init()
    node=Collector()
    try:
        with (args.out/"evaluation_bridge.log").open("w") as log:
            bridge=subprocess.Popen(["ros2","run","ros_gz_bridge","parameter_bridge",
                "--ros-args","-p",f"config_file:={config.resolve()}"],stdout=log,
                stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
            node.until(lambda: min(map(len,node.rows.values()))>=30,30)
            mission=subprocess.Popen([sys.executable,
                str(ROOT/"ros2_ws/src/dynnav_bringup/scripts/probe_navigation.py"),
                "--simulation-only","--base-frame","base_footprint","--clearance",str(args.clearance),
                "--out",str(args.out/"navigation.json"),"--timeout","120"],
                stdin=subprocess.DEVNULL,start_new_session=True)
            node.until(lambda: mission.poll() is not None,175)
            counts={k:len(v) for k,v in node.rows.items()}
            node.until(lambda: all(len(node.rows[k])>=counts[k]+40 for k in counts),15)
            report["navigation"]=json.loads((args.out/"navigation.json").read_text())
            report["evaluation"]=evaluate(node.rows)
            e=report["evaluation"]
            report["checks"]=dict(mission_success=mission.returncode==0 and report["navigation"]["passed"],
                separate_models=e["initial_separation_m"]>1.,
                primary_moved=e["primary_displacement_m"]>=.30,
                peer_remained_passive=e["peer_displacement_m"]<.10,
                finite_forecasts=all(math.isfinite(r["velocity_m"]) for r in e["forecasts"]))
            report["passed"]=all(report["checks"].values())
    except (OSError,ValueError,RuntimeError,KeyError) as exc:
        report["failure"]=f"{type(exc).__name__}: {exc}"
    finally:
        if mission is not None and mission.poll() is None:
            report["mission_stop"]=stop_process(mission)
        if bridge is not None:
            report["bridge_stop"]=stop_process(bridge)
        (args.out/"raw_poses.json").write_text(json.dumps(node.rows,allow_nan=False)+"\n")
        (args.out/"c09_forecasts.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k!="evaluation"}),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
