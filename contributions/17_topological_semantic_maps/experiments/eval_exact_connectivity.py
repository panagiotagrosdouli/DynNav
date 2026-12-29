"""Replay the exact geometry audit at fixed scales; not semantic or robot evidence."""
import argparse
import hashlib
import json
from pathlib import Path

import yaml
from audit_topology import audit
from eval_real_office_geometric_topology import (
    TopologicalSemanticMap,
    extract_topology,
    load_ros_map,
    occupancy,
)

EXPECTED_IMAGE = "8a9ff6aa0d954e7743ed7dd1801d9df2a44a4d023cfda8de6ef12daa39cd57bf"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map_yaml", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    meta = yaml.safe_load(args.map_yaml.read_text())
    image = args.map_yaml.parent / meta["image"]
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    if digest != EXPECTED_IMAGE:
        raise ValueError("Original LILocBench map image digest mismatch")
    grid = occupancy(load_ros_map(args.map_yaml, unknown_as_obstacle=True))
    if grid.shape != (1000, 1000):
        raise ValueError("Unexpected original map dimensions")
    cases = []
    for tile in (25, 50, 100):
        graph, regions = extract_topology(grid, tile)
        initial = audit(grid, regions, graph)
        restored = TopologicalSemanticMap.from_dict(json.loads(json.dumps(graph.to_dict())))
        reloaded = audit(grid, regions, restored)
        cases.append({"tile_cells": tile, "original": initial, "reloaded": reloaded,
                      "identical_audit_after_reload": initial == reloaded})
    report = {"evidence": "static authentic occupancy geometry, exhaustive connectivity audit",
              "image_sha256": digest,
              "yaml_sha256": hashlib.sha256(args.map_yaml.read_bytes()).hexdigest(),
              "cases": cases, "semantic_grounding_evaluated": False,
              "metric_optimality_evaluated": False, "robot_clearance_evaluated": False,
              "physical_robot_trials": 0}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    if not all(c["original"]["exact_static_abstraction"] and c["identical_audit_after_reload"]
               for c in cases):
        raise SystemExit("C17 exhaustive topology audit failed; inspect retained report")


if __name__ == "__main__":
    main()
