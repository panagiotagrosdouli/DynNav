"""Causal pairing contracts; fixtures are synthetic, not robot evidence."""
import hashlib

import pytest

from dynnav.recorded_causal_pairing import pair_causal_dingo, summarize_causal_pairs
from dynnav.recorded_dataset import (
    DatasetProvenance,
    LaserScanObservation,
    ObservationStamp,
    PoseObservation,
    RecordedDataset,
)


def dataset(poses, scans):
    provenance = DatasetProvenance("fixture", "fixture", hashlib.sha256(b"x").hexdigest(), "test", "fixture://x")
    def stamp(h, b, frame):
        return ObservationStamp(h * 1_000_000, "sensor_header", frame,
                                bag_record_time_ns=None if b is None else b * 1_000_000)
    return RecordedDataset(
        provenance,
        tuple(PoseObservation(stamp(h, b, "odom"), (0., 0., 0.), (0., 0., 0., 1.), "base_link") for h, b in poses),
        tuple(LaserScanObservation(stamp(h, b, "scan_front_link"), "laser_scan", "/laser_scan_front/scan",
                                   (1.,), 0., 1., 0.1, 10., 0., 0.) for h, b in scans),
    )


def test_no_future_pose_and_no_equal_bag_time():
    d = dataset([(0, 0), (40, 50), (90, 90)], [(10, 0), (35, 60), (50, 70), (100, 90)])
    pairs = pair_causal_dingo(d)
    assert [p.pose_index for p in pairs] == [None, 0, 1, 1]


def test_two_clock_tolerances_independently():
    d = dataset([(0, 90)], [(110, 110)])
    assert pair_causal_dingo(d)[0].status == "header_gap_exceeded"
    d = dataset([(90, 0)], [(100, 110)])
    assert pair_causal_dingo(d)[0].status == "bag_gap_exceeded"
    d = dataset([(0, 0)], [(100, 100)])
    assert pair_causal_dingo(d)[0].pose_index == 0


def test_summary_retains_rejections():
    report = summarize_causal_pairs(dataset([(0, 1)], [(0, 0), (10, 11), (300, 301)]))
    assert report["matched_scans"] == 1
    assert sum(report["status_counts"].values()) == 3
    assert report["median_header_gap_ms"] == 10
    assert report["header_clock_synchronization_validated"] is False


@pytest.mark.parametrize("poses,scans", [
    ([(0, None)], [(1, 1)]),
    ([(1, 1), (0, 2)], [(3, 3)]),
    ([(1, 2), (2, 1)], [(3, 3)]),
    ([(0, 0)], [(2, 2), (1, 3)]),
    ([], [(1, 1)]),
])
def test_bad_streams_fail_closed(poses, scans):
    with pytest.raises(ValueError):
        pair_causal_dingo(dataset(poses, scans))


def test_against_brute_force_selection():
    poses = [(i * 13, i * 17 + 3) for i in range(50)]
    scans = [(i * 11, i * 19) for i in range(60)]
    pairs = pair_causal_dingo(dataset(poses, scans))
    for (h, b), pair in zip(scans, pairs, strict=True):
        candidates = [i for i, (ph, pb) in enumerate(poses) if 0 <= h-ph <= 100 and 0 < b-pb <= 100]
        assert pair.pose_index == (max(candidates) if candidates else None)
