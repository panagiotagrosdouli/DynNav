from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import yaml
from matplotlib.animation import FuncAnimation, PillowWriter

PLANNERS = {
    "dijkstra": (0.0, 0.0, 0.0),
    "astar": (0.0, 0.0, 0.0),
    "risk_astar": (3.0, 0.0, 0.0),
    "uncertainty_astar": (0.0, 1.7, 0.0),
    "recoverability_astar": (2.5, 1.2, 1.0),
}


def load_config(path: str | Path | None) -> dict[str, Any]:
    """Read a pipeline configuration from YAML."""
    data = yaml.safe_load(Path(path or "configs/default.yaml").read_text()) or {}
    data.setdefault("seed", 7)
    data.setdefault("map_size", [32, 48])
    data.setdefault("start", [2, 2])
    data.setdefault("goal", [45, 28])
    data.setdefault("obstacle_density", 0.16)
    data.setdefault("dynamic_obstacle_count", 5)
    data.setdefault("planner", "risk_astar")
    data.setdefault("max_steps", 180)
    data.setdefault("output_dir", "results")
    return data


def mkdirs(root: Path) -> None:
    """Create the output folders."""
    for rel in ["metrics", "figures", "videos", "reports"]:
        (root / rel).mkdir(parents=True, exist_ok=True)
    for rel in ["assets/figures", "assets/gifs", "assets/videos"]:
        Path(rel).mkdir(parents=True, exist_ok=True)


def make_grid(cfg: dict[str, Any]) -> np.ndarray:
    """Draw random obstacles and keep one route from start to goal free."""
    h, w = cfg["map_size"]
    rng = np.random.default_rng(int(cfg["seed"]))
    grid = (rng.random((h, w)) < float(cfg["obstacle_density"])).astype(np.int8)
    sx, sy = cfg["start"]
    gx, gy = cfg["goal"]
    grid[sy, sx] = grid[gy, gx] = 0
    for x in range(min(sx, gx), max(sx, gx) + 1):
        y = sy + round((gy - sy) * (x - sx) / max(1, gx - sx))
        grid[y, x] = 0
    grid[min(sy, gy) : max(sy, gy) + 1, sx] = 0
    grid[gy, min(sx, gx) : max(sx, gx) + 1] = 0
    return grid


def dynamic_obstacles(
    cfg: dict[str, Any],
    grid: np.ndarray | None = None,
) -> list[tuple[int, int]]:
    """Generate seeded, in-bounds dynamic obstacles on free cells."""
    if grid is None:
        grid = make_grid(cfg)
    grid = np.asarray(grid)
    if grid.ndim != 2 or not grid.size:
        raise ValueError("grid must be a nonempty 2D array")
    count = cfg.get("dynamic_obstacle_count", 0)
    if isinstance(count, bool) or not isinstance(count, int | np.integer) or count < 0:
        raise ValueError("dynamic_obstacle_count must be a nonnegative integer")
    if count == 0:
        return []
    h, w = grid.shape
    sx, sy = map(int, cfg["start"])
    gx, gy = map(int, cfg["goal"])
    interior = [
        (x, y)
        for y in range(h)
        for x in range(w)
        if 0 < x < w - 1
        and 0 < y < h - 1
        and grid[y, x] == 0
        and (x, y) not in {(sx, sy), (gx, gy)}
    ]
    candidates = interior or [
        (x, y)
        for y in range(h)
        for x in range(w)
        if grid[y, x] == 0 and (x, y) not in {(sx, sy), (gx, gy)}
    ]
    if count > len(candidates):
        raise ValueError("dynamic_obstacle_count exceeds available free cells")
    rng = np.random.default_rng(int(cfg.get("seed", 0)))
    selected = rng.choice(len(candidates), size=int(count), replace=False)
    return [candidates[int(index)] for index in selected]


def fields(
    grid: np.ndarray,
    known: np.ndarray,
    dyn: list[tuple[int, int]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return heuristic risk, unknown-cell mask and recoverability scores.

    These normalized scores are not calibrated probabilities of failure or return.
    """
    grid = np.asarray(grid)
    known = np.asarray(known)
    if grid.ndim != 2 or not grid.size or not np.all(np.isin(grid, (0, 1))):
        raise ValueError("grid must be a nonempty binary 2D array")
    if known.shape != grid.shape or known.dtype != np.bool_:
        raise ValueError("known must be a boolean mask matching grid")
    for x, y in dyn:
        if any(isinstance(v, bool | np.bool_) or not isinstance(v, int | np.integer) for v in (x, y)) or not (0 <= x < grid.shape[1] and 0 <= y < grid.shape[0]):
            raise ValueError("dynamic obstacle must be an in-bounds integer cell")
    yy, xx = np.indices(grid.shape)
    obs = np.argwhere(grid == 1)
    proximity = np.zeros_like(grid, dtype=float)
    for y in range(grid.shape[0]):
        for x in range(grid.shape[1]):
            dist = (
                float(np.min((obs[:, 0] - y) ** 2 + (obs[:, 1] - x) ** 2))
                ** 0.5
                if len(obs)
                else 99.0
            )
            proximity[y, x] = min(1.0, 1.0 / (dist + 1.0))
    dynamic = np.zeros_like(proximity)
    for x, y in dyn:
        dynamic = np.maximum(dynamic, np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 18.0))
    uncertainty = (~known).astype(float)
    risk = np.clip(0.52 * proximity + 0.28 * dynamic + 0.20 * uncertainty, 0, 1)
    recoverability = np.clip(1.0 - 0.6 * proximity - 0.4 * uncertainty, 0, 1)
    return risk, uncertainty, recoverability


def neighbors(p: tuple[int, int], grid: np.ndarray) -> list[tuple[int, int]]:
    """Return the free cells next to ``p``."""
    x, y = p
    pts = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return [(a, b) for a, b in pts if 0 <= a < grid.shape[1] and 0 <= b < grid.shape[0] and grid[b, a] == 0]


def plan(
    grid: np.ndarray,
    start: tuple[int, int],
    goal: tuple[int, int],
    risk: np.ndarray,
    uncertainty: np.ndarray,
    recoverability: np.ndarray,
    planner: str,
) -> tuple[list[tuple[int, int]], dict[str, int | float | bool]]:
    """Search a route with the named planner."""
    import heapq
    import time

    t0 = time.perf_counter()
    wr, wu, wg = PLANNERS[planner]
    use_h = planner != "dijkstra"
    pq = [(0.0, start)]
    came = {start: None}
    cost = {start: 0.0}
    expanded = 0
    while pq:
        _, cur = heapq.heappop(pq)
        expanded += 1
        if cur == goal:
            break
        for nxt in neighbors(cur, grid):
            x, y = nxt
            step = max(
                0.05,
                1.0
                + wr * risk[y, x]
                + wu * uncertainty[y, x]
                - wg * recoverability[y, x],
            )
            new_cost = cost[cur] + step
            if nxt not in cost or new_cost < cost[nxt]:
                cost[nxt] = new_cost
                came[nxt] = cur
                h = abs(nxt[0] - goal[0]) + abs(nxt[1] - goal[1]) if use_h else 0
                heapq.heappush(pq, (new_cost + h, nxt))
    if goal not in came:
        return [], {
            "success": False,
            "planning_time": time.perf_counter() - t0,
            "expanded_nodes": expanded,
        }
    path: list[tuple[int, int]] = []
    cur = goal
    while cur is not None:
        path.append(cur)
        cur = came[cur]
    return path[::-1], {
        "success": True,
        "planning_time": time.perf_counter() - t0,
        "expanded_nodes": expanded,
    }


def write_csv(path: Path, rows: list[dict[str, Any]], cols: list[str]) -> None:
    """Write rows as CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)


def save_fig(path: Path, arr: np.ndarray, title: str) -> None:
    """Save an array as a figure."""
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.imshow(arr, origin="lower")
    ax.set_title(title)
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(Path("assets/figures") / path.name, bbox_inches="tight")
    plt.close(fig)


def run_pipeline(cfg: dict[str, Any], smoke: bool = False) -> dict[str, Any]:
    """Run one planner from grid to saved results."""
    root = Path(cfg["output_dir"])
    mkdirs(root)
    grid = make_grid(cfg)
    h, w = grid.shape
    start = tuple(cfg["start"])
    goal = tuple(cfg["goal"])
    dyn = dynamic_obstacles(cfg, grid)
    known = np.zeros_like(grid, dtype=bool)
    robot = start
    path: list[tuple[int, int]] = []
    traj: list[dict[str, Any]] = []
    reroutes: list[dict[str, Any]] = []
    planned_paths: list[dict[str, Any]] = []
    safety: list[dict[str, Any]] = []
    dyn_rows: list[dict[str, Any]] = []
    plan_times: list[float] = []
    executed_steps = 0
    max_steps = min(int(cfg["max_steps"]), 35) if smoke else int(cfg["max_steps"])
    planner = str(cfg["planner"])
    for t in range(max_steps):
        yy, xx = np.indices(grid.shape)
        known[((xx - robot[0]) ** 2 + (yy - robot[1]) ** 2) <= 25] = True
        risk, uncertainty, recoverability = fields(grid, known, dyn)
        need = (
            not path
            or len(path) < 2
            or any(point in dyn for point in path[:5])
            or risk[robot[1], robot[0]] > 0.62
            or uncertainty[robot[1], robot[0]] > 0.70
            or recoverability[robot[1], robot[0]] < 0.25
        )
        if need:
            old = len(path)
            path, info = plan(
                grid,
                robot,
                goal,
                risk,
                uncertainty,
                recoverability,
                planner,
            )
            plan_times.append(float(info["planning_time"]))
            planned_paths.append(
                {
                    "timestep": t,
                    "path": [[int(x), int(y)] for x, y in path],
                    "success": bool(info["success"]),
                    "expanded_nodes": int(info["expanded_nodes"]),
                }
            )
            reroutes.append(
                {
                    "timestep": t,
                    "robot_x": robot[0],
                    "robot_y": robot[1],
                    "trigger": (
                        "initial"
                        if old == 0
                        else "risk_uncertainty_recoverability_or_blockage"
                    ),
                    "old_path_length": old,
                    "new_path_length": len(path),
                    "risk_before": float(risk[robot[1], robot[0]]),
                    "risk_after": (
                        float(np.mean([risk[y, x] for x, y in path]))
                        if path
                        else 1.0
                    ),
                    "uncertainty_before": float(uncertainty[robot[1], robot[0]]),
                    "uncertainty_after": (
                        float(np.mean([uncertainty[y, x] for x, y in path]))
                        if path
                        else 1.0
                    ),
                    "success": bool(path),
                }
            )
        nxt = path[1] if len(path) > 1 else robot
        blocked = nxt in dyn
        state = "REROUTE" if blocked else "NORMAL"
        if risk[robot[1], robot[0]] > 0.70:
            state = "SLOW_DOWN"
        elif (
            risk[robot[1], robot[0]] > 0.55
            or uncertainty[robot[1], robot[0]] > 0.65
            or recoverability[robot[1], robot[0]] < 0.25
        ):
            state = "CAUTION"
        safety.append(
            {
                "timestep": t,
                "state": state,
                "risk": float(risk[robot[1], robot[0]]),
                "uncertainty": float(uncertainty[robot[1], robot[0]]),
                "recoverability": float(recoverability[robot[1], robot[0]]),
                "path_blocked": blocked,
            }
        )
        if not blocked and path:
            robot = nxt
            path = path[1:]
            executed_steps += 1
        traj.append(
            {
                "timestep": t,
                "x": robot[0],
                "y": robot[1],
                "risk": float(risk[robot[1], robot[0]]),
                "uncertainty": float(uncertainty[robot[1], robot[0]]),
                "recoverability": float(recoverability[robot[1], robot[0]]),
                "safety_state": state,
            }
        )
        for i, (x, y) in enumerate(dyn):
            dyn_rows.append({"timestep": t, "id": i, "x": x, "y": y})
        if robot == goal:
            break
        moved_obstacles: list[tuple[int, int]] = []
        for index, (x, y) in enumerate(dyn):
            candidate_x = (x + (1 if index % 2 == 0 else -1)) % w
            moved_obstacles.append(
                (candidate_x, y) if grid[y, candidate_x] == 0 else (x, y)
            )
        dyn = moved_obstacles
    risk, uncertainty, recoverability = fields(grid, known, dyn)
    np.save(root / "risk_map.npy", risk)
    np.save(root / "uncertainty_map.npy", uncertainty)
    np.save(root / "recoverability_map.npy", recoverability)
    write_csv(
        root / "executed_trajectory.csv",
        traj,
        [
            "timestep",
            "x",
            "y",
            "risk",
            "uncertainty",
            "recoverability",
            "safety_state",
        ],
    )
    write_csv(
        root / "dynamic_obstacles.csv",
        dyn_rows,
        ["timestep", "id", "x", "y"],
    )
    write_csv(
        root / "reroute_events.csv",
        reroutes,
        [
            "timestep",
            "robot_x",
            "robot_y",
            "trigger",
            "old_path_length",
            "new_path_length",
            "risk_before",
            "risk_after",
            "uncertainty_before",
            "uncertainty_after",
            "success",
        ],
    )
    write_csv(
        root / "safety_events.csv",
        safety,
        [
            "timestep",
            "state",
            "risk",
            "uncertainty",
            "recoverability",
            "path_blocked",
        ],
    )
    (root / "planned_paths.json").write_text(
        json.dumps(planned_paths, indent=2), encoding="utf-8"
    )

    prevented_collisions = sum(1 for event in safety if event["path_blocked"])
    mean_planning_time = float(np.mean(plan_times)) if plan_times else 0.0
    metrics = {
        "planner": planner,
        "path_length": executed_steps,
        "executed_trajectory_length": len(traj),
        "planning_time": mean_planning_time,
        "replanning_count": len(reroutes),
        "reroute_success_rate": sum(1 for event in reroutes if event["success"])
        / max(1, len(reroutes)),
        # The simulator vetoes a step into a dynamic obstacle. These are prevented
        # contacts, not observed collisions.
        "collision_count": 0,
        "prevented_collision_count": prevented_collisions,
        "near_miss_count": prevented_collisions,
        "mission_success": robot == goal,
        "mission_completion_time": len(traj),
        "risk_exposure": sum(row["risk"] for row in traj),
        "uncertainty_exposure": sum(row["uncertainty"] for row in traj),
        "recoverability_exposure": sum(row["recoverability"] for row in traj),
        "irreversibility_proxy_exposure": sum(
            1.0 - row["recoverability"] for row in traj
        ),
        "safety_intervention_count": sum(
            1 for event in safety if event["state"] != "NORMAL"
        ),
        "average_replanning_latency": mean_planning_time,
    }
    write_csv(root / "metrics/metrics.csv", [metrics], list(metrics))
    (root / "metrics/summary.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    limitations = [
        "Synthetic grid simulation, not a ROS 2, Gazebo, or hardware trial.",
        "Dynamic-obstacle motion and sensing are scripted.",
        "Risk and recoverability layers are heuristic proxies, not calibrated probabilities.",
    ]
    (root / "mission_summary.json").write_text(
        json.dumps({**metrics, "limitations": limitations}, indent=2),
        encoding="utf-8",
    )

    save_fig(root / "figures/occupancy_grid.png", grid, "Occupancy grid")
    save_fig(root / "figures/risk_heatmap.png", risk, "Risk proxy")
    save_fig(root / "figures/uncertainty_heatmap.png", uncertainty, "Uncertainty proxy")
    save_fig(
        root / "figures/recoverability_heatmap.png",
        recoverability,
        "Recoverability proxy",
    )
    xs = [row["x"] for row in traj]
    ys = [row["y"] for row in traj]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.imshow(grid, origin="lower", alpha=0.35)
    ax.plot(xs, ys, label="executed trajectory")
    ax.scatter(*start, marker="o", label="start")
    ax.scatter(*goal, marker="*", label="goal")
    ax.set_title("Executed synthetic trajectory")
    ax.legend()
    fig.savefig(root / "figures/trajectory.png", bbox_inches="tight")
    fig.savefig("assets/figures/trajectory.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 3))
    for obstacle_id in range(int(cfg["dynamic_obstacle_count"])):
        rows = [row for row in dyn_rows if row["id"] == obstacle_id]
        ax.plot(
            [row["timestep"] for row in rows],
            [row["x"] for row in rows],
            label=f"obstacle {obstacle_id}",
        )
    ax.set_xlabel("timestep")
    ax.set_ylabel("x cell")
    ax.set_title("Scripted dynamic-obstacle positions")
    if dyn_rows:
        ax.legend(ncols=2, fontsize="small")
    fig.savefig(root / "figures/dynamic_obstacle_timeline.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot([row["risk"] for row in traj], label="risk proxy")
    ax.plot([row["uncertainty"] for row in traj], label="uncertainty proxy")
    ax.plot(
        [1.0 - row["recoverability"] for row in traj],
        label="irreversibility proxy",
    )
    ax.set_xlabel("timestep")
    ax.set_ylim(0.0, 1.05)
    ax.set_title("Safety signals along the executed trajectory")
    ax.legend()
    fig.savefig(root / "figures/safety_timeline.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(
        [event["timestep"] for event in reroutes],
        [event["new_path_length"] for event in reroutes],
        marker="o",
    )
    ax.set_xlabel("replanning timestep")
    ax.set_ylabel("new path length (cells)")
    ax.set_title("Replanning events")
    fig.savefig(root / "figures/rerouting_timeline.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))

    def animate(index: int) -> None:
        ax.clear()
        ax.imshow(grid, origin="lower", alpha=0.35)
        ax.imshow(risk, origin="lower", alpha=0.35)
        ax.plot(xs[: index + 1], ys[: index + 1])
        ax.scatter(xs[index], ys[index])
        ax.set_title(f"DynNav t={index} {traj[index]['safety_state']}")

    anim = FuncAnimation(fig, animate, frames=len(traj), interval=80)
    anim.save(root / "videos/dynnav_demo.gif", writer=PillowWriter(fps=8))
    anim.save("assets/gifs/demo.gif", writer=PillowWriter(fps=8))
    try:
        anim.save(root / "videos/dynnav_demo.mp4", fps=8)
        anim.save("assets/videos/demo.mp4", fps=8)
    except Exception as exc:
        (root / "reports/mp4_fallback.md").write_text(
            f"MP4 export failed: {exc}; GIF fallback produced.\n",
            encoding="utf-8",
        )
    plt.close(fig)
    (root / "reports/evaluation_report.md").write_text(
        "# Evaluation Report\n\n"
        "This report contains a seeded synthetic demonstration only. It does not "
        "constitute ROS 2, Gazebo, or physical-robot evidence.\n\n"
        "## Limitations\n\n"
        + "".join(f"- {item}\n" for item in limitations)
        + "\n## Metrics\n\n```json\n"
        + json.dumps(metrics, indent=2)
        + "\n```\n",
        encoding="utf-8",
    )
    (root / "reports/reproducibility_report.md").write_text(
        "# Reproducibility Report\n\n"
        "Run `python scripts/run_all.py --config configs/default.yaml`. "
        "The demonstration is seeded through the YAML configuration.\n",
        encoding="utf-8",
    )
    return metrics


def main(argv=None):
    """Command line."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--planner", choices=sorted(PLANNERS), default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    if args.planner:
        cfg["planner"] = args.planner
    if args.seed is not None:
        cfg["seed"] = args.seed
    if args.out_dir:
        cfg["output_dir"] = args.out_dir
    metrics = run_pipeline(cfg, smoke=args.smoke)
    root = Path(cfg["output_dir"])
    print("DynNav pipeline complete")
    for rel in ["metrics/metrics.csv", "figures/trajectory.png", "videos/dynnav_demo.gif", "videos/dynnav_demo.mp4", "reports/evaluation_report.md", "reports/reproducibility_report.md"]:
        print(f"- {root / rel}: {(root / rel).exists()}")
    print("Remaining limitations: Synthetic Demo; ROS2/Nav2 needs runtime validation.")
    return metrics
