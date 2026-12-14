"""Actual ROS2 Float64 risk replay of a pinned FR079 recording (not LaserScan or actuation)."""
import argparse
import json
from pathlib import Path
import time

from eval_native_cross_site_pareto import read_site, proxy, SafeModeConfig, SafeModeController

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    scans = read_site("fr079", args.cache)
    risks = [1. if fault else risk for _, ranges in scans for risk, fault in [proxy("fr079", ranges)]]

    import rclpy
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Float64, String

    rclpy.init()
    node = Node("c05_fr079_recorded_risk_roundtrip")
    pub = node.create_publisher(Float64, "/c05/risk_proxy", 10)
    inbox = []
    sub = node.create_subscription(String, "/c05/mode_diagnostics",
                                   lambda m: inbox.append(json.loads(m.data)),
                                   QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    reference = SafeModeController(SafeModeConfig(emergency_exit_risk=.65, emergency_exit_count=5))
    reference.update(float("nan"))

    def wait_count(n, timeout=15):
        deadline = time.monotonic() + timeout
        while len(inbox) < n and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.05)
        if len(inbox) != n:
            raise RuntimeError(f"Expected {n} diagnostics; got {len(inbox)}")

    try:
        deadline = time.monotonic() + 15
        while pub.get_subscription_count() == 0:
            if time.monotonic() >= deadline:
                raise RuntimeError("DDS subscriber discovery timed out")
            rclpy.spin_once(node, timeout_sec=.1)
        wait_count(1)
        assert inbox[0]["input_status"] == "missing_at_startup"
        assert inbox[0]["state"] == "EMERGENCY_STOP" and inbox[0]["speed_scale"] == 0
        rows = []
        for i, risk in enumerate(risks):
            expected = reference.update(risk)
            msg = Float64()
            msg.data = risk
            pub.publish(msg)
            wait_count(i + 2)
            observed = inbox[-1]
            assert observed["input_status"] == "observation", observed
            assert observed["input_kind"] == "scalar"
            assert observed["risk"] == expected.risk
            assert observed["state"] == expected.state.value
            assert observed["speed_scale"] == expected.speed_scale
            assert observed["recovery_counter"] == expected.recovery_counter
            assert not observed["actuation_commanded"]
            rows.append({"scan_index": i, "recorded_timestamp": scans[i][0], "risk": risk, "state": observed["state"]})
        # The timeout must be observed even if the last recorded state is already STOP.
        wait_count(len(risks) + 2, timeout=20)
        assert inbox[-1]["input_status"] == "arrival_timeout"
        assert inbox[-1]["state"] == "EMERGENCY_STOP" and inbox[-1]["speed_scale"] == 0
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({
            "scope": "Actual ROS2 scalar risk pub/sub; accelerated ACK-paced, not original sensor timing or LaserScan; startup watchdog differs from offline initial state.",
            "scans_sent": len(risks), "diagnostics_received": len(inbox),
            "state_agreement": len(rows), "physical_robot_trials": 0,
            "actuation_commanded": False, "startup_stop": True, "timeout_stop": True,
            "rows": rows,
        }, indent=2, allow_nan=False) + "\n")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
