#!/usr/bin/env python3
"""Legacy ROS 2 frontier goal publisher; does not execute navigation actions."""

import math

import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from .cpp_manager import CPPManager


class CPPNode(Node):
    def __init__(self):
        super().__init__("cpp_node")
        map_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.map_sub = self.create_subscription(OccupancyGrid, "/map", self.map_callback, map_qos)
        self.pose_sub = self.create_subscription(PoseStamped, "/robot_pose", self.pose_callback, 10)
        self.goal_pub = self.create_publisher(PoseStamped, "/cpp_goal", 10)
        self.occupancy = None
        self.geometry = None
        self.cpp_manager = None
        self.current_pose = None
        self.pose_received_ns = None
        self.declare_parameter("max_pose_age_s", 5.0)
        self.timer = self.create_timer(2.0, self.timer_callback)

    def map_callback(self, msg):
        info = msg.info
        q = info.origin.orientation
        try:
            if not msg.header.frame_id or info.width <= 0 or info.height <= 0:
                raise ValueError("missing frame or invalid dimensions")
            if len(msg.data) != info.width * info.height:
                raise ValueError("occupancy length does not match dimensions")
            data = np.asarray(msg.data, dtype=np.int16).reshape((info.height, info.width))
            if np.any((data < -1) | (data > 100)):
                raise ValueError("invalid ROS occupancy values")
            norm = math.sqrt(q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w)
            if not math.isfinite(norm) or norm <= 0 or abs(q.x/norm) > 1e-6 or abs(q.y/norm) > 1e-6:
                raise ValueError("origin must have a valid planar quaternion")
            yaw = 2 * math.atan2(q.z/norm, q.w/norm)
            geometry = (msg.header.frame_id, info.width, info.height, info.resolution,
                        info.origin.position.x, info.origin.position.y, yaw)
            if geometry != self.geometry:
                self.cpp_manager = CPPManager(*geometry[1:])
                self.geometry = geometry
                self.current_pose = None
                self.pose_received_ns = None
            self.occupancy = data
        except (ValueError, OverflowError) as exc:
            self.occupancy = self.geometry = self.cpp_manager = self.current_pose = None
            self.pose_received_ns = None
            self.get_logger().warning(f"Rejected occupancy map: {exc}")

    def pose_callback(self, msg):
        if self.cpp_manager is None or msg.header.frame_id != self.geometry[0]:
            self.current_pose = None
            self.pose_received_ns = None
            return
        position = msg.pose.position
        if self.cpp_manager.update_pose(position.x, position.y) is None:
            self.current_pose = None
            self.pose_received_ns = None
            return
        self.current_pose = msg
        self.pose_received_ns = self.get_clock().now().nanoseconds

    def timer_callback(self):
        if self.cpp_manager is None or self.occupancy is None or self.current_pose is None:
            return
        age = (self.get_clock().now().nanoseconds - self.pose_received_ns) / 1e9
        limit = self.get_parameter("max_pose_age_s").value
        if not math.isfinite(limit) or limit <= 0 or not 0 <= age <= limit:
            return
        goal_cell = self.cpp_manager.decide_next_goal(self.occupancy)
        if goal_cell is None:
            self.get_logger().info("No reachable unvisited frontier in the current map.")
            return
        gx, gy = self.cpp_manager.cg.cell_center(goal_cell)
        goal = PoseStamped()
        goal.header.frame_id = self.geometry[0]
        goal.header.stamp = self.get_clock().now().to_msg()
        goal.pose.position.x = gx
        goal.pose.position.y = gy
        goal.pose.orientation.w = 1.0
        self.goal_pub.publish(goal)


def main(args=None):
    rclpy.init(args=args)
    node = CPPNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
