#!/usr/bin/env python3
"""Replay recorded TUM ground-truth poses against a real ROS occupancy map.

This is an observational *map-alignment diagnostic*, not an executed DynNav
planner trial or an action-triggered hazard efficacy experiment.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from dynnav.mapping.ros_map import load_ros_map
from scripts.analyze_lilocbench_ground_truth import read_tum_poses


def replay(map_yaml: Path, poses_path: Path, *, allow_unknown: bool = False) -> tuple[dict, list[dict]]:
    """Quantize measured positions without inventing missing transitions."""
    ros_map = load_ros_map(map_yaml, unknown_as_obstacle=not allow_unknown)
    poses = read_tum_poses(poses_path)
    rows: list[dict] = []
    previous_cell = None
    skipped = 0
    outside = 0
    blocked = 0
    adjacent = 0
    repeated = 0
    distance = 0.0
    previous_xy = None

    for timestamp, x, y, z in poses:
        cell = ros_map.world_to_cell(x, y)
        in_bounds = ros_map.grid.in_bounds(cell)
        traversable = in_bounds and ros_map.grid.passable(cell)
        status = "free" if traversable else ("blocked_or_unknown" if in_bounds else "outside_map")
        outside += not in_bounds
        blocked += in_bounds and not traversable
        transition = "first"
        if previous_cell is not None:
            delta = abs(cell[0] - previous_cell[0]) + abs(cell[1] - previous_cell[1])
            if delta == 0:
                transition = "same_cell"
                repeated += 1
            elif delta == 1:
                transition = "adjacent_observed"
                adjacent += 1
            else:
                transition = "skipped_cells_unobserved"
                skipped += 1
        if previous_xy is not None:
            distance += math.hypot(x - previous_xy[0], y - previous_xy[1])
        rows.append({
            "timestamp_s": timestamp, "x_m": x, "y_m": y, "z_m": z,
            "cell_x": cell[0], "cell_y": cell[1],
            "map_status": status, "transition_status": transition,
        })
        previous_cell = cell
        previous_xy = (x, y)

    metadata = json.loads(map_yaml.read_text(encoding="utf-8")) if map_yaml.suffix == ".json" else None
    if metadata is None:
        import yaml
        metadata = yaml.safe_load(map_yaml.read_text(encoding="utf-8"))
    image_file = (map_yaml.parent / metadata["image"]).resolve()
    summary = {
        "evidence_class": "observational_real_trajectory_map_alignment",
        "not_evidence_of": [
            "DynNav planner execution", "action-caused topology change",
            "safe-return success", "physical-robot planner efficacy",
        ],
        "poses_sha256": hashlib.sha256(poses_path.read_bytes()).hexdigest(),
        "map_yaml_sha256": hashlib.sha256(map_yaml.read_bytes()).hexdigest(),
        "map_image_sha256": hashlib.sha256(image_file.read_bytes()).hexdigest(),
        "map_resolution_m": ros_map.resolution,
        "unknown_policy": "traversable" if allow_unknown else "blocked",
        "pose_count": len(rows),
        "duration_s": poses[-1][0] - poses[0][0],
        "observed_xy_path_m": distance,
        "outside_map_samples": outside,
        "blocked_or_unknown_samples": blocked,
        "adjacent_cell_transitions": adjacent,
        "same_cell_samples": repeated,
        "skipped_cell_intervals": skipped,
        "map_membership_checks_pass": outside == 0 and blocked == 0,
        "interpretation": (
            "Map membership alone cannot establish frame alignment or sensor accuracy; "
            "verify the dataset map frame, transformations, and robot footprint independently. "
            "Skipped cells are not interpolated into executed transitions."
        ),
    }
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map_yaml", type=Path)
    parser.add_argument("poses", type=Path, help="TUM ground truth: t x y z qx qy qz qw")
    parser.add_argument("--output-dir", type=Path, default=Path("results/real_data/replay"))
    parser.add_argument("--allow-unknown", action="store_true")
    args = parser.parse_args()
    summary, rows = replay(args.map_yaml.resolve(), args.poses.resolve(), allow_unknown=args.allow_unknown)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "real_map_validation.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (args.output_dir / "trajectory_replay.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
