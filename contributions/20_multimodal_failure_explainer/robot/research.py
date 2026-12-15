"""C20 Clarity: passive synchronized observations and a diagnostic-only ablation."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts/dedicated_robot"))
sys.path.insert(0, str(HERE.parent))
from local_research_inputs import rgb_array
from multimodal_failure_explainer import FailureEvent, FailureType, MultimodalFailureExplainer

MAX_SKEW_NS = 250_000_000


def aligned(scans, odometry, images):
    """Select nearest timestamp observations, with a bound on total span."""
    if not scans or not odometry or not images:
        return None
    for scan in reversed(scans):
        stamp = scan["stamp_ns"]
        odom = min(odometry, key=lambda x: abs(x["stamp_ns"] - stamp))
        image = min(images, key=lambda x: abs(x["stamp_ns"] - stamp))
        times = [stamp, odom["stamp_ns"], image["stamp_ns"]]
        if min(times) > 0 and max(times) - min(times) <= MAX_SKEW_NS:
            return scan, odom, image
    return None


def evaluate(scan, odom, image):
    times = [x["stamp_ns"] for x in (scan, odom, image)]
    if min(times) <= 0 or max(times) - min(times) > MAX_SKEW_NS:
        raise ValueError("unsynchronized observations")
    ranges = np.asarray(scan["ranges"], dtype=float)
    lo, hi = scan["range_min"], scan["range_max"]
    angle, increment = scan["angle_min"], scan["angle_increment"]
    if (ranges.shape != (1080,) or not np.isfinite([lo, hi, angle, increment]).all()
            or not 0 <= lo < hi or increment <= 0):
        raise ValueError("invalid LiDAR geometry")
    valid = np.isfinite(ranges) & (ranges >= lo) & (ranges <= hi)
    if not valid.any():
        raise ValueError("no valid LiDAR returns")
    pos, vel = tuple(odom["xy"]), tuple(odom["velocity"])
    if len(pos) != 2 or len(vel) != 2 or not np.isfinite(pos + vel).all():
        raise ValueError("invalid odometry")
    rgb = image["rgb"]
    if rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 2 or rgb.dtype != np.uint8:
        raise ValueError("invalid RGB observation")
    # No failure label is inferred from proximity, standstill or the RGB image.
    observed = dict(failure_status="not_established", root_causes=[],
                    causal_confidence=None, nearest_scan_return_m=float(ranges[valid].min()),
                    valid_scan_returns=int(valid.sum()), position_odom_m=list(pos),
                    velocity_base_m_s=list(vel), rgb_shape=list(rgb.shape),
                    rgb_sha256=hashlib.sha256(rgb.tobytes()).hexdigest())
    # A declared missing-input counterfactual: withhold the scan ONLY from
    # the explainer. No sensor is disabled, no failure or causal truth is asserted.
    event = FailureEvent(FailureType.SENSOR_FAULT, times[1] / 1e9, pos, vel,
                         frame=rgb, sensor_readings=None)
    report = MultimodalFailureExplainer(use_vlm=False, use_causal=False).explain(event)
    native = report.to_dict()
    if native["root_causes"] or native["failure_type"] != "sensor_fault":
        raise RuntimeError("native explainer violated abstention contract")
    # The native confidence is a heuristic constant and its actions are not
    # validated advice for this robot. Do not expose either as live conclusions.
    return dict(passed=True, observed=observed, stamp_ns=dict(scan=times[0], odom=times[1], rgb=times[2]),
                synchronization_span_ns=max(times)-min(times),
                counterfactual=dict(label_source="declared diagnostic input omission",
                                    actual_sensor_fault=False, scan_withheld_from_explainer=True,
                                    native_failure_type=native["failure_type"],
                                    scene_description=native["scene_description"],
                                    root_causes=[], causal_confidence=None,
                                    stl_summary=native["stl_summary"],
                                    corrective_actions_executed=False),
                vlm_enabled=False, causal_enabled=False, independent_failure_labels=0,
                scope="Live simulated LiDAR, wheel odometry and RGB context; declared missing-input explainer exercise only. No observed failure, VLM inference, causal attribution, or physical validation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--clearance", type=float, required=True)
    args = parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID") != "76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        parser.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance <= 0:
        parser.error("invalid clearance")
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan, Image

    from collections import deque
    scans, odometry, images = deque(maxlen=32), deque(maxlen=128), deque(maxlen=8)
    rejected = dict(scan=0, odom=0, rgb=0)

    def stamp(msg):
        return msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec

    def append(rows, msg, frame, kind, make):
        t = stamp(msg)
        if msg.header.frame_id != frame or t <= 0 or (rows and t <= rows[-1]["stamp_ns"]):
            rejected[kind] += 1
            return
        try:
            rows.append(dict(stamp_ns=t, **make(msg)))
        except ValueError:
            rejected[kind] += 1

    def on_scan(msg):
        append(scans, msg, "scan_link", "scan", lambda m: dict(
            ranges=np.asarray(m.ranges, dtype=float), range_min=m.range_min, range_max=m.range_max,
            angle_min=m.angle_min, angle_increment=m.angle_increment))

    def on_odom(msg):
        if msg.child_frame_id != "base_footprint":
            rejected["odom"] += 1
            return
        append(odometry, msg, "odom", "odom", lambda m: dict(
            xy=[m.pose.pose.position.x, m.pose.pose.position.y],
            velocity=[m.twist.twist.linear.x, m.twist.twist.linear.y]))

    def on_rgb(msg):
        if msg.height * msg.width > 2_000_000:
            rejected["rgb"] += 1
            return
        append(images, msg, "rgb_optical_frame", "rgb", lambda m: dict(
            rgb=rgb_array(m.data, m.height, m.width, m.step, m.encoding),
            source_sha256=hashlib.sha256(bytes(m.data)).hexdigest()))

    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(id="C20", passed=False, actuation_commanded=False, physical_robot_trials=0)
    rclpy.init()
    node = Node("c20_clarity_failure_evidence")
    try:
        subs = [node.create_subscription(t, name, cb, qos_profile_sensor_data) for t, name, cb in
                ((LaserScan, "/scan", on_scan), (Odometry, "/odom", on_odom), (Image, "/rgb", on_rgb))]
        deadline = time.monotonic() + 60
        pair = None
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
            pair = aligned(scans, odometry, images)
            if pair is not None:
                break
        if pair is None:
            raise RuntimeError("no synchronized LiDAR/odometry/RGB observations")
        scan, odom, image = pair
        np.savez_compressed(args.out / "observations.npz", ranges=scan["ranges"], rgb=image["rgb"],
                            xy=odom["xy"], velocity=odom["velocity"],
                            stamps_ns=[x["stamp_ns"] for x in pair],
                            scan_geometry=[scan[k] for k in ("range_min", "range_max", "angle_min", "angle_increment")])
        result.update(evaluate(*pair), source_rgb_sha256=image["source_sha256"])
        json.dumps(result, allow_nan=False)
    except Exception as exc:
        result = dict(id="C20", passed=False, actuation_commanded=False, physical_robot_trials=0,
                      failure=f"{type(exc).__name__}: {exc}")
    finally:
        result["rejected_observations"] = rejected
        (args.out / "research.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
