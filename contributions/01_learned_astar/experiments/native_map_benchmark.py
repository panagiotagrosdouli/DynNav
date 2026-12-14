"""Paired native-core benchmark on retained Gazebo map rasters (not live ROS)."""
import argparse
import csv
import hashlib
import io
import json
import statistics
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
MAPS = (
    "results/ros2_gazebo/static_run_31488640827/map_image_snapshot.pgm",
    "results/ros2_gazebo/dynamic_run_31488640894/map_image_snapshot.pgm",
    "ros2_ws/src/dynnav_nav2_benchmark/maps/g1_parallel_corridor.pgm",
)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {
        "scope": "offline native C++ core; archived simulation maps; no inflation or motion",
        "source_commit": subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
        ).strip(),
        "seed": 20261214,
        "queries_per_unique_grid": 64,
        "timed_repeats_per_method": 6,
        "physical_robot_trials": 0,
        "maps": [],
        "passed": False,
    }
    seen = set()
    ok = True
    for index, name in enumerate(MAPS):
        path = ROOT / name
        raw = path.read_bytes()
        with Image.open(io.BytesIO(raw)) as image:
            if image.mode != "L":
                raise ValueError(f"expected grayscale map: {name}")
            w, h = image.size
            # ROS map rows increase upwards, whereas raster rows run downwards.
            # Trinary free threshold = 0.196, negate = 0, as in retained YAML.
            pix = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        grid = bytes(0 if (255 - v) / 255.0 < 0.196 else 255 for v in pix)
        payload = f"{w} {h}\n".encode() + grid
        digest = hashlib.sha256(payload).hexdigest()
        info = {
            "source": name, "source_sha256": hashlib.sha256(raw).hexdigest(),
            "grid_sha256": digest, "width": w, "height": h, "free_cells": grid.count(0),
        }
        report["maps"].append(info)
        if digest in seen:
            info["duplicate_grid_skipped"] = True
            continue
        seen.add(digest)
        run = subprocess.run([str(args.binary.resolve())], input=payload, capture_output=True)
        csv_path = args.output / f"map_{index}.csv"
        csv_path.write_bytes(run.stdout)
        (args.output / f"map_{index}.stderr").write_bytes(run.stderr)
        rows = list(csv.DictReader(io.StringIO(run.stdout.decode())))
        valid = run.returncode == 0 and len(rows) == 64 * 6 * 2
        queries = []
        for q in range(64):
            pair = [[r for r in rows if int(r["query"]) == q and int(r["learned"]) == mode]
                    for mode in (0, 1)]
            if any(len(group) != 6 for group in pair):
                valid = False
                continue
            all_rows = pair[0] + pair[1]
            valid &= all(int(r["valid"]) == 1 and r["cost"] == r["bfs_cost"] for r in all_rows)
            valid &= len({(r["start"], r["goal"], r["bfs_cost"]) for r in all_rows}) == 1
            valid &= all({int(r["repeat"]) for r in group} == set(range(6)) for group in pair)
            valid &= all(int(r["neural_calls"]) == 0 for r in pair[0])
            queries.append({
                "query": q, "reachable": int(pair[0][0]["bfs_cost"]) >= 0,
                "baseline_median_ns": statistics.median(int(r["elapsed_ns"]) for r in pair[0]),
                "learned_median_ns": statistics.median(int(r["elapsed_ns"]) for r in pair[1]),
                "baseline_expansions": int(pair[0][0]["expansions"]),
                "learned_expansions": int(pair[1][0]["expansions"]),
            })
        info.update(passed=bool(valid), timed_rows=len(rows), csv=csv_path.name,
                    reachable_queries=sum(q["reachable"] for q in queries), queries=queries)
        if queries:
            info["median_paired_latency_delta_ns"] = statistics.median(
                q["learned_median_ns"] - q["baseline_median_ns"] for q in queries)
            info["median_paired_expansion_delta"] = statistics.median(
                q["learned_expansions"] - q["baseline_expansions"] for q in queries)
        ok &= valid
        (args.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    report["passed"] = bool(ok and seen)
    report["unique_grids"] = len(seen)
    (args.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "maps"}, indent=2))
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
