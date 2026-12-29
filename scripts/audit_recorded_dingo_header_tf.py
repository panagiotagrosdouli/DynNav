#!/usr/bin/env python3
"""Audit message header stamps and available TF edges in authentic Dingo ROS1 bag.

This reports measured timestamp coverage and named TF edges. It does not claim
transform lookup success at scan times, calibrated extrinsics or localization.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

EXPECTED_BAG_SHA256 = "df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58"


def stamp_ns(value) -> int | None:
    """Extract ROS1 sec/nanosec or secs/nsecs, rejecting invalid timestamps."""
    if value is None:
        return None
    sec = getattr(value, "sec", getattr(value, "secs", None))
    nanos = getattr(value, "nanosec", getattr(value, "nsecs", None))
    if not isinstance(sec, int) or not isinstance(nanos, int):
        return None
    if sec < 0 or nanos < 0 or nanos >= 1_000_000_000:
        return None
    return sec * 1_000_000_000 + nanos


def summarize_header_offsets(rows: list[tuple[int, int | None]], *, topic: str) -> dict:
    """Bag timestamp minus message header timestamp, without clock assumptions."""
    if not rows:
        raise ValueError(f"No messages for {topic}")
    valid = [(bag - header) / 1e6 for bag, header in rows if header is not None]
    missing = len(rows) - len(valid)
    return {
        "topic": topic,
        "messages": len(rows),
        "valid_header_stamps": len(valid),
        "missing_or_invalid_header_stamps": missing,
        "median_bag_minus_header_ms": median(valid) if valid else None,
        "min_bag_minus_header_ms": min(valid) if valid else None,
        "max_bag_minus_header_ms": max(valid) if valid else None,
        "header_stamp_monotonic": all(
            b >= a for a, b in zip(
                [head for _bag, head in rows if head is not None],
                [head for _bag, head in rows if head is not None][1:], strict=False,
            )
        ),
    }


def tf_graph_report(edges: list[tuple[str, str]], *, requested_source: str, requested_target: str) -> dict:
    """Report graph connectivity only; ignores transform timestamps and values."""
    adjacency: dict[str, set[str]] = {}
    for parent, child in edges:
        if not parent or not child or parent == child:
            continue
        adjacency.setdefault(parent, set()).add(child)
        adjacency.setdefault(child, set()).add(parent)
    seen = {requested_source}
    frontier = [requested_source]
    while frontier:
        node = frontier.pop()
        for neighbor in adjacency.get(node, ()):
            if neighbor not in seen:
                seen.add(neighbor)
                frontier.append(neighbor)
    return {
        "observed_edges": sorted([{"parent": p, "child": c} for p, c in set(edges)], key=lambda x: (x["parent"], x["child"])),
        "requested_source_frame": requested_source,
        "requested_target_frame": requested_target,
        "undirected_frame_graph_path_exists": requested_target in seen,
        "time_varying_transform_lookup_validated": False,
        "extrinsic_calibration_validated": False,
    }


def analyze_bag(path: Path) -> dict:
    from rosbags.highlevel import AnyReader

    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    digest = sha.hexdigest()
    if digest != EXPECTED_BAG_SHA256 or path.stat().st_size != 38063988:
        raise ValueError("Unexpected original LILocBench bag")
    with AnyReader([path]) as reader:
        lasers = sorted((c for c in reader.connections if "LaserScan" in c.msgtype), key=lambda c: c.topic)
        odoms = sorted((c for c in reader.connections if "Odometry" in c.msgtype), key=lambda c: c.topic)
        tf_connections = [c for c in reader.connections if c.msgtype.endswith("/TFMessage")]
        if not lasers or not odoms:
            raise ValueError("Required LaserScan/Odometry data absent")
        selected_laser, selected_odom = lasers[0], odoms[0]
        rows: dict[int, list[tuple[int, int | None]]] = {selected_laser.id: [], selected_odom.id: []}
        frames: dict[int, Counter[str]] = {selected_laser.id: Counter(), selected_odom.id: Counter()}
        tf_edges: list[tuple[str, str]] = []
        tf_count = 0
        for connection, bag_stamp, raw in reader.messages(connections=[selected_laser, selected_odom, *tf_connections]):
            msg = reader.deserialize(raw, connection.msgtype)
            if connection.id in rows:
                header = getattr(msg, "header", None)
                rows[connection.id].append((int(bag_stamp), stamp_ns(getattr(header, "stamp", None))))
                frame = str(getattr(header, "frame_id", "")).strip().lstrip("/")
                if frame:
                    frames[connection.id][frame] += 1
            else:
                for transform in getattr(msg, "transforms", ()):
                    parent = str(getattr(getattr(transform, "header", None), "frame_id", "")).strip().lstrip("/")
                    child = str(getattr(transform, "child_frame_id", "")).strip().lstrip("/")
                    if parent and child and parent != child:
                        tf_edges.append((parent, child))
                    tf_count += 1
        laser_frames = frames[selected_laser.id]
        odom_frames = frames[selected_odom.id]
        lidar_frame = laser_frames.most_common(1)[0][0] if laser_frames else ""
        odom_frame = odom_frames.most_common(1)[0][0] if odom_frames else ""
        graph = tf_graph_report(tf_edges, requested_source=lidar_frame, requested_target=odom_frame)
    return {
        "dataset": "LILocBench",
        "sequence": "dynamics_0",
        "evidence_class": "recorded_header_stamp_and_tf_inventory",
        "bag_sha256": digest,
        "bag_bytes": path.stat().st_size,
        "lidar": summarize_header_offsets(rows[selected_laser.id], topic=selected_laser.topic),
        "odometry": summarize_header_offsets(rows[selected_odom.id], topic=selected_odom.topic),
        "lidar_frame_counts": dict(laser_frames),
        "odometry_header_frame_counts": dict(odom_frames),
        "tf_messages_transforms_read": tf_count,
        "tf_topic_names": sorted({c.topic for c in tf_connections}),
        "frame_graph": graph,
        "header_time_clock_sync_proven": False,
        "tf_lookup_at_scan_times_validated": False,
        "physical_dynnav_robot_trials": 0,
        "limitations": (
            "Header minus bag timestamp distribution and TF frame-name topology only. "
            "No direct header-clock synchronization, scan-time TF lookup, extrinsic "
            "calibration, dynamic obstacle tracking or planner performance is inferred."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze_bag(args.bag)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
