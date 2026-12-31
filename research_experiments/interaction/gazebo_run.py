"""Drive the planned routes in Gazebo, shut the drawn doors, and drive back.

Gazebo runs inside this process and advances step by step. The robot is a
differential-drive body with two driven wheels and real contacts. Its controller
reads the simulator's pose, so localisation is not tested here. A doorway shuts
when a solid door drops into it after the robot has reached the goal. The robot
then takes the shortest open way back; if none exists it still drives back along
its own route, so that failure is measured and not assumed.

    python research_experiments/interaction/gazebo_run.py --out results/hazard_interaction/gazebo
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import tempfile
from collections import deque
from multiprocessing import get_context
from pathlib import Path

import yaml
from dynnav.hazard_interaction import history_plan, memoryless_plan, modular_plan
from gz.math7 import Pose3d
from gz.sim8 import Joint, Link, Model, TestFixture, World, world_entity

from worlds import building

HERE = Path(__file__).parent
PROTOCOL = yaml.safe_load((HERE / "protocol_gazebo.yaml").read_text())
CELL, WALL, STEP = 0.6, 0.6, 0.004
RADIUS, TRACK = 0.08, 0.30
SPEED, TURN = 0.6, 2.0


def metres(cell) -> tuple[float, float]:
    return cell[0] * CELL, cell[1] * CELL


def box(name: str, x: float, y: float, z: float, size: str) -> str:
    shape = f"<geometry><box><size>{size}</size></box></geometry>"
    return f'<collision name="{name}"><pose>{x} {y} {z} 0 0 0</pose>{shape}</collision>'


def sdf(grid, start, doors) -> str:
    side = max(grid.width, grid.height) * CELL
    walls = "".join(
        box(f"w{x}_{y}", *metres((x, y)), WALL / 2, f"{CELL} {CELL} {WALL}")
        for x, y in sorted(grid.obstacles)
        if any(grid.passable((x + a, y + b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if grid.in_bounds((x + a, y + b)))
    )
    floor = box("floor", side / 2, side / 2, -0.05, f"{side + 2} {side + 2} 0.1")
    parked = "".join(
        f'<model name="door{i}"><pose>{metres(cell)[0]} {metres(cell)[1]} 5 0 0 0</pose><link name="link">'
        f"<gravity>false</gravity><inertial><mass>1000000</mass><inertia><ixx>60000</ixx><iyy>60000</iyy>"
        f"<izz>60000</izz></inertia></inertial>"
        f"{box('c', 0, 0, 0, f'{CELL * 0.98} {CELL * 0.98} {WALL}')}</link></model>"
        for i, cell in enumerate(doors)
    )
    x, y = metres(start)
    inertia = "<inertia><ixx>{0}</ixx><iyy>{0}</iyy><izz>{0}</izz></inertia>"

    def wheel(side_name: str, offset: float) -> str:
        return (
            f'<link name="{side_name}"><pose>0 {offset} {RADIUS} -1.5707963 0 0</pose><inertial><mass>0.4</mass>'
            f"{inertia.format(0.001)}</inertial><collision name='c'><geometry><cylinder><radius>{RADIUS}</radius>"
            f"<length>0.03</length></cylinder></geometry></collision></link>"
            f'<joint name="{side_name}_joint" type="revolute"><parent>base</parent><child>{side_name}</child>'
            f"<axis><xyz>0 0 1</xyz></axis></joint>"
        )

    slick = "<surface><friction><ode><mu>0</mu><mu2>0</mu2></ode></friction></surface>"
    casters = "".join(
        f"<collision name='k{i}'><pose>{dx} 0 -0.06 0 0 0</pose><geometry><sphere><radius>0.03</radius></sphere>"
        f"</geometry>{slick}</collision>"
        for i, dx in enumerate((-0.12, 0.12))
    )
    robot = (
        f'<model name="robot"><pose>{x} {y} 0.002 0 0 0</pose><link name="base"><pose>0 0 0.09 0 0 0</pose><inertial>'
        f"<mass>4</mass>{inertia.format(0.04)}</inertial><collision name='c'><geometry><cylinder><radius>0.17"
        f"</radius><length>0.10</length></cylinder></geometry></collision>{casters}</link>"
        f"{wheel('left', TRACK / 2)}{wheel('right', -TRACK / 2)}</model>"
    )
    return (
        f'<?xml version="1.0"?><sdf version="1.9"><world name="building"><physics name="p" type="dart">'
        f"<max_step_size>{STEP}</max_step_size><real_time_factor>0</real_time_factor></physics>"
        f'<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>'
        f"<model name='arena'><static>true</static><link name='link'>{floor}{walls}</link></model>{parked}{robot}"
        f"</world></sdf>"
    )


def way_back(grid, start, goal, shut) -> list | None:
    previous, queue = {goal: None}, deque([goal])
    while queue:
        cell = queue.popleft()
        if cell == start:
            route = []
            while cell is not None:
                route.append(cell)
                cell = previous[cell]
            return route[::-1]
        for near in grid.neighbors4(cell):
            if near not in previous and near not in shut:
                previous[near] = cell
                queue.append(near)
    return None


class Episode:
    """One drive to the goal, the door event, and one drive back."""

    def __init__(self, world, doors, path, shut):
        self.world, self.doors, self.shut = world, doors, shut
        self.route, self.index, self.phase = list(path), 1, "out"
        self.time = self.distance = self.out_time = self.door_shift = 0.0
        self.last = self.still_since = None
        self.outcome = self.robot = None
        self.trace = []
        self.open_route = way_back(world.grid, world.start, world.goal, shut)
        with tempfile.NamedTemporaryFile("w", suffix=".sdf", delete=False) as stream:
            stream.write(sdf(world.grid, world.start, doors))
        self.fixture = TestFixture(stream.name)
        self.fixture.on_pre_update(self.update)
        self.fixture.finalize()
        self.file = Path(stream.name)

    def configure(self, ecm):
        world = World(world_entity(ecm))
        self.robot = Model(world.model_by_name(ecm, "robot"))
        self.wheels = [Joint(self.robot.joint_by_name(ecm, f"{side}_joint")) for side in ("left", "right")]
        self.panels = [
            Link(Model(world.model_by_name(ecm, f"door{i}")).link_by_name(ecm, "link")) for i in range(len(self.doors))
        ]
        for panel in self.panels:
            panel.enable_velocity_checks(ecm)
        self.door_models = [Model(world.model_by_name(ecm, f"door{i}")) for i in range(len(self.doors))]
        self.base = Link(self.robot.link_by_name(ecm, "base"))
        self.base.enable_velocity_checks(ecm)

    def update(self, info, ecm):
        if info.paused or self.outcome:
            return
        if self.robot is None:
            self.configure(ecm)
        pose = self.base.world_pose(ecm)
        if pose is None:
            return
        x, y, yaw = pose.pos().x(), pose.pos().y(), pose.rot().yaw()
        self.time += STEP
        if self.phase == "back" and self.time - self.out_time > 0.1:
            for i, cell in enumerate(self.doors):
                if cell in self.shut:
                    at, (px, py) = self.panels[i].world_pose(ecm).pos(), metres(cell)
                    self.door_shift = max(self.door_shift, math.hypot(at.x() - px, at.y() - py))
        if self.last:
            self.distance += math.hypot(x - self.last[0], y - self.last[1])
        self.last = (x, y)
        if not self.trace or math.hypot(x - self.trace[-1][0], y - self.trace[-1][1]) > 0.1:
            self.trace.append((round(x, 3), round(y, 3)))
            self.still_since = self.time
        left = right = 0.0
        target = metres(self.route[self.index])
        gap = math.hypot(target[0] - x, target[1] - y)
        if gap < 0.08:
            self.index += 1
            if self.index == len(self.route):
                if self.phase == "back":
                    self.outcome = "returned"
                else:
                    self.phase, self.out_time = "back", self.time
                    for i, cell in enumerate(self.doors):
                        if cell in self.shut:
                            px, py = metres(cell)
                            self.door_models[i].set_world_pose_cmd(ecm, Pose3d(px, py, WALL / 2 + 0.01, 0, 0, 0))
                    self.route, self.index = self.open_route or self.route[::-1], 1
                    self.still_since = self.time
        else:
            turn = math.atan2(target[1] - y, target[0] - x) - yaw
            turn = math.atan2(math.sin(turn), math.cos(turn))
            forward = 0.0 if abs(turn) > 0.35 else min(SPEED, 2.5 * gap)
            spin = max(-TURN, min(TURN, 4.0 * turn))
            left = (forward - spin * TRACK / 2) / RADIUS
            right = (forward + spin * TRACK / 2) / RADIUS
        for joint, value in zip(self.wheels, (left, right), strict=True):
            joint.set_velocity(ecm, [value])
        if self.time - self.still_since > 8.0:
            self.outcome = f"stuck on the way {self.phase}"
        elif self.time > 400.0:
            self.outcome = "timeout"

    def run(self) -> dict:
        server = self.fixture.server()
        while not self.outcome:
            server.run(True, 500, False)
        self.file.unlink()
        home = metres(self.world.start)
        end = math.hypot(self.last[0] - home[0], self.last[1] - home[1])
        return {
            "outcome": self.outcome,
            "returned": self.outcome == "returned" and end < 0.15,
            "end_to_start_m": round(end, 4),
            "sim_seconds": round(self.time, 2),
            "outbound_seconds": round(self.out_time, 2),
            "largest_door_shift_m": round(self.door_shift, 4),
            "driven_m": round(self.distance, 2),
            "trace": self.trace,
        }


def episodes(base: int, worlds: int):
    """The first worlds in which the three planners do not all choose the same doors."""
    spec, weight, seed, found = PROTOCOL["worlds"], float(PROTOCOL["weight"]), base, 0
    while found < worlds:
        loops = spec["loops"][seed % len(spec["loops"])]
        world = building(seed, loops=loops, mechanism=spec["mechanism"], rooms=spec["rooms"])
        problem = world.problem()
        plans = {
            "shortest": modular_plan(problem, world.start, weight, charge=0.0),
            "memoryless": memoryless_plan(problem, world.start, weight),
            "history": history_plan(problem, world.start, weight),
        }
        seed += 1
        if len({plan.active for plan in plans.values()}) > 1:
            found += 1
            yield seed - 1, loops, world, problem, plans


def world_job(task: tuple) -> list[dict]:
    base, worlds, draws, wanted = task
    seed, loops, world, problem, plans = list(episodes(base, worlds))[wanted]
    rng = random.Random(f"gazebo-{seed}")
    rows = []
    for draw in range(draws):
        shut = {i for i, p in enumerate(problem.probability) if rng.random() < p}
        done: dict = {}
        for name, plan in plans.items():
            closed = {problem.cells[i] for i in shut & plan.active} - {world.goal}
            key = (plan.path, frozenset(closed))
            if key not in done:
                done[key] = Episode(world, problem.cells, plan.path, closed).run()
            rows.append(
                {
                    "seed": seed,
                    "loops": loops,
                    "draw": draw,
                    "planner": name,
                    "path_cells": plan.length,
                    "active": len(plan.active),
                    "shut": len(closed),
                    "return_probability": plan.return_probability,
                    "model_says_return": way_back(world.grid, world.start, world.goal, closed) is not None,
                    **done[key],
                }
            )
    print(seed, "done", flush=True)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=("development", "final"), default="final")
    parser.add_argument("--worlds", type=int, default=PROTOCOL["worlds"]["count"])
    parser.add_argument("--draws", type=int, default=PROTOCOL["draws_per_world"])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    base = PROTOCOL["seeds"][args.split]
    tasks = [(base, args.worlds, args.draws, k) for k in range(args.worlds)]
    # Each world gets a fresh process: the simulator keeps state between servers.
    with get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
        rows = [row for part in pool.imap(world_job, tasks, chunksize=1) for row in part]
    with (args.out / "episodes.jsonl").open("w") as stream:
        stream.writelines(json.dumps(row) + "\n" for row in rows)
    summary = {
        "evidence_level": "Gazebo physics simulation with known pose; no physical robot",
        "split": args.split,
        "protocol_sha256": hashlib.sha256((HERE / "protocol_gazebo.yaml").read_bytes()).hexdigest(),
        "episodes": len(rows),
        "reached_goal": sum(row["outbound_seconds"] > 0 for row in rows),
        "model_and_physics_agree": sum(row["returned"] == row["model_says_return"] for row in rows),
        "planners": {},
    }
    for name in ("shortest", "memoryless", "history"):
        mine = [row for row in rows if row["planner"] == name]
        summary["planners"][name] = {
            "episodes": len(mine),
            "returned": sum(row["returned"] for row in mine),
            "expected_share": sum(row["return_probability"] for row in mine) / len(mine),
            "mean_outbound_seconds": sum(row["outbound_seconds"] for row in mine) / len(mine),
        }
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
