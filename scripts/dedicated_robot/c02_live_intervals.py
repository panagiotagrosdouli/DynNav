"""Actual C02 Gazebo odometry and evaluation-only world pose, baseline Nav2 goal."""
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

from c02_interval_core import evaluate
from record_mission import stop_process

ROOT = Path(__file__).resolve().parents[2]


class Collector(Node):
    def __init__(self):
        super().__init__("c02_evaluation_only")
        self.odom, self.truth = [], []
        self.create_subscription(Odometry, "/odom", self.on_odom, qos_profile_sensor_data)
        self.create_subscription(Odometry, "/c02/evaluation/world_pose", self.on_truth,
                                 qos_profile_sensor_data)

    def append(self, msg, rows, frame, child):
        p = msg.pose.pose.position
        t = msg.header.stamp.sec*10**9 + msg.header.stamp.nanosec
        if (msg.header.frame_id != frame or msg.child_frame_id != child
                or t <= 0 or not math.isfinite(p.x) or not math.isfinite(p.y)):
            return
        if not rows or t > rows[-1][0]:
            rows.append((t, p.x, p.y))

    def on_odom(self, msg):
        self.append(msg, self.odom, "odom", "base_footprint")

    def on_truth(self, msg):
        self.append(msg, self.truth, "world", "c02/truth")

    def until(self, condition, seconds):
        deadline = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < deadline:
            if condition():
                return
            rclpy.spin_once(self, timeout_sec=.05)
        if not condition():
            raise RuntimeError("C02 collection deadline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--clearance", type=float, required=True)
    args = parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID") != "76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        parser.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance < .25:
        parser.error("invalid clearance")
    args.out.mkdir(parents=True, exist_ok=True)
    config = args.out / "evaluation_bridge.json"
    config.write_text(json.dumps([dict(
        ros_topic_name="/c02/evaluation/world_pose",
        gz_topic_name="/model/c02/ground_truth",
        ros_type_name="nav_msgs/msg/Odometry", gz_type_name="gz.msgs.Odometry",
        direction="GZ_TO_ROS")], indent=2))
    report = dict(passed=False, physical_robot_trials=0,
                  ground_truth_used_for_navigation=False,
                  planner="baseline Nav2; C02 offline evaluation only")
    bridge = mission = None
    rclpy.init()
    node = Collector()
    try:
        with (args.out/"evaluation_bridge.log").open("w") as log:
            bridge = subprocess.Popen(
                ["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args",
                 "-p",f"config_file:={config.resolve()}"],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True)
            node.until(lambda: len(node.odom)>=20 and len(node.truth)>=20, 30)
            mission = subprocess.Popen(
                [sys.executable,str(ROOT/"ros2_ws/src/dynnav_bringup/scripts/probe_navigation.py"),
                 "--simulation-only","--base-frame","base_footprint","--clearance",str(args.clearance),
                 "--out",str(args.out/"navigation.json"),"--timeout","120"],
                stdin=subprocess.DEVNULL,start_new_session=True)
            node.until(lambda: mission.poll() is not None, 175)
            report["mission_returncode"] = mission.returncode
            count = len(node.odom)
            node.until(lambda: len(node.odom)>=count+20, 10)
            navigation = json.loads((args.out/"navigation.json").read_text())
            report["navigation"] = navigation
            report["intervals"] = evaluate(node.odom,node.truth)
            report["passed"] = mission.returncode == 0 and navigation.get("passed") is True
    except (OSError,ValueError,RuntimeError,KeyError) as exc:
        report["failure"] = f"{type(exc).__name__}: {exc}"
    finally:
        if mission is not None and mission.poll() is None:
            report["mission_stop"] = stop_process(mission)
        if bridge is not None:
            report["bridge_stop"] = stop_process(bridge)
        report.update(odom_count=len(node.odom),truth_count=len(node.truth))
        (args.out/"raw_poses.json").write_text(json.dumps({"odom":node.odom,"world":node.truth},allow_nan=False)+"\n")
        (args.out/"c02_intervals.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k!="intervals"}),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
