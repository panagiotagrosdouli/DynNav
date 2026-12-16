"""Full-rate C05 diagnostic replay on genuine front LiDAR with recorded timing.

Compare original lower-decile proximity, all-beam minimum and forward minimum.
All are uncalibrated range scores, not collision probability or stop distance.
No physical actuation or counterfactual braking outcome is inferred.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
import sys

import numpy as np

from dynnav.recorded_causal_pairing import pair_causal_dingo
from dynnav.recorded_dingo_adapter import load_dingo_recorded_dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from lidar_proximity import proximity_proxy
from risk_feed_watchdog import RiskFeedWatchdog


def all_beam_minimum(scan):
    lower, upper = scan.range_min_m, scan.range_max_m
    if not (math.isfinite(lower) and math.isfinite(upper) and 0 <= lower < upper):
        return 1., None, 0
    ranges = np.asarray(scan.ranges_m, dtype=float)
    valid = ranges[np.isfinite(ranges) & (ranges >= lower) & (ranges <= upper)]
    if not len(valid):
        return 1., None, 0
    distance = float(valid.min())
    return float(np.clip((2.-distance)/1.5, 0., 1.)), distance, int(len(valid))


def forward_proximity(scan):
    if not (math.isfinite(scan.range_min_m) and math.isfinite(scan.range_max_m)
            and 0 <= scan.range_min_m < scan.range_max_m):
        return 1., None, 0, 0
    if not (math.isfinite(scan.angle_min_rad) and math.isfinite(scan.angle_increment_rad)
            and scan.angle_increment_rad != 0):
        return 1., None, 0, 0
    ranges = np.asarray(scan.ranges_m, dtype=float)
    angles = scan.angle_min_rad + np.arange(len(ranges)) * scan.angle_increment_rad
    angles = np.arctan2(np.sin(angles), np.cos(angles))
    sector = np.abs(angles) <= math.radians(15)
    valid = sector & np.isfinite(ranges) & (ranges >= scan.range_min_m) & (ranges <= scan.range_max_m)
    if not valid.any():
        return 1., None, int(sector.sum()), 0
    distance = float(ranges[valid].min())
    return float(np.clip((2.-distance)/1.5, 0., 1.)), distance, int(sector.sum()), int(valid.sum())


def recorded_motion(dataset, index):
    """Previous two observed odom positions; not actual commanded/stopping speed."""
    if index is None or not 0 < index < len(dataset.poses):
        return None
    a, b = dataset.poses[index-1], dataset.poses[index]
    dt = (b.stamp.time_ns-a.stamp.time_ns)/1e9
    if not 0 < dt <= .25:
        return None
    speed = math.dist(a.position_xyz_m[:2], b.position_xyz_m[:2])/dt
    return speed if math.isfinite(speed) else None


def evaluate(dataset):
    pairs = pair_causal_dingo(dataset)
    if not pairs:
        raise ValueError("No recorded front scans")
    controllers = {name: RiskFeedWatchdog(2.) for name in ("all_beam_q10", "all_beam_min", "forward_min")}
    counts = {name: Counter() for name in controllers}
    rows = []
    first = dataset.sensors[0].stamp.bag_record_time_ns
    previous = None
    if first is None:
        raise ValueError("Recorded arrival time required")
    gap_max = 0.
    for pair in pairs:
        scan = dataset.sensors[pair.scan_index]
        stamp = scan.stamp.bag_record_time_ns
        if stamp is None or (previous is not None and stamp < previous):
            raise ValueError("Missing or nonmonotone bag arrival")
        now = (stamp-first)/1e9
        gap = (stamp-previous)/1e9 if previous is not None else None
        if gap is not None:
            gap_max = max(gap_max,gap)
        previous = stamp
        risk, q10 = proximity_proxy(scan.ranges_m, scan.range_min_m, scan.range_max_m)
        forward, minimum, sector, valid = forward_proximity(scan)
        all_min_score, all_min, all_valid = all_beam_minimum(scan)
        row = {
            "scan_index": pair.scan_index, "bag_time_ns": stamp, "sensor_time_ns":scan.stamp.time_ns,
            "arrival_gap_s":gap, "q10_m":q10, "forward_min_m":minimum,
            "forward_beams":sector, "forward_valid_beams":valid,
            "all_beam_min_m":all_min, "all_valid_beams":all_valid,
            "pose_index":pair.pose_index, "pose_header_gap_ms":pair.header_gap_ms,
            "pose_bag_gap_ms":pair.bag_gap_ms,
            "odom_motion_estimate_mps":recorded_motion(dataset,pair.pose_index),
            "odom_pair_status":pair.status,
        }
        for name, value in (("all_beam_q10",risk),("all_beam_min",all_min_score),("forward_min",forward)):
            diagnostics = controllers[name].receive(value,now)
            for d in diagnostics:
                counts[name][d.input_status] += 1
            output = diagnostics[-1].output
            if output.emergency_stop and output.speed_scale != 0:
                raise AssertionError("Emergency diagnostic must have zero scale")
            counts[name][output.state.value] += 1
            row.update({name+"_score":value,name+"_state":output.state.value,
                        name+"_speed_scale":output.speed_scale,
                        name+"_diagnostic_statuses":";".join(d.input_status for d in diagnostics)})
        rows.append(row)
    report = {
        "contribution":"C05","evidence_class":"authentic_recorded_full_rate_front_lidar_diagnostic",
        "source_sha256":dataset.provenance.sha256,"source_license":dataset.provenance.license_id,
        "scans":len(rows),"max_recorded_arrival_gap_s":gap_max,
        "front_sector_half_angle_deg":15,"watchdog_timeout_s":2,
        "controller_counts":{k:dict(v) for k,v in counts.items()},
        "no_valid_forward_beams":sum(r["forward_valid_beams"]==0 for r in rows),
        "forward_critical_all_q10_not_critical":sum(
            r["forward_min_m"] is not None and r["forward_min_score"]>=.95
            and r["all_beam_q10_score"]<.95 for r in rows),
        "all_q10_critical_forward_not_critical":sum(
            r["forward_min_m"] is not None and r["all_beam_q10_score"]>=.95
            and r["forward_min_score"]<.95 for r in rows),
        "state_disagreements":sum(r["all_beam_q10_state"]!=r["forward_min_state"] for r in rows),
        "matched_prior_pose":sum(r["pose_index"] is not None for r in rows),
        "paired_odom_motion_estimates":sum(r["odom_motion_estimate_mps"] is not None for r in rows),
        "all_min_critical_q10_not_critical":sum(
            r["all_beam_min_m"] is not None and r["all_beam_min_score"]>=.95
            and r["all_beam_q10_score"]<.95 for r in rows),
        "all_min_critical_q10_not_critical_moving_context":sum(
            r["all_beam_min_m"] is not None and r["all_beam_min_score"]>=.95
            and r["all_beam_q10_score"]<.95 and r["odom_motion_estimate_mps"] is not None
            and r["odom_motion_estimate_mps"]>.05 for r in rows),
        "physical_robot_trials":0,"hardware_motion_commanded":False,
        "collision_ground_truth":False,"physical_stop_latency_measured":False,
        "limitations":"Forward sector is in recorded scanner coordinates, not certified footprint clearance. Numeric odom motion is observational context only. Watchdog replay uses bag arrivals, not measured live DDS or braking latency. Neither policy was controlling the original robot."
    }
    return rows,report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    rows,report=evaluate(load_dingo_recorded_dataset(args.bag))
    args.output_dir.mkdir(parents=True,exist_ok=True)
    with (args.output_dir/"trace.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    text=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n"
    (args.output_dir/"summary.json").write_text(text,encoding="utf-8")
    print(text)


if __name__=="__main__":
    main()
