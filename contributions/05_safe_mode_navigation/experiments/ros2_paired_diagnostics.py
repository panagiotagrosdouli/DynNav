"""Typed C04/C05 pair consumer; publishes diagnostics only."""
import argparse
import json
import math
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from pair_ingress import Pair, PairIngress
from paired_supervisor import PairedSupervisor
from safe_mode_controller import SafeModeController


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context-id", required=True)
    parser.add_argument("--max-age", type=float, default=2.0)
    args = parser.parse_args()
    if not args.context_id.strip() or not math.isfinite(args.max_age) or args.max_age <= 0:
        parser.error("nonempty context and finite positive max-age required")

    import rclpy
    from rclpy.clock import Clock, ClockType
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import String
    from dynnav_research_interfaces.msg import RiskReturnPair

    class Diagnostics(Node):
        def __init__(self):
            super().__init__("dynnav_paired_diagnostics")
            self.ingress = PairIngress(PairedSupervisor(SafeModeController(), args.max_age),
                                       args.context_id)
            qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.pub = self.create_publisher(String, "/dynnav/paired_diagnostics", qos)
            self.sub = self.create_subscription(RiskReturnPair, "/dynnav/risk_return_pair",
                                                self.receive, 10)
            self.steady = Clock(clock_type=ClockType.STEADY_TIME)
            self.timer = self.create_timer(min(0.1, args.max_age / 4),
                                           self.watchdog, clock=self.steady)
            self.watchdog()

        def publish_receipt(self, receipt, input_ids=None):
            decision = receipt.decision
            msg = String()
            msg.data = json.dumps({
                **decision.output.to_dict(),
                "ingress_reason": receipt.reason,
                "policy_reason": decision.reason,
                "consumed_pair": decision.consumed_pair,
                "context_id": args.context_id,
                "input_sequences": input_ids,
                "last_accepted_sequences": self.ingress.last_ids,
                "freshness_basis": "LOCAL_RECEIPT_NOT_SOURCE_AGE",
                "actuation_commanded": False,
            }, allow_nan=False, sort_keys=True)
            self.pub.publish(msg)

        def receive(self, msg):
            pair = Pair(msg.context_id, msg.risk_sequence, msg.return_sequence,
                        msg.risk_valid, msg.return_valid, msg.risk_proxy,
                        msg.return_cost, msg.unreachable_cost)
            self.publish_receipt(self.ingress.receive(pair, time.monotonic()),
                                 (msg.risk_sequence, msg.return_sequence))

        def watchdog(self):
            self.publish_receipt(self.ingress.poll(time.monotonic()))

    rclpy.init()
    node = Diagnostics()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
