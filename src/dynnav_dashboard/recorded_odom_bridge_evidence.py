"""Conservative validation of recorded odometry frame-bridge audit."""

from __future__ import annotations

import json
import math


def validate_bridge_report(result: dict, *, source_sha: str) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if not isinstance(result, dict) or result.get("evidence_class") != "recorded_odometry_pose_candidate_frame_chain":
        raise ValueError("Not a recorded odometry-frame candidate report")
    if result.get("bag_sha256") != source_sha:
        raise ValueError("Odometry bridge report uses a different ROS bag")
    if result.get("full_time_indexed_tf_lookup_validated") is not False:
        raise ValueError("Candidate frame evidence cannot claim tf2 lookup")
    if result.get("odometry_pose_used_as_tf") is not False:
        raise ValueError("Odometry pose must not silently become TF")
    if result.get("physical_dynnav_robot_trials") != 0:
        raise ValueError("Offline replay does not establish physical DynNav trials")
    matched = result.get("header_match")
    if not isinstance(matched, dict):
        raise ValueError("Missing actual header timing")
    n = matched.get("laser_headers_evaluated")
    good = matched.get("nearest_header_within_tolerance")
    bad = matched.get("nearest_header_outside_tolerance")
    if any(type(x) is not int or x < 0 for x in (n, good, bad)):
        raise ValueError("Invalid sensor matching counts")
    if n < 1 or n != good + bad:
        raise ValueError("Header matching counts do not reconcile")
    for key in ("tolerance_ms", "absolute_header_difference_median_ms", "absolute_header_difference_max_ms"):
        value = matched.get(key)
        if not isinstance(value, float | int) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Invalid header offset: {key}")
    if matched.get("clock_synchronization_proven") is not False or matched.get("tf_lookup_performed") is not False:
        raise ValueError("Nearest timestamp join cannot prove sync or TF")
    return result


def parse_bridge_report(raw: str, *, source_sha: str) -> dict:
    """Read a report from JSON text and validate it."""
    return validate_bridge_report(json.loads(raw), source_sha=source_sha)
