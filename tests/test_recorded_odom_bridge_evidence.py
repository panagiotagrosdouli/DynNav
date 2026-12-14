"""Reject claimed physical or TF validation in recorded candidate-frame summaries."""

import pytest

from dynnav_dashboard.recorded_odom_bridge_evidence import validate_bridge_report


def sample():
    return {
        "evidence_class": "recorded_odometry_pose_candidate_frame_chain",
        "bag_sha256": "a" * 64,
        "full_time_indexed_tf_lookup_validated": False,
        "odometry_pose_used_as_tf": False,
        "physical_dynnav_robot_trials": 0,
        "header_match": {
            "laser_headers_evaluated": 4,
            "nearest_header_within_tolerance": 3,
            "nearest_header_outside_tolerance": 1,
            "tolerance_ms": 100.0,
            "absolute_header_difference_median_ms": 17.0,
            "absolute_header_difference_max_ms": 200.0,
            "clock_synchronization_proven": False,
            "tf_lookup_performed": False,
        },
    }


def test_candidate_frame_report():
    assert validate_bridge_report(sample(), source_sha="a" * 64)["header_match"]["laser_headers_evaluated"] == 4


def test_reject_tf_claim():
    s = sample()
    s["full_time_indexed_tf_lookup_validated"] = True
    with pytest.raises(ValueError, match="cannot claim"):
        validate_bridge_report(s, source_sha="a" * 64)


def test_reject_source_mismatch():
    with pytest.raises(ValueError, match="different ROS bag"):
        validate_bridge_report(sample(), source_sha="b" * 64)


def test_reject_inconsistent_matched_counts():
    s = sample()
    s["header_match"]["nearest_header_within_tolerance"] = 4
    with pytest.raises(ValueError, match="do not reconcile"):
        validate_bridge_report(s, source_sha="a" * 64)
