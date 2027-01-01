"""Validate real-recorded header/TF inventory without implying transform lookup."""

from __future__ import annotations

import json
import math


def validate_header_tf(report: dict, *, expected_sha: str) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if not isinstance(report, dict) or report.get("evidence_class") != "recorded_header_stamp_and_tf_inventory":
        raise ValueError("Unexpected header/TF evidence class")
    if report.get("bag_sha256") != expected_sha:
        raise ValueError("Header/TF report must match pinned original bag")
    for label in ("lidar", "odometry"):
        item = report.get(label)
        if not isinstance(item, dict):
            raise ValueError(f"Missing {label} measurements")
        count = item.get("messages")
        valid = item.get("valid_header_stamps")
        missing = item.get("missing_or_invalid_header_stamps")
        if any(type(v) is not int or v < 0 for v in (count, valid, missing)):
            raise ValueError("Header sample counts must be nonnegative integers")
        if count < 1 or valid + missing != count:
            raise ValueError("Header sample counts do not reconcile")
        for field in ("median_bag_minus_header_ms", "min_bag_minus_header_ms", "max_bag_minus_header_ms"):
            v = item.get(field)
            if v is not None and (not isinstance(v, int | float) or not math.isfinite(v)):
                raise ValueError(f"Invalid header timing statistic: {field}")
    graph = report.get("frame_graph")
    if not isinstance(graph, dict):
        raise ValueError("Missing TF frame inventory")
    if (
        graph.get("time_varying_transform_lookup_validated") is not False
        or graph.get("extrinsic_calibration_validated") is not False
    ):
        raise ValueError("TF edge inventory cannot claim scan-time transforms or calibration")
    if (
        report.get("header_time_clock_sync_proven") is not False
        or report.get("tf_lookup_at_scan_times_validated") is not False
    ):
        raise ValueError("Header inventory cannot prove clock sync or TF lookup")
    if report.get("physical_dynnav_robot_trials") != 0:
        raise ValueError("Offline TF inventory cannot assert physical trials")
    return report


def parse_header_tf(text: str, *, expected_sha: str) -> dict:
    """Read a report from JSON text and validate it."""
    return validate_header_tf(json.loads(text), expected_sha=expected_sha)
