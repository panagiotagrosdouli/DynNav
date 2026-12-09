"""Replay the pinned real Dingo ROS1 LaserScan recording over actual ROS2.

Accelerated acknowledgement-paced replay, NOT original timing, live sensing,
clock synchronization, physical actuation, or a calibrated safety assessment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from lidar_proximity import proximity_proxy
from safe_mode_controller import SafeModeController

BAG_SHA256 = "df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58"
TOPIC = "/laser_scan_front/scan"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    digest = hashlib.sha256(args.bag.read_bytes()).hexdigest()
    if digest != BAG_SHA256:
        raise ValueError(f"Unexpected Dingo recording SHA256: {digest}")

    from rosbags.highlevel import AnyReader
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from sensor_msgs.msg import LaserScan
    from std_msgs.msg import String

    # Decode before publishing, so bag IO does not masquerade as sensor timing.
    scans = []
    front_count = 0
    with AnyReader([args.bag]) as reader:
        connections = [c for c in reader.connections if c.topic == TOPIC and c.msgtype.endswith("/LaserScan")]
        if not connections:
            raise RuntimeError("Pinned bag missing expected front LaserScan")
        for index, (conn, bag_stamp, raw) in enumerate(reader.messages(connections=connections)):
            front_count += 1
            if index % 5 == 0:
                scans.append((bag_stamp, reader.deserialize(raw, conn.msgtype)))
    if front_count != 2400 or len(scans) != 480:
        raise AssertionError(f"Expected 2400 front scans and 480 stride-5 samples, got {front_count}/{len(scans)}")

    rclpy.init()
    node = Node("c05_recorded_scan_replay")
    pub = node.create_publisher(LaserScan, "/c05/scan", 10)
    diagnostics = []
    sub = node.create_subscription(
        String, "/c05/mode_diagnostics", lambda m: diagnostics.append(json.loads(m.data)),
        QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL),
    )

    def wait_count(count):
        deadline = time.monotonic() + 10
        while len(diagnostics) < count and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.05)
        if len(diagnostics) != count:
            raise RuntimeError(f"Expected {count} diagnostics, got {len(diagnostics)}")

    rows = []
    reference = SafeModeController()
    reference.update(float("nan"))  # startup watchdog state is part of the contract
    try:
        deadline = time.monotonic() + 15
        while pub.get_subscription_count() == 0:
            if time.monotonic() >= deadline:
                raise RuntimeError("No matching LaserScan subscriber")
            rclpy.spin_once(node, timeout_sec=0.1)
        wait_count(1)
        assert diagnostics[0]["input_status"] == "missing_at_startup"
        assert diagnostics[0]["speed_scale"] == 0
        for index, (bag_stamp, scan) in enumerate(scans):
            msg = LaserScan()
            msg.header.frame_id = scan.header.frame_id
            msg.header.stamp.sec = scan.header.stamp.sec
            msg.header.stamp.nanosec = scan.header.stamp.nanosec
            for field in ("angle_min", "angle_max", "angle_increment", "time_increment",
                          "scan_time", "range_min", "range_max"):
                setattr(msg, field, float(getattr(scan, field)))
            msg.ranges = scan.ranges.tolist()
            msg.intensities = scan.intensities.tolist()
            risk, q10 = proximity_proxy(msg.ranges, msg.range_min, msg.range_max)
            expected = reference.update(risk)
            pub.publish(msg)
            wait_count(index + 2)
            observed = diagnostics[-1]
            assert observed["input_status"] == "observation", observed
            assert observed["input_kind"] == "scan" and observed["risk_is_proximity_proxy"]
            assert math.isclose(observed["risk"], expected.risk, rel_tol=1e-9, abs_tol=1e-9)
            assert observed["state"] == expected.state.value
            assert observed["speed_scale"] == expected.speed_scale
            assert not observed["actuation_commanded"] and observed["physical_robot_trials"] == 0
            rows.append({"bag_record_time_ns": bag_stamp, "header_time_ns":
                         scan.header.stamp.sec * 1_000_000_000 + scan.header.stamp.nanosec,
                         "frame": msg.header.frame_id, "beam_count": len(msg.ranges),
                         "p10_m": q10, "risk_proxy": observed["risk"], "state": observed["state"],
                         "speed_scale": observed["speed_scale"]})
        wait_count(len(scans) + 2)
        assert diagnostics[-1]["input_status"] == "arrival_timeout"
        assert diagnostics[-1]["state"] == "EMERGENCY_STOP" and diagnostics[-1]["speed_scale"] == 0
        result = {
            "evidence": "PRERECORDED_DINGO_LASERSCAN_ACTUAL_ROS2_REPLAY",
            "source_sha256": digest, "source_topic": TOPIC,
            "replay_timing": "accelerated_acknowledgement_paced_not_original_timing",
            "source_front_scan_count": front_count, "front_scan_stride": 5,
            "scans_sent": len(scans), "diagnostics_received": len(diagnostics),
            "offline_policy_agreement": len(rows), "physical_robot_trials": 0,
            "actuation_commanded": False, "risk_proxy_not_probability": True,
            "state_counts": {state: sum(row["state"] == state for row in rows)
                             for state in ("NORMAL", "SAFE_MODE", "EMERGENCY_STOP")},
            "startup_stop": True, "timeout_stop": True,
            "rows": rows,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        print(json.dumps({k: v for k, v in result.items() if k != "rows"}, sort_keys=True))
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
