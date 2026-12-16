"""Read-only, bounded runtime commissioning probe for live SLAM (simulation only)."""
import argparse
import json
import math
from pathlib import Path
import time

import rclpy
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener
from occupancy_export import validate_grid


class Probe(Node):
    def __init__(self, base_frame="base_link"):
        super().__init__("dynnav_live_slam_probe")
        self.base_frame = base_frame
        self.clock_progress_time = None
        self.accepted_grid = None
        self.first_clock = None
        self.last_clock = None
        self.clock_epoch = 0
        self.scan_time = None
        self.odom_time = None
        self.map_info = None
        self.tf = Buffer()
        self.listener = TransformListener(self.tf, self)
        map_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.subs = [
            self.create_subscription(Clock, "/clock", self.on_clock, qos_profile_sensor_data),
            self.create_subscription(LaserScan, "/scan", self.on_scan, qos_profile_sensor_data),
            self.create_subscription(Odometry, "/odom", self.on_odom, qos_profile_sensor_data),
            self.create_subscription(OccupancyGrid, "/map", self.on_map, map_qos),
        ]
        self.action = ActionClient(self, NavigateToPose, "/navigate_to_pose")
        self.lifecycle_clients = {name: self.create_client(GetState, f"/{name}/get_state")
                        for name in ("planner_server", "controller_server", "bt_navigator")}
        self.pending = {}
        self.pending_times = {}
        self.states = {}
        self.state_times = {}

    def on_clock(self, msg):
        stamp = msg.clock.sec * 1_000_000_000 + msg.clock.nanosec
        if self.last_clock is None:
            self.first_clock = stamp
        elif stamp < self.last_clock:
            self.clock_epoch += 1
            self.first_clock = stamp
            self.clock_progress_time = None
            self.scan_time = self.odom_time = None
            self.map_info = self.accepted_grid = None
        elif stamp > self.last_clock:
            self.clock_progress_time = time.monotonic()
        self.last_clock = stamp

    def on_scan(self, msg):
        self.scan_time = None
        if (msg.header.frame_id and math.isfinite(msg.range_min) and math.isfinite(msg.range_max)
                and 0 <= msg.range_min < msg.range_max and any(math.isfinite(x) and msg.range_min <= x <= msg.range_max
                                       for x in msg.ranges)):
            self.scan_time = time.monotonic()

    def on_odom(self, msg):
        self.odom_time = None
        p = msg.pose.pose.position
        if msg.header.frame_id and msg.child_frame_id and all(math.isfinite(x) for x in (p.x, p.y, p.z)):
            self.odom_time = time.monotonic()

    def on_map(self, msg):
        self.map_info = self.accepted_grid = None
        try:
            validate_grid(msg)
        except ValueError:
            return
        known = sum(0 <= v <= 100 for v in msg.data)
        free = sum(v == 0 for v in msg.data)
        if known and free:
            self.accepted_grid = msg
            self.map_info = {"width": msg.info.width, "height": msg.info.height,
                             "resolution_m": msg.info.resolution, "known_cells": known,
                             "free_cells": free}

    def snapshot(self):
        now = time.monotonic()
        for name, client in self.lifecycle_clients.items():
            future = self.pending.get(name)
            if not client.service_is_ready():
                self.states.pop(name, None)
                self.state_times.pop(name, None)
                if future is not None:
                    client.remove_pending_request(future)
                    self.pending.pop(name, None)
                    self.pending_times.pop(name, None)
                continue
            if future is not None and future.done():
                try:
                    self.states[name] = future.result().current_state.label
                    self.state_times[name] = now
                except Exception:
                    self.states[name] = "unavailable"
                self.pending.pop(name)
                self.pending_times.pop(name, None)
            elif future is not None and now - self.pending_times[name] >= 5:
                client.remove_pending_request(future)
                self.pending.pop(name)
                self.pending_times.pop(name)
                self.states.pop(name, None)
                self.state_times.pop(name, None)
            elif future is None:
                self.pending[name] = client.call_async(GetState.Request())
                self.pending_times[name] = now
        checks = {
            "clock_advanced": (self.first_clock is not None and self.last_clock is not None
                               and self.last_clock > self.first_clock and self.clock_progress_time is not None
                               and now - self.clock_progress_time < 5),
            "fresh_valid_scan": self.scan_time is not None and now - self.scan_time < 5,
            "fresh_valid_odom": self.odom_time is not None and now - self.odom_time < 5,
            "valid_live_map": self.map_info is not None,
            "tf_map_odom": self.tf.can_transform("map", "odom", Time()),
            "tf_odom_base": self.tf.can_transform("odom", self.base_frame, Time()),
            "navigate_action_available": self.action.server_is_ready(),
            "nav2_lifecycle_active": all(self.states.get(n) == "active" and now - self.state_times.get(n, -math.inf) < 5
                                         for n in self.lifecycle_clients),
        }
        return {"checks": checks, "map": self.map_info, "lifecycle": dict(self.states),
                "clock_epoch": self.clock_epoch}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=180)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be positive and finite")
    rclpy.init()
    node = Probe()
    start = time.monotonic()
    report = {}
    ready_since = None
    try:
        while rclpy.ok() and time.monotonic() - start < args.timeout:
            rclpy.spin_once(node, timeout_sec=0.1)
            report = node.snapshot()
            if all(report["checks"].values()):
                if ready_since is None:
                    ready_since = time.monotonic()
                elif time.monotonic() - ready_since >= 2:
                    break
            else:
                ready_since = None
        passed = bool(ready_since is not None and time.monotonic() - ready_since >= 2
                      and report and all(report["checks"].values()))
        report.update(passed=passed, wall_seconds=time.monotonic() - start,
                      scope="Gazebo live SLAM readiness only; no goal or safety claim")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if passed:
            from occupancy_export import save
            save(node.accepted_grid, args.out.parent)
        args.out.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
        return 0 if passed else 1
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
