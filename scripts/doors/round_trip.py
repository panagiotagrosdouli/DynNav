"""Drive to the goal, shut the doors that were set off, and drive home.

Whether a door shuts is drawn from its probability with --seed, after the robot
has reached the goal. The robot is not told: it has to see the shut door.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener


def crosses(a, b, c, d) -> bool:
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) > 0.0

    return side(c, d, a) != side(c, d, b) and side(a, b, c) != side(a, b, d)


class RoundTrip(Node):
    def __init__(self, scene: dict):
        super().__init__("door_round_trip", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.scene = scene
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.client = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.reports: list[dict] = []
        self.track: list[tuple[float, float, float]] = []
        self.used: list[str] = []
        self.last = None  # not rounded: a rounded point can jump over a door line unseen
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, "/planner_server/GridBased/report", self.on_report, latched)

    def on_report(self, message: String) -> None:
        report = json.loads(message.data)
        if not self.reports or self.reports[-1] != report:
            self.reports.append(report)

    def pose(self):
        try:
            t = self.buffer.lookup_transform("map", "base_footprint", rclpy.time.Time()).transform.translation
        except Exception:  # noqa: BLE001 - the transform is simply not there yet
            return None
        return t.x, t.y

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def follow(self) -> None:
        at = self.pose()
        if at is None:
            return
        if self.last is not None:
            if math.dist(self.last, at) < 0.03:
                return
            for name, door in self.scene["doors"].items():
                if name not in self.used and crosses(self.last, at, door["from"], door["to"]):
                    self.used.append(name)
        self.last = at
        self.track.append((round(self.now(), 2), round(at[0], 3), round(at[1], 3)))

    def drive(self, target, limit: float) -> dict:
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x, goal.pose.pose.position.y = map(float, target)
        goal.pose.pose.orientation.w = 1.0
        sent = self.client.send_goal_async(goal)
        while not sent.done():
            rclpy.spin_once(self, timeout_sec=0.05)
        handle = sent.result()
        if not handle.accepted:
            return {"outcome": "rejected"}
        started = self.now()
        result = handle.get_result_async()
        while not result.done():
            rclpy.spin_once(self, timeout_sec=0.05)
            self.follow()
            if self.now() - started > limit:
                handle.cancel_goal_async()
                return {"outcome": "timeout", "sim_seconds": round(self.now() - started, 1), **self.error(target)}
        reached = result.result().status == GoalStatus.STATUS_SUCCEEDED
        return {
            "outcome": "reached" if reached else "failed",
            "sim_seconds": round(self.now() - started, 1),
            **self.error(target),
        }

    def error(self, target) -> dict:
        at = self.pose()
        return {"distance_to_target_m": round(math.dist(at, target), 3) if at else None}

    def settle(self, seconds: float) -> None:
        until = self.get_clock().now() + Duration(seconds=seconds)
        while self.get_clock().now() < until:
            rclpy.spin_once(self, timeout_sec=0.05)
            self.follow()


def shut(name: str, door: dict) -> None:
    x, y = ((a + b) / 2 for a, b in zip(door["from"], door["to"], strict=True))
    request = f'name: "door_{name}", position: {{x: {x}, y: {y}, z: 0.41}}'
    command = ["gz", "service", "-s", "/world/fleet/set_pose", "--reqtype", "gz.msgs.Pose"]
    command += ["--reptype", "gz.msgs.Boolean", "--timeout", "5000", "--req", request]
    answer = subprocess.run(command, capture_output=True, text=True, check=True).stdout
    if "true" not in answer:
        raise RuntimeError(f"Gazebo did not move door {name}: {answer!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, required=True, help="folder written by build_scene.py")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--limit", type=float, default=300.0, help="simulated seconds for each way")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    scene = json.loads((args.scene / "scene.json").read_text())
    rclpy.init()
    node = RoundTrip(scene)
    row = {"mode": scene["mode"], "seed": args.seed, "evidence_level": "Gazebo and Nav2, no physical robot"}
    try:
        deadline = time.monotonic() + 120.0
        while time.monotonic() < deadline and (node.pose() is None or not node.client.server_is_ready()):
            rclpy.spin_once(node, timeout_sec=0.1)
        if node.pose() is None or not node.client.server_is_ready():
            row["setup"] = "Nav2 did not become ready"
        else:
            node.settle(5.0)
            row["out"] = node.drive(scene["goal"], args.limit)
            row["doors_used"] = list(node.used)
            row["planned"] = node.reports[-1] if node.reports else None
            rng = random.Random(args.seed)
            draw = {name: rng.random() for name in scene["doors"]}
            row["shut"] = []
            for name in node.used:
                door = scene["doors"][name]
                if door["closes"] and draw[name] < door["probability"] and door["closes"] not in row["shut"]:
                    shut(door["closes"], scene["doors"][door["closes"]])
                    row["shut"].append(door["closes"])
            if row["out"]["outcome"] == "reached":
                node.settle(2.0)
                row["back"] = node.drive(scene["safe_point"], args.limit)
            row["returned"] = row.get("back", {}).get("outcome") == "reached" and (
                row["back"]["distance_to_target_m"] < 0.35
            )
    finally:
        row["track"] = node.track
        row["reports"] = node.reports
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(row) + "\n")
        print(json.dumps({k: v for k, v in row.items() if k not in ("track", "reports")}))
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
