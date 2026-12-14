"""Deterministic tests for real-sensor header nearest-neighbor join."""

import pytest

from scripts.audit_dingo_odometry_frame_bridge import nearest_header_statistics


def test_header_nearest_tolerance_inclusive():
    stats = nearest_header_statistics(
        [100_000_000, 300_000_000],
        [0, 280_000_000],
        tolerance_ms=100,
    )
    assert stats["nearest_header_within_tolerance"] == 2
    assert stats["absolute_header_difference_max_ms"] == 100
    assert stats["tf_lookup_performed"] is False


def test_missing_headers_fail():
    with pytest.raises(ValueError, match="nonempty"):
        nearest_header_statistics([], [1])


def test_invalid_clock_fails():
    with pytest.raises(ValueError, match="nonnegative"):
        nearest_header_statistics([-1], [1])


def test_out_of_tolerance_is_accounted():
    stats = nearest_header_statistics([1_000_000_000], [0], tolerance_ms=100)
    assert stats["nearest_header_outside_tolerance"] == 1
    assert stats["clock_synchronization_proven"] is False
