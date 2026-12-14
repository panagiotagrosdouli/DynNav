"""Live ROS 2 diagnostic roundtrip on synthetic scalar observations."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--pareto", action="store_true", help="Expect explicit 0.65 / 5 emergency exit configuration")
    args = parser.parse_args()
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Float64, String

    recovery = [0.2] * 6
    recovery_states = ["EMERGENCY_STOP"] * 2 + ["SAFE_MODE"] * 3 + ["NORMAL"]
    if args.pareto:
        recovery = [0.6] * 5 + [0.2] * 3
        recovery_states = ["EMERGENCY_STOP"] * 4 + ["SAFE_MODE"] * 3 + ["NORMAL"]
    invalid_index = 2 * len(recovery) + 4
    sequence = recovery + [0.2, 0.75, 0.75, 0.98] + recovery + [float("nan")] + recovery
    expected = recovery_states + ["NORMAL", "NORMAL", "SAFE_MODE", "EMERGENCY_STOP"] + recovery_states + [
        "EMERGENCY_STOP"
    ] + recovery_states
    rclpy.init()
    node = Node("c05_actual_ros2_mode_test")
    pub = node.create_publisher(Float64, "/c05/risk_proxy", 10)
    responses = []
    qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    sub = node.create_subscription(
        String, "/c05/mode_diagnostics", lambda m: responses.append(json.loads(m.data)), qos
    )

    def wait_for_count(count, timeout=7):
        deadline = time.monotonic() + timeout
        while len(responses) < count and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.05)
        if len(responses) != count:
            raise RuntimeError(f"Expected {count} diagnostics, got {len(responses)}")

    def verify_stop(diagnostic, reason):
        assert diagnostic["input_status"] == reason, diagnostic
        assert diagnostic["state"] == "EMERGENCY_STOP", diagnostic
        assert diagnostic["speed_scale"] == 0 and diagnostic["emergency_stop"], diagnostic

    try:
        deadline = time.monotonic() + 15
        while (pub.get_subscription_count() == 0 or node.count_publishers("/c05/mode_diagnostics") == 0):
            if time.monotonic() >= deadline:
                raise RuntimeError("C05 ROS2 supervisor discovery timed out")
            rclpy.spin_once(node, timeout_sec=0.1)
        # No risk has been published: require the retained startup stop.
        wait_for_count(1)
        verify_stop(responses[0], "missing_at_startup")
        for index, risk in enumerate(sequence):
            msg = Float64()
            msg.data = risk
            pub.publish(msg)
            wait_for_count(index + 2)
            observed = responses[index + 1]
            assert observed["input_status"] == "observation", observed
            assert observed["state"] == expected[index], (index, observed)
            if index == invalid_index:
                verify_stop(observed, "observation")
                assert observed["transition"] == "INVALID_RISK->EMERGENCY_STOP"

        # Stop the input from NORMAL, not from an already stopped state.
        assert responses[-1]["state"] == "NORMAL"
        wait_for_count(len(sequence) + 2)
        verify_stop(responses[-1], "arrival_timeout")
        assert all(not x["actuation_commanded"] and x["physical_robot_trials"] == 0 for x in responses)
        result = dict(
            evidence="actual_ros2_pubsub_with_synthetic_scalar_risk_sequence",
            messages_sent=len(sequence), messages_received=len(responses),
            watchdog_messages=2, startup_emergency_stop=True, watchdog_emergency_stop=True,
            expected_states=expected, actual_states=[x["state"] for x in responses[1:-1]],
            final_speed_scale=responses[-1]["speed_scale"],
            emergency_stop_on_nan=responses[invalid_index + 1]["emergency_stop"],
            profile="pareto" if args.pareto else "default",
            freshness_basis="local_monotonic_arrival_not_sensor_timestamp",
            physical_robot_trials=0, robot_movement=False, diagnostics=responses,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(json.dumps(result, indent=2, sort_keys=True))
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
