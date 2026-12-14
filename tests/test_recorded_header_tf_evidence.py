"""Regression checks for pinned real sensor header and TF evidence."""

import pytest

from dynnav_dashboard.recorded_header_tf_evidence import validate_header_tf


def fixture() -> dict:
    return {
        "evidence_class": "recorded_header_stamp_and_tf_inventory",
        "bag_sha256": "a" * 64,
        "lidar": {"messages": 2, "valid_header_stamps": 2, "missing_or_invalid_header_stamps": 0,
                  "median_bag_minus_header_ms": 0.1, "min_bag_minus_header_ms": 0.1, "max_bag_minus_header_ms": 0.2},
        "odometry": {"messages": 1, "valid_header_stamps": 1, "missing_or_invalid_header_stamps": 0,
                     "median_bag_minus_header_ms": 0.5, "min_bag_minus_header_ms": 0.5, "max_bag_minus_header_ms": 0.5},
        "frame_graph": {"time_varying_transform_lookup_validated": False,
                        "extrinsic_calibration_validated": False,
                        "undirected_frame_graph_path_exists": False},
        "header_time_clock_sync_proven": False,
        "tf_lookup_at_scan_times_validated": False,
        "physical_dynnav_robot_trials": 0,
    }


def test_valid_offline_inventory() -> None:
    assert validate_header_tf(fixture(), expected_sha="a" * 64)["lidar"]["messages"] == 2


def test_wrong_bag_is_rejected() -> None:
    with pytest.raises(ValueError, match="original bag"):
        validate_header_tf(fixture(), expected_sha="b" * 64)


def test_false_transform_guarantee_is_rejected() -> None:
    result = fixture()
    result["tf_lookup_at_scan_times_validated"] = True
    with pytest.raises(ValueError, match="cannot prove"):
        validate_header_tf(result, expected_sha="a" * 64)


def test_missing_samples_are_explicit() -> None:
    result = fixture()
    result["lidar"]["missing_or_invalid_header_stamps"] = 1
    with pytest.raises(ValueError, match="do not reconcile"):
        validate_header_tf(result, expected_sha="a" * 64)
