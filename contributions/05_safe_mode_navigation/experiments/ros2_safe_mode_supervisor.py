"""C05 actual ROS 2 risk-to-safe-mode supervisor (diagnostics ONLY).

Local arrival freshness is not sensor timestamp freshness. No /cmd_vel
publisher, hardware stop, or safety certification is provided.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from risk_feed_watchdog import RiskFeedWatchdog
from safe_mode_controller import SafeModeConfig, SafeModeController


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout-seconds", type=float, default=2.0)
    parser.add_argument("--input", choices=("scalar", "scan"), default="scalar")
    parser.add_argument("--emergency-exit-risk", type=float, default=None)
    parser.add_argument("--emergency-exit-count", type=int, default=None)
    args = parser.parse_args()
    try:
        config = SafeModeConfig(emergency_exit_risk=args.emergency_exit_risk,
                                emergency_exit_count=args.emergency_exit_count)
    except ValueError as exc:
        parser.error(str(exc))
    if not math.isfinite(args.timeout_seconds) or args.timeout_seconds <= 0:
        parser.error("timeout-seconds must be finite and positive")

    import rclpy
    from rclpy.clock import Clock, ClockType
    from rclpy.impl.implementation_singleton import rclpy_implementation
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Float64, String

    if args.input == "scan":
        from sensor_msgs.msg import LaserScan
        from rclpy.qos import qos_profile_sensor_data
        from lidar_proximity import proximity_proxy

    class Supervisor(Node):
        def __init__(self):
            super().__init__("c05_safe_mode_ros2_diagnostics_only")
            self.watchdog = RiskFeedWatchdog(args.timeout_seconds, SafeModeController(config))
            # Retain the latest diagnostic for late-joining subscribers.
            qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.pub = self.create_publisher(String, "/c05/mode_diagnostics", qos)
            if args.input == "scan":
                self.topic = self.create_subscription(
                    LaserScan, "/c05/scan", self.on_scan, qos_profile_sensor_data
                )
            else:
                self.topic = self.create_subscription(Float64, "/c05/risk_proxy", self.on_risk, 10)
            self.on_watchdog()
            self.timer = self.create_timer(0.1, self.on_watchdog, clock=Clock(clock_type=ClockType.STEADY_TIME))

        def publish_output(self, diagnostic):
            msg = String()
            msg.data = json.dumps({
                **diagnostic.output.to_dict(),
                "input_status": diagnostic.input_status,
                "input_kind": args.input,
                "risk_is_proximity_proxy": args.input == "scan",
                "freshness_basis": "LOCAL_MONOTONIC_ARRIVAL_NOT_SENSOR_TIMESTAMP",
                "evidence": "ACTUAL_ROS2_MIDDLEWARE_DIAGNOSTICS_NOT_HARDWARE_SAFETY",
                "physical_robot_trials": 0,
                "physical_robot_movement": False,
                "actuation_commanded": False,
            }, sort_keys=True)
            self.pub.publish(msg)

        def on_scan(self, msg):
            risk, _ = proximity_proxy(msg.ranges, msg.range_min, msg.range_max)
            self.accept_risk(risk)

        def on_risk(self, msg):
            self.accept_risk(msg.data)

        def accept_risk(self, risk):
            for diagnostic in self.watchdog.receive(risk, time.monotonic()):
                self.publish_output(diagnostic)

        def on_watchdog(self):
            diagnostic = self.watchdog.poll(time.monotonic())
            if diagnostic is not None:
                self.publish_output(diagnostic)

    rclpy.init()
    node = Supervisor()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except rclpy_implementation.RCLError:
        # Jazzy can invalidate the context between spin's check and WaitSet creation.
        # Do not suppress a middleware error while the context is still running.
        if rclpy.ok(context=node.context):
            raise
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
