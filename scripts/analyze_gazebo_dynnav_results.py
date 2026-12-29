#!/usr/bin/env python3
"""
Analyse JSON results produced by run_gazebo_dynnav_experiment.py.

Usage:
    python3 scripts/analyze_gazebo_dynnav_results.py \
        results/gazebo_dynnav/experiment_results.json
"""

import argparse
import json
import sys
from pathlib import Path


def analyze(path: Path) -> None:
    with open(path) as f:
        data = json.load(f)

    waypoints = data.get("waypoints", [])
    total = len(waypoints)
    if total == 0:
        print("No waypoints in results.")
        return

    success = sum(1 for w in waypoints if w.get("status") == "SUCCESS")
    failed  = sum(1 for w in waypoints if w.get("status") not in ("SUCCESS", "SKIPPED"))
    times   = [w["elapsed_s"] for w in waypoints if "elapsed_s" in w and w["elapsed_s"] > 0]

    print("=== DynNav Gazebo Experiment Analysis ===")
    print(f"  Timestamp : {data.get('timestamp', 'N/A')}")
    print(f"  Waypoints : {total}")
    print(f"  Success   : {success}  ({100*success/total:.0f}%)")
    print(f"  Failed    : {failed}")
    if times:
        avg_t = sum(times) / len(times)
        max_t = max(times)
        print(f"  Avg time  : {avg_t:.1f}s")
        print(f"  Max time  : {max_t:.1f}s")

    print()
    print("Per-waypoint:")
    for w in waypoints:
        label = w.get("label", "?")
        status = w.get("status", "?")
        t = w.get("elapsed_s", 0)
        mark = "✓" if status == "SUCCESS" else "✗"
        print(f"  {mark} {label:<20} {status:<10} {t:5.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("results", nargs="?", default="results/gazebo_dynnav/experiment_results.json")
    args = parser.parse_args()

    path = Path(args.results)
    if not path.exists():
        print(f"ERROR: results file not found: {path}", file=sys.stderr)
        sys.exit(1)

    analyze(path)


if __name__ == "__main__":
    main()
