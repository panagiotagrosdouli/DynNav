#!/usr/bin/env python3
"""Conservative 3D reconstruction of sampled real LaserScan points in odom coordinates.

Uses *recorded* Odometry poses for odom->base_link, a direct recorded /tf_static
extrinsic for base_link->scan_front_link, and the nearest *header-stamped* pose
(no interpolation). This is a model-dependent OFFLINE geometric reconstruction,
NOT a validated TF2 lookup, synchronized scan deskew, or map-frame alignment.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path

from scripts.audit_recorded_dingo_header_tf import EXPECTED_BAG_SHA256, stamp_ns


def quaternion(q) -> tuple[float, float, float, float]:
    values = tuple(float(v) for v in q)
    if len(values) != 4 or not all(math.isfinite(v) for v in values):
        raise ValueError("Invalid quaternion components")
    magnitude = math.sqrt(sum(v * v for v in values))
    if abs(magnitude - 1.0) > 0.01:
        raise ValueError("Quaternion not unit length within 1%")
    return tuple(v / magnitude for v in values)


def rotate(point: tuple[float, float, float], quat: tuple[float, float, float, float]) -> tuple[float, float, float]:
    """Rotate a child-frame vector into its parent frame, quaternion xyzw."""
    x, y, z, w = quaternion(quat)
    px, py, pz = point
    tx = 2 * (y * pz - z * py)
    ty = 2 * (z * px - x * pz)
    tz = 2 * (x * py - y * px)
    return (
        px + w * tx + (y * tz - z * ty),
        py + w * ty + (z * tx - x * tz),
        pz + w * tz + (x * ty - y * tx),
    )


def transform_point(point, xyz, q):
    rx, ry, rz = rotate(tuple(point), tuple(q))
    return (rx + xyz[0], ry + xyz[1], rz + xyz[2])


def xyz_of(obj) -> tuple[float, float, float]:
    values = (float(obj.x), float(obj.y), float(obj.z))
    if not all(math.isfinite(v) for v in values):
        raise ValueError("Invalid transform translation")
    return values


def quat_of(obj) -> tuple[float, float, float, float]:
    return quaternion((obj.x, obj.y, obj.z, obj.w))


def project_sample(scan, odom, extrinsic, *, beam_stride: int = 20) -> list[tuple[float, float, float]]:
    """Laser plane -> base_link (/tf_static) -> odom (Odometry pose)."""
    if beam_stride < 1:
        raise ValueError("beam_stride must be positive")
    pose = odom.pose.pose
    base_t = xyz_of(pose.position)
    base_q = quat_of(pose.orientation)
    laser_t, laser_q = extrinsic
    angle_min, angle_inc = float(scan.angle_min), float(scan.angle_increment)
    rmin, rmax = float(scan.range_min), float(scan.range_max)
    if not all(math.isfinite(x) for x in (angle_min, angle_inc, rmin, rmax)) or angle_inc == 0 or rmin < 0 or rmax <= rmin:
        raise ValueError("Invalid original LaserScan geometry")
    points = []
    for index in range(0, len(scan.ranges), beam_stride):
        rng = float(scan.ranges[index])
        if not math.isfinite(rng) or rng < rmin or rng > rmax:
            continue
        phi = angle_min + index * angle_inc
        local = (rng * math.cos(phi), rng * math.sin(phi), 0.0)
        in_base = transform_point(local, laser_t, laser_q)
        in_odom = transform_point(in_base, base_t, base_q)
        if not all(math.isfinite(v) for v in in_odom):
            raise ValueError("Non-finite projected coordinate")
        points.append(in_odom)
    return points


def analyze_bag(path: Path, *, max_scans: int = 120, scan_stride: int = 20,
                beam_stride: int = 20, tolerance_ms: float = 100.0) -> dict:
    from rosbags.highlevel import AnyReader

    if any(type(v) is not int or v < 1 for v in (max_scans, scan_stride, beam_stride)):
        raise ValueError("Sampling counts and strides must be positive integers")
    if not math.isfinite(tolerance_ms) or tolerance_ms <= 0:
        raise ValueError("Invalid header matching tolerance")
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            sha.update(block)
    if sha.hexdigest() != EXPECTED_BAG_SHA256 or path.stat().st_size != 38063988:
        raise ValueError("Unexpected original LILocBench bag")

    with AnyReader([path]) as reader:
        laser = sorted((c for c in reader.connections if "LaserScan" in c.msgtype), key=lambda c: c.topic)
        odom = sorted((c for c in reader.connections if "Odometry" in c.msgtype), key=lambda c: c.topic)
        tf_connections = [c for c in reader.connections if c.msgtype.endswith("/TFMessage")]
        if not laser or not odom:
            raise ValueError("Recorded laser and odometry are both required")
        selected_laser, selected_odom = laser[0], odom[0]
        scans = []
        poses = []
        static_extrinsics = []
        dynamic_extrinsics = []
        count = 0
        for connection, _bag_stamp, raw in reader.messages(connections=[selected_laser, selected_odom, *tf_connections]):
            msg = reader.deserialize(raw, connection.msgtype)
            if connection.id == selected_laser.id:
                count += 1
                if (count - 1) % scan_stride == 0 and len(scans) < max_scans:
                    frame = str(msg.header.frame_id).strip().lstrip("/")
                    if frame != "scan_front_link":
                        raise ValueError("Unexpected LaserScan source frame")
                    stamp = stamp_ns(msg.header.stamp)
                    if stamp is not None:
                        scans.append((stamp, msg))
            elif connection.id == selected_odom.id:
                parent = str(msg.header.frame_id).strip().lstrip("/")
                child = str(msg.child_frame_id).strip().lstrip("/")
                if parent != "odom" or child != "base_link":
                    raise ValueError("Unsupported odometry pose frame relation")
                stamp = stamp_ns(msg.header.stamp)
                if stamp is not None:
                    poses.append((stamp, msg))
            else:
                for tf in getattr(msg, "transforms", ()):
                    parent = str(tf.header.frame_id).strip().lstrip("/")
                    child = str(tf.child_frame_id).strip().lstrip("/")
                    if (parent, child) == ("base_link", "scan_front_link"):
                        candidate = (xyz_of(tf.transform.translation), quat_of(tf.transform.rotation))
                        if connection.topic == "/tf_static":
                            static_extrinsics.append(candidate)
                        else:
                            tf_stamp = stamp_ns(tf.header.stamp)
                            if tf_stamp is not None:
                                dynamic_extrinsics.append((tf_stamp, candidate))
    if not scans or not poses:
        raise ValueError("Missing stamped samples to project")
    if static_extrinsics:
        extrinsic = static_extrinsics[0]
        if any(
            max(abs(a - b) for a, b in zip(t[0] + t[1], extrinsic[0] + extrinsic[1], strict=False)) > 1e-5
            for t in static_extrinsics[1:]
        ):
            raise ValueError("Conflicting recorded scanner static extrinsics")
        tf_source = "/tf_static"
    elif dynamic_extrinsics:
        extrinsic = None
        tf_source = "/tf (time-nearest header transform)"
    else:
        return {
            "evidence_class": "recorded_odometry_lidar_projection_preflight",
            "dataset": "LILocBench", "sequence": "dynamics_0",
            "bag_sha256": EXPECTED_BAG_SHA256,
            "projection_status": "blocked_missing_direct_recorded_tf_lidar_extrinsic",
            "selected_scans": len(scans),
            "recorded_static_transform_found": False,
            "recorded_dynamic_transform_found": False,
            "projected_points": 0,
            "time_indexed_tf2_lookup_validated": False,
            "physical_dynnav_robot_trials": 0,
        }
    dynamic_extrinsics.sort(key=lambda row: row[0])
    tf_stamps = [stamp for stamp, _ in dynamic_extrinsics]
    poses.sort(key=lambda entry: entry[0])
    times = [stamp for stamp, _ in poses]
    total_points = 0
    accepted_scans = 0
    rejected_time = 0
    bounds = [math.inf, math.inf, -math.inf, -math.inf]
    max_abs_gap_ms = 0.0
    max_tf_gap_ms = 0.0
    rejected_tf = 0
    for stamp, scan in scans:
        # Reject extrapolation outside observed odometry headers.
        if stamp < times[0] or stamp > times[-1]:
            rejected_time += 1
            continue
        index = bisect.bisect_left(times, stamp)
        candidates = [max(index - 1, 0), min(index, len(times) - 1)]
        nearest = min(candidates, key=lambda j: (abs(times[j] - stamp), j))
        gap_ms = abs(times[nearest] - stamp) / 1e6
        if gap_ms > tolerance_ms:
            rejected_time += 1
            continue
        max_abs_gap_ms = max(max_abs_gap_ms, gap_ms)
        if tf_source == "/tf_static":
            selected_extrinsic = extrinsic
        else:
            if stamp < tf_stamps[0] or stamp > tf_stamps[-1]:
                rejected_tf += 1
                continue
            tf_index = bisect.bisect_left(tf_stamps, stamp)
            tf_candidates = [max(tf_index - 1, 0), min(tf_index, len(tf_stamps) - 1)]
            nearest_tf = min(tf_candidates, key=lambda j: (abs(tf_stamps[j] - stamp), j))
            tf_gap_ms = abs(tf_stamps[nearest_tf] - stamp) / 1e6
            if tf_gap_ms > tolerance_ms:
                rejected_tf += 1
                continue
            max_tf_gap_ms = max(max_tf_gap_ms, tf_gap_ms)
            selected_extrinsic = dynamic_extrinsics[nearest_tf][1]
        pts = project_sample(scan, poses[nearest][1], selected_extrinsic, beam_stride=beam_stride)
        if not pts:
            continue
        accepted_scans += 1
        total_points += len(pts)
        for x, y, _z in pts:
            bounds[0] = min(bounds[0], x)
            bounds[1] = min(bounds[1], y)
            bounds[2] = max(bounds[2], x)
            bounds[3] = max(bounds[3], y)
    return {
        "evidence_class": "recorded_odometry_lidar_projection_preflight",
        "dataset": "LILocBench", "sequence": "dynamics_0",
        "bag_sha256": EXPECTED_BAG_SHA256,
        "projection_status": "offline_odom_frame_sample_projection" if accepted_scans else "blocked_no_projectable_scans",
        "selected_scans": len(scans),
        "projected_scans": accepted_scans,
        "rejected_scans_for_time_coverage_or_tolerance": rejected_time,
        "projected_points": total_points,
        "scan_stride": scan_stride, "beam_stride": beam_stride,
        "nearest_header_tolerance_ms": tolerance_ms,
        "max_accepted_header_gap_ms": max_abs_gap_ms,
        "odom_frame_xy_bounds_m": bounds if total_points else None,
        "recorded_static_transform_found": bool(static_extrinsics),
        "recorded_dynamic_transform_found": bool(dynamic_extrinsics),
        "recorded_static_transform_count": len(static_extrinsics),
        "recorded_dynamic_transform_count": len(dynamic_extrinsics),
        "tf_extrinsic_source": tf_source,
        "rejected_scans_for_tf_coverage_or_tolerance": rejected_tf,
        "max_accepted_tf_header_gap_ms": max_tf_gap_ms if tf_source != "/tf_static" else None,
        "odometry_pose_used_as_frame_transform_assumption": True,
        "scan_motion_deskew_performed": False,
        "time_indexed_tf2_lookup_validated": False,
        "map_frame_registration_validated": False,
        "physical_dynnav_robot_trials": 0,
        "limitations": (
            "Model-dependent transformation of sampled real LiDAR endpoints into odom using "
            "nearest Odometry pose and recorded direct scanner TF transformations. "
            "A /tf transform is sampled by nearest header stamp, not interpolated. No laser deskew, tf2 lookup, map registration, "
            "uncertainty quantification, independent target ground truth or planner trial."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-scans", type=int, default=120)
    parser.add_argument("--scan-stride", type=int, default=20)
    parser.add_argument("--beam-stride", type=int, default=20)
    parser.add_argument("--tolerance-ms", type=float, default=100.0)
    args = parser.parse_args()
    report = analyze_bag(args.bag, max_scans=args.max_scans, scan_stride=args.scan_stride,
                         beam_stride=args.beam_stride, tolerance_ms=args.tolerance_ms)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
