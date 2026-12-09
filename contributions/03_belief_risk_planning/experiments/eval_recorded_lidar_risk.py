"""C03: offline belief-risk planning from original Dingo LiDAR observations.

Use disjoint chronological scan subsets to construct a prior and a later
observation map. Later scan-derived occupancy is not independent map truth;
neither occupancy score nor a planned route is physical collision probability.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from dynnav.mapping.occupancy_grid import (
    OccupancyBeliefGrid,
    OccupancyGridMetadata,
    PlanarLaserScan,
)
from dynnav.recorded_causal_pairing import pair_causal_dingo
from dynnav.recorded_dingo_adapter import load_dingo_recorded_dataset
from scripts.recorded_dingo_mapping_planner import (
    planar_sensor_geometry,
    read_direct_dynamic_tf,
    select_prior_tf,
)

from eval_real_map_proximity_risk import search, validate_path


def later_labels(prior, later):
    """Compare only cells observed in both maps with decisive later evidence."""
    if prior.metadata != later.metadata:
        raise ValueError("Map geometry differs")
    p, q = prior.probability_grid(), later.probability_grid()
    comparable = prior.observed_mask & later.observed_mask & ((q <= .35) | (q >= .65))
    labels = q >= .65
    n = int(comparable.sum())
    return comparable, labels, {
        "comparable_cells": n,
        "later_occupied_cells": int(np.count_nonzero(labels & comparable)),
        "brier_against_later_scan_labels": (
            float(np.mean((p[comparable] - labels[comparable]) ** 2)) if n else None
        ),
        "constant_half_brier": .25 if n else None,
    }


def path_observation(path, comparable, labels):
    # Unknown or ambiguous later cells are never counted as free.
    cells = path[1:]
    covered = [(x, y) for x, y in cells if comparable[y, x]]
    occupied = sum(bool(labels[y, x]) for x, y in covered)
    return {
        "route_cells": len(cells),
        "later_observed_decisive_cells": len(covered),
        "later_occupied_cells": occupied,
        "later_free_cells": len(covered) - occupied,
        "later_unknown_or_ambiguous_cells": len(cells) - len(covered),
    }


def evaluate(dataset, transforms, bag_tolerance):
    pairs = pair_causal_dingo(dataset)
    cutoff = len(pairs) // 2
    counts = {"prior": Counter(), "later": Counter()}
    maps = {}
    indices = {"prior": [], "later": []}
    pose_positions = []
    for pair in pairs[::20]:
        phase = "prior" if pair.scan_index < cutoff else "later"
        counts[phase]["selected"] += 1
        if pair.pose_index is None:
            counts[phase]["rejected_pose"] += 1
            continue
        scan = dataset.sensors[pair.scan_index]
        pose = dataset.poses[pair.pose_index]
        tf = select_prior_tf(transforms, scan, bag_tolerance_ms=bag_tolerance)
        if tf is None:
            counts[phase]["rejected_tf"] += 1
            continue
        geometry = planar_sensor_geometry(pose, tf)
        if geometry is None:
            counts[phase]["rejected_tilt"] += 1
            continue
        position, yaw = geometry
        if "prior" not in maps:
            if phase != "prior":
                counts[phase]["rejected_no_prior_geometry"] += 1
                continue
            meta = OccupancyGridMetadata(200, 200, .2, position[0]-20, position[1]-20, "odom")
            maps = {name: OccupancyBeliefGrid(meta) for name in counts}
        grid = maps[phase]
        if grid.world_to_grid(position) is None:
            counts[phase]["rejected_origin"] += 1
            continue
        ranges = tuple(
            r if math.isfinite(r) and scan.range_min_m <= r <= scan.range_max_m else float("nan")
            for r in scan.ranges_m[::10]
        )
        planar = PlanarLaserScan(
            ranges, scan.angle_min_rad, scan.angle_increment_rad*10,
            scan.range_min_m, scan.range_max_m, scan.stamp.time_ns/1e9,
        )
        stats = grid.update_scan(position, yaw, planar)
        if not stats.processed_beams:
            counts[phase]["rejected_no_beams"] += 1
            continue
        counts[phase]["mapped"] += 1
        counts[phase]["processed_beams"] += stats.processed_beams
        indices[phase].append(pair.scan_index)
        if phase == "prior":
            pose_positions.append(pose.position_xyz_m[:2])

    report = {
        "contribution_id": "C03",
        "evidence_class": "authentic_recorded_lidar_scan_derived_belief_offline",
        "source_sha256": dataset.provenance.sha256,
        "dataset": dataset.provenance.dataset_id,
        "sequence": dataset.provenance.sequence_id,
        "source_license": dataset.provenance.license_id,
        "scan_cutoff_index": cutoff, "scan_stride": 20, "beam_stride": 10,
        "tf_bag_tolerance_ms": bag_tolerance, "tf_header_tolerance_ms": 100,
        "protocol": "strict" if bag_tolerance == 100 else "previously explored wider TF bag window",
        "scan_counts": {k: dict(v) for k, v in counts.items()},
        "accepted_scan_indices": indices,
        "physical_robot_trials": 0, "actuation_commanded": False,
        "independent_ground_truth_map": False, "collision_probability_calibrated": False,
        "clock_sync_validated": False, "extrinsics_validated": False,
        "routes": [],
    }
    if not maps or not all(indices.values()):
        return {**report, "status": "blocked_missing_usable_scan_segment"}
    prior, later = maps["prior"], maps["later"]
    p = prior.probability_grid()
    obstacle = ~(prior.observed_mask & (p <= .35))
    comparable, labels, metrics = later_labels(prior, later)
    report.update(metrics)
    # Fixed retrospective endpoints from earlier recorded poses, never a
    # future pose. Plan on the prior map alone. Score later observations only
    # after each path is fixed. Unreachable endpoints are retained.
    for offset in (10, 20, 30):
        row = {"offset_accepted_prior_scans": offset}
        if len(pose_positions) <= offset:
            report["routes"].append({**row, "status": "insufficient_prior_poses"})
            continue
        start = prior.world_to_grid(pose_positions[-1])
        goal = prior.world_to_grid(pose_positions[-1-offset])
        row.update(start=start, goal=goal)
        if start is None or goal is None or start == goal or any(obstacle[y,x] for x,y in (start,goal)):
            report["routes"].append({**row, "status": "invalid_or_blocked_endpoint"})
            continue
        methods = {}
        for name, weight in (("distance_only", 0.), ("occupancy_weighted", 8.)):
            path, expansions, objective = search(obstacle, start, goal, p, weight)
            if path is None:
                methods[name] = {"status": "disconnected", "expansions": expansions}
                continue
            if not validate_path(obstacle, path, start, goal):
                raise AssertionError("Invalid planned path")
            methods[name] = {
                "status": "planned", "path": path, "expansions": expansions,
                "length_cells": len(path)-1, "objective": objective,
                "prior_occupancy_score_sum": sum(float(p[y,x]) for x,y in path[1:]),
                **path_observation(path, comparable, labels),
            }
        if all(v["status"] == "planned" for v in methods.values()):
            a, b = methods["distance_only"], methods["occupancy_weighted"]
            if b["objective"] > a["length_cells"] + 8*a["prior_occupancy_score_sum"] + 1e-7:
                raise AssertionError("Risk-weighted objective exceeds baseline")
        report["routes"].append({**row, "status": "evaluated", "methods": methods})
    return {**report, "status": "evaluated" if metrics["comparable_cells"] else "blocked_no_later_labels"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    dataset = load_dingo_recorded_dataset(args.bag)
    transforms = read_direct_dynamic_tf(args.bag)
    report = {
        "strict": evaluate(dataset, transforms, 100.),
        "exploratory": evaluate(dataset, transforms, 200.),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    args.output.write_text(encoded, encoding="utf-8")
    print(encoded)
    if report["exploratory"]["status"] != "evaluated":
        raise RuntimeError("No comparable authentic observations; retained blocked result")


if __name__ == "__main__":
    main()
