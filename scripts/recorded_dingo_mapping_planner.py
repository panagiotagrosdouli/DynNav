"""Offline Dingo mapping-to-A* integration with recorded availability constraints.

No ground-truth map, certified transform calibration, footprint clearance,
deskew, closed-loop execution or action-triggered hazard labels are assumed.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from dynnav.mapping.occupancy_grid import OccupancyBeliefGrid, OccupancyGridMetadata, PlanarLaserScan
from dynnav.planners.astar import astar
from dynnav.planners.grid_map import GridMap
from dynnav.recorded_causal_pairing import pair_causal_dingo
from dynnav.recorded_dataset import LaserScanObservation, PoseObservation, RecordedDataset
from dynnav.recorded_dingo_adapter import load_dingo_recorded_dataset
from scripts.audit_recorded_dingo_header_tf import stamp_ns
from scripts.project_dingo_lidar_odom_offline import quat_of, rotate, transform_point, xyz_of


@dataclass(frozen=True)
class RecordedTF:
    bag_ns: int
    header_ns: int
    translation: tuple[float, float, float]
    quaternion: tuple[float, float, float, float]


def read_direct_dynamic_tf(path: Path) -> tuple[RecordedTF, ...]:
    """Only direct recorded base_link -> scan_front_link dynamic transforms."""
    from rosbags.highlevel import AnyReader

    records = []
    with AnyReader([path]) as reader:
        connections = [c for c in reader.connections if c.topic == "/tf" and c.msgtype.endswith("/TFMessage")]
        if not connections:
            raise ValueError("No recorded dynamic TF connection")
        for conn, bag_ns, raw in reader.messages(connections=connections):
            msg = reader.deserialize(raw, conn.msgtype)
            for tf in msg.transforms:
                if (tf.header.frame_id.lstrip("/"), tf.child_frame_id.lstrip("/")) != (
                    "base_link", "scan_front_link"
                ):
                    continue
                header = stamp_ns(tf.header.stamp)
                if header is None:
                    continue
                records.append(RecordedTF(bag_ns, header, xyz_of(tf.transform.translation),
                                          quat_of(tf.transform.rotation)))
    return tuple(records)


def select_prior_tf(records: tuple[RecordedTF, ...], scan: LaserScanObservation,
                    tolerance_ms: float = 100.0, *, bag_tolerance_ms: float | None = None) -> RecordedTF | None:
    if not math.isfinite(tolerance_ms) or tolerance_ms <= 0:
        raise ValueError("TF tolerance must be finite and positive")
    if bag_tolerance_ms is None:
        bag_tolerance_ms = tolerance_ms
    if not math.isfinite(bag_tolerance_ms) or bag_tolerance_ms <= 0:
        raise ValueError("TF bag tolerance must be finite and positive")
    bag = scan.stamp.bag_record_time_ns
    if bag is None or scan.stamp.clock_basis != "sensor_header":
        raise ValueError("Both scan clocks required")
    header = scan.stamp.time_ns
    limit = tolerance_ms * 1e6
    bag_limit = bag_tolerance_ms * 1e6
    eligible = [r for r in records if 0 < bag - r.bag_ns <= bag_limit and 0 <= header - r.header_ns <= limit]
    if not eligible:
        return None
    latest = max(eligible, key=lambda r: (r.bag_ns, r.header_ns))
    if any(r.bag_ns == latest.bag_ns and r.header_ns == latest.header_ns and r != latest for r in eligible):
        raise ValueError("Conflicting transforms at selected timestamp")
    return latest


def planar_sensor_geometry(pose: PoseObservation, tf: RecordedTF) -> tuple[tuple[float, float], float] | None:
    """Compose the recorded poses; accept an upright scanner within five degrees."""
    origin = transform_point(tf.translation, pose.position_xyz_m, pose.orientation_xyzw)
    normal = rotate(rotate((0., 0., 1.), tf.quaternion), pose.orientation_xyzw)
    if normal[2] < math.cos(math.radians(5.0)):
        return None
    forward = rotate(rotate((1., 0., 0.), tf.quaternion), pose.orientation_xyzw)
    return (origin[0], origin[1]), math.atan2(forward[1], forward[0])


def conservative_grid(belief: OccupancyBeliefGrid, *, free_threshold: float = 0.35) -> GridMap:
    if not math.isfinite(free_threshold) or not 0 < free_threshold < 0.5:
        raise ValueError("Free threshold must be in (0, 0.5)")
    free = belief.observed_mask & (belief.probability_grid() <= free_threshold)
    obstacles = ((int(x), int(y)) for y, x in np.argwhere(~free))
    return GridMap.from_obstacles(belief.metadata.width, belief.metadata.height, obstacles)


def bfs_distance(grid: GridMap, start: tuple[int, int], goal: tuple[int, int]) -> int | None:
    """Independent unit-cost reference, using an explicit four-connected traversal."""
    if not grid.in_bounds(start) or not grid.in_bounds(goal) or start in grid.obstacles or goal in grid.obstacles:
        return None
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        (x, y), dist = queue.popleft()
        if (x, y) == goal:
            return dist
        for cell in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if grid.in_bounds(cell) and cell not in grid.obstacles and cell not in seen:
                seen.add(cell)
                queue.append((cell, dist+1))
    return None


def plan_to_past_pose(belief: OccupancyBeliefGrid, current, previous) -> dict:
    start, goal = belief.world_to_grid(current), belief.world_to_grid(previous)
    if start is None or goal is None:
        return {"status": "outside_map"}
    if start == goal:
        return {"status": "same_cell", "start": start, "goal": goal}
    grid = conservative_grid(belief)
    result = astar(grid, start, goal)
    reference = bfs_distance(grid, start, goal)
    if result.success != (reference is not None):
        raise AssertionError("A* and independent BFS disagree on reachability")
    row = {"start": start, "goal": goal, "nodes_expanded": result.nodes_expanded}
    if not result.success:
        return {**row, "status": "blocked_endpoint" if start in grid.obstacles or goal in grid.obstacles
                else "disconnected"}
    if (result.path[0] != start or result.path[-1] != goal or result.cost != reference
            or len(result.path)-1 != reference or any(c in grid.obstacles for c in result.path)
            or any(abs(a[0]-b[0])+abs(a[1]-b[1]) != 1 for a, b in zip(result.path, result.path[1:], strict=False))):
        raise AssertionError("Invalid A* path or reference cost")
    return {**row, "status": "planned", "steps": reference,
            "length_m": reference * belief.metadata.resolution, "path": result.path}


def run_mapping(dataset: RecordedDataset, transforms: tuple[RecordedTF, ...], *, tf_bag_tolerance_ms=100.0, query_observer=None) -> dict:
    """Fixed protocol: scan stride 20, beam stride 10, 0.2 m cells, 40 m square.

    Every 20 accepted scans request a route to the pose 10 accepted scans earlier.
    Never mark the robot's cell free by fiat. Query outcomes include failures.
    """
    pairs = pair_causal_dingo(dataset)
    belief = None
    counts: Counter[str] = Counter()
    poses = []
    queries = []
    processed_beams = 0
    scanner_normal_z = []
    rejected_tf_nearest_prior = []
    for pair in pairs[::20]:
        counts["selected"] += 1
        if pair.pose_index is None:
            counts["rejected_pose"] += 1
            continue
        scan = dataset.sensors[pair.scan_index]
        if not isinstance(scan, LaserScanObservation):
            raise ValueError("Expected typed scan")
        pose = dataset.poses[pair.pose_index]
        tf = select_prior_tf(transforms, scan, bag_tolerance_ms=tf_bag_tolerance_ms)
        if tf is None:
            counts["rejected_tf"] += 1
            bag_ns = scan.stamp.bag_record_time_ns
            prior = [r for r in transforms if r.bag_ns < bag_ns]
            if prior:
                latest = max(prior, key=lambda r: r.bag_ns)
                rejected_tf_nearest_prior.append({
                    "bag_gap_ms": (bag_ns-latest.bag_ns)/1e6,
                    "header_gap_ms": (scan.stamp.time_ns-latest.header_ns)/1e6,
                })
            continue
        scanner_normal_z.append(rotate(rotate((0., 0., 1.), tf.quaternion), pose.orientation_xyzw)[2])
        geometry = planar_sensor_geometry(pose, tf)
        if geometry is None:
            counts["rejected_tilt"] += 1
            continue
        position, yaw = geometry
        if belief is None:
            belief = OccupancyBeliefGrid(OccupancyGridMetadata(
                200, 200, 0.2, position[0]-20., position[1]-20., "odom"))
        if belief.world_to_grid(position) is None:
            counts["rejected_origin"] += 1
            continue
        ranges = tuple(r if math.isfinite(r) and scan.range_min_m <= r <= scan.range_max_m else float("nan")
                       for r in scan.ranges_m[::10])
        planar = PlanarLaserScan(ranges, scan.angle_min_rad, scan.angle_increment_rad*10,
                                 scan.range_min_m, scan.range_max_m, scan.stamp.time_ns/1e9)
        stats = belief.update_scan(position, yaw, planar)
        if not stats.processed_beams:
            counts["rejected_no_beams"] += 1
            continue
        processed_beams += stats.processed_beams
        counts["mapped"] += 1
        poses.append((pose.position_xyz_m[:2], pair.scan_index))
        if len(poses) % 20 == 0:
            previous, prior_index = poses[-11]
            current, current_index = poses[-1]
            row = {"current_scan_index": current_index, "past_scan_index": prior_index,
                   **plan_to_past_pose(belief, current, previous)}
            queries.append(row)
            if query_observer is not None:
                query_observer(belief, row)
    if belief is None or not counts["mapped"]:
        diagnostics = {"scan_counts": dict(counts), "direct_dynamic_tf_records": len(transforms),
                       "scanner_normal_z_min": min(scanner_normal_z) if scanner_normal_z else None,
                       "scanner_normal_z_max": max(scanner_normal_z) if scanner_normal_z else None,
                       "rejected_tf_nearest_prior_examples": rejected_tf_nearest_prior[:10]}
        return {
            "evidence_class": "offline_recorded_causal_mapping_to_grid_astar",
            "status": "blocked_no_recorded_scans_mapped",
            "source_sha256": dataset.provenance.sha256,
            "tf_bag_tolerance_ms": tf_bag_tolerance_ms,
            "tf_header_tolerance_ms": 100,
            "physical_robot_trials": 0,
            "queries": [],
            **diagnostics,
        }
    grid = conservative_grid(belief)
    return {
        "evidence_class": "offline_recorded_causal_mapping_to_grid_astar",
        "source_sha256": dataset.provenance.sha256,
        "frame": "odom", "map_shape": list(belief.shape), "resolution_m": belief.metadata.resolution,
        "map_origin_xy_m": [belief.metadata.origin_x, belief.metadata.origin_y],
        "scan_stride": 20, "beam_stride": 10, "free_threshold": 0.35,
        "status": "mapping_executed",
        "pose_tolerance_ms": 100, "tf_header_tolerance_ms": 100,
        "tf_bag_tolerance_ms": tf_bag_tolerance_ms, "maximum_scanner_tilt_deg": 5,
        "direct_dynamic_tf_records": len(transforms),
        "scan_counts": dict(counts), "processed_beams": processed_beams,
        "observed_cells": int(np.count_nonzero(belief.observed_mask)),
        "traversable_cells": grid.width*grid.height-len(grid.obstacles),
        "query_policy": "every 20 mapped scans, goal at base position 10 mapped scans earlier",
        "query_counts": dict(Counter(q["status"] for q in queries)),
        "queries": queries, "unknown_and_uncertain_blocked": True,
        "independent_bfs_reference": True, "point_robot_only": True,
        "physical_robot_trials": 0, "actuation_commanded": False,
        "ground_truth_map_validation": False, "tf_calibration_validated": False,
        "clock_synchronization_validated": False, "scan_deskew_performed": False,
        "action_triggered_hazard_model_used": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tf-bag-tolerance-ms", type=float, default=100.0, choices=(100.0, 200.0))
    parser.add_argument("--report-only", action="store_true", help="Retain a blocked result without treating it as success")
    args = parser.parse_args()
    dataset = load_dingo_recorded_dataset(args.bag)
    report = run_mapping(dataset, read_direct_dynamic_tf(args.bag), tf_bag_tolerance_ms=args.tf_bag_tolerance_ms)
    report["protocol"] = ("strict_original" if args.tf_bag_tolerance_ms == 100.0
                          else "post_outcome_exploratory_wider_tf_bag_window")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    if report["status"] != "mapping_executed" and not args.report_only:
        raise SystemExit("No recorded scans mapped")


if __name__ == "__main__":
    main()
