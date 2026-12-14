"""Tests for the real-data timestamp report displayed in Streamlit."""

import pytest

from dynnav_dashboard.recorded_sensor_timing import validate_timing_report


def report() -> dict:
    return {
        "evidence_class": "recorded_bag_timestamp_proximity_audit",
        "bag_sha256": "a" * 64,
        "laser_scans_total": 4,
        "matched_scans_within_tolerance": 3,
        "unmatched_scans": 1,
        "matching_tolerance_ms": 100.0,
        "nearest_odometry_abs_bag_time_ms_median": 13.0,
        "nearest_odometry_abs_bag_time_ms_p95": 70.0,
        "nearest_odometry_abs_bag_time_ms_max": 99.0,
        "header_clock_alignment_validated": False,
        "tf_frame_alignment_validated": False,
        "physical_dynnav_robot_trials": 0,
    }


def test_valid_measurement() -> None:
    assert validate_timing_report(report(), expected_bag_sha256="a" * 64)["unmatched_scans"] == 1


def test_wrong_input_bag_rejected() -> None:
    with pytest.raises(ValueError, match="same original ROS bag"):
        validate_timing_report(report(), expected_bag_sha256="b" * 64)


def test_fake_tf_validation_rejected() -> None:
    x = report()
    x["tf_frame_alignment_validated"] = True
    with pytest.raises(ValueError, match="cannot prove"):
        validate_timing_report(x)


def test_inconsistent_counts_rejected() -> None:
    x = report()
    x["matched_scans_within_tolerance"] = 4
    with pytest.raises(ValueError, match="do not reconcile"):
        validate_timing_report(x)
