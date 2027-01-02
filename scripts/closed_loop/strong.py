"""Third series: the twelve contributions that helped, each against a stronger simple method.

    python scripts/closed_loop/strong.py --ids C18 --seeds 1-3 --show
    python scripts/closed_loop/strong.py --out results/closed_loop_strong/trials.jsonl    # the full protocol

Both arms drive the same mission of ``missions.py``. In the arm ``simple`` the
algorithm of the contribution is replaced by a method of a few lines from this
file, behind the same interface. Scene, sensors and controller do not change.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import subprocess
import sys
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ("simple", "own")


def _with(module, **changes) -> SimpleNamespace:
    """The module of a contribution with some of its parts replaced."""
    return SimpleNamespace(**{**vars(module), **changes})


def stop_when_close(module):
    """C05: stop while anything in front is nearer than 1 m, otherwise drive at full speed."""

    class Controller:
        def update(self, risk):
            scale = 0.0 if risk >= 0.8 else 1.0  # the mission's risk is 0.8 at 1 m
            return SimpleNamespace(speed_scale=scale, state=SimpleNamespace(value="stop" if scale == 0 else "drive"))

    return _with(module, SafeModeController=Controller)


def charge_when_needed(module):
    """C06: drive to the goal if the battery lasts, else to the station in reach that is nearest to the goal."""
    from missions import distances, shortest

    def plan(grid, start, goal, stations, battery, mode):
        real = module.energy_astar(grid, start, goal, stations, battery, mode)
        if not real["found"]:  # the mission draws another scene
            return real
        free, here, left = np.asarray(grid) == 0, start[::-1], [s[::-1] for s in stations]
        target, route = goal[::-1], [start[::-1]]
        while True:
            reach, home = distances(free, here), distances(free, target)
            if reach[target] <= battery.capacity:
                route += shortest(free, here, target)[1:]
                break
            near = [s for s in left if 0 < reach[s] <= battery.capacity]
            if not near:  # nothing in reach: try the goal anyway
                route += shortest(free, here, target)[1:]
                break
            stop = min(near, key=lambda s: home[s])
            route += shortest(free, here, stop)[1:]
            left.remove(stop)
            here = stop
        return {**real, "path": [c[::-1] for c in route]}

    return _with(module, energy_astar=plan)


def average_of_last_second(module):
    """C08: alarm when the wheels and the gyro differ, on average over the last ten steps, by more than the noise allows."""

    class Detector:
        def __init__(self, config):
            self.last = deque(maxlen=10)

        def update(self, z):
            self.last.append(z)
            return len(self.last) == 10 and abs(np.mean(self.last)) > 4 / math.sqrt(10)

    return _with(module, CUSUMDetector=Detector)


def one_after_the_other(module):
    """C09: the robots cross one at a time; the others stand still and count as obstacles."""
    from missions import shortest

    def run(grid, agents, max_steps, trace):
        starts = [a.pos[::-1] for a in agents]
        goals = [a.goal[::-1] for a in agents]
        result = module.run_decentralized(grid, agents, max_steps=max_steps, trace=trace)
        if not result.all_reached:  # the mission draws another scene
            return result
        for order in itertools.permutations(range(len(agents))):
            cells, steps = list(starts), []
            for i in order:
                free = np.asarray(grid) == 0
                for j, cell in enumerate(cells):
                    free[cell] &= j == i
                path = shortest(free, cells[i], goals[i]) if free[goals[i]] else []
                if not path:
                    break
                for cell in path[1:]:
                    cells[i] = cell
                    steps.append([c[::-1] for c in cells])
            else:
                trace[:] = steps
                break
        return result

    return _with(module, run_decentralized=run)


def slow_when_close(module):
    """C10: a quarter of full speed while anything is nearer than 1.6 m."""

    def decide(context):
        return SimpleNamespace(max_speed=0.25 if context.distance_to_human_m < 1.6 else 1.0)

    return _with(module, decide_human_ethics_policy=decide)


def same_answer_twice(module):
    """C11: accept an answer when the same name for the same place has come twice."""
    heard: Counter = Counter()

    def validate(region_label, pixel_hint, **_):
        heard[region_label, pixel_hint] += 1
        twice = heard[region_label, pixel_hint] >= 2
        return SimpleNamespace(decision=module.GoalDecision.ACCEPT if twice else None)

    return _with(module, validate_vlm_goal=validate)


def two_wheel_factors(module):
    """C13: measure one correction factor for each wheel from the same log."""
    half = 0.365 / 2

    class Calibration:
        def fit(self, logs):
            states, actions = logs[0]
            real = module.LearnedMotionModel._body_velocity(states)[1:]
            told = np.asarray(actions)[1:]
            sides = [(told[:, 0] + s * half * told[:, 1], real[:, 0] + s * half * real[:, 1]) for s in (-1, 1)]
            left, right = ((a @ b) / (a @ a) for a, b in sides)
            mean, gap = (left + right) / 2, (right - left) / 2
            self.weights = np.array([[mean, gap / half], [gap * half, mean]])
            return self

        @staticmethod
        def _features(velocity, action):
            return np.asarray(action)

    return _with(module, LearnedMotionModel=Calibration)


def wheels_first(module):
    """C14: blame a wheel that is more than 0.03 m/s slower than told, otherwise the gyro."""

    class Rule:
        def __init__(self):
            self.nodes = {}

        def add_node(self, node):
            self.nodes[node.name] = node

        def mechanism_anomaly_ranking(self, seen, outcome):
            worst = min(("left_motor", "right_motor"), key=lambda k: seen[k])
            return [(worst if seen[worst] < -0.03 else "gyro", 1.0)]

    return _with(module, NavigationSCM=Rule)


def push_away(module):
    """C18: a potential field. Everything nearer than 0.9 m pushes the robot away, more strongly when closer."""

    class Field:
        def __init__(self, config):
            pass

        def filter(self, command, point, near):
            result = np.array(command, dtype=float)
            for obstacle in near:
                away = point - obstacle
                gap = max(float(np.linalg.norm(away)), 0.05)
                if gap < 0.9:
                    result += 0.25 * (1 / gap - 1 / 0.9) / gap * away
            speed = float(np.linalg.norm(result))
            return result * min(1.0, 0.35 / speed) if speed > 0 else result

    return _with(module, CBFSafetyFilter=Field)


def order_of_mention(module):
    """C19: visit the places in the order in which the text names them."""

    class Planner(module.LLMMissionPlanner):
        def _keyword_fallback(self, text):
            low = text.lower()
            named = sorted((low.find(z.replace("_", " ")), z) for z in self.cfg.known_zones if z.replace("_", " ") in low)
            named = [z for _, z in named if z != "start"]  # "start by ..." is not the place
            return SimpleNamespace(waypoints=[SimpleNamespace(label=z) for z in named])

    return _with(module, LLMMissionPlanner=Planner)


def count_returns(module):
    """C25: alarm when a scan has at least 3% fewer returns than the one before."""

    class Detector:
        def __init__(self, rate):
            pass

        def calibrate(self, clean):
            return self

        def detect(self, previous, current, motion):
            return len(current) < 0.97 * len(previous)

    return _with(module, ScanConsistencyDetector=Detector)


def middle_offer(module):
    """C26: take the offer with the middle cost."""

    class Middle:
        def __init__(self, count):
            pass

        def reach_consensus(self, offers):
            ranked = sorted(offers, key=lambda o: o.cost)
            return SimpleNamespace(agreed_path=ranked[len(ranked) // 2].path)

    return _with(module, BFTConsensus=Middle)


SIMPLE = {
    "C05": ("05_safe_mode_navigation/code/safe_mode_controller.py", stop_when_close),
    "C06": ("06_energy_connectivity/code/recharge_planner.py", charge_when_needed),
    "C08": ("08_security_ids/code/cusum_detector.py", average_of_last_second),
    "C09": ("09_multi_robot/code/decentralized_nav.py", one_after_the_other),
    "C10": ("10_human_language_ethics/code/human_ethics_policy.py", slow_when_close),
    "C11": ("11_vlm_navigation_agent/vlm_goal_validator.py", same_answer_twice),
    "C13": ("13_latent_world_model/learned_motion.py", two_wheel_factors),
    "C14": ("14_causal_risk_attribution/causal_risk.py", wheels_first),
    "C18": ("18_formal_safety_shields/formal_safety_shields.py", push_away),
    "C19": ("19_llm_mission_planner/llm_mission_planner.py", order_of_mention),
    "C25": ("25_adversarial_attack_simulator/scan_consistency.py", count_returns),
    "C26": ("26_swarm_consensus/swarm_consensus.py", middle_offer),
}


def one(mission: str, seed: str, arm: str) -> None:
    """Drive one trial in this process and print its result."""
    import missions
    from run import plain

    if arm == "simple":
        original, (path, build) = missions.load, SIMPLE[mission]
        changed = build(original(path))
        missions.load = lambda relative: changed if relative == path else original(relative)
    result = missions.MISSIONS[mission](int(seed), True)
    print("RESULT " + json.dumps(result, default=plain), flush=True)
    os._exit(0)  # the renderer of a finished simulator may hang on a normal exit


def trial(mission: str, seed: int, arm: str) -> dict:
    """Drive one trial in its own process. A trial that breaks counts as not done."""
    row = {"id": mission, "seed": seed, "arm": arm}
    command = [sys.executable, str(HERE / "strong.py"), "--one", mission, str(seed), arm]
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
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--one", nargs=3, help=argparse.SUPPRESS)
    parser.add_argument("--ids", default=",".join(SIMPLE))
    parser.add_argument("--seeds", default="", help="for example 1-9; default: the protocol's seeds")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--show", action="store_true", help="print every trial")
    args = parser.parse_args()
    if args.one:
        return one(*args.one)
    import yaml

    text = args.seeds or yaml.safe_load((HERE / "protocol_strong.yaml").read_text())["seeds"]
    low, _, high = text.partition("-")
    seeds, ids = range(int(low), int(high or low) + 1), args.ids.split(",")
    kept = [json.loads(line) for line in args.out.read_text().splitlines()] if args.out and args.out.exists() else []
    done = {(r["id"], r["seed"], r["arm"]) for r in kept}
    jobs = [job for job in itertools.product(ids, seeds, ARMS) if job not in done]
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        for future in as_completed([pool.submit(trial, *job) for job in jobs]):
            row = future.result()
            kept.append(row)
            if args.show:
                print(json.dumps(row), flush=True)
            if args.out:
                with args.out.open("a") as stream:
                    stream.write(json.dumps(row) + "\n")
    for name in ids:
        mine = [r for r in kept if r["id"] == name and r["seed"] in seeds]
        counts = [f"{a} {sum(r['done'] for r in mine if r['arm'] == a)}/{sum(r['arm'] == a for r in mine)}" for a in ARMS]
        print(name, ", ".join(counts), "broken", sum("error" in r for r in mine))


if __name__ == "__main__":
    main()
