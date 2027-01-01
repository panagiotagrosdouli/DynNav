"""Strict observational dataset contract; no implicit alignment or interpolation."""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from numbers import Real
from pathlib import Path
from typing import Literal

ClockBasis = Literal["bag_record", "sensor_header", "hardware", "ground_truth"]


def _finite_tuple(values: tuple[float, ...], *, length: int, name: str) -> None:
    if (
        len(values) != length
        or any(isinstance(value, bool) or not isinstance(value, Real) for value in values)
        or not all(math.isfinite(float(value)) for value in values)
    ):
        raise ValueError(f"{name} must contain {length} finite real values")


def _frame(value: str) -> None:
    if not isinstance(value, str) or not value or not value.strip() or value != value.strip():
        raise ValueError("frame_id must be a nonempty, whitespace-trimmed string")


@dataclass(frozen=True)
class DatasetProvenance:
    dataset_id: str
    sequence_id: str
    sha256: str
    license_id: str
    original_source: str

    def __post_init__(self) -> None:
        fields = (self.dataset_id, self.sequence_id, self.license_id, self.original_source)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("dataset provenance fields must be nonempty strings")
        if len(self.sha256) != 64 or any(c not in "0123456789abcdef" for c in self.sha256):
            raise ValueError("sha256 must be a lowercase 64-character hex digest")

    def verify_source(self, path: Path) -> str:
        """Return verified SHA-256 or fail closed; never infer validity from filename."""
        digest = hashlib.sha256()
        with Path(path).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        observed = digest.hexdigest()
        if observed != self.sha256:
            raise ValueError(f"source SHA-256 mismatch: expected {self.sha256}, observed {observed}")
        return observed


@dataclass(frozen=True)
class ObservationStamp:
    time_ns: int
    clock_basis: ClockBasis
    frame_id: str
    bag_record_time_ns: int | None = None

    def __post_init__(self) -> None:
        if isinstance(self.time_ns, bool) or not isinstance(self.time_ns, int) or self.time_ns < 0:
            raise ValueError("time_ns must be a nonnegative integer")
        if self.clock_basis not in ("bag_record", "sensor_header", "hardware", "ground_truth"):
            raise ValueError("clock basis must be explicit")
        if self.bag_record_time_ns is not None and (
            isinstance(self.bag_record_time_ns, bool)
            or not isinstance(self.bag_record_time_ns, int)
            or self.bag_record_time_ns < 0
        ):
            raise ValueError("bag_record_time_ns must be a nonnegative integer")
        _frame(self.frame_id)


@dataclass(frozen=True)
class PoseObservation:
    stamp: ObservationStamp
    position_xyz_m: tuple[float, float, float]
    orientation_xyzw: tuple[float, float, float, float]
    child_frame_id: str

    def __post_init__(self) -> None:
        _finite_tuple(self.position_xyz_m, length=3, name="position")
        _finite_tuple(self.orientation_xyzw, length=4, name="quaternion")
        squared_norm = sum(v * v for v in self.orientation_xyzw)
        if abs(squared_norm - 1.0) > 0.02:
            raise ValueError("orientation quaternion must be approximately unit length")
        _frame(self.child_frame_id)
        if self.child_frame_id == self.stamp.frame_id:
            raise ValueError("parent and child frames must differ")


@dataclass(frozen=True)
class SensorObservation:
    stamp: ObservationStamp
    modality: Literal["laser_scan", "point_cloud", "camera", "other"]
    source_topic: str

    def __post_init__(self) -> None:
        if self.modality not in ("laser_scan", "point_cloud", "camera", "other"):
            raise ValueError("unsupported modality")
        if not isinstance(self.source_topic, str) or not self.source_topic.strip():
            raise ValueError("source_topic must be a nonempty string")


@dataclass(frozen=True)
class LaserScanObservation(SensorObservation):
    """Recorded LaserScan payload and acquisition metadata, without calibration."""

    ranges_m: tuple[float, ...]
    angle_min_rad: float
    angle_increment_rad: float
    range_min_m: float
    range_max_m: float
    time_increment_s: float
    scan_time_s: float
    intensities: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.modality != "laser_scan":
            raise ValueError("LaserScanObservation requires laser_scan modality")
        if not self.ranges_m:
            raise ValueError("LaserScan ranges cannot be empty")
        if any(isinstance(value, bool) or not isinstance(value, Real) for value in self.ranges_m):
            raise ValueError("LaserScan ranges must contain real values")
        if any(isinstance(value, bool) or not isinstance(value, Real) for value in self.intensities):
            raise ValueError("LaserScan intensities must contain real values")
        metadata = (
            self.angle_min_rad, self.angle_increment_rad, self.range_min_m,
            self.range_max_m, self.time_increment_s, self.scan_time_s,
        )
        if (
            any(isinstance(value, bool) or not isinstance(value, Real) for value in metadata)
            or not all(math.isfinite(float(value)) for value in metadata)
        ):
            raise ValueError("LaserScan metadata must be finite real values")
        if self.range_min_m < 0 or self.range_max_m < self.range_min_m:
            raise ValueError("LaserScan range limits are invalid")
        if self.time_increment_s < 0 or self.scan_time_s < 0:
            raise ValueError("LaserScan timing values must be nonnegative")
        if self.intensities and len(self.intensities) != len(self.ranges_m):
            raise ValueError("LaserScan intensities must be empty or match ranges")


@dataclass(frozen=True)
class RecordedDataset:
    provenance: DatasetProvenance
    poses: tuple[PoseObservation, ...] = ()
    sensors: tuple[SensorObservation, ...] = ()

    @property
    def available_modalities(self) -> frozenset[str]:
        """Return the sensor types that the recording holds."""
        return frozenset(obs.modality for obs in self.sensors)

    def require_modality(self, modality: str) -> None:
        """Raise an error if the recording lacks a sensor type."""
        if modality not in self.available_modalities:
            raise ValueError(f"recorded modality unavailable: {modality}")
