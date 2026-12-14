"""Read-only live C05 supervisor probe on isolated dedicated simulation.

Relay actual scans only to the diagnostic input; deliberately pause that relay
without changing the original /scan stream or publishing any velocity command.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from record_mission import stop_process

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "contributions/05_safe_mode_navigation/code"
sys.path.insert(0, str(CODE))
from lidar_proximity import proximity_proxy  # noqa: E402


class Probe(Node):
    def __init__(self):
        super().__init__("dedicated_c05_diagnostics_probe")
        self.relay = False
        self.scans = []
        self.forwarded = []
        self.diagnostics = []
        self.pub = self.create_publisher(LaserScan, "/c05/scan", qos_profile_sensor_data)
        self.create_subscription(LaserScan, "/scan", self.scan, qos_profile_sensor_data)
        self.create_subscription(
            String, "/c05/mode_diagnostics", self.diagnostic,
            QoSProfile(depth=100, durability=DurabilityPolicy.TRANSIENT_LOCAL),
        )

    def scan(self, msg):
        stamp = [msg.header.stamp.sec, msg.header.stamp.nanosec]
        if msg.header.frame_id != "scan_link" or len(msg.ranges) != 1080:
            return
        risk, q10 = proximity_proxy(msg.ranges, msg.range_min, msg.range_max)
        row = dict(stamp=stamp, risk=risk, q10_m=q10,
                   arrival_monotonic_s=time.monotonic(),
                   valid_ranges=sum(math.isfinite(x) and msg.range_min <= x <= msg.range_max
                                    for x in msg.ranges),
                   sha256=hashlib.sha256(msg.ranges.tobytes()).hexdigest())
        self.scans.append(row)
        if self.relay:
            self.forwarded.append(row)
            self.pub.publish(msg)

    def diagnostic(self, msg):
        row = json.loads(msg.data)
        row["arrival_monotonic_s"] = time.monotonic()
        self.diagnostics.append(row)

    def until(self, condition, seconds=15.):
        deadline = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < deadline:
            if condition():
                return
            rclpy.spin_once(self, timeout_sec=.05)
        if not condition():
            raise RuntimeError("diagnostic phase deadline expired")

    def observations(self):
        return [r for r in self.diagnostics if r["input_status"] == "observation"]

    def timeouts(self):
        return [r for r in self.diagnostics if r["input_status"] == "arrival_timeout"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID") != "76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        parser.error("isolated simulation only")
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(passed=False, scope="dedicated simulated LiDAR to native C05 diagnostics; no actuation",
                  physical_robot_trials=0, checks={})
    rclpy.init()
    node = Probe()
    child = None
    try:
        with (args.out / "supervisor.log").open("w") as log:
            child = subprocess.Popen(
                [sys.executable, str(CODE.parent / "experiments/ros2_safe_mode_supervisor.py"),
                 "--input", "scan", "--timeout-seconds", "2.0"],
                stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                start_new_session=True,
            )
            node.until(lambda: any(r["input_status"] == "missing_at_startup" for r in node.diagnostics)
                       and node.pub.get_subscription_count() > 0 and len(node.scans) >= 5)
            initial = next(r for r in node.diagnostics if r["input_status"] == "missing_at_startup")
            report["checks"]["startup_diagnostic_stop"] = initial["state"] == "EMERGENCY_STOP" and initial["speed_scale"] == 0
            node.relay = True
            node.until(lambda: len(node.observations()) >= 12)
            node.relay = False
            pause_start = time.monotonic()
            scans_before = len(node.scans)
            previous_timeouts = len(node.timeouts())
            node.until(lambda: len(node.timeouts()) > previous_timeouts and len(node.scans) >= scans_before + 5)
            timeout = node.timeouts()[-1]
            report["dropout_diagnostic_delay_after_relay_pause_s"] = timeout["arrival_monotonic_s"] - pause_start
            report["checks"]["diagnostic_dropout_stop"] = (
                timeout["state"] == "EMERGENCY_STOP" and timeout["speed_scale"] == 0
                and timeout["alert_operator"] and timeout["emergency_stop"]
            )
            report["checks"]["original_scan_continued"] = len(node.scans) >= scans_before + 5
            report["checks"]["bounded_arrival_timeout"] = (
                0 <= report["dropout_diagnostic_delay_after_relay_pause_s"] <= 3.5
            )
            before = len(node.observations())
            node.relay = True
            node.until(lambda: len(node.observations()) >= before + 12)
            node.relay = False
            report["checks"]["diagnostics_resume"] = len(node.observations()) >= before + 12
            report["checks"]["actual_valid_scan_samples"] = (
                len({tuple(r["stamp"]) for r in node.forwarded}) >= 24
                and all(r["valid_ranges"] > 0 for r in node.forwarded)
            )
            # DDS arrival may drop samples; require each observed diagnostic to
            # match a forwarded real scan risk without claiming one-to-one pairing.
            report["checks"]["proxy_consistency"] = all(
                any(abs(r["risk"] - s["risk"]) <= 1e-10 for s in node.forwarded)
                for r in node.observations()
            )
            report["checks"]["diagnostic_only"] = all(
                not r["actuation_commanded"] and r["physical_robot_trials"] == 0
                and r["risk_is_proximity_proxy"]
                for r in node.diagnostics
            )
            report["checks"]["supervisor_alive"] = child.poll() is None
            report["passed"] = all(report["checks"].values())
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        report["failure"] = f"{type(exc).__name__}: {exc}"
    finally:
        if child is not None:
            report["supervisor_stop"] = stop_process(child)
        report.update(actual_scans=node.scans, forwarded=node.forwarded,
                      diagnostics=node.diagnostics,
                      interpretation="arrival timeout only; no source timestamp validation, collision probability or measured braking")
        (args.out / "c05_diagnostics.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("actual_scans","forwarded","diagnostics")}), flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
