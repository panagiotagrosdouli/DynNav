"""C16 Federator: read-only transfer of frozen real-recorded models to Gazebo odometry."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts/dedicated_robot"))
from recorded_motion_transfer import load_models, evaluate_odometry


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--clearance", type=float, required=True)
    args = p.parse_args()
    if (os.environ.get("ROS_DOMAIN_ID") != "76" or
            os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST"):
        p.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance <= 0:
        p.error("invalid clearance")
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry

    args.out.mkdir(parents=True, exist_ok=True)
    records = []
    rejected = 0

    def callback(msg):
        nonlocal rejected
        stamp = msg.header.stamp.sec*10**9 + msg.header.stamp.nanosec
        pos = msg.pose.pose.position
        if (msg.header.frame_id != "odom" or msg.child_frame_id != "base_footprint"
                or stamp <= 0 or not math.isfinite(pos.x) or not math.isfinite(pos.y)
                or (records and stamp <= records[-1][0])):
            rejected += 1
            return
        if len(records) < 100000:
            records.append((stamp, pos.x, pos.y))

    result = {"id": "C16", "passed": False, "actuation_commanded": False,
              "physical_robot_trials": 0}
    rclpy.init()
    node = Node("c16_recorded_model_transfer")
    sub = node.create_subscription(Odometry, "/odom", callback, qos_profile_sensor_data)
    try:
        weights, sha = load_models()
        deadline = time.monotonic() + 90
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
            if len(records) >= 2 and records[-1][0]-records[0][0] >= 15*10**9:
                break
        if len(records) < 2 or records[-1][0]-records[0][0] < 15*10**9:
            raise RuntimeError("insufficient simulated odometry duration")
        ts = np.array([r[0] for r in records], dtype=np.int64)
        xy = np.array([r[1:] for r in records], dtype=float)
        np.savez_compressed(args.out/"observations.npz", stamps_ns=ts, xy_m=xy)
        result.update(evaluate_odometry(ts, xy, weights))
        result.update(passed=True, model_evidence_sha256=sha, source_odometry_rows=len(records),
                      rejected_odometry_rows=rejected, odometry_frame="odom",
                      scope="Frozen real MR.CLAM linear/FedAvg models evaluated on simulated wheel odometry; no reference frame calibration or independent motion truth, no commands, may be stationary; diagnostic only, not a federation or transfer efficacy claim.")
        json.dumps(result, allow_nan=False)
    except Exception as exc:
        result = {"id":"C16", "passed":False, "actuation_commanded":False,
                  "physical_robot_trials":0, "failure":f"{type(exc).__name__}: {exc}",
                  "source_odometry_rows":len(records), "rejected_odometry_rows":rejected}
    finally:
        (args.out/"research.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
