"""Regression contracts for descriptive header proximity, not synchronization."""
import hashlib

import pytest

from dynnav.recorded_dataset import (
    DatasetProvenance,
    ObservationStamp,
    PoseObservation,
    RecordedDataset,
    SensorObservation,
)
from dynnav.recorded_header_proximity import assess_typed_dingo_header_proximity


def sample(*, odom=(0, 100_000_000, 200_000_000),
           scan=(10_000_000, 130_000_000, 400_000_000),
           scan_basis="sensor_header"):
    provenance = DatasetProvenance(
        "fixture", "sequence", hashlib.sha256(b"fixture").hexdigest(),
        "test-only", "fixture://bytes",
    )
    poses = tuple(PoseObservation(
        ObservationStamp(t, "sensor_header", "odom"),
        (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), "base_link",
    ) for t in odom)
    sensors = tuple(SensorObservation(
        ObservationStamp(t, scan_basis, "scan_front_link"),
        "laser_scan", "/laser_scan_front/scan",
    ) for t in scan)
    return RecordedDataset(provenance, poses, sensors)


def test_exact_header_gaps_and_evidence_boundary():
    report = assess_typed_dingo_header_proximity(sample(), tolerance_ms=40)
    assert report["laser_scans_total"] == 3
    assert report["odometry_messages_total"] == 3
    assert report["matched_scans_within_tolerance"] == 2
    assert report["unmatched_scans"] == 1
    assert report["median_abs_header_difference_ms"] == 30
    assert report["max_abs_header_difference_ms"] == 200
    assert report["independent_clock_synchronization_validated"] is False
    assert report["tf_at_scan_time_validated"] is False
    assert report["physical_dynnav_robot_trials"] == 0


@pytest.mark.parametrize(
    ("dataset", "error"),
    [
        (sample(odom=(100, 20)), "Odometry headers not monotonic"),
        (sample(scan=(100, 20)), "LaserScan headers not monotonic"),
        (sample(scan_basis="bag_record"), "LaserScan header clock basis"),
        (sample(scan=()), "modality unavailable"),
        (sample(odom=()), "Odometry poses unavailable"),
    ],
)
def test_refuses_noncomparable_or_missing_observations(dataset, error):
    with pytest.raises(ValueError, match=error):
        assess_typed_dingo_header_proximity(dataset)


@pytest.mark.parametrize("tolerance", [0.0, -1.0, float("nan"), float("inf")])
def test_refuses_invalid_tolerance(tolerance):
    with pytest.raises(ValueError, match="tolerance_ms"):
        assess_typed_dingo_header_proximity(sample(), tolerance_ms=tolerance)
