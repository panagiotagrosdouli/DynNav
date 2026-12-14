"""Passive live scan policy tests for C08 and C10, isolated simulation only."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

ROOT = Path(__file__).resolve().parents[2]


class Collector(Node):
    def __init__(self):
        super().__init__("dedicated_scan_policy_probe")
        self.rows = []
        self.create_subscription(LaserScan, "/scan", self.scan, qos_profile_sensor_data)

    def scan(self, msg):
        stamp = msg.header.stamp.sec*10**9 + msg.header.stamp.nanosec
        if (stamp <= 0 or msg.header.frame_id != "scan_link" or len(msg.ranges) != 1080
                or not math.isfinite(msg.angle_min) or not math.isfinite(msg.angle_increment)
                or msg.angle_increment <= 0 or not 0 <= msg.range_min < msg.range_max
                or (self.rows and stamp <= self.rows[-1]["stamp_ns"])):
            return
        ranges = np.asarray(msg.ranges, dtype=float)
        angles = msg.angle_min + np.arange(len(ranges))*msg.angle_increment
        valid = np.isfinite(ranges) & (ranges >= msg.range_min) & (ranges <= msg.range_max)
        front = ranges[valid & (np.abs(angles) <= .08)]
        if len(front) < 3:
            return
        self.rows.append(dict(stamp_ns=stamp, valid_count=int(valid.sum()),
            front_count=len(front), front_median_m=float(np.median(front)),
            front_min_m=float(front.min()), sha256=hashlib.sha256(msg.ranges.tobytes()).hexdigest()))


def c08(rows):
    sys.path.insert(0,str(ROOT/"contributions/08_security_ids/code"))
    from cusum_detector import CUSUMDetector
    from ids_response_policy import classify_ids_response

    reference = float(np.median([r["front_median_m"] for r in rows[:10]]))
    # Fixed design scale, not a learned innovation covariance. No messages
    # are modified or sent to the navigation graph.
    scale = .05
    live = CUSUMDetector()
    trace = []
    for row in rows[10:]:
        z = (row["front_median_m"]-reference)/scale
        live.update(z)
        trace.append(dict(stamp_ns=row["stamp_ns"],normalized_scan_change=z,**live.summary()))
    # Separate benign algorithm fixture: known constant residual, never
    # injected into any sensor, communication channel or robot controller.
    fixture = CUSUMDetector()
    control = []
    for z in [0.]*5+[3.]*8:
        fixture.update(z)
        control.append(fixture.summary())
    checks = dict(live_rows=len(trace)>=20, finite_reference=math.isfinite(reference),
                  finite_live_statistics=all(math.isfinite(r["normalized_scan_change"]) for r in trace),
                  fixture_baseline_quiet=not any(r["alarm"] for r in control[:5]),
                  fixture_shift_detected=any(r["alarm"] for r in control[5:]),
                  fixture_severe=control[-1]["safe_mode"])
    # The response policy's input is a separate declared diagnostic fixture,
    # not a claim that CUSUM is a Mahalanobis innovation statistic.
    responses = [classify_ids_response(dict(d2=d2,thr=1.,flag_rate=0.,triggered=False,streak=0)).to_dict()
                 for d2 in (0.,.75,1.5,3.)]
    checks["response_fixture_levels"] = [r["severity"] for r in responses] == [
        "NORMAL","WATCH","WARNING","CRITICAL"]
    return dict(passed=all(checks.values()),checks=checks,reference_m=reference,
                design_scale_m=scale,live_trace=trace,fixture_trace=control,
                response_fixtures=responses,live_alarm_samples=sum(r["alarm"] for r in trace),
                scope="live stationary scan change monitor plus separate benign residual fixtures; not attack detection efficacy")


def c10(rows):
    sys.path.insert(0,str(ROOT/"contributions/10_human_language_ethics/code"))
    from human_ethics_policy import HumanEthicsContext, ZoneType, decide_human_ethics_policy

    # The world contains a declared static person-sized proxy centered ahead.
    # Semantic identity is supplied by the experimental fixture, not inferred
    # from the scan. Use the measured front surface range conservatively.
    observed = float(np.median([r["front_min_m"] for r in rows]))
    contexts = [
        ("near_proxy",HumanEthicsContext(distance_to_human_m=observed)),
        ("no_go_fixture",HumanEthicsContext(zone_type=ZoneType.NO_GO,distance_to_human_m=observed)),
        ("uncertain_instruction_fixture",HumanEthicsContext(distance_to_human_m=observed,language_confidence=.2)),
        ("missing_context_fixture",HumanEthicsContext(distance_to_human_m=float("nan"))),
        ("far_counterfactual_fixture",HumanEthicsContext(distance_to_human_m=3.)),
    ]
    outputs = {}
    for label,context in contexts:
        row=decide_human_ethics_policy(context).to_dict()
        if not math.isfinite(row["ethical_cost_multiplier"]):
            row["ethical_cost_multiplier"]=None
            row["infinite_blocking_cost"]=True
        outputs[label]=row
    checks = dict(proxy_range_observed=.45<=observed<=1.2,
                  nearby_slow=outputs["near_proxy"]["action"]=="SLOW_DOWN",
                  hard_zone_block=not outputs["no_go_fixture"]["path_allowed"],
                  low_confidence_asks=outputs["uncertain_instruction_fixture"]["action"]=="ASK_OPERATOR",
                  missing_context_block=not outputs["missing_context_fixture"]["path_allowed"],
                  far_counterfactual_normal=outputs["far_counterfactual_fixture"]["action"]=="NORMAL")
    return dict(passed=all(checks.values()),checks=checks,observed_front_surface_range_m=observed,
                semantic_identity="scenario-defined static proxy, not human detection",
                decisions=outputs,scope="passive policy decision audit; no human subjects or enforced speed")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id",required=True,choices=("C08","C10"))
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    args.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,id=args.id,physical_robot_trials=0,actuation_commanded=False)
    rclpy.init()
    node=Collector()
    try:
        deadline=time.monotonic()+35
        while rclpy.ok() and time.monotonic()<deadline and len(node.rows)<30:
            rclpy.spin_once(node,timeout_sec=.1)
        if len(node.rows)!=30:
            raise RuntimeError("insufficient valid live scans")
        report.update(c08(node.rows) if args.id=="C08" else c10(node.rows))
    except (ValueError,RuntimeError,KeyError) as exc:
        report["failure"]=f"{type(exc).__name__}: {exc}"
    finally:
        report["actual_scans"]=node.rows
        (args.out/"policy.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("actual_scans","live_trace","fixture_trace")}),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
