"""Offline contract tests: no claim of parsing a real ROS bag."""
import hashlib
from pathlib import Path

import pytest

from dynnav.recorded_dataset import (
    DatasetProvenance, ObservationStamp, PoseObservation, RecordedDataset, SensorObservation,
)


def provenance(content: bytes = b"genuine test fixture") -> DatasetProvenance:
    return DatasetProvenance("fixture", "sequence", hashlib.sha256(content).hexdigest(), "test-only", "fixture://bytes")


def test_checksum_matches_bytes_not_name(tmp_path: Path) -> None:
    artifact = tmp_path / "dynamics_0.bag"
    content = b"genuine test fixture"
    artifact.write_bytes(content)
    assert provenance(content).verify_source(artifact) == hashlib.sha256(content).hexdigest()
    artifact.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="mismatch"):
        provenance(content).verify_source(artifact)


def test_explicit_frames_and_time_basis() -> None:
    stamp = ObservationStamp(1_000_000, "sensor_header", "odom")
    pose = PoseObservation(stamp, (0, 0, 0), (0, 0, 0, 1), "base_link")
    assert pose.child_frame_id == "base_link"
    with pytest.raises(ValueError, match="clock basis"):
        ObservationStamp(0, "unknown", "odom")
    with pytest.raises(ValueError, match="must differ"):
        PoseObservation(stamp, (0, 0, 0), (0, 0, 0, 1), "odom")
    with pytest.raises(ValueError, match="quaternion"):
        PoseObservation(stamp, (0, 0, 0), (0, 0, 0, 0), "base_link")


def test_absent_camera_cannot_be_invented() -> None:
    scan = SensorObservation(ObservationStamp(1, "bag_record", "scan_front_link"), "laser_scan", "/scan")
    dataset = RecordedDataset(provenance(), sensors=(scan,))
    assert dataset.available_modalities == {"laser_scan"}
    with pytest.raises(ValueError, match="unavailable"):
        dataset.require_modality("camera")


def test_reject_invalid_provenance_and_timestamp() -> None:
    with pytest.raises(ValueError, match="sha256"):
        DatasetProvenance("d", "s", "invalid", "license", "source")
    with pytest.raises(ValueError, match="time_ns"):
        ObservationStamp(True, "bag_record", "odom")
