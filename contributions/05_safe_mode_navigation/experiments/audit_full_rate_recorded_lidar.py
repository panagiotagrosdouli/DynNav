"""Full-rate C05 audit on hash-verified original front LiDAR and odometry.

Compare the historical lower-decile proximity rule with a minimum-beam
diagnostic. Neither is a calibrated hazard label or an executed stop.
The previous odometry displacement rate is descriptive and uses no future
pose. The original robot was not commanded by either replay controller.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from dynnav.recorded_causal_pairing import pair_causal_dingo
from dynnav.recorded_dingo_adapter import load_dingo_recorded_dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from lidar_proximity import proximity_proxy
from safe_mode_controller import SafeModeController, summarize_outputs


def scan_distances(ranges, lower, upper):
    risk, q10 = proximity_proxy(ranges, lower, upper)
    if q10 is None:
        return risk, q10, None, 1.0, 0
    values = np.asarray(ranges, dtype=float)
    valid = values[np.isfinite(values) & (values >= lower) & (values <= upper)]
    minimum = float(valid.min())
    minimum_risk = float(np.clip((2.0 - minimum) / 1.5, 0.0, 1.0))
    return risk, q10, minimum, minimum_risk, int(valid.size)


def prior_displacement_rate(poses, index):
    if index is None or index == 0:
        return None
    a, b = poses[index-1], poses[index]
    dt = (b.stamp.time_ns-a.stamp.time_ns)*1e-9
    if not 0 < dt <= .2:
        return None
    distance = math.dist(a.position_xyz_m[:2], b.position_xyz_m[:2])
    return distance/dt


def evaluate(dataset):
    pairs = pair_causal_dingo(dataset)
    original, minimum = SafeModeController(), SafeModeController()
    q_outputs, m_outputs, rows = [], [], []
    counts = Counter()
    critical = original.cfg.critical_threshold
    for pair in pairs:
        scan = dataset.sensors[pair.scan_index]
        q_risk, q10, min_range, m_risk, valid = scan_distances(
            scan.ranges_m, scan.range_min_m, scan.range_max_m,
        )
        q, m = original.update(q_risk), minimum.update(m_risk)
        q_outputs.append(q)
        m_outputs.append(m)
        speed = prior_displacement_rate(dataset.poses, pair.pose_index)
        disagreement = min_range is not None and m_risk >= critical and q_risk < critical
        counts["matched_prior_pose"] += pair.pose_index is not None
        counts["valid_prior_displacement_rate"] += speed is not None
        counts["invalid_scan"] += q10 is None
        counts["minimum_critical_q10_not_critical"] += disagreement
        counts["minimum_critical_q10_not_critical_with_rate"] += disagreement and speed is not None
        counts["minimum_critical_q10_not_critical_rate_above_0_05_mps"] += (
            disagreement and speed is not None and speed > .05
        )
        counts["q10_stop"] += q.emergency_stop
        counts["minimum_stop"] += m.emergency_stop
        rows.append({
            "scan_index": pair.scan_index, "header_ns": scan.stamp.time_ns,
            "bag_record_ns": scan.stamp.bag_record_time_ns,
            "valid_beams": valid, "q10_m": q10, "minimum_m": min_range,
            "q10_proxy": q_risk, "minimum_proxy": m_risk,
            "q10_state": q.state.value, "minimum_state": m.state.value,
            "q10_speed_scale": q.speed_scale, "minimum_speed_scale": m.speed_scale,
            "pose_index": pair.pose_index, "pair_status": pair.status,
            "pose_header_gap_ms": pair.header_gap_ms, "pose_bag_gap_ms": pair.bag_gap_ms,
            "prior_odom_displacement_rate_mps": speed,
            "minimum_critical_q10_not_critical": disagreement,
        })
    return rows, {
        "contribution": "C05",
        "evidence_class": "authentic_full_rate_recorded_lidar_odometry_offline",
        "source_sha256": dataset.provenance.sha256,
        "source_uri": dataset.provenance.original_source,
        "source_license": dataset.provenance.license_id,
        "scan_count": len(rows),
        "scan_stride": 1,
        "critical_proxy_threshold": critical,
        "equivalent_range_threshold_m": 2.0-1.5*critical,
        "pose_gap_limits_ms": {"header": 100, "bag": 100},
        "counts": dict(counts),
        "q10_controller": summarize_outputs(q_outputs),
        "minimum_controller": summarize_outputs(m_outputs),
        "physical_robot_trials": 0,
        "c05_commanded_original_robot": False,
        "calibrated_collision_probability": False,
        "physical_stop_latency_measured": False,
        "limitations": [
            "Both rules are offline replay decisions; minimum is sensitive to outliers.",
            "A critical beam is a range observation, not an independently labeled hazard.",
            "Odometry displacement rate is derived from earlier recorded poses, not independent speed truth.",
            "Persistence steps depend on sampling frequency; compare the two rules at the same full rate.",
            "No certified clocks, extrinsics, stopping distance, or safety benefit.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    rows, report = evaluate(load_dingo_recorded_dataset(args.bag))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "full_rate_decisions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    (args.output_dir / "summary.json").write_text(encoded, encoding="utf-8")
    print(encoded)


if __name__ == "__main__":
    main()
