"""Diagnostic-only ROS 2 adapter for assembled C02/C03/C04 observations."""
from dataclasses import asdict
from importlib import import_module

import rclpy
from rclpy.node import Node
from dynnav_research_interfaces.msg import MissionSnapshot, RiskReturnPair

m = import_module("contributions.05_safe_mode_navigation.code.mission_pair_producer")


class ProducerNode(Node):
    def __init__(self):
        super().__init__("dynnav_mission_pair_producer")
        defaults = m.Config("session", "map")
        self.declare_parameter("context_id", "")
        self.declare_parameter("frame_id", defaults.frame_id)
        keys = ("max_age_s", "max_skew_s", "horizon_s", "footprint_m",
                "radius_cap_m", "lambda_value", "alpha", "return_tau")
        for key in keys:
            self.declare_parameter(key, getattr(defaults, key))
        cfg = m.Config(self.get_parameter("context_id").value,
                       self.get_parameter("frame_id").value,
                       **{key: self.get_parameter(key).value for key in keys})
        self.producer = m.MissionPairProducer(cfg)
        self.pub = self.create_publisher(RiskReturnPair, "/dynnav/risk_return_pair", 10)
        self.sub = self.create_subscription(MissionSnapshot, "/dynnav/mission_snapshot",
                                            self.receive, 1)

    def now_s(self):
        return self.get_clock().now().nanoseconds / 1e9

    def receive(self, msg):
        uncertainty = m.route.Packet(
            msg.uncertainty_issued, msg.uncertainty_radius_m,
            msg.uncertainty_time_s, msg.uncertainty_horizon_s,
            msg.uncertainty_quality_ok)
        candidates = tuple(m.route.Candidate(
            c.name, c.length_m, c.min_clearance_m, tuple(c.risk_samples))
            for c in msg.candidates)
        snapshot = m.Snapshot(
            msg.context_id, msg.frame_id, msg.risk_sequence, msg.return_sequence,
            msg.risk_time_s, msg.return_time_s, uncertainty, candidates,
            msg.width, msg.height, list(msg.free_mask), list(msg.irreversibility),
            (msg.base_row, msg.base_col), (msg.current_row, msg.current_col))
        started = self.now_s()
        result = self.producer.process(snapshot, started)
        if result.pair is None:
            self.get_logger().warning(result.reason)
            return
        data = asdict(result.pair)
        finished = self.now_s()
        times = (msg.risk_time_s, msg.return_time_s, msg.uncertainty_time_s)
        # Recheck source age after computing the grid, before publication.
        if (finished < started or not all(
                0 <= finished-t < self.producer.cfg.max_age_s for t in times)):
            data.update(risk_valid=False, return_valid=False, risk_proxy=0.0,
                        return_cost=data["unreachable_cost"])
            self.get_logger().warning("source_expired_during_processing")
        elif result.reason != "evaluated":
            self.get_logger().warning(result.reason)
        out = RiskReturnPair()
        for key, value in data.items():
            setattr(out, key, value)
        self.pub.publish(out)


def main():
    rclpy.init()
    node = None
    try:
        node = ProducerNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
