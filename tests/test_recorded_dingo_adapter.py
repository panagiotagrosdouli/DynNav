"""Deterministic offline adapter regression tests; fake reader, not real bag evidence."""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from dynnav.recorded_dataset import DatasetProvenance
from dynnav.recorded_dingo_adapter import (
    ODOM_TOPIC, SCAN_TOPIC, load_dingo_recorded_dataset,
)


def _fixture(tmp_path: Path, *, odom_frame="odom", scan_frame="scan_front_link",
             odom_time=(1, 10), scan_time=(1, 20), missing=False, invalid_quat=False):
    bag = tmp_path / "sample.bag"
    bag.write_bytes(b"synthetic reader fixture; not official ROS bag")
    provenance = DatasetProvenance(
        "fixture", "fixture", hashlib.sha256(bag.read_bytes()).hexdigest(),
        "test-only", "fixture://sample",
    )
    odom = NS(id=1, topic=ODOM_TOPIC, msgtype="nav_msgs/msg/Odometry")
    scan = NS(id=2, topic=SCAN_TOPIC, msgtype="sensor_msgs/msg/LaserScan")
    def stamp(pair):
        return NS(sec=pair[0], nanosec=pair[1])
    pose = NS(
        header=NS(stamp=stamp(odom_time), frame_id=odom_frame),
        child_frame_id="base_link",
        pose=NS(pose=NS(
            position=NS(x=1.0, y=2.0, z=0.0),
            orientation=NS(x=0.0, y=0.0, z=0.0, w=0.0 if invalid_quat else 1.0),
        )),
    )
    laser = NS(
        header=NS(stamp=stamp(scan_time), frame_id=scan_frame),
        ranges=[1.25, 2.5],
        intensities=[12.0, 8.0],
        angle_min=-1.0,
        angle_increment=0.5,
        range_min=0.1,
        range_max=20.0,
        time_increment=0.01,
        scan_time=0.1,
    )
    records = [(odom, 1_000_000_100, pose)]
    if not missing:
        records.append((scan, 1_000_000_150, laser))

    class Reader:
        def __init__(self, paths):
            assert paths == [bag]
            self.connections = [odom, scan]

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def messages(self, *, connections):
            assert connections == [odom, scan]
            for connection, when, message in records:
                yield connection, when, message

        def deserialize(self, raw, _msgtype):
            return raw

    return bag, provenance, Reader


def test_dingo_contract_keeps_header_clock_and_raw_frame(tmp_path):
    bag, provenance, reader = _fixture(tmp_path)
    result = load_dingo_recorded_dataset(bag, provenance=provenance, reader_factory=reader)
    assert len(result.poses) == len(result.sensors) == 1
    assert result.poses[0].stamp.time_ns == 1_000_000_010
    assert result.sensors[0].stamp.time_ns == 1_000_000_020
    assert result.poses[0].stamp.bag_record_time_ns == 1_000_000_100
    assert result.sensors[0].stamp.bag_record_time_ns == 1_000_000_150
    assert result.poses[0].stamp.clock_basis == "sensor_header"
    assert result.poses[0].stamp.frame_id == "odom"
    assert result.poses[0].child_frame_id == "base_link"
    assert result.sensors[0].stamp.frame_id == "scan_front_link"
    assert result.sensors[0].source_topic == SCAN_TOPIC
    assert result.sensors[0].ranges_m == (1.25, 2.5)
    assert result.sensors[0].intensities == (12.0, 8.0)
    assert result.sensors[0].angle_min_rad == -1.0
    assert result.sensors[0].angle_increment_rad == 0.5
    assert result.sensors[0].range_min_m == 0.1
    assert result.sensors[0].range_max_m == 20.0
    assert result.sensors[0].time_increment_s == 0.01
    assert result.sensors[0].scan_time_s == 0.1
    with pytest.raises(ValueError, match="unavailable"):
        result.require_modality("camera")


def test_tampered_source_refused_before_decode(tmp_path):
    bag, provenance, reader = _fixture(tmp_path)
    bag.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_dingo_recorded_dataset(bag, provenance=provenance, reader_factory=reader)


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"odom_frame": "map"}, "odometry frames"),
        ({"scan_frame": "camera"}, "LaserScan frame"),
        ({"odom_time": (1, 1_000_000_000)}, "header stamp"),
        ({"invalid_quat": True}, "quaternion"),
        ({"missing": True}, "Missing actual observations"),
    ],
)
def test_fail_closed(tmp_path, kwargs, error):
    bag, provenance, reader = _fixture(tmp_path, **kwargs)
    with pytest.raises(ValueError, match=error):
        load_dingo_recorded_dataset(bag, provenance=provenance, reader_factory=reader)
