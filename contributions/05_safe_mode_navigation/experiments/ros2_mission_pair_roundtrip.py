"""Synthetic native middleware check of C02/C03/C04 producer and C05 consumer."""
import argparse
import json
import time
from pathlib import Path

import rclpy
from dynnav_research_interfaces.msg import GridMissionSnapshot, MissionSnapshot, RiskReturnPair, RouteCandidate
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--grid-source", action="store_true")
    args = parser.parse_args()
    rclpy.init()
    node = rclpy.create_node("mission_pair_roundtrip")
    pairs, diagnostics = [], []
    if args.grid_source:
        pub = node.create_publisher(GridMissionSnapshot, "/dynnav/grid_mission_snapshot", 1)
    else:
        pub = node.create_publisher(MissionSnapshot, "/dynnav/mission_snapshot", 1)
    pair_sub = node.create_subscription(RiskReturnPair, "/dynnav/risk_return_pair",
                                        pairs.append, 10)
    qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    diagnostic_sub = node.create_subscription(
        String, "/dynnav/paired_diagnostics",
        lambda msg: diagnostics.append(json.loads(msg.data)), qos)
    report = {"passed": False, "scope": "synthetic middleware; no actuation",
              "rows": [], "wait_trace": []}

    def wait(phase, predicate, sequence=None, seconds=8):
        start = time.monotonic()
        record = {"phase": phase, "sequence": sequence,
                  "timeout_s": seconds, "status": "interrupted"}
        report["wait_trace"].append(record)
        try:
            while rclpy.ok() and time.monotonic()-start < seconds:
                rclpy.spin_once(node, timeout_sec=0.05)
                value = predicate()
                if value:
                    record["status"] = "observed"
                    return value
            record["status"] = "not_observed"
            raise RuntimeError(f"timeout awaiting middleware observation: {phase}")
        finally:
            record.update(elapsed_s=time.monotonic()-start,
                          received_pairs=len(pairs),
                          received_diagnostics=len(diagnostics))

    def send(seq, closed=False, issued=True):
        msg = MissionSnapshot()
        msg.context_id, msg.frame_id = "mission-smoke", "map"
        msg.risk_sequence = msg.return_sequence = seq
        now = node.get_clock().now().nanoseconds / 1e9
        msg.risk_time_s = msg.return_time_s = msg.uncertainty_time_s = now
        msg.uncertainty_issued = issued
        msg.uncertainty_quality_ok = True
        msg.uncertainty_radius_m, msg.uncertainty_horizon_s = 0.1, 1.0
        a, b = RouteCandidate(), RouteCandidate()
        a.name, a.length_m, a.min_clearance_m, a.risk_samples = "short", 1.0, 0.2, [0.1]
        b.name, b.length_m, b.min_clearance_m, b.risk_samples = "eligible", 2.0, 0.5, [0.1, 0.4]
        msg.candidates = [a, b]
        msg.width, msg.height = 5, 1
        msg.free_mask = [True, True, not closed, True, True]
        msg.irreversibility = [0.0]*5
        msg.base_row, msg.base_col, msg.current_row, msg.current_col = 0, 0, 0, 4
        if args.grid_source:
            msg.candidates = []
            msg.width, msg.height = 9, 7
            msg.free_mask = [not (closed and col == 4)
                             for row in range(7) for col in range(9)]
            msg.irreversibility = [0.0]*63
            msg.base_row, msg.base_col = 3, 6
            msg.current_row, msg.current_col = 3, 2
            grid = GridMissionSnapshot()
            grid.snapshot = msg
            grid.goal_row, grid.goal_col = 3, 6
            grid.resolution_m = 0.25
            grid.risk_grid = [0.9 if (row, col) == (3, 4) else 0.0
                              for row in range(7) for col in range(9)]
            pub.publish(grid)
        else:
            pub.publish(msg)
        pair = wait("pair", lambda: next((p for p in pairs if p.risk_sequence == seq), None),
                    sequence=seq)
        diagnostic = wait("consumer_diagnostic", lambda: next((d for d in diagnostics
                          if d.get("input_sequences") == [seq, seq]
                          and d.get("consumed_pair")), None), sequence=seq)
        assert diagnostic["actuation_commanded"] is False
        report["rows"].append({"sequence": seq, "risk_valid": pair.risk_valid,
                               "risk_proxy": pair.risk_proxy, "return_valid": pair.return_valid,
                               "return_cost": pair.return_cost, "diagnostic": diagnostic})
        return pair, diagnostic

    try:
        wait("discovery", lambda: pub.get_subscription_count() > 0
             and pair_sub.get_publisher_count() > 0
             and diagnostic_sub.get_publisher_count() > 0
             # This node and the C05 consumer both listen for pairs.
             and node.count_subscribers("/dynnav/risk_return_pair") >= 2, seconds=30)
        # Each side matches on its own; a message sent before the other nodes have
        # matched this one is lost, because these topics are volatile.
        settle = time.monotonic() + 1.0
        while time.monotonic() < settle:
            rclpy.spin_once(node, timeout_sec=0.05)
        # Wait for the consumer's startup diagnostic before sending.
        assert wait("startup_diagnostic", lambda: next((d for d in diagnostics
                                 if d["policy_reason"] == "missing_pair"), None), seconds=15)["emergency_stop"]
        for seq in range(1, 4):
            pair, diagnostic = send(seq)
            assert pair.risk_valid and pair.risk_proxy == (0.0 if args.grid_source else 0.4)
            assert pair.return_valid and pair.return_cost == 4.0
        assert diagnostic["state"] == "SAFE_MODE"
        pair, diagnostic = send(4, closed=True)
        assert pair.return_valid and pair.return_cost == pair.unreachable_cost
        assert diagnostic["emergency_stop"]
        if args.grid_source:
            assert not pair.risk_valid
        pair, diagnostic = send(5, issued=False)
        assert not pair.risk_valid and pair.return_valid and diagnostic["emergency_stop"]
        report["passed"] = True
    except Exception as exc:
        report["failure"] = repr(exc)
    finally:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        if not report["passed"]:
            print(json.dumps(report), flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
