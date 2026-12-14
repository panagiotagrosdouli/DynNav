"""Tests for actual-recording timestamp proximity, without inventing sensor TF."""

import pytest

from scripts.analyze_recorded_sensor_timing import assess_timestamps


def test_nearest_neighbor_without_interpolated_actions() -> None:
    result = assess_timestamps(
        [0, 100_000_000, 200_000_000],
        [0, 99_000_000, 250_000_000],
        tolerance_ms=20,
    )
    assert result["laser_scans_total"] == 3
    assert result["matched_scans_within_tolerance"] == 2
    assert result["unmatched_scans"] == 1
    assert result["nearest_odometry_abs_bag_time_ms_max"] == 50
    assert result["tf_frame_alignment_validated"] is False


def test_empty_stream_fails_closed() -> None:
    with pytest.raises(ValueError, match="required"):
        assess_timestamps([], [10])


def test_unordered_stream_fails_closed() -> None:
    with pytest.raises(ValueError, match="monotonically"):
        assess_timestamps([2, 1], [0, 3])


def test_bad_tolerance_fails_closed() -> None:
    with pytest.raises(ValueError, match="positive"):
        assess_timestamps([0], [0], tolerance_ms=float("nan"))


def test_boundary_timestamp_counts_as_match() -> None:
    result = assess_timestamps([100_000_000], [0], tolerance_ms=100)
    assert result["matched_scans_within_tolerance"] == 1
