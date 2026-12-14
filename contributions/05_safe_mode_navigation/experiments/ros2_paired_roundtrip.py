"""Prospective ROS 2 typed-message smoke test; synthetic inputs only."""
import argparse
import json
from pathlib import Path
import time

import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from dynnav_research_interfaces.msg import RiskReturnPair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rclpy.init()
    node = rclpy.create_node("dynnav_paired_roundtrip")
    rows = []
    qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    sub = node.create_subscription(String, "/dynnav/paired_diagnostics",
                                   lambda m: rows.append(json.loads(m.data)), qos)
    pub = node.create_publisher(RiskReturnPair, "/dynnav/risk_return_pair", 10)
    report = {"passed": False, "scope": "synthetic middleware; no actuation"}

    def wait(predicate, seconds=8):
        start = time.monotonic()
        while time.monotonic() - start < seconds and rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.05)
            result = predicate()
            if result:
                return result
        raise RuntimeError("timeout awaiting diagnostic")

    def send(i, j, expected, cost=4.0, context="typed-smoke"):
        msg = RiskReturnPair()
        msg.context_id = context
        msg.risk_sequence, msg.return_sequence = i, j
        msg.risk_valid = msg.return_valid = True
        msg.risk_proxy, msg.return_cost, msg.unreachable_cost = 0.1, float(cost), 100.0
        start = len(rows)
        pub.publish(msg)
        return wait(lambda: next((r for r in rows[start:]
                                  if r.get("input_sequences") == [i,j]
                                  and r["ingress_reason"] == expected), None))

    try:
        wait(lambda: pub.get_subscription_count() > 0 and sub.get_publisher_count() > 0)
        startup = wait(lambda: next((r for r in rows if r["policy_reason"] == "missing_pair"), None))
        assert startup["emergency_stop"]
        first = send(1, 1, "new_pair")
        assert first["consumed_pair"] and first["emergency_stop"]
        for _ in range(3):
            duplicate = send(1, 1, "duplicate")
            assert not duplicate["consumed_pair"] and duplicate["emergency_stop"]
        assert send(2, 2, "new_pair")["emergency_stop"]
        assert send(3, 3, "new_pair")["state"] == "SAFE_MODE"
        assert send(4, 4, "new_pair", cost=100)["emergency_stop"]
        assert send(5, 4, "partial_or_regressed_sequence")["emergency_stop"]
        assert send(5, 5, "new_pair")["emergency_stop"]
        assert send(6, 6, "context_mismatch", context="wrong")["emergency_stop"]
        assert send(6, 6, "new_pair")["emergency_stop"]
        before = len(rows)
        expired = wait(lambda: next((r for r in rows[before:]
                        if r["policy_reason"] == "pair_expired"), None))
        assert expired["emergency_stop"]
        assert all(r["actuation_commanded"] is False for r in rows)
        report["passed"] = True
    except Exception as exc:
        report["failure"] = repr(exc)
    finally:
        report["rows"] = rows
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
