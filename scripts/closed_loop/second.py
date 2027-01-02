"""Second series for C12 and C23, each against its plain alternative and against a stronger simple method.

    python scripts/closed_loop/second.py --ids C12 --seeds 1-3 --show
    python scripts/closed_loop/second.py --out results/closed_loop_second/trials.jsonl    # the full protocol

The scenes are those of ``missions.py``. Three arms drive each of them:
``plain`` is the alternative of the first series, ``simple`` is a textbook
method without learning or Gaussians, ``own`` is the contribution.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ("plain", "simple", "own")


def c12(seed: int, arm: str, wrong: float | None = None) -> dict:
    """Two carts go to and fro in a lane. When may the robot cross?

    Plain: when the crossing is clear now. Simple: a line through the last three positions of each cart, compared
    with where the robot will be for the next 8 s. Own: the trained C12 model predicts the lane 1.5, 3, 4.5 and 6 s
    ahead, and the robot goes when the place where it will be at each of these times is free.
    """
    from missions import LIDAR, c12_model, clusters, load, untouched
    from sim import DT, SPEED, Arena, Shape, follow

    rng, cell, beat = np.random.default_rng([12, seed]), 0.35, 0.5  # metres a cell, seconds between frames
    size, radius, lane = load("12_diffusion_occupancy/trained_predictor.py").SIZE, 0.36, 1.5
    model = c12_model() if arm == "own" else None
    half = size * cell / 2 - 0.5
    begin, pace = rng.uniform(-half, half, 2), rng.choice([-1, 1], 2) * rng.uniform(0.2, 0.4, 2)
    rows = (lane - 0.45, lane + 0.45)
    carts = [Shape(0, y, radius, moving=True) for y in rows]

    def roll(now):
        for cart, x, v in zip(carts, begin, pace, strict=True):
            phase = (x + half + v * now) % (4 * half)
            cart.x = float(phase - half if phase < 2 * half else 3 * half - phase)

    roll(0.0)
    axis = (np.arange(size) + 0.5) * cell - size * cell / 2
    xs, ys = np.meshgrid(axis, axis + lane)
    crossing = (np.abs(xs) < 0.45) & (np.abs(ys - lane) < 1.0)

    def height(after):  # where the robot will be, along its straight way
        return np.clip(SPEED * (after - 0.3), 0, 3.0)

    def simple(seen):
        after = np.arange(0, 8, 0.1)
        for y in rows:
            track = [(-k * beat, c[0]) for k in range(3) for c in seen[-1 - k] if abs(c[1] - y) < 0.44]
            if len(track) < 3:  # a cart is hidden behind the other one
                return False
            speed, now = np.polyfit(*np.array(track).T, 1)
            if np.hypot(now + speed * after, y - height(after)).min() < radius + 0.25:
                return False
        return True

    def own(frames, seen):
        if min(map(len, seen)) < 2:  # a cart is hidden behind the other one
            return False
        for apart in (1, 2, 3, 4):
            expected = model.predict(np.array(frames)[[-1 - 2 * apart, -1 - apart, -1]], samples=16)
            place = np.hypot(xs, ys - height(1.5 * apart)) < 0.7
            if expected[place].sum() > 0.2:  # expected number of occupied cells
                return False
        return True

    with Arena([("C12", 0, 0, math.pi / 2)], carts, sensors=LIDAR) as arena:
        robot, frames, seen, left = arena.robots[0], deque(maxlen=9), deque(maxlen=9), None
        while arena.time < 90 and left is None:
            frame, centres = np.zeros((size, size), np.float32), []
            for group in clusters(robot.world(robot.scan())):
                middle = group.mean(0)
                away = (middle - robot.true[:2]) / max(math.dist(middle, robot.true[:2]), 1e-6)
                centres.append(middle + 0.7 * radius * away)  # the lidar sees only the near side of a cart
                frame[np.hypot(xs - centres[-1][0], ys - centres[-1][1]) < radius] = 1.0
            frames.append(frame)
            seen.append(centres)
            if len(frames) == 9 and frame[crossing].max() < 0.5:
                if arm == "plain" or (simple(seen) if arm == "simple" else own(frames, seen)):
                    left = arena.time
                    break
            for _ in range(round(beat / DT)):
                arena.step(roll)
        arrived = left is not None and follow(arena, robot, [(0, 3.0)], move=roll, limit=60)
        return {"done": arrived and untouched(robot), "closest_m": robot.closest, "seconds": arena.time, "waited_s": left}


def c23(seed: int, arm: str, wrong: float | None = 0.03) -> dict:
    """A depth camera maps boxes, with noise and a share ``wrong`` of plainly wrong readings. The robot drives behind them.

    Plain: every cell with a point is an obstacle. Simple: every cell with at least two points.
    Own: the cells that the C23 Gaussians cover, if at least two points support them.
    """
    from missions import _plan_on, at, load, untouched
    from scipy.ndimage import distance_transform_edt
    from sim import Arena, Shape, follow, wrap

    rng, cell, side = np.random.default_rng([23, seed]), 0.1, 100
    module = load("23_gaussian_splatting_mapper/gaussian_splatting_map.py")
    mapper = module.GaussianSplattingMap(
        module.GSMapConfig(grid_resolution=cell, grid_size=(side, side), merge_threshold=1.5)
    )
    hits, origin, goal = np.zeros((side, side), int), -side * cell / 2, (4.0, 0.0)
    boxes = [
        Shape(x + rng.uniform(-0.2, 0.2), rng.uniform(-0.5, 0.5), (0.4, 0.4), yaw=rng.uniform(0, 1.5))
        for x in (1.5, 2.8)
    ]
    boxes += [Shape(rng.uniform(1.2, 3.2), s * rng.uniform(1.4, 1.8), 0.2) for s in (-1, 1)]
    with Arena([("C23", 0, 0, 0)], boxes, sensors={"depth": {"update_rate": 5}}) as arena:
        robot = arena.robots[0]

        def look():
            depth = robot.depth()
            rows, columns = rng.integers(20, 62, 90), rng.integers(0, 160, 90)
            reach = depth[rows, columns]
            good = np.isfinite(reach) & (reach < 5)
            rows, columns, reach = rows[good], columns[good], reach[good]
            reach = reach * (1 + rng.normal(0, 0.02, len(reach)))
            false = rng.random(len(reach)) < wrong
            reach[false] = rng.uniform(0.4, 3.0, false.sum())
            focal = 80 / math.tan(1.047 / 2)
            local = np.column_stack([0.185 + reach, -0.055 - (columns - 79.5) / focal * reach])
            height = 0.23 - (rows - 59.5) / focal * reach
            points = np.column_stack([robot.world(local), height])[(height > 0.1) & (height < 0.6)]
            if arm == "own":
                mapper.add_frame(points)
            else:
                column, row = (np.floor((points[:, k] - origin) / cell).astype(int) for k in (0, 1))
                keep = (np.minimum(row, column) >= 0) & (np.maximum(row, column) < side)
                np.add.at(hits, (row[keep], column[keep]), 1)

        def turn(to):
            while abs(wrap(to - robot.true[2])) > 0.05:
                robot.drive(0, 2.0 * wrap(to - robot.true[2]))
                arena.step()

        arena.step()
        for angle in (0.6, 0.0, -0.6, 0.0):
            turn(angle)
            for _ in range(3):
                arena.step()
                look()
        found = True
        while arena.time < 120 and not at(robot, goal, 0.15):
            grid = mapper.occupied_cells() if arm == "own" else hits >= (1 if arm == "plain" else 2)
            blocked = distance_transform_edt(~grid) * cell < 0.4 if grid.any() else grid
            route = _plan_on(blocked, robot.true[:2], goal, cell, origin)
            if not route:
                found = False
                break
            follow(arena, robot, route[2 : 7 if len(route) > 7 else None : 2] or [goal], limit=15)
            for _ in range(2):
                arena.step()
                look()
        return {
            "done": at(robot, goal) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "route_found": found,
        }


def one(mission: str, seed: str, arm: str, wrong: str) -> None:
    """Drive one trial in this process and print its result."""
    from run import plain

    share = float(wrong)
    result = {"C12": c12, "C23": c23}[mission](int(seed), arm, share)
    print("RESULT " + json.dumps(result, default=plain), flush=True)
    os._exit(0)  # the renderer of a finished simulator may hang on a normal exit


def trial(mission: str, wrong: float, seed: int, arm: str) -> dict:
    """Drive one trial in its own process. A trial that breaks counts as not done."""
    row = {"id": mission, "wrong": wrong, "seed": seed, "arm": arm}
    command = [sys.executable, str(HERE / "second.py"), "--one", mission, str(seed), arm, str(wrong)]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=900, cwd=HERE)
        lines = [line for line in run.stdout.splitlines() if line.startswith("RESULT ")]
        if lines:
            result = json.loads(lines[-1][7:])
            return {**row, **{k: round(v, 4) if isinstance(v, float) else v for k, v in result.items()}}
        error = (run.stderr.strip().splitlines() or ["no output"])[-1]
    except subprocess.TimeoutExpired:
        error = "no result within 900 s"
    return {**row, "done": False, "error": error[:300]}


def main() -> None:
    """Drive the protocol, or a part of it, and keep every trial."""
    import yaml

    protocol = yaml.safe_load((HERE / "protocol_second.yaml").read_text())
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--one", nargs=4, help=argparse.SUPPRESS)
    parser.add_argument("--ids", default="C12,C23")
    parser.add_argument("--seeds", default="", help="for example 1-9; default: the protocol's seeds")
    parser.add_argument("--wrong", default="", help="shares of wrong depth readings for C23; default: the protocol's")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--show", action="store_true", help="print every trial")
    args = parser.parse_args()
    if args.one:
        return one(*args.one)
    shares = {"C12": [0.0], "C23": [float(w) for w in args.wrong.split(",") if w] or protocol["wrong_readings"]}
    jobs = []
    for name in args.ids.split(","):
        low, _, high = (args.seeds or protocol["seeds"][name]).partition("-")
        seeds = range(int(low), int(high or low) + 1)
        jobs += [(name, w, s, arm) for w in shares[name] for s in seeds for arm in ARMS]
    kept = [json.loads(line) for line in args.out.read_text().splitlines()] if args.out and args.out.exists() else []
    done = {(r["id"], r["wrong"], r["seed"], r["arm"]) for r in kept}
    if any(job[0] == "C12" for job in jobs):  # train the predictor once, before the trials need it
        subprocess.run([sys.executable, "-c", "import missions; missions.c12_model()"], check=True, cwd=HERE)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        for future in as_completed([pool.submit(trial, *job) for job in jobs if job not in done]):
            row = future.result()
            kept.append(row)
            if args.show:
                print(json.dumps(row), flush=True)
            if args.out:
                with args.out.open("a") as stream:
                    stream.write(json.dumps(row) + "\n")
    for name, w in sorted({job[:2] for job in jobs}):
        mine = [r for r in kept if (r["id"], r["wrong"]) == (name, w)]
        counts = [f"{a} {sum(r['done'] for r in mine if r['arm'] == a)}/{sum(r['arm'] == a for r in mine)}" for a in ARMS]
        print(name, w, ", ".join(counts))


if __name__ == "__main__":
    main()
