"""Diagnostic-only ROS 2 adapter for assembled C02/C03/C04 observations."""
from dataclasses import asdict
from importlib import import_module
import math

import numpy as np

import rclpy
from rclpy.node import Node
from dynnav_research_interfaces.msg import (GridMissionSnapshot, MissionSnapshot,
                                            RiskReturnPair, RouteCandidate)

m = import_module("contributions.05_safe_mode_navigation.code.mission_pair_producer")
grid_source = import_module("contributions.05_safe_mode_navigation.code.grid_candidate_source")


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
        self.declare_parameter("candidate_source", "prepared")
        mode = self.get_parameter("candidate_source").value
        if mode == "prepared":
            self.sub = self.create_subscription(MissionSnapshot, "/dynnav/mission_snapshot",
                                                self.receive, 1)
        elif mode == "grid":
            self.sub = self.create_subscription(GridMissionSnapshot, "/dynnav/grid_mission_snapshot",
                                                self.receive_grid, 1)
        else:
            raise ValueError("candidate_source must be prepared or grid")

    def now_s(self):
        return self.get_clock().now().nanoseconds / 1e9

    def receive_grid(self, msg):
        snapshot = msg.snapshot
        cfg = self.producer.cfg
        now = self.now_s()
        times = (snapshot.risk_time_s, snapshot.return_time_s,
                 snapshot.uncertainty_time_s)
        try:
            if snapshot.candidates:
                raise ValueError("grid mode requires empty prepared candidates")
            w, h = snapshot.width, snapshot.height
            r = snapshot.uncertainty_radius_m
            if (not snapshot.uncertainty_issued or not snapshot.uncertainty_quality_ok
                    or not math.isfinite(r) or not 0 <= r <= cfg.radius_cap_m
                    or snapshot.uncertainty_horizon_s != cfg.horizon_s
                    or (snapshot.context_id, snapshot.frame_id) != (cfg.context_id, cfg.frame_id)
                    or not all(0 <= now-t < cfg.max_age_s for t in times)
                    or max(times)-min(times) > cfg.max_skew_s
                    or min(w, h) <= 0 or w*h > 250_000):
                raise ValueError("invalid or stale grid input")
            routes = grid_source.generate(
                np.asarray(snapshot.free_mask).reshape(h, w),
                np.asarray(msg.risk_grid).reshape(h, w),
                (snapshot.current_row, snapshot.current_col),
                (msg.goal_row, msg.goal_col), msg.resolution_m,
                clearance_floor_m=cfg.footprint_m+r)
            generated = []
            for route in routes:
                candidate = RouteCandidate()
                candidate.name = route.name
                candidate.length_m = route.length_m
                candidate.min_clearance_m = route.min_clearance_m
                candidate.risk_samples = list(route.risk_samples)
                generated.append(candidate)
            snapshot.candidates = generated
        except (ValueError, TypeError, OverflowError) as exc:
            snapshot.candidates = []
            self.get_logger().warning("grid_candidate_generation_hold: " + str(exc))
        # The existing producer rechecks timestamps and sequence IDs after search.
        self.receive(snapshot)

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
