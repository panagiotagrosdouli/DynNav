"""Read-only canonical A* evaluation on a hash-verified native SLAM replay map.

The endpoints are selected from the derived map, not claimed as executed
robot goals. This script sends no ROS motion commands.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import deque
from pathlib import Path

import numpy as np
from dynnav.planners.astar import astar
from ros2_ws.src.dynnav_nav2.dynnav_nav2.occupancy_grid_conversion import (
    OccupancyGridSpec,
    occupancy_grid_spec_to_grid_map,
)
from ros2_ws.src.dynnav_nav2.dynnav_nav2.path_conversion import grid_path_to_world
from scripts.real_robot.native_slam_sources import source_spec


def verified_map(report_path, map_path, *, report=None):
    if report is None:
        report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    source = source_spec(report.get('sequence', 'dynamics_0'))
    if report.get("passed") is not True or report.get("source_sha256") != source['sha256']:
        raise ValueError("native SLAM source provenance or replay status invalid")
    if report.get("source") != source['source'] or report.get("actuation_commanded") is not False:
        raise ValueError("unexpected source or actuation claim")
    last = report["map_updates"][-1]
    with np.load(map_path, allow_pickle=False) as archive:
        grid = archive["occupancy"]
        resolution = float(archive["resolution_m"])
        origin = np.asarray(archive["origin_xyz_m"], dtype=float)
        quat = np.asarray(archive["origin_quaternion_xyzw"], dtype=float)
    if grid.ndim != 2 or not grid.size or grid.dtype.kind not in "iu" or np.any((grid < -1) | (grid > 100)):
        raise ValueError("invalid native occupancy")
    digest = hashlib.sha256(grid.astype("<i2").tobytes()).hexdigest()
    if digest != last["grid_sha256"] or list(grid.shape) != last["shape"]:
        raise ValueError("map digest or shape differs from replay receipt")
    if not math.isfinite(resolution) or resolution <= 0 or resolution != last["resolution_m"]:
        raise ValueError("invalid or inconsistent resolution")
    if origin.shape != (3,) or quat.shape != (4,) or not np.isfinite(origin).all() or not np.isfinite(quat).all():
        raise ValueError("invalid map transform")
    if not np.array_equal(origin, last["origin_xyz_m"]) or not np.array_equal(quat, last["origin_quaternion_xyzw"]):
        raise ValueError("map transform differs from replay receipt")
    norm = float(np.linalg.norm(quat))
    if not math.isclose(norm, 1.0, abs_tol=1e-5) or abs(quat[0]) > 1e-6 or abs(quat[1]) > 1e-6:
        raise ValueError("map origin must have a unit planar quaternion")
    yaw = 2 * math.atan2(quat[2], quat[3])
    return grid, resolution, (float(origin[0]), float(origin[1])), yaw, digest


def select_endpoints(grid):
    """Deterministic map-derived query inside the largest known-free component."""
    free = grid == 0
    height, width = free.shape
    visited = set()
    largest = []
    for row, col in np.argwhere(free):
        start = (int(col), int(row))
        if start in visited:
            continue
        queue = deque([start])
        visited.add(start)
        component = []
        while queue:
            x, y = queue.popleft()
            component.append((x, y))
            for nx, ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if 0 <= nx < width and 0 <= ny < height and free[ny,nx] and (nx,ny) not in visited:
                    visited.add((nx,ny))
                    queue.append((nx,ny))
        if len(component) > len(largest):
            largest = component
    if len(largest) < 2:
        raise ValueError("no connected known-free query")
    start = largest[0]
    goal = max(largest, key=lambda p: (abs(p[0]-start[0])+abs(p[1]-start[1]),p))
    return start, goal, len(largest)


def evaluate(report_path, map_path):
    report=json.loads(Path(report_path).read_text(encoding='utf-8'))
    source=source_spec(report.get('sequence','dynamics_0'))
    grid, resolution, origin, yaw, digest = verified_map(report_path,map_path,report=report)
    start, goal, component_size = select_endpoints(grid)
    h,w = grid.shape
    # Threshold 1 deliberately excludes every nonzero cell, including unknown.
    model = occupancy_grid_spec_to_grid_map(OccupancyGridSpec(
        width=w,height=h,data=tuple(int(v) for v in grid.ravel()),
        occupied_threshold=1,unknown_is_obstacle=True))
    result = astar(model,start,goal)
    path = result.path
    valid = (result.success and len(path) >= 2 and path[0] == start and path[-1] == goal
             and all(0 <= x < w and 0 <= y < h and grid[y,x] == 0 for x,y in path)
             and all(abs(a[0]-b[0])+abs(a[1]-b[1]) == 1 for a,b in zip(path,path[1:], strict=False)))
    if not valid:
        raise RuntimeError("canonical A* did not produce a valid known-free route")
    world = grid_path_to_world(path,resolution,origin_xy=origin,yaw=yaw)
    return dict(passed=True,sequence=source['sequence'],source=source['source'],source_sha256=source['sha256'],
                map_sha256=digest,shape=[h,w],resolution_m=resolution,
                query_source="deterministic map-derived endpoints; not executed robot goals",
                known_free_component_cells=component_size,start_xy=start,goal_xy=goal,
                path_cells=path,path_world_xy_m=world,path_length_m=(len(path)-1)*resolution,
                expanded_nodes=result.nodes_expanded,physical_dynnav_trials=0,
                actuation_commanded=False,scope="offline point-grid planning on native SLAM output; no footprint or localization accuracy certification")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slam-dir",type=Path,required=True)
    args = parser.parse_args()
    output = args.slam_dir/"canonical_plan.json"
    try:
        result = evaluate(args.slam_dir/"report.json",args.slam_dir/"slam_map.npz")
    except Exception as exc:
        result = dict(passed=False,failure=f"{type(exc).__name__}: {exc}",physical_dynnav_trials=0,actuation_commanded=False)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("path_cells","path_world_xy_m")},indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
