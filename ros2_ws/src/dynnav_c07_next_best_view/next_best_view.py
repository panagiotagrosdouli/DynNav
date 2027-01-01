#!/usr/bin/env python3
"""C07 passive frontier proposal; prepared pose and base in map frame required."""

import json
import math
import time

import numpy as np
import rclpy
from frontier_core import evaluate
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from std_msgs.msg import String


def stamp(header):
    return header.stamp.sec + header.stamp.nanosec / 1e9


class NBVNode(Node):
    def __init__(self):
        super().__init__("next_best_view", namespace="/dynnav/c07")
        self.declare_parameter("max_age_s", 2.0)
        self.declare_parameter("max_skew_s", 0.5)
        self.declare_parameter("max_return_m", 2.0)
        self.declare_parameter("base_frame", "map")
        self.base_frame = self.get_parameter("base_frame").value
        self.declare_parameter("base_x", float("nan"))
        self.declare_parameter("base_y", float("nan"))
        self.age = self.get_parameter("max_age_s").value
        self.skew = self.get_parameter("max_skew_s").value
        self.budget = self.get_parameter("max_return_m").value
        if not self.base_frame.strip():
            raise ValueError("nonempty base_frame required")
        self.base = (self.get_parameter("base_x").value, self.get_parameter("base_y").value)
        if (
            not all(map(math.isfinite, (self.age, self.skew, self.budget, *self.base)))
            or self.age <= 0
            or min(self.skew, self.budget) < 0
        ):
            raise ValueError("finite map-frame base and timing parameters required")
        self.map_msg = self.pose = None
        self.map_receipt = self.pose_receipt = None
        self.pub = self.create_publisher(String, "view_goal", 10)
        self.create_subscription(
            OccupancyGrid, "/map", self.on_map, QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        )
        self.create_subscription(PoseStamped, "robot_pose", self.on_pose, qos_profile_sensor_data)
        self.timer = self.create_timer(0.5, self.tick, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def on_map(self, msg):
        self.map_msg, self.map_receipt = msg, time.monotonic()

    def on_pose(self, msg):
        self.pose, self.pose_receipt = msg, time.monotonic()

    def tick(self):
        row = {"status": "HOLD", "reason": "missing_or_invalid_observations", "actuation_commanded": False}
        try:
            grid, pose = self.map_msg, self.pose
            now = self.get_clock().now().nanoseconds / 1e9
            receipt = time.monotonic()
            if grid is None or pose is None:
                raise ValueError("missing map or pose")
            times = (stamp(grid.header), stamp(pose.header))
            if (
                grid.header.frame_id != self.base_frame
                or grid.header.frame_id != pose.header.frame_id
                or not all(0 <= now - t < self.age and t > 0 for t in times)
                or abs(times[0] - times[1]) > self.skew
                or not all(0 <= receipt - t < self.age for t in (self.map_receipt, self.pose_receipt))
            ):
                raise ValueError("frame or freshness mismatch")
            info = grid.info
            q = info.origin.orientation
            # This adapter only supports planar axis-aligned origins.
            if not (abs(q.x) < 1e-6 and abs(q.y) < 1e-6 and abs(q.z) < 1e-6 and abs(abs(q.w) - 1) < 1e-6):
                raise ValueError("rotated map origin not supported")
            res = info.resolution
            ox, oy = info.origin.position.x, info.origin.position.y
            if (
                not all(map(math.isfinite, (res, ox, oy)))
                or res <= 0
                or min(info.width, info.height) <= 0
                or info.width * info.height > 250000
            ):
                raise ValueError("invalid or oversized map")

            def cell(x, y):
                return (math.floor((y - oy) / res), math.floor((x - ox) / res))

            arr = np.asarray(grid.data, dtype=np.int16).reshape(info.height, info.width)
            p = pose.pose.position
            row = evaluate(arr, cell(p.x, p.y), cell(*self.base), res, max_return_m=self.budget)
            finished = self.get_clock().now().nanoseconds / 1e9
            if finished < now or not all(0 <= finished - t < self.age for t in times):
                raise ValueError("source expired during evaluation")
            if row.get("safe"):
                r, c = row["safe"]["cell"]
                row["proposed_xy_m"] = [ox + (c + 0.5) * res, oy + (r + 0.5) * res]
            row["frame_id"] = grid.header.frame_id
            row["source_stamps_s"] = list(times)
        except (ValueError, TypeError, OverflowError, IndexError) as exc:
            row = {"status": "HOLD", "reason": str(exc), "actuation_commanded": False}
        row["actuation_commanded"] = False
        msg = String()
        msg.data = json.dumps(row, allow_nan=False)
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = None
    try:
        node = NBVNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
