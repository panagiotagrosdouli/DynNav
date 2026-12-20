import math

import pytest

from dynnav.recorded_dataset import (
    DatasetProvenance,
    LaserScanObservation,
    ObservationStamp,
    PoseObservation,
)


def test_provenance_requires_strings():
    with pytest.raises(ValueError):
        DatasetProvenance(1, "seq", "a" * 64, "license", "source")


def test_pose_rejects_non_numeric_values():
    stamp = ObservationStamp(1, "sensor_header", "odom")
    with pytest.raises(ValueError):
        PoseObservation(stamp, ("bad", 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), "base_link")


def test_laser_scan_rejects_non_real_payload_values():
    stamp = ObservationStamp(1, "sensor_header", "scan")
    with pytest.raises(ValueError):
        LaserScanObservation(
            stamp, "laser_scan", "/scan", ("bad",), 0.0, 0.1, 0.1, 2.0, 0.0, 0.0
        )
    scan = LaserScanObservation(
        stamp,
        "laser_scan",
        "/scan",
        (math.inf,),
        0.0,
        0.1,
        0.1,
        2.0,
        0.0,
        0.0,
    )
    assert math.isinf(scan.ranges_m[0])
