"""Live SLAM frontier explorer using only map, TF and Nav2 NavigateToPose.

This node is simulation/robot-stack agnostic. It never publishes velocity commands,
uses no ground-truth pose, and treats unknown or occupied cells as non-traversable.
The baseline is intentionally conservative: every selected approach cell must
satisfy the configured square clearance and be reachable through known free cells.
"""
import argparse
import json
import math
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener

from frontier_baseline import select_goal
from frontier_navigation import grid_to_world, heading_to, nearest_free_cell, world_to_grid
from occupancy_export import validate_grid


class FrontierExplorer(Node):
    def __init__(self, clearance, base_frame, period, max_goals, once):
        super().__init__("dynnav_frontier_explorer")
        self.clearance = clearance
        self.base_frame = base_frame
        self.max_goals = max_goals
        self.once = once
        self.map_msg = None
        self.excluded = set()
        self.goal_handle = None
        self.goal_count = 0
        self.report = {
            "scope": "live SLAM frontier exploration through Nav2 NavigateToPose",
            "physical_robot_trials": 0,
            "goals": [],
            "passed": False,
        }
        self.tf = Buffer()
        self.listener = TransformListener(self.tf, self)
        self.map_sub = self.create_subscription(
            OccupancyGrid, "/map", self.on_map, 10
        )
        self.action = ActionClient(self, NavigateToPose, "/navigate_to_pose")
        self.timer = self.create_timer(period, self.try_goal)

    def on_map(self, msg):
        try:
            validate_grid(msg)
        except ValueError:
            self.map_msg = None
            return
        if not any(value == 0 for value in msg.data):
            self.map_msg = None
            return
        self.map_msg = msg

    def _grid(self):
        msg = self.map_msg
        if msg is None:
            return None
        width, height = msg.info.width, msg.info.height
        return [list(msg.data[row * width:(row + 1) * width])
                for row in range(height)]

    def _robot_pose(self):
        transform = self.tf.lookup_transform("map", self.base_frame, Time())
        t = transform.transform.translation
        q = transform.transform.rotation
        yaw = math.atan2(
            2.0 * (q.w * q.z + q.x * q.y),
            1.0 - 2.0 * (q.y * q.y + q.z * q.z),
        )
        return (t.x, t.y), yaw

    def try_goal(self):
        if self.goal_handle is not None:
            return
        if self.max_goals > 0 and self.goal_count >= self.max_goals:
            self.report["passed"] = True
            return
        if not self.action.server_is_ready() or self.map_msg is None:
            return
        try:
            robot_xy, _ = self._robot_pose()
        except TransformException:
            return
        msg = self.map_msg
        grid = self._grid()
        start = nearest_free_cell(
            grid,
            world_to_grid(
                robot_xy,
                msg.info.resolution,
                msg.info.origin.position.x,
                msg.info.origin.position.y,
                math.atan2(
                    2.0 * (msg.info.origin.orientation.w * msg.info.origin.orientation.z
                           + msg.info.origin.orientation.x * msg.info.origin.orientation.y),
                    1.0 - 2.0 * (msg.info.origin.orientation.y ** 2
                                 + msg.info.origin.orientation.z ** 2),
                ),
            ),
        )
        if start is None:
            return
        cell = select_goal(
            grid, start, msg.info.resolution, self.clearance, self.excluded
        )
        if cell is None:
            self.report["no_frontier"] = True
            return
        origin_yaw = math.atan2(
            2.0 * (msg.info.origin.orientation.w * msg.info.origin.orientation.z
                   + msg.info.origin.orientation.x * msg.info.origin.orientation.y),
            1.0 - 2.0 * (msg.info.origin.orientation.y ** 2
                         + msg.info.origin.orientation.z ** 2),
        )
        goal_xy = grid_to_world(
            cell, msg.info.resolution, msg.info.origin.position.x,
            msg.info.origin.position.y, origin_yaw
        )
        goal_yaw = heading_to(robot_xy, goal_xy)
        pose = PoseStamped()
        pose.header.frame_id = "map"
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x, pose.pose.position.y = goal_xy
        pose.pose.orientation.z = math.sin(goal_yaw / 2.0)
        pose.pose.orientation.w = math.cos(goal_yaw / 2.0)
        goal = NavigateToPose.Goal()
        goal.pose = pose
        self.excluded.add(cell)
        self.goal_count += 1
        self.report["goals"].append({"cell": list(cell), "world": list(goal_xy)})
        self.report["last_goal"] = list(cell)
        future = self.action.send_goal_async(goal)
        future.add_done_callback(self._goal_response)
        self.get_logger().info("sent frontier goal cell=%s world=(%.3f, %.3f)",
                               cell, goal_xy[0], goal_xy[1])
        if self.once:
            self.timer.cancel()

    def _goal_response(self, future):
        try:
            handle = future.result()
        except Exception as exc:
            self.report["failure"] = f"goal send failed: {exc}"
            return
        if not handle.accepted:
            self.report["failure"] = "Nav2 rejected frontier goal"
            self.goal_handle = None
            return
        self.goal_handle = handle
        result_future = handle.get_result_async()
        result_future.add_done_callback(self._goal_result)

    def _goal_result(self, future):
        try:
            status = future.result().status
        except Exception as exc:
            self.report["failure"] = f"goal result failed: {exc}"
            self.goal_handle = None
            return
        self.report["goals"][-1]["status"] = int(status)
        self.report["goals"][-1]["succeeded"] = status == GoalStatus.STATUS_SUCCEEDED
        self.goal_handle = None
        if status != GoalStatus.STATUS_SUCCEEDED:
            self.report["failure"] = f"Nav2 status {status}"
        elif self.once or (self.max_goals > 0 and self.goal_count >= self.max_goals):
            self.report["passed"] = True

    def close_report(self, output):
        self.report["goal_count"] = self.goal_count
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(self.report, indent=2) + "\n")
        return 0 if self.report.get("passed") else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clearance", type=float, default=0.25)
    parser.add_argument("--base-frame", default="base_link")
    parser.add_argument("--period", type=float, default=1.0)
    parser.add_argument("--max-goals", type=int, default=1)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (not math.isfinite(args.clearance) or args.clearance < 0
            or not math.isfinite(args.period) or args.period <= 0
            or args.max_goals < 0
            or not math.isfinite(args.timeout) or args.timeout <= 0):
        parser.error("clearance >= 0; period and timeout > 0; max-goals >= 0 required")
    rclpy.init()
    node = FrontierExplorer(args.clearance, args.base_frame, args.period,
                            args.max_goals, args.once)
    start = time.monotonic()
    try:
        while rclpy.ok() and time.monotonic() - start < args.timeout:
            rclpy.spin_once(node, timeout_sec=0.1)
            if node.report.get("passed") or node.report.get("failure"):
                break
        if not node.report.get("passed") and "failure" not in node.report:
            node.report["failure"] = "exploration timeout or no eligible frontier"
        print(json.dumps(node.report, indent=2), flush=True)
        return node.close_report(args.out)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
