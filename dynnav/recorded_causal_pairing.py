"""Recorded-data causal availability, not sensor synchronization or pose fusion."""
from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from statistics import median

from dynnav.recorded_dataset import LaserScanObservation, ObservationStamp, RecordedDataset


@dataclass(frozen=True)
class CausalPair:
    scan_index: int
    pose_index: int | None
    status: str
    header_gap_ms: float | None = None
    bag_gap_ms: float | None = None


def _ordered_times(stamps: list[ObservationStamp]) -> tuple[list[int], list[int]]:
    headers: list[int] = []
    records: list[int] = []
    for stamp in stamps:
        if stamp.clock_basis != "sensor_header" or stamp.bag_record_time_ns is None:
            raise ValueError("Both sensor-header and bag-record timestamps are required")
        headers.append(stamp.time_ns)
        records.append(stamp.bag_record_time_ns)
    for values in (headers, records):
        if any(b < a for a, b in zip(values, values[1:], strict=False)):
            raise ValueError("Each timestamp stream must be nondecreasing")
    return headers, records


def pair_causal_dingo(
    dataset: RecordedDataset, *, max_header_gap_ms: float = 100.0, max_bag_gap_ms: float = 100.0,
) -> tuple[CausalPair, ...]:
    """Select the latest recorded pose available strictly before each scan.

    A pose must also have a numeric header no later than the scan header.
    Equal bag times are excluded because ordering cannot be established from
    the typed contract. No interpolation or clock-alignment claim is made.
    """
    for value in (max_header_gap_ms, max_bag_gap_ms):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Both gap tolerances must be finite and positive")
    if not dataset.poses or not dataset.sensors:
        raise ValueError("Pose and LaserScan observations are required")
    if any(p.stamp.frame_id != "odom" or p.child_frame_id != "base_link" for p in dataset.poses):
        raise ValueError("Unexpected odometry frame")
    if any(
        not isinstance(s, LaserScanObservation)
        or s.stamp.frame_id != "scan_front_link"
        or s.source_topic != "/laser_scan_front/scan"
        for s in dataset.sensors
    ):
        raise ValueError("Typed front LaserScan observations required")
    ph, pb = _ordered_times([p.stamp for p in dataset.poses])
    sh, sb = _ordered_times([s.stamp for s in dataset.sensors])
    pairs = []
    for i, (header, record) in enumerate(zip(sh, sb, strict=True)):
        # Both sorted prefixes must contain the selected pose.
        j = min(bisect_left(pb, record), bisect_right(ph, header)) - 1
        if j < 0:
            pairs.append(CausalPair(i, None, "no_prior_pose"))
            continue
        hg = (header - ph[j]) / 1e6
        bg = (record - pb[j]) / 1e6
        if hg > max_header_gap_ms:
            pairs.append(CausalPair(i, None, "header_gap_exceeded", hg, bg))
        elif bg > max_bag_gap_ms:
            pairs.append(CausalPair(i, None, "bag_gap_exceeded", hg, bg))
        else:
            pairs.append(CausalPair(i, j, "matched", hg, bg))
    return tuple(pairs)


def summarize_causal_pairs(dataset: RecordedDataset, *, tolerance_ms: float = 100.0) -> dict:
    """Count the usable pairs of a recording."""
    pairs = pair_causal_dingo(dataset, max_header_gap_ms=tolerance_ms, max_bag_gap_ms=tolerance_ms)
    matched = [p for p in pairs if p.pose_index is not None]
    hg = [p.header_gap_ms for p in matched if p.header_gap_ms is not None]
    bg = [p.bag_gap_ms for p in matched if p.bag_gap_ms is not None]
    return {
        "evidence_class": "offline_recorded_availability_audit_not_sensor_fusion",
        "source_sha256": dataset.provenance.sha256,
        "total_scans": len(pairs),
        "matched_scans": len(matched),
        "status_counts": {
            status: sum(p.status == status for p in pairs)
            for status in ("matched", "no_prior_pose", "header_gap_exceeded", "bag_gap_exceeded")
        },
        "tolerance_ms_for_each_clock": tolerance_ms,
        "median_header_gap_ms": median(hg) if hg else None,
        "max_header_gap_ms": max(hg) if hg else None,
        "median_bag_gap_ms": median(bg) if bg else None,
        "max_bag_gap_ms": max(bg) if bg else None,
        "unique_matched_poses": len({p.pose_index for p in matched}),
        "matching_rule": "strictly earlier bag record and nonfuture numeric header; latest eligible pose",
        "header_clock_synchronization_validated": False,
        "physical_robot_trials": 0,
    }
