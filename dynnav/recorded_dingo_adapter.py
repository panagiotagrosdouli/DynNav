"""Fail-closed offline adapter for the original LILocBench Dingo ROS1 recording.

Observations retain sensor *header* timestamps and frames; no clock
synchronization, TF, extrinsic, localization or planner efficacy is inferred.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from dynnav.recorded_dataset import (
    DatasetProvenance,
    LaserScanObservation,
    ObservationStamp,
    PoseObservation,
    RecordedDataset,
)

DINGO_SHA256 = "df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58"
DINGO_BYTES = 38_063_988
ODOM_TOPIC = "/dingo_velocity_controller/odom"
SCAN_TOPIC = "/laser_scan_front/scan"
DINGO_SOURCE = (
    "https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/"
    "data/bagfiles_no_cams/dynamics_0.bag"
)


def dingo_provenance() -> DatasetProvenance:
    """Describe where the Dingo recording comes from."""
    return DatasetProvenance(
        dataset_id="LILocBench",
        sequence_id="dynamics_0",
        sha256=DINGO_SHA256,
        license_id="CC-BY-NC-SA-4.0",
        original_source=DINGO_SOURCE,
    )


def _stamp_ns(stamp: object) -> int:
    sec = getattr(stamp, "sec", getattr(stamp, "secs", None))
    nsec = getattr(stamp, "nanosec", getattr(stamp, "nsecs", None))
    if (type(sec) is not int or type(nsec) is not int
            or sec < 0 or not 0 <= nsec < 1_000_000_000):
        raise ValueError("Invalid ROS message header stamp")
    return sec * 1_000_000_000 + nsec


def _frame(raw: object) -> str:
    value = str(raw)
    # Original ROS recordings sometimes prefix frame identifiers with "/".
    value = value.lstrip("/")
    if not value or value != value.strip():
        raise ValueError("Invalid or empty recorded frame")
    return value


def load_dingo_recorded_dataset(
    path: Path,
    *,
    provenance: DatasetProvenance | None = None,
    reader_factory: Callable | None = None,
) -> RecordedDataset:
    """Decode only the specified source topics after verifying the raw bytes.

    `provenance` and `reader_factory` permit deterministic fixture testing.
    Production callers must leave them unspecified to enforce the official hash.
    All records are retained; caller should ensure sufficient memory.
    """
    path = Path(path)
    source = dingo_provenance() if provenance is None else provenance
    source.verify_source(path)
    if provenance is None and path.stat().st_size != DINGO_BYTES:
        raise ValueError("Original Dingo recording byte count mismatch")
    if reader_factory is None:
        from rosbags.highlevel import AnyReader
        reader_factory = AnyReader
    poses: list[PoseObservation] = []
    sensors: list[LaserScanObservation] = []
    with reader_factory([path]) as reader:
        odom = [c for c in reader.connections
                if c.topic == ODOM_TOPIC and c.msgtype.endswith("/Odometry")]
        scans = [c for c in reader.connections
                 if c.topic == SCAN_TOPIC and c.msgtype.endswith("/LaserScan")]
        if len(odom) != 1 or len(scans) != 1:
            raise ValueError("Expected exactly one official Odometry and LaserScan connection")
        last_bag_stamp: dict[int, int] = {}
        for connection, bag_time, raw in reader.messages(connections=[odom[0], scans[0]]):
            if type(bag_time) is not int or bag_time < 0:
                raise ValueError("Invalid ROS bag-record timestamp")
            previous = last_bag_stamp.get(connection.id)
            if previous is not None and bag_time < previous:
                raise ValueError("Nonmonotonic ROS bag-record timestamps")
            last_bag_stamp[connection.id] = bag_time
            message = reader.deserialize(raw, connection.msgtype)
            header = message.header
            frame = _frame(header.frame_id)
            stamp = ObservationStamp(
                _stamp_ns(header.stamp), "sensor_header", frame,
                bag_record_time_ns=bag_time,
            )
            if connection.id == odom[0].id:
                child = _frame(message.child_frame_id)
                if frame != "odom" or child != "base_link":
                    raise ValueError("Unexpected official Dingo odometry frames")
                pose = message.pose.pose
                position, orientation = pose.position, pose.orientation
                poses.append(PoseObservation(
                    stamp, (float(position.x), float(position.y), float(position.z)),
                    (float(orientation.x), float(orientation.y),
                     float(orientation.z), float(orientation.w)), child,
                ))
            elif connection.id == scans[0].id:
                if frame != "scan_front_link":
                    raise ValueError("Unexpected official Dingo LaserScan frame")
                sensors.append(LaserScanObservation(
                    stamp=stamp,
                    modality="laser_scan",
                    source_topic=connection.topic,
                    ranges_m=tuple(float(value) for value in message.ranges),
                    angle_min_rad=float(message.angle_min),
                    angle_increment_rad=float(message.angle_increment),
                    range_min_m=float(message.range_min),
                    range_max_m=float(message.range_max),
                    time_increment_s=float(message.time_increment),
                    scan_time_s=float(message.scan_time),
                    intensities=tuple(float(value) for value in message.intensities),
                ))
            else:
                raise ValueError("Unrecognized connection")
    if not poses or not sensors:
        raise ValueError("Missing actual observations in required Dingo modalities")
    dataset = RecordedDataset(source, poses=tuple(poses), sensors=tuple(sensors))
    dataset.require_modality("laser_scan")
    return dataset
