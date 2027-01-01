#!/usr/bin/env python3
"""Send one Nav2 goal to the simulated TurtleBot3 and report what happened.

Start the simulation first, in another terminal:

    ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py headless:=True use_rviz:=False slam:=False planner:=dynnav
"""

from __future__ import annotations

import argparse
import time


def main() -> int:
    """Localise the robot, plan, drive, and return 0 only when the goal was reached."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", type=float, nargs=2, default=(-2.0, -0.5), metavar=("X", "Y"))
    parser.add_argument("--goal", type=float, nargs=2, default=(0.5, -0.5), metavar=("X", "Y"))
    parser.add_argument("--timeout", type=float, default=150.0, help="seconds to drive")
    args = parser.parse_args()
    try:
        import rclpy
        from geometry_msgs.msg import PoseStamped
        from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
        from rclpy.parameter import Parameter
    except ImportError as error:
        parser.exit(2, f"{error}. Run: source /opt/ros/jazzy/setup.bash, and install ros-jazzy-nav2-simple-commander\n")

    rclpy.init()
    navigator = BasicNavigator()
    navigator.set_parameters([Parameter("use_sim_time", value=True)])

    def pose(xy) -> PoseStamped:
        message = PoseStamped()
        message.header.frame_id = "map"
        message.header.stamp = navigator.get_clock().now().to_msg()
        message.pose.position.x, message.pose.position.y = map(float, xy)
        message.pose.orientation.w = 1.0
        return message

    navigator.setInitialPose(pose(args.start))
    navigator.waitUntilNav2Active()
    path = navigator.getPath(pose(args.start), pose(args.goal))
    if path is None:
        print("No path")
        return 1
    print(f"Path with {len(path.poses)} poses")
    navigator.goToPose(pose(args.goal))
    started = time.monotonic()
    while not navigator.isTaskComplete():
        if time.monotonic() - started > args.timeout:
            navigator.cancelTask()
            print("Timed out")
            return 1
    result = navigator.getResult()
    print(f"{result.name} after {time.monotonic() - started:.0f} s")
    return 0 if result == TaskResult.SUCCEEDED else 1


if __name__ == "__main__":
    raise SystemExit(main())
