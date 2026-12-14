#!/usr/bin/env python3
"""Audit a *candidate* odom -> base_link -> front-LiDAR chain on recorded Dingo data.

Record the odometry child_frame_id and time-nearest odometry header stamps at
all front LaserScan headers. A chain is a candidate only, not a tf2 lookup;
odometry poses are distinct from TF messages. No transforms are synthesized.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

from scripts.audit_recorded_dingo_header_tf import EXPECTED_BAG_SHA256, stamp_ns


def nearest_header_statistics(
    laser_stamps: list[int], odometry_stamps: list[int], *, tolerance_ms: float = 100.0,
) -> dict:
    if not laser_stamps or not odometry_stamps:
        raise ValueError("Both header timestamp series must be nonempty")
    if not math.isfinite(tolerance_ms) or tolerance_ms <= 0:
        raise ValueError("Invalid header timestamp tolerance")
    if any(type(t) is not int or t < 0 for t in laser_stamps + odometry_stamps):
        raise ValueError("Header timestamps must be nonnegative integers")
    odom = sorted(odometry_stamps)
    differences = []
    for stamp in laser_stamps:
        index = bisect.bisect_left(odom, stamp)
        candidates = []
        if index < len(odom):
            candidates.append(abs(odom[index] - stamp))
        if index > 0:
            candidates.append(abs(odom[index - 1] - stamp))
        differences.append(min(candidates) / 1e6)
    matched = sum(delta <= tolerance_ms for delta in differences)
    return {
        "laser_headers_evaluated": len(laser_stamps),
        "odometry_headers_available": len(odom),
        "nearest_header_within_tolerance": matched,
        "nearest_header_outside_tolerance": len(differences) - matched,
        "tolerance_ms": tolerance_ms,
        "absolute_header_difference_median_ms": median(differences),
        "absolute_header_difference_max_ms": max(differences),
        "clock_synchronization_proven": False,
        "tf_lookup_performed": False,
    }


def analyze_bag(path: Path, *, tolerance_ms: float = 100.0) -> dict:
    from rosbags.highlevel import AnyReader

    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    if h.hexdigest() != EXPECTED_BAG_SHA256 or path.stat().st_size != 38063988:
        raise ValueError("Unexpected source recording")

    laser_stamps: list[int] = []
    odom_stamps: list[int] = []
    laser_frames: Counter[str] = Counter()
    odom_parent: Counter[str] = Counter()
    odom_child: Counter[str] = Counter()
    tf_edges: set[tuple[str, str]] = set()

    with AnyReader([path]) as reader:
        lasers = sorted((c for c in reader.connections if "LaserScan" in c.msgtype), key=lambda c: c.topic)
        odoms = sorted((c for c in reader.connections if "Odometry" in c.msgtype), key=lambda c: c.topic)
        tfs = [c for c in reader.connections if c.msgtype.endswith("/TFMessage")]
        if not lasers or not odoms:
            raise ValueError("Required recorded sensor streams absent")
        laser, odometry = lasers[0], odoms[0]
        for conn, _bag_time, raw in reader.messages(connections=[laser, odometry, *tfs]):
            msg = reader.deserialize(raw, conn.msgtype)
            if conn.id == laser.id:
                frame = str(getattr(msg.header, "frame_id", "")).strip().lstrip("/")
                laser_frames[frame] += 1
                t = stamp_ns(msg.header.stamp)
                if t is not None:
                    laser_stamps.append(t)
            elif conn.id == odometry.id:
                parent = str(getattr(msg.header, "frame_id", "")).strip().lstrip("/")
                child = str(getattr(msg, "child_frame_id", "")).strip().lstrip("/")
                odom_parent[parent] += 1
                odom_child[child] += 1
                t = stamp_ns(msg.header.stamp)
                if t is not None:
                    odom_stamps.append(t)
            else:
                for transform in getattr(msg, "transforms", ()):
                    parent = str(transform.header.frame_id).strip().lstrip("/")
                    child = str(transform.child_frame_id).strip().lstrip("/")
                    if parent and child:
                        tf_edges.add((parent, child))
    times = nearest_header_statistics(laser_stamps, odom_stamps, tolerance_ms=tolerance_ms)
    laser_frame = laser_frames.most_common(1)[0][0]
    parent = odom_parent.most_common(1)[0][0]
    child = odom_child.most_common(1)[0][0]
    adjacency: dict[str, set[str]] = {}
    for a, b in tf_edges:
        adjacency.setdefault(a, set()).add(b)
        adjacency.setdefault(b, set()).add(a)
    visited = {child}
    frontier = [child]
    while frontier:
        current = frontier.pop()
        for nxt in adjacency.get(current, ()):
            if nxt not in visited:
                visited.add(nxt)
                frontier.append(nxt)
    return {
        "dataset": "LILocBench", "sequence": "dynamics_0",
        "evidence_class": "recorded_odometry_pose_candidate_frame_chain",
        "bag_sha256": EXPECTED_BAG_SHA256,
        "laser_topic": laser.topic,
        "odometry_topic": odometry.topic,
        "laser_frame_counts": dict(laser_frames),
        "odometry_parent_frame_counts": dict(odom_parent),
        "odometry_child_frame_counts": dict(odom_child),
        "candidate_odometry_pose_parent": parent,
        "candidate_odometry_pose_child": child,
        "static_or_dynamic_recorded_tf_graph_connects_child_to_laser": laser_frame in visited,
        "odometry_pose_could_supply_missing_parent_child_relation": bool(
            parent and child and parent != child and laser_frame in visited
        ),
        "header_match": times,
        "odometry_pose_used_as_tf": False,
        "full_time_indexed_tf_lookup_validated": False,
        "physical_dynnav_robot_trials": 0,
        "limitations": (
            "Odometry child_frame_id and pose suggest a potential frame connection, "
            "but recorded TF graph is incomplete. This audit does not synthesize or "
            "validate a tf2 transform, perform SE(3) composition, or prove common "
            "clock synchronization. No robot actuation or planner trial."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--tolerance-ms", type=float, default=100.0)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = analyze_bag(args.bag, tolerance_ms=args.tolerance_ms)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
