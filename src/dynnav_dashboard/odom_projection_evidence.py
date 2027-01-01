"""Strict report contract for offline odometry-frame LaserScan projection."""

from __future__ import annotations

import json
import math

ALLOWED_STATUS = {
    "blocked_missing_direct_recorded_static_lidar_extrinsic",
    "blocked_missing_direct_recorded_tf_lidar_extrinsic",
    "blocked_no_projectable_scans",
    "offline_odom_frame_sample_projection",
}


def validate_projection_report(result: dict, *, expected_sha: str) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if not isinstance(result, dict) or result.get("evidence_class") != "recorded_odometry_lidar_projection_preflight":
        raise ValueError("Unexpected odometry projection evidence")
    if result.get("bag_sha256") != expected_sha:
        raise ValueError("Projection source bag mismatch")
    status = result.get("projection_status")
    if status not in ALLOWED_STATUS:
        raise ValueError("Unrecognized projection status")
    if result.get("time_indexed_tf2_lookup_validated") is not False:
        raise ValueError("Offline projection does not validate scan-time tf2 lookup")
    if result.get("physical_dynnav_robot_trials") != 0:
        raise ValueError("Offline projection cannot claim physical DynNav trials")
    for key in ("selected_scans", "projected_points"):
        if type(result.get(key)) is not int or result[key] < 0:
            raise ValueError(f"Invalid projection sample count: {key}")
    if status == "offline_odom_frame_sample_projection":
        n = result.get("projected_scans")
        rejected = result.get("rejected_scans_for_time_coverage_or_tolerance")
        if type(n) is not int or type(rejected) is not int or n < 1 or rejected < 0:
            raise ValueError("Invalid projected/rejected scan counts")
        if n + rejected > result["selected_scans"] or result["projected_points"] < 1:
            raise ValueError("Projection accounting invalid")
        if result.get("map_frame_registration_validated") is not False:
            raise ValueError("Odom frame points do not imply map registration")
        if result.get("scan_motion_deskew_performed") is not False:
            raise ValueError("Nearest odometry pose does not deskew the scan")
        if result.get("odometry_pose_used_as_frame_transform_assumption") is not True:
            raise ValueError("Odometry pose assumption must be disclosed")
        bounds = result.get("odom_frame_xy_bounds_m")
        if (
            not isinstance(bounds, list)
            or len(bounds) != 4
            or any(not isinstance(v, int | float) or not math.isfinite(v) for v in bounds)
        ):
            raise ValueError("Invalid odom-frame bounds")
        if bounds[0] > bounds[2] or bounds[1] > bounds[3]:
            raise ValueError("Invalid bounds ordering")
    elif result["projected_points"] != 0:
        raise ValueError("Blocked reconstruction must not claim projected points")
    return result


def parse_projection_report(raw: str, *, expected_sha: str) -> dict:
    """Read a report from JSON text and validate it."""
    return validate_projection_report(json.loads(raw), expected_sha=expected_sha)
