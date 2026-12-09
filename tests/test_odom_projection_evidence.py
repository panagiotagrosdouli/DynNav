"""Validation of bounded real recorded LiDAR odometry-frame projection evidence."""

import pytest

from dynnav_dashboard.odom_projection_evidence import validate_projection_report


def sample():
    return {
        "evidence_class": "recorded_odometry_lidar_projection_preflight",
        "bag_sha256": "a" * 64,
        "projection_status": "offline_odom_frame_sample_projection",
        "selected_scans": 30,
        "projected_scans": 29,
        "rejected_scans_for_time_coverage_or_tolerance": 1,
        "projected_points": 200,
        "odom_frame_xy_bounds_m": [1.0, 2.0, 3.0, 4.0],
        "time_indexed_tf2_lookup_validated": False,
        "map_frame_registration_validated": False,
        "scan_motion_deskew_performed": False,
        "odometry_pose_used_as_frame_transform_assumption": True,
        "physical_dynnav_robot_trials": 0,
    }


def test_valid_report():
    assert validate_projection_report(sample(), expected_sha="a" * 64)["projected_points"] == 200


def test_map_registration_cannot_be_claimed():
    r = sample()
    r["map_frame_registration_validated"] = True
    with pytest.raises(ValueError, match="map registration"):
        validate_projection_report(r, expected_sha="a" * 64)


def test_blocked_report_must_have_zero_points():
    r = sample()
    r["projection_status"] = "blocked_missing_direct_recorded_static_lidar_extrinsic"
    with pytest.raises(ValueError, match="Blocked"):
        validate_projection_report(r, expected_sha="a" * 64)


def test_provenance_must_match():
    with pytest.raises(ValueError, match="mismatch"):
        validate_projection_report(sample(), expected_sha="b" * 64)
