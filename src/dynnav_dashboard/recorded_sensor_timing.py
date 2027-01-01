"""Recorded-data timing audit validation for the Streamlit evidence browser."""

from __future__ import annotations

import json
import math


def validate_timing_report(report: dict, *, expected_bag_sha256: str | None = None) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if not isinstance(report, dict):
        raise ValueError("Timing report must be an object")
    if report.get("evidence_class") != "recorded_bag_timestamp_proximity_audit":
        raise ValueError("Unexpected timestamp evidence class")
    sha = report.get("bag_sha256")
    if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("Invalid timing report source SHA-256")
    if expected_bag_sha256 is not None and sha != expected_bag_sha256:
        raise ValueError("Timing audit must use the same original ROS bag as the sensor summary")
    total = report.get("laser_scans_total")
    matched = report.get("matched_scans_within_tolerance")
    unmatched = report.get("unmatched_scans")
    if not all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in (total, matched, unmatched)):
        raise ValueError("Invalid scan count")
    if total < 1 or matched + unmatched != total:
        raise ValueError("Timestamp match counts do not reconcile")
    if (
        report.get("header_clock_alignment_validated") is not False
        or report.get("tf_frame_alignment_validated") is not False
    ):
        raise ValueError("Bag timestamp proximity cannot prove sensor clock or TF alignment")
    if report.get("physical_dynnav_robot_trials") != 0:
        raise ValueError("Offline timing analysis cannot claim physical robot trials")
    for key in (
        "matching_tolerance_ms",
        "nearest_odometry_abs_bag_time_ms_median",
        "nearest_odometry_abs_bag_time_ms_p95",
        "nearest_odometry_abs_bag_time_ms_max",
    ):
        x = report.get(key)
        if not isinstance(x, int | float) or not math.isfinite(x) or x < 0:
            raise ValueError(f"Invalid timing measurement: {key}")
    if report["matching_tolerance_ms"] <= 0:
        raise ValueError("Timing tolerance must be positive")
    return report


def parse_timing_report(raw: str, *, expected_bag_sha256: str | None = None) -> dict:
    """Read a report from JSON text and validate it."""
    return validate_timing_report(json.loads(raw), expected_bag_sha256=expected_bag_sha256)
