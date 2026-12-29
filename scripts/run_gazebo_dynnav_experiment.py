#!/usr/bin/env python3
"""
Run a DynNav experiment inside a live Gazebo Harmonic simulation.

Usage:
    python3 scripts/run_gazebo_dynnav_experiment.py \
        --config configs/gazebo_dynnav_protocol.yaml \
        --output results/gazebo_dynnav/

Requires ROS 2 Jazzy + Nav2 + Gazebo Harmonic to be running and the
DynNav ROS 2 workspace to be sourced.  The script sends navigation goals
via the Nav2 action server and records return-path metrics.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import yaml


def _require_ros2() -> None:
    try:
        import rclpy  # noqa: F401
    except ImportError:
        print("ERROR: rclpy not available. Source ROS 2 Jazzy + workspace first.", file=sys.stderr)
        sys.exit(1)


def load_config(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def run_experiment(config: dict, output_dir: Path) -> dict:
    _require_ros2()
    import rclpy
    from geometry_msgs.msg import PoseStamped
    from nav2_msgs.action import NavigateToPose
    from rclpy.action import ActionClient
    from rclpy.node import Node

    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    class NavExperimentNode(Node):
        def __init__(self) -> None:
            super().__init__("dynnav_experiment")
            self._client = ActionClient(self, NavigateToPose, "navigate_to_pose")

        def send_goal(self, x: float, y: float, label: str) -> dict:
            self.get_logger().info(f"Sending goal: {label} ({x:.2f}, {y:.2f})")
            goal = NavigateToPose.Goal()
            goal.pose = PoseStamped()
            goal.pose.header.frame_id = "map"
            goal.pose.pose.position.x = x
            goal.pose.pose.position.y = y
            goal.pose.pose.orientation.w = 1.0

            self._client.wait_for_server(timeout_sec=30.0)
            t0 = time.time()
            future = self._client.send_goal_async(goal)
            rclpy.spin_until_future_complete(self, future, timeout_sec=10.0)
            goal_handle = future.result()
            if not goal_handle or not goal_handle.accepted:
                return {"label": label, "status": "REJECTED", "elapsed_s": 0.0}

            result_future = goal_handle.get_result_async()
            rclpy.spin_until_future_complete(self, result_future, timeout_sec=120.0)
            elapsed = time.time() - t0
            status = "SUCCESS" if result_future.result() else "TIMEOUT"
            return {"label": label, "x": x, "y": y, "status": status, "elapsed_s": round(elapsed, 3)}

    rclpy.init()
    node = NavExperimentNode()
    waypoints = config.get("waypoints", [])
    for wp in waypoints:
        result = node.send_goal(wp["x"], wp["y"], wp.get("label", f"wp_{len(results)}"))
        results.append(result)
        print(f"  {result['label']}: {result['status']} ({result.get('elapsed_s', 0):.1f}s)")

    node.destroy_node()
    rclpy.shutdown()
    return {"waypoints": results, "total": len(results), "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ")}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DynNav Gazebo experiment")
    parser.add_argument("--config", default="configs/gazebo_dynnav_protocol.yaml")
    parser.add_argument("--output", default="results/gazebo_dynnav/")
    args = parser.parse_args()

    config = load_config(args.config)
    output_dir = Path(args.output)

    print("=== DynNav Gazebo Experiment ===")
    print(f"  Config:  {args.config}")
    print(f"  Output:  {args.output}")
    print()

    summary = run_experiment(config, output_dir)

    out_file = output_dir / "experiment_results.json"
    with open(out_file, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults saved: {out_file}")


if __name__ == "__main__":
    main()
