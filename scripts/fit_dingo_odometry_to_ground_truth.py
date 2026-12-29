#!/usr/bin/env python3
"""Candidate SE(2) alignment of genuine Dingo odometry to official TUM ground truth.

Time-nearest association, ordered 70/30 training/held-out split, rigid planar
least-squares alignment without scaling. This is a TRAJECTORY FIT only: ground
truth may refer to a different rigid body frame; no map->odom TF is certified.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scripts.analyze_lilocbench_ground_truth import read_tum_poses
from scripts.audit_recorded_dingo_header_tf import EXPECTED_BAG_SHA256, stamp_ns

EXPECTED_GT_SHA256 = "606f9392c1a992c9acdb5e680a9108ef7647ba8943d747435c90dfa56feaa38f"


def associate(
    odom: list[tuple[float, float, float]],
    ground_truth: list[tuple[float, float, float]],
    *,
    tolerance_s: float = 0.1,
) -> tuple[np.ndarray, np.ndarray, dict]:
    """Match each odometry header to closest GT pose, unique GT indices."""
    if not 0 < tolerance_s <= 1 or not math.isfinite(tolerance_s):
        raise ValueError("Invalid temporal tolerance")
    if not odom or not ground_truth:
        raise ValueError("Both trajectories must be nonempty")
    stamps = [p[0] for p in ground_truth]
    if any(b <= a for a, b in zip(stamps, stamps[1:], strict=False)):
        raise ValueError("Ground truth times must increase")
    pairs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    dt = []
    last_gt = -1
    for t, x, y in odom:
        if not all(math.isfinite(v) for v in (t, x, y)):
            continue
        idx = bisect.bisect_left(stamps, t)
        candidates = [j for j in (idx - 1, idx) if 0 <= j < len(stamps) and j > last_gt]
        if not candidates:
            continue
        closest = min(candidates, key=lambda j: (abs(stamps[j] - t), j))
        delta = abs(stamps[closest] - t)
        if delta > tolerance_s:
            continue
        _, gx, gy = ground_truth[closest]
        if not all(math.isfinite(v) for v in (gx, gy)):
            raise ValueError("Nonfinite GT position")
        pairs.append(((x, y), (gx, gy)))
        dt.append(delta)
        last_gt = closest
    if len(pairs) < 20:
        raise ValueError("Insufficient unique timestamp-matched observations")
    return np.asarray([p[0] for p in pairs]), np.asarray([p[1] for p in pairs]), {
        "matched_unique_ground_truth_pairs": len(pairs),
        "maximum_abs_header_to_gt_time_s": max(dt),
        "median_abs_header_to_gt_time_s": float(np.median(dt)),
        "time_tolerance_s": tolerance_s,
        "association": "unique monotonically indexed nearest ground truth timestamp",
    }


def fit_rigid(source: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Find rotation and translation mapping odometry XY to GT XY; no scaling."""
    if source.shape != target.shape or source.ndim != 2 or source.shape[1] != 2 or len(source) < 3:
        raise ValueError("Expected matched planar point arrays")
    if not np.isfinite(source).all() or not np.isfinite(target).all():
        raise ValueError("Nonfinite trajectory points")
    src_mean, tgt_mean = source.mean(axis=0), target.mean(axis=0)
    a, b = source - src_mean, target - tgt_mean
    if np.linalg.svd(a, compute_uv=False)[1] < 1e-6:
        raise ValueError("Degenerate trajectory geometry")
    u, _, vt = np.linalg.svd(a.T @ b)
    m = np.diag([1.0, np.linalg.det(u @ vt)])
    rot = u @ m @ vt  # row-vector: source @ rot + translation
    translation = tgt_mean - src_mean @ rot
    if not np.isfinite(rot).all() or not np.isfinite(translation).all():
        raise ValueError("Invalid planar registration")
    return rot, translation


def residual_metrics(points: np.ndarray, targets: np.ndarray, rot: np.ndarray, translation: np.ndarray) -> dict:
    residuals = np.linalg.norm(points @ rot + translation - targets, axis=1)
    return {
        "pairs": len(points),
        "rmse_m": float(np.sqrt(np.mean(residuals ** 2))),
        "median_error_m": float(np.median(residuals)),
        "p95_error_m": float(np.percentile(residuals, 95)),
        "max_error_m": float(np.max(residuals)),
    }


def evaluate_pairs(source: np.ndarray, target: np.ndarray) -> dict:
    if len(source) < 30:
        raise ValueError("Not enough pairs for temporal holdout")
    cutoff = int(len(source) * 0.7)
    rot, translation = fit_rigid(source[:cutoff], target[:cutoff])
    train = residual_metrics(source[:cutoff], target[:cutoff], rot, translation)
    held = residual_metrics(source[cutoff:], target[cutoff:], rot, translation)
    return {
        "training": train, "held_out_contiguous_later_30_percent": held,
        "rotation_matrix_xy_row_vector": rot.tolist(),
        "translation_xy_m": translation.tolist(),
        "yaw_rad_candidate": float(math.atan2(rot[0, 1], rot[0, 0])),
        "fit_method": "unscaled 2D rigid Procrustes; first 70% train, last 30% held out",
        "geometric_transform_only_candidate": True,
        "map_to_odom_tf_validated": False,
        "gt_frame_and_base_link_extrinsic_validated": False,
        "physical_dynnav_robot_trials": 0,
    }


def analyze(bag: Path, poses_file: Path, *, tolerance_s: float = 0.1) -> dict:
    from rosbags.highlevel import AnyReader
    if hashlib.sha256(bag.read_bytes()).hexdigest() != EXPECTED_BAG_SHA256 or bag.stat().st_size != 38063988:
        raise ValueError("Incorrect source ROS bag")
    gt_hash = hashlib.sha256(poses_file.read_bytes()).hexdigest()
    if gt_hash != EXPECTED_GT_SHA256:
        raise ValueError("Unexpected original ground-truth file")
    gt = [(t, x, y) for t, x, y, _z in read_tum_poses(poses_file)]
    records = []
    with AnyReader([bag]) as reader:
        connections = sorted((c for c in reader.connections if "Odometry" in c.msgtype), key=lambda c: c.topic)
        if not connections:
            raise ValueError("Missing Odometry stream")
        selected = connections[0]
        for connection, _bag_stamp, raw in reader.messages(connections=[selected]):
            message = reader.deserialize(raw, connection.msgtype)
            if str(message.header.frame_id).strip().lstrip("/") != "odom" or str(message.child_frame_id).strip().lstrip("/") != "base_link":
                raise ValueError("Unexpected odometry frame convention")
            timestamp = stamp_ns(message.header.stamp)
            if timestamp is None:
                continue
            xyz = message.pose.pose.position
            records.append((timestamp * 1e-9, float(xyz.x), float(xyz.y)))
    source, target, pairing = associate(records, gt, tolerance_s=tolerance_s)
    estimate = evaluate_pairs(source, target)
    return {
        "evidence_class": "candidate_offline_odometry_to_ground_truth_trajectory_fit",
        "dataset": "LILocBench", "sequence": "dynamics_0",
        "bag_sha256": EXPECTED_BAG_SHA256,
        "ground_truth_sha256": gt_hash,
        "odometry_topic": selected.topic,
        **pairing, **estimate,
        "limitations": (
            "Rigid XY fit against GT pose positions with contiguous holdout. "
            "GT may represent a different sensor origin; timestamps alone do not "
            "guarantee shared clocks. Fit not certified as a ROS map->odom TF. "
            "No laser-to-map registration or planner performance claim."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("ground_truth", type=Path)
    parser.add_argument("--tolerance-s", type=float, default=0.1)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = analyze(args.bag, args.ground_truth, tolerance_s=args.tolerance_s)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
