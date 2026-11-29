"""Descriptive nearest-header-time audit for typed recorded observations.

Comparable numeric header values do not establish synchronized clocks,
a time-indexed TF chain, sensor extrinsics, or physical robot efficacy.
"""
from __future__ import annotations

import bisect
import math
from statistics import median

from dynnav.recorded_dataset import RecordedDataset


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    x = (len(ordered) - 1) * 0.95
    lower = int(x)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (x - lower)


def assess_typed_dingo_header_proximity(
    dataset: RecordedDataset, *, tolerance_ms: float = 100.0,
) -> dict:
    """Summarize nearest odometry-to-scan header gaps; never interpolate poses."""
    if not math.isfinite(tolerance_ms) or tolerance_ms <= 0:
        raise ValueError("tolerance_ms must be finite and positive")
    dataset.require_modality("laser_scan")
    if not dataset.poses:
        raise ValueError("Odometry poses unavailable")
    scans = [s for s in dataset.sensors if s.modality == "laser_scan"]
    if not scans:
        raise ValueError("LaserScan observations unavailable")
    if any(p.stamp.clock_basis != "sensor_header" for p in dataset.poses):
        raise ValueError("Odometry header clock basis required")
    if any(s.stamp.clock_basis != "sensor_header" for s in scans):
        raise ValueError("LaserScan header clock basis required")
    if any(p.stamp.frame_id != "odom" or p.child_frame_id != "base_link"
           for p in dataset.poses):
        raise ValueError("Unexpected odometry coordinate frame")
    if any(s.stamp.frame_id != "scan_front_link" for s in scans):
        raise ValueError("Unexpected scan coordinate frame")
    odom = [p.stamp.time_ns for p in dataset.poses]
    lidar = [s.stamp.time_ns for s in scans]
    if any(b < a for a, b in zip(odom, odom[1:], strict=False)):
        raise ValueError("Odometry headers not monotonic")
    if any(b < a for a, b in zip(lidar, lidar[1:], strict=False)):
        raise ValueError("LaserScan headers not monotonic")
    gaps_ms: list[float] = []
    for timestamp in lidar:
        index = bisect.bisect_left(odom, timestamp)
        neighbors = []
        if index < len(odom):
            neighbors.append(abs(odom[index] - timestamp))
        if index > 0:
            neighbors.append(abs(odom[index - 1] - timestamp))
        gaps_ms.append(min(neighbors) / 1_000_000.0)
    matched = sum(gap <= tolerance_ms for gap in gaps_ms)
    return {
        "evidence_class": "offline_typed_sensor_header_timestamp_proximity",
        "source_dataset_id": dataset.provenance.dataset_id,
        "source_sequence_id": dataset.provenance.sequence_id,
        "source_sha256": dataset.provenance.sha256,
        "laser_scans_total": len(lidar),
        "odometry_messages_total": len(odom),
        "matched_scans_within_tolerance": matched,
        "unmatched_scans": len(lidar) - matched,
        "median_abs_header_difference_ms": median(gaps_ms),
        "p95_abs_header_difference_ms": _p95(gaps_ms),
        "max_abs_header_difference_ms": max(gaps_ms),
        "matching_tolerance_ms": tolerance_ms,
        "matching_method": "nearest odometry header stamp, no interpolation; odometry reuse permitted",
        "clock_basis": "sensor_header",
        "bag_record_timestamp_coverage": {
            "odometry": sum(p.stamp.bag_record_time_ns is not None for p in dataset.poses),
            "laser_scan": sum(s.stamp.bag_record_time_ns is not None for s in scans),
        },
        "independent_clock_synchronization_validated": False,
        "tf_at_scan_time_validated": False,
        "sensor_extrinsics_validated": False,
        "map_to_odom_validated": False,
        "physical_dynnav_robot_trials": 0,
    }
