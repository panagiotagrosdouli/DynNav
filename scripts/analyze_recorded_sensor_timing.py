#!/usr/bin/env python3
"""Offline bag-time nearest-neighbor analysis for real Dingo LaserScan/Odometry.

This checks ROS bag recording timestamps, NOT sensor clock calibration, TF
transforms, robot pose fusion or the correctness of any motion policy.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path
from statistics import median

EXPECTED_SHA256 = "df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58"


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    point = 0.95 * (len(ordered) - 1)
    lo = int(point)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (point - lo)


def assess_timestamps(lidar_ns: list[int], odom_ns: list[int], *, tolerance_ms: float = 100.0) -> dict:
    """Count nearest odometry bag timestamps within the prespecified tolerance."""
    if not lidar_ns or not odom_ns:
        raise ValueError("Both LaserScan and Odometry bag timestamps are required")
    if not math.isfinite(tolerance_ms) or tolerance_ms <= 0:
        raise ValueError("tolerance_ms must be finite and positive")
    for stream in (lidar_ns, odom_ns):
        if any(not isinstance(t, int) or t < 0 for t in stream):
            raise ValueError("Bag timestamps must be nonnegative integers")
        if any(b < a for a, b in zip(stream, stream[1:], strict=False)):
            raise ValueError("Timestamps must be monotonically nondecreasing")
    errors_ms = []
    for stamp in lidar_ns:
        index = bisect.bisect_left(odom_ns, stamp)
        candidates = []
        if index < len(odom_ns):
            candidates.append(abs(odom_ns[index] - stamp))
        if index > 0:
            candidates.append(abs(odom_ns[index - 1] - stamp))
        errors_ms.append(min(candidates) / 1_000_000.0)
    matched = sum(error <= tolerance_ms for error in errors_ms)
    return {
        "laser_scans_total": len(lidar_ns),
        "odometry_messages_total": len(odom_ns),
        "matched_scans_within_tolerance": matched,
        "unmatched_scans": len(lidar_ns) - matched,
        "nearest_odometry_abs_bag_time_ms_median": median(errors_ms),
        "nearest_odometry_abs_bag_time_ms_p95": _p95(errors_ms),
        "nearest_odometry_abs_bag_time_ms_max": max(errors_ms),
        "matching_tolerance_ms": tolerance_ms,
        "matching_method": "nearest recorded ROS bag message timestamp; no interpolation",
        "time_basis": "ROS bag record timestamp, not sensor header timestamp",
        "header_clock_alignment_validated": False,
        "tf_frame_alignment_validated": False,
        "physical_dynnav_robot_trials": 0,
    }


def analyze_bag(path: Path, *, tolerance_ms: float = 100.0) -> dict:
    from rosbags.highlevel import AnyReader

    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    sha = hasher.hexdigest()
    if sha != EXPECTED_SHA256 or path.stat().st_size != 38063988:
        raise ValueError("Not the expected original LILocBench dynamics_0 recording")
    with AnyReader([path]) as reader:
        laser = sorted(
            (c for c in reader.connections if "LaserScan" in c.msgtype),
            key=lambda c: c.topic,
        )
        odom = sorted(
            (c for c in reader.connections if "Odometry" in c.msgtype),
            key=lambda c: c.topic,
        )
        if not laser or not odom:
            raise ValueError("Required LiDAR/Odometry streams absent")
        # Do not combine different odometry origins or multiple scan devices.
        laser_connection, odom_connection = laser[0], odom[0]
        laser_ns: list[int] = []
        odom_ns: list[int] = []
        for connection, stamp, _raw in reader.messages(connections=[laser_connection, odom_connection]):
            if connection.id == laser_connection.id:
                laser_ns.append(int(stamp))
            elif connection.id == odom_connection.id:
                odom_ns.append(int(stamp))
    result = assess_timestamps(laser_ns, odom_ns, tolerance_ms=tolerance_ms)
    return {
        "dataset": "LILocBench", "sequence": "dynamics_0",
        "evidence_class": "recorded_bag_timestamp_proximity_audit",
        "bag_sha256": sha,
        "bag_bytes": path.stat().st_size,
        "lidar_topic": laser_connection.topic,
        "odometry_topic": odom_connection.topic,
        **result,
        "limitations": (
            "Bag-record timestamp proximity does not prove header clock synchronization, "
            "TF transform availability, calibration, obstacle association, real-time "
            "actuation or planner efficacy."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--tolerance-ms", type=float, default=100.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze_bag(args.bag, tolerance_ms=args.tolerance_ms)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
