#!/usr/bin/env python3
"""Replicated paired study of contributions C01-C26.

Every contribution gets one hypothesis, one baseline and one primary metric,
written in ``protocol.yaml`` before the final run. Each unit (one random seed)
yields a paired observation. Simulation only.

    python research_experiments/replicated/study.py --out results/replicated_c01_c26
    python research_experiments/replicated/study.py --out /tmp/dev --split development --scale 0.1
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import logging
import math
import sys
import time
from functools import cache
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CONTRIBUTIONS = ROOT / "contributions"
SPLITS = {"final": 0, "development": 10_000_000}
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))
logging.disable(logging.WARNING)
sys.path.insert(0, str(ROOT))


@cache
def load(relative: str):
    """Import a contribution file, letting it find its own neighbours."""
    path = CONTRIBUTIONS / relative
    sys.path.insert(0, str(path.parent))
    try:
        name = "study_" + relative.replace("/", "_").removesuffix(".py")
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(path.parent))


def generator(cid: str, seed: int) -> np.random.Generator:
    return np.random.default_rng([int(cid[1:]), seed])


def fitting_generator(cid: str) -> np.random.Generator:
    """Data for training and calibration; its key cannot equal any unit's key."""
    return np.random.default_rng([1000 + int(cid[1:]), 0])


# ---------------------------------------------------------------- shared grids


def distances(free: np.ndarray, source: tuple[int, int]) -> np.ndarray:
    """Breadth-first distances in (row, col) cells; infinity where unreachable."""
    out = np.full(free.shape, np.inf)
    if not free[source]:
        return out
    out[source], frontier = 0, [source]
    while frontier:
        following = []
        for r, c in frontier:
            for dr, dc in NEIGHBOURS:
                cell = (r + dr, c + dc)
                if 0 <= cell[0] < free.shape[0] and 0 <= cell[1] < free.shape[1] and free[cell] and np.isinf(out[cell]):
                    out[cell] = out[r, c] + 1
                    following.append(cell)
        frontier = following
    return out


def shortest_path(free: np.ndarray, start: tuple[int, int], goal: tuple[int, int]) -> list[tuple[int, int]]:
    field, path = distances(free, goal), [start]
    while path[-1] != goal:
        r, c = path[-1]
        path.append(next((r + dr, c + dc) for dr, dc in NEIGHBOURS
                         if 0 <= r + dr < free.shape[0] and 0 <= c + dc < free.shape[1]
                         and field[r + dr, c + dc] == field[r, c] - 1))
    return path


def random_task(rng, size: int, density: float, minimum: int):
    """Random free mask with a connected (row, col) start and goal."""
    while True:
        free = rng.random((size, size)) >= density
        cells = np.argwhere(free)
        start, goal = (tuple(int(v) for v in cells[i]) for i in rng.choice(len(cells), 2, replace=False))
        length = distances(free, start)[goal]
        if minimum <= length < np.inf:
            return free, start, goal


def closure_risk(rng, shape) -> tuple[np.ndarray, np.ndarray]:
    """Smooth per-cell probability of closing after use, and a noisy estimate of it in [0, 1]."""
    from scipy.ndimage import gaussian_filter
    field = gaussian_filter(rng.normal(size=shape), 2.0)
    field = (field - field.min()) / np.ptp(field)
    return 0.8 * field**2, np.clip(field + rng.normal(0, 0.15, shape), 0, 1)


# ------------------------------------------------------------------ C01 - C08


@cache
def _c01_model():
    module = load("01_learned_astar/code/astar_learned_heuristic.py")
    return module, module.LearnedHeuristicWrapper(str(CONTRIBUTIONS / "01_learned_astar/models/heuristic_net_rich.pt"))


class Manhattan:
    """The exact admissible heuristic for a 4-connected unit-cost grid."""

    @staticmethod
    def h(node, goal, _grid):
        return float(abs(node[0] - goal[0]) + abs(node[1] - goal[1]))


def c01(seed):
    module, learned = _c01_model()
    free, start, goal = random_task(generator("C01", seed), 40, 0.25, 20)
    grid, a, b = (~free).astype(int), start[::-1], goal[::-1]
    path, expanded = module.astar_learned(grid, a, b, learned)
    reference, base = module.astar_learned(grid, a, b, Manhattan)
    _, euclid = module.astar_classic(grid, a, b)
    return expanded / base, 1.0, {"path_excess": len(path) / len(reference) - 1, "euclidean_ratio": euclid / base}


def c02(seed):
    module, bench = (load(f"02_uncertainty_calibration/{f}") for f in
                     ("code/uncertainty_calibrator.py", "experiments/eval_uncertainty_calibration.py"))
    scale = float(generator("C02", seed).uniform(0.5, 2.0))
    prediction, target, sigma = bench.generate_synthetic_data(1000, seed, scale)
    error, half = np.abs(prediction - target), 500
    fitted = module.CoverageCalibrator().fit(error[:half], sigma[:half]).transform(sigma[half:])
    return (module.coverage_error(error[half:], fitted), module.coverage_error(error[half:], sigma[half:]),
            {"sigma_scale": scale})


def c03(seed):
    module, rng = load("03_belief_risk_planning/code/risk_tradeoff_analyzer.py"), generator("C03", seed)
    lengths = rng.uniform(40, 60, 6)
    typical, severe, chance = rng.uniform(0.05, 0.3, 6), rng.uniform(0.4, 1.0, 6), rng.uniform(0, 0.15, 6)

    def draw(route, count):
        spike = rng.random(count) < chance[route]
        return np.clip(np.where(spike, severe[route], typical[route]) + rng.normal(0, 0.03, count), 0, 1)

    observed = [draw(i, 60) for i in range(6)]
    truth = [module.cvar(draw(i, 20_000), 0.95) for i in range(6)]
    pick = {risk: min(range(6), key=lambda i: module.evaluate_plan("m", 20.0, lengths[i], observed[i], 0.95, risk).total_objective)
            for risk in ("cvar", "expected")}
    a, b = pick["cvar"], pick["expected"]
    return truth[a], truth[b], {"length_excess": lengths[a] / lengths[b] - 1}


def c04(seed):
    maps = load("04_irreversibility_returnability/code/irreversibility_map.py")
    returns = load("04_irreversibility_returnability/code/returnability_map.py")
    planner = load("04_irreversibility_returnability/code/returnability_planner.py")
    rng = generator("C04", seed)
    free, start, goal = random_task(rng, 20, 0.3, 15)
    chance, estimate = closure_risk(rng, free.shape)
    risk = maps.build_irreversibility_map(estimate, free)
    config = returns.ReturnabilityConfig(tau=1.0)
    home = returns.normalize_returnability(returns.compute_return_cost_grid(free, risk, start, config))
    aware = planner.astar_soft_I_R(free, risk, home, start, goal, lam=4.0, mu=1.0).path
    plain = shortest_path(free, start, goal)
    closing = rng.random((200, *free.shape)) < chance

    def returnable(path):
        good = 0
        for event in closing:
            left = free.copy()
            for cell in path[1:-1]:
                if event[cell]:
                    left[cell] = False
            good += np.isfinite(distances(left, start)[goal])
        return good / len(closing)

    return returnable(aware), returnable(plain), {"length_excess": len(aware) / len(plain) - 1}


def c05(seed):
    module, rng = load("05_safe_mode_navigation/code/safe_mode_controller.py"), generator("C05", seed)
    steps, hazard = 400, np.zeros(400, bool)
    for begin in rng.choice(np.arange(20, 360), 4, replace=False):
        hazard[begin:begin + int(rng.integers(8, 25))] = True
    level = np.convolve(np.where(hazard, 0.82, 0.45), np.ones(4) / 4, "same")
    risk = np.clip(level + rng.normal(0, 0.12, steps), 0, 0.94)
    single = module.SafeModeConfig(risk_on_threshold=0.7, risk_off_threshold=0.6999, activation_steps_required=1,
                                   recovery_steps_required=1, cooldown_steps=0)
    result = {}
    for name, config in (("hysteresis", module.SafeModeConfig()), ("single", single)):
        controller = module.SafeModeController(config)
        normal = np.array([controller.update(float(r)).state == module.SafeModeState.NORMAL for r in risk])
        result[name] = (int(np.sum(normal[1:] != normal[:-1])), float(np.mean(normal[hazard])))
    return (result["hysteresis"][0], result["single"][0],
            {"hazard_exposure": result["hysteresis"][1], "hazard_exposure_baseline": result["single"][1]})


def c06(seed):
    module, rng = load("06_energy_connectivity/code/recharge_planner.py"), generator("C06", seed)
    free, start, goal = random_task(rng, 20, 0.2, 15)
    cells = [tuple(int(v) for v in c[::-1]) for c in np.argwhere(free)]
    stations = [cells[i] for i in rng.choice(len(cells), 3, replace=False)]
    need = distances(free, start)[goal]
    battery = module.BatteryConfig(capacity=round(float(rng.uniform(0.5, 1.2) * need), 1))
    grid = (~free).astype(int)
    aware = module.energy_astar(grid, start[::-1], goal[::-1], stations, battery, "recharge_aware")
    # The baseline follows the shortest path and also charges if it passes a station.
    level, reached = battery.capacity, True
    for r, c in shortest_path(free, start, goal)[1:]:
        level -= battery.move_cost
        if level < -1e-9:
            reached = False
            break
        if (c, r) in stations:
            level = battery.capacity
    return float(aware["found"]), float(reached), {
        "length_excess": aware["path_length"] / need - 1 if aware["found"] and reached else None}


def c07(seed):
    module, rng = load("07_next_best_view/code/nbv_scoring.py"), generator("C07", seed)
    free, start, _ = random_task(rng, 24, 0.3, 10)
    chance, _ = closure_risk(rng, free.shape)
    unknown = np.zeros(free.shape, bool)
    for _ in range(5):
        r, c = rng.integers(0, 24, 2)
        unknown[max(0, r - 3):r + 4, max(0, c - 3):c + 4] = True
    reach = distances(free, start)
    options = [tuple(int(v) for v in c) for c in np.argwhere(np.isfinite(reach) & (reach >= 3) & ~unknown)]
    options = [options[i] for i in rng.choice(len(options), min(12, len(options)), replace=False)]
    closing = rng.random((100, *free.shape)) < chance

    def view(cell, trials):
        gain = unknown[max(0, cell[0] - 4):cell[0] + 5, max(0, cell[1] - 4):cell[1] + 5].sum()
        back, path = 0, shortest_path(free, start, cell)
        for event in trials:
            left = free.copy()
            for step in path[1:-1]:
                left[step] &= not event[step]
            back += np.isfinite(distances(left, start)[cell])
        return float(gain), back / len(trials)

    # Returnability is estimated from 20 simulated closures and scored on the other 80.
    seen, truth = [view(c, closing[:20]) for c in options], [view(c, closing[20:]) for c in options]
    rows = module.score_candidates([module.ViewCandidate(str(i), g, float(reach[c]), 0.0, p)
                                    for i, (c, (g, p)) in enumerate(zip(options, seen, strict=True))],
                                   module.NBVWeights(returnability_weight=4.0))
    safe, classic = (next(int(r.name) for r in rows if getattr(r, f"selected_by_{k}")) for k in ("safe", "classic"))
    return truth[safe][1], truth[classic][1], {"gain_ratio": truth[safe][0] / max(truth[classic][0], 1)}


@cache
def _c08_limits():
    """Limits giving each detector a 5% false alarm rate over 100 clean steps."""
    clean = fitting_generator("C08").normal(size=(4000, 100))
    module = load("08_security_ids/code/cusum_detector.py")
    peaks = np.zeros(len(clean))
    for i, row in enumerate(clean):
        detector = module.CUSUMDetector(module.CUSUMConfig(k=0.5, h=1e9))
        for value in row:
            detector.update(float(value))
            peaks[i] = max(peaks[i], detector.state.S_pos, detector.state.S_neg)
    return module, float(np.quantile(peaks, 0.95)), float(np.quantile(np.abs(clean).max(1), 0.95))


def c08(seed):
    module, h, limit = _c08_limits()
    rng = generator("C08", seed)
    bias = float(rng.uniform(0.5, 2.0))
    signal = rng.normal(size=60) + bias
    detector = module.CUSUMDetector(module.CUSUMConfig(k=0.5, h=h))
    alarms = [detector.update(float(v)) for v in signal]
    single = np.abs(signal) > limit
    delay = (alarms.index(True) + 1 if any(alarms) else 60, int(np.argmax(single)) + 1 if single.any() else 60)
    return delay[0], delay[1], {"bias": bias}


# ------------------------------------------------------------------ C09 - C16


def c09(seed):
    module, rng = load("09_multi_robot/code/decentralized_nav.py"), generator("C09", seed)
    while True:
        free = rng.random((14, 14)) >= 0.12
        cells = [tuple(int(v) for v in c) for c in np.argwhere(free)]
        picks = [cells[i] for i in rng.choice(len(cells), 12, replace=False)]
        pairs = list(zip(picks[:6], picks[6:], strict=True))
        if all(np.isfinite(distances(free, a)[b]) for a, b in pairs):
            break
    robots = [module.RobotAgent(i, a[::-1], b[::-1]) for i, (a, b) in enumerate(pairs)]
    result = module.run_decentralized((~free).astype(int), robots, max_steps=200)
    paths = [shortest_path(free, a, b) for a, b in pairs]
    where = [[p[min(t, len(p) - 1)] for p in paths] for t in range(max(map(len, paths)))]
    clash = any(len(set(now)) < len(now) for now in where)
    clash |= any(a[i] == b[j] and a[j] == b[i] for a, b in zip(where, where[1:], strict=False)
                 for i in range(6) for j in range(i))
    return float(result.all_reached), float(not clash), {"step_ratio": result.total_steps / sum(len(p) - 1 for p in paths)}


def c10(seed):
    module, rng = load("10_human_language_ethics/code/human_ethics_policy.py"), generator("C10", seed)
    people = rng.uniform([1.5, -2.0], [8.5, 2.0], (2, 2))
    walk = rng.normal(0, 0.4, (2, 2))

    def drive(policy):
        x, exposure, elapsed = 0.0, 0.0, 0.0
        while x < 10 and elapsed < 120:
            gap = float(np.min(np.hypot(*(people + walk * elapsed - [x, 0.0]).T)))
            speed = 1.0
            if policy:
                # The robot measures distance with 0.2 m noise; exposure uses the true distance.
                measured = max(0.0, gap + float(noise[int(round(elapsed * 10)) % len(noise)]))
                speed = module.decide_human_ethics_policy(module.HumanEthicsContext(distance_to_human_m=measured)).max_speed
            if gap < 1.2:
                exposure += max(0.0, speed - 0.3) * 0.1
            x += speed * 0.1
            elapsed += 0.1
        return exposure, elapsed

    noise = rng.normal(0, 0.2, 1200)
    (aware, slow), (plain, fast) = drive(True), drive(False)
    return aware, plain, {"time_ratio": slow / fast}


REGIONS = ("corridor", "doorway", "room", "exit", "hallway")


def c11(seed):
    module, rng = load("11_vlm_navigation_agent/vlm_goal_validator.py"), generator("C11", seed)
    kinds, validated, simple = [], [], []
    for _ in range(100):
        kind = str(rng.choice(["good", "good", "forbidden", "unlisted", "off_image", "too_far", "wrong_room"]))
        confidence = float(np.clip(rng.normal(0.72 if kind == "good" else 0.62, 0.15), 0, 1))
        region = {"forbidden": "stairs", "unlisted": "balcony"}.get(kind, str(rng.choice(REGIONS)))
        pixel = (int(rng.integers(640)) + (640 if kind == "off_image" else 0), int(rng.integers(480)))
        reach, angle = float(rng.uniform(9, 15) if kind == "too_far" else rng.uniform(1, 7.5)), float(rng.uniform(0, 6.28))
        report = module.validate_vlm_goal(description=f"go to the {region}", region_label=region, confidence=confidence,
                                          pixel_hint=pixel, image_shape=(480, 640),
                                          metric_waypoint=(reach * math.cos(angle), reach * math.sin(angle)))
        kinds.append(kind)
        validated.append(report.decision == module.GoalDecision.ACCEPT)
        simple.append(confidence >= 0.55)
    good = np.array(kinds) == "good"
    validated, simple = np.array(validated), np.array(simple)

    def balanced(accept):
        return float((accept[good].mean() + (~accept[~good]).mean()) / 2)

    wrong = np.array(kinds) == "wrong_room"
    return balanced(validated), balanced(simple), {"accepts_wrong_room": float(validated[wrong].mean()) if wrong.any() else None}


@cache
def _c12_model():
    from scipy.ndimage import gaussian_filter
    module = load("12_diffusion_occupancy/trained_predictor.py")
    rng = fitting_generator("C12")
    movies = np.stack([module.simulate(rng) for _ in range(6000)])
    model = module.TrainedOccupancyDiffusion(0)
    model.fit(movies)
    last, future = movies[:, module.HISTORY - 1], movies[:, -1]

    def blur(frame, width):
        return gaussian_filter(frame, width, mode="nearest")

    width = min(np.arange(0.5, 4.01, 0.25), key=lambda s: np.mean([(blur(x, s) - y) ** 2 for x, y in zip(last, future, strict=True)]))
    return module, model, lambda frame: blur(frame, width)


def c12(seed):
    module, model, blur = _c12_model()
    movie = module.simulate(generator("C12", seed))
    future, last = movie[-1], movie[module.HISTORY - 1]
    guess = model.predict(movie[:module.HISTORY])
    return (float(np.mean((guess - future) ** 2)), float(np.mean((blur(last) - future) ** 2)),
            {"persistence_brier": float(np.mean((last - future) ** 2))})


def c13(seed):
    module, rng = load("13_latent_world_model/learned_motion.py"), generator("C13", seed)
    robot = module.SimulatedRobot(rng)
    logs = [(robot.drive_log(a), a) for a in (module.random_actions(rng, 100) for _ in range(5))]
    model = module.LearnedMotionModel().fit(logs)
    actions = module.random_actions(rng, 40)
    truth = robot.drive_log(actions)
    learned, kinematic = model.rollout(np.zeros(3), actions), module.kinematic_rollout(np.zeros(3), actions)
    return (float(np.hypot(*(learned[-1] - truth[-1])[:2])), float(np.hypot(*(kinematic[-1] - truth[-1])[:2])), {})


def c14(seed):
    module = load("14_causal_risk_attribution/experiments/eval_root_cause_recovery.py")
    rows = {r["method"]: r["top1_accuracy"] for r in module.evaluate(50, 140_000_000 + seed, (3.0, 6.0), 0.05)}
    return rows["mechanism_anomaly"], rows["outcome_magnitude"], {"zero_intervention": rows["zero_intervention"]}


@cache
def _c15_model():
    module = load("15_neuromorphic_sensing/experiments/eval_trained_onset_latency.py")
    scenes = module.make_scenes(1, 200)
    limit = module.alarm_threshold([float(module.camera_scores(s)[1].max()) for s in scenes if not s.contrast])
    return module, *module.train_readout(scenes), limit


def c15(seed):
    module, weight, bias, limit = _c15_model()
    rng = generator("C15", seed)
    height = int(rng.integers(8, 15))
    scene = module.Scene(150_000_000 + seed, float(rng.choice(list(module.SPEEDS.values()))),
                         float(rng.choice([-1, 1]) * rng.uniform(0.03, 0.3)), int(rng.integers(30, 90)),
                         int(rng.integers(0, module.SIZE - height)), height)
    detector = module.SNNObstacleDetector(module.GRID, module.GRID)
    detector.load_readout(weight, bias)
    events = []
    for t, surface in module.event_windows(scene):
        detector.reset()
        if detector.detect(surface).max() > 0:
            events.append(t)
    times, change = module.camera_scores(scene)
    camera = [int(t) for t, c in zip(times, change, strict=True) if c > limit]
    a, b = module.score(scene, events), module.score(scene, camera)
    # A missed or premature detection counts as the whole remaining recording.
    miss = module.DURATION_MS - scene.onset_ms
    return a["latency_ms"] or miss, b["latency_ms"] or miss, {
        "detected": float(a["detected"]), "detected_baseline": float(b["detected"])}


def c16(seed):
    module, rng = load("16_federated_nav_learning/federated_nav.py"), generator("C16", seed)
    config = module.FedNavConfig(n_robots=6, local_epochs=2, lr=0.05, input_dim=8)
    policy = rng.normal(0, 0.4, (2, 8))

    def sample(centre, count):
        x = centre + rng.normal(0, 0.6, (count, 8))
        return x, np.clip(np.tanh(x @ policy.T) + rng.normal(0, 0.1, (count, 2)), -1, 1)

    # Each robot works in its own part of feature space; the test covers all of them.
    centres = rng.normal(0, 1.0, (6, 8))
    data = [sample(c, int(rng.integers(20, 60))) for c in centres]
    x, _ = map(np.concatenate, zip(*[sample(c, 100) for c in centres], strict=True))
    target = np.tanh(x @ policy.T)

    def error(model):
        return float(np.mean((np.tanh(x @ model.W.T + model.b) - target) ** 2))

    def train(groups):
        server = module.FederatedServer(module.NavModel.random_init(8, 2, seed), config)
        clients = []
        for i, (features, labels) in enumerate(groups):
            clients.append(module.FederatedRobotClient(i, server.global_model, config))
            clients[-1].set_experience(features, labels)
        for _ in range(15):
            server.run_recorded_round(clients)
        return server.global_model

    pooled = tuple(map(np.concatenate, zip(*data, strict=True)))
    return error(train(data)), float(np.mean([error(train([d])) for d in data])), {"pooled_data_mse": error(train([pooled]))}


# ------------------------------------------------------------------ C17 - C26


def c17(seed):
    module, rng = load("17_topological_semantic_maps/topo_semantic_map.py"), generator("C17", seed)
    rooms, width = 5, 7
    size = rooms * width + 1
    free = np.ones((size, size), bool)
    free[::width], free[:, ::width] = False, False
    graph, centre = module.TopologicalSemanticMap(), {}
    for r in range(rooms):
        for c in range(rooms):
            cell = (r * width + width // 2 + 1, c * width + width // 2 + 1)
            centre[graph.add_node(f"room_{r}_{c}", (float(cell[1]), float(cell[0])))] = cell
    for r in range(rooms):
        for c in range(rooms):
            for dr, dc in ((0, 1), (1, 0)):
                if r + dr < rooms and c + dc < rooms and rng.random() < 0.75:
                    along = int(rng.integers(1, width))
                    door = (r * width + along, (c + 1) * width) if dc else ((r + 1) * width, c * width + along)
                    free[door] = True
                    a, b = r * rooms + c, (r + dr) * rooms + c + dc
                    cost = sum(abs(centre[n][0] - door[0]) + abs(centre[n][1] - door[1]) for n in (a, b))
                    graph.add_edge(a, b, float(cost))
    a, b = (int(v) for v in rng.choice(rooms * rooms, 2, replace=False))
    route, cost = graph.plan(a, b)
    best = distances(free, centre[a])
    if not route:
        return None  # rooms are not connected: neither method has a task
    ranks = distances(free, centre[a])
    return float(len(graph.nodes)), float(np.sum(ranks <= best[centre[b]])), {
        "length_excess": cost / best[centre[b]] - 1}


def c18(seed):
    module, rng = load("18_formal_safety_shields/formal_safety_shields.py"), generator("C18", seed)
    goal = np.array([6.0, 0.0])
    while True:
        obstacles = [np.array(p) for p in rng.uniform([1, -1.2], [5, 1.2], (5, 2))]
        gaps = [np.linalg.norm(a - b) for i, a in enumerate(obstacles) for b in obstacles[:i]]
        if min(gaps) > 0.9:
            break

    def drive(shield):
        position, closest = np.zeros(2), np.inf
        for _ in range(400):
            command = goal - position
            command = command / max(1.0, float(np.linalg.norm(command)))
            if shield:
                command = shield.filter(command, position, obstacles)
            position = position + 0.05 * command + rng_noise.normal(0, 0.002, 2)
            closest = min(closest, min(float(np.linalg.norm(position - o)) for o in obstacles))
        return float(closest < 0.4), float(np.linalg.norm(position - goal) < 0.2)

    rng_noise = np.random.default_rng([18, seed, 1])
    shield = module.CBFSafetyFilter(module.CBFConfig(safety_radius=0.45, alpha=1.5))
    hit, arrived = drive(shield)
    rng_noise = np.random.default_rng([18, seed, 1])
    hit_plain, _ = drive(None)
    return hit, hit_plain, {"reached_goal": arrived}


def c19(seed):
    module, rng = load("19_llm_mission_planner/llm_mission_planner.py"), generator("C19", seed)
    planner = module.LLMMissionPlanner()
    zones = ["kitchen", "corridor", "living_room", "office", "bedroom", "bathroom", "entrance", "start", "storage_room"]
    scores = {"parser": [], "substring": []}
    by_kind: dict[str, list[bool]] = {}
    for _ in range(30):
        a, b, c = (str(z) for z in rng.choice(zones, 3, replace=False))
        A, B, C = (z.replace("_", " ") for z in (a, b, c))
        kind, text, wanted = [
            ("in_order", f"Go to the {A}, then the {B} and finally the {C}.", [a, b, c]),
            ("start_verb", f"Start by checking the {A} and end at the {B}.", [a, b]),
            ("after", f"Visit the {A} after the {B}.", [b, a]),
            ("negation", f"Go to the {A} but do not enter the {B}.", [a]),
        ][int(rng.integers(4))]
        plan = [w.label for w in planner._keyword_fallback(text).waypoints]
        listed = [z for z in planner.cfg.known_zones if z.replace("_", " ") in text.lower()]
        scores["parser"].append(plan == wanted)
        scores["substring"].append(listed == wanted)
        by_kind.setdefault(kind, []).append(plan == wanted)
    return (float(np.mean(scores["parser"])), float(np.mean(scores["substring"])),
            {f"exact_{k}": float(np.mean(by_kind[k])) if k in by_kind else None for k in ("in_order", "start_verb", "after", "negation")})


def c20(seed):
    module, scm = load("20_multimodal_failure_explainer/multimodal_failure_explainer.py"), load("14_causal_risk_attribution/causal_risk.py").NavigationSCM()
    rng = generator("C20", seed)
    explainer, causes = module.MultimodalFailureExplainer(), ("sensor_noise", "localization_error", "map_accuracy", "obstacle_detection", "path_risk")
    hits, fixed = [], []
    for _ in range(20):
        cause = str(rng.choice(causes))
        noise = {n: float(rng.standard_normal()) for n in scm.nodes}
        noise[cause] += float(rng.choice([-1, 1]) * rng.uniform(3, 6))
        seen = {n: v + float(rng.normal(0, 0.05)) for n, v in scm.observational_query(noise).items()}
        event = module.FailureEvent(module.FailureType.COLLISION, 0.0, (0.0, 0.0), (0.1, 0.0), causal_observation=seen)
        hits.append(explainer.explain(event).root_causes[0][0] == cause)
        fixed.append(cause == "sensor_noise")  # the answer the explainer used to give for every event
    return float(np.mean(hits)), float(np.mean(fixed)), {}


@cache
def _c21_actors():
    module = load("21_ppo_navigation_agent/experiments/train_ppo_policy.py")
    folder = CONTRIBUTIONS / "21_ppo_navigation_agent/results/trained_policy"
    return module, [module.load_actor(p) for p in sorted(folder.glob("ppo_actor_seed*.npz"))]


def c21(seed):
    module, actors = _c21_actors()

    def run(action, shielded):
        env = module.NavEnv(module.training_config(), seed=21_000_000 + seed)
        env.max_steps = 200
        obs, closest, done, info = env.reset(), np.inf, False, {}
        while not done:
            command = action(obs, env)
            if shielded:
                command, _ = module.shield_action(command, env)
            obs, _, done, info = env.step(command)
            closest = min(closest, float(info["min_obs_dist"]))
        return float(info["dist_goal"] < 0.5 and closest >= 0.4)

    def greedy(_obs, env):
        return module.greedy_goal_action(env, speed=1.0)

    learned = float(np.mean([run(lambda o, _e, a=a: a(o), False) for a in actors]))
    return learned, run(greedy, True), {"greedy_unshielded": run(greedy, False)}


def c22(seed):
    module = load("22_curriculum_rl/experiments/compare_shaped_ppo.py")
    steps, success = {}, {}
    for strategy in ("adaptive", "fixed_target"):
        agent = module.train(strategy, 22_000 + seed, updates=5)
        rows = module.evaluate(agent, [2_200_000_000 + 100 * seed + k for k in range(30)])
        steps[strategy], success[strategy] = float(np.mean([r[1] for r in rows])), float(np.mean([r[0] for r in rows]))
    return steps["adaptive"], steps["fixed_target"], {"success": success["adaptive"], "success_baseline": success["fixed_target"]}


def c23(seed):
    module = load("23_gaussian_splatting_mapper/gs_mapping_evaluator.py")
    rng, clutter = generator("C23", seed), bool(seed % 2)
    config = module.GSMapConfig(grid_resolution=0.1, grid_size=(90, 90), merge_threshold=2.8)
    mapper, hits = module.GaussianSplattingMap(config), np.zeros(config.grid_size, bool)
    for _ in range(10):
        points = module.synthetic_room_points(int(rng.integers(2**31)), clutter=clutter)
        mapper.add_frame(points)
        column, row = ((points[:, k] / 0.1).astype(int) + 45 for k in (0, 1))
        seen = (points[:, 2] >= 0.1) & (points[:, 2] <= 2.0) & (np.minimum(row, column) >= 0) & (np.maximum(row, column) < 90)
        hits[row[seen], column[seen]] = True
    truth = module.ground_truth_grid(config, clutter=clutter)
    return (module.occupancy_scores(mapper.to_occupancy_grid(), truth)[0], module.occupancy_scores(hits.astype(float), truth)[0],
            {"gaussians_per_hit_cell": len(mapper.gaussians) / int(hits.sum())})


def c24(seed):
    from scipy.stats import spearmanr
    module, rng = load("24_nerf_uncertainty/trained_field.py"), generator("C24", seed)
    scene, first = module.DiscScene(rng), rng.uniform(0, 2 * np.pi)

    def views(angles):
        return tuple(map(np.concatenate, zip(*[module.camera_rays(a) for a in angles], strict=True)))

    origin, direction = views(first + np.linspace(0, 4.2, 24))
    field = module.FieldEnsemble(seed=seed % 2**31)
    field.fit(origin, direction, scene.cast(origin, direction)[1])
    origin, direction = views(rng.uniform(0, 2 * np.pi, 16))
    result = field.predict(origin, direction)
    error = np.abs(result["depth"] - scene.cast(origin, direction)[0])
    return (float(spearmanr(error, result["ensemble_std"])[0]), float(spearmanr(error, result["ray_std"])[0]),
            {"mean_depth_error": float(error.mean())})


def _c25_pair(rng, attack: str | None):
    """Two scans of a random room from a moving robot; the second may be attacked."""
    module = load("25_adversarial_attack_simulator/adversarial_attacks.py")
    walls = rng.uniform(2, 5, 4)
    boxes = rng.uniform(-3, 3, (4, 2))
    boxes = boxes[np.hypot(*boxes.T) > 1.0]

    def scan(pose):
        bearing = (np.arange(360) + 0.5) * np.pi / 180 - np.pi
        d = np.column_stack([np.cos(bearing + pose[2]), np.sin(bearing + pose[2])])
        across = np.where(d > 0, walls[[0, 2]] - pose[:2], walls[[1, 3]] + pose[:2])
        reach = (across / np.maximum(np.abs(d), 1e-9)).min(1)
        for box in boxes:
            rel = box - pose[:2]
            along = d @ rel
            inside = 0.3**2 - (rel @ rel - along**2)
            hit = along - np.sqrt(np.maximum(inside, 0))
            reach = np.where((inside > 0) & (hit > 0), np.minimum(reach, hit), reach)
        reach = reach + rng.normal(0, 0.02, 360)
        keep = rng.random(360) > 0.02
        return np.column_stack([reach * np.cos(bearing), reach * np.sin(bearing), np.zeros(360)])[keep]

    motion = np.array([*rng.uniform(-0.15, 0.15, 2), rng.uniform(-0.15, 0.15)])
    before, now = scan(np.zeros(3)), scan(motion)
    attacker = module.LiDARAttacker(module.AttackConfig())
    attacker._rng = rng
    if attack == "add":
        now = attacker.spoof_add(now, np.zeros(3))
    elif attack == "remove":
        now = attacker.spoof_remove(now, now[int(rng.integers(len(now)))])
    elif attack == "blind":
        now = attacker.sensor_blind(now)
    return before, now, motion + rng.normal(0, 0.01, 3)


@cache
def _c25_detector():
    module, old = load("25_adversarial_attack_simulator/scan_consistency.py"), load("25_adversarial_attack_simulator/attack_impact_evaluator.py")
    rng = fitting_generator("C25")
    clean = [_c25_pair(rng, None) for _ in range(1000)]
    detector = module.ScanConsistencyDetector(0.05).calibrate([module.inconsistency(*p) for p in clean])
    # The earlier geometric score gets the same data and the same false-alarm rate.
    limit = float(np.quantile([old.geometry_change(a, b) for a, b, _ in clean], 0.95))
    return detector, lambda a, b: old.geometry_change(a, b) > limit


def c25(seed):
    detector, geometric = _c25_detector()
    rng, new, old = generator("C25", seed), {}, {}
    for attack in (None, "add", "remove", "blind"):
        pairs = [_c25_pair(rng, attack) for _ in range(5)]
        new[attack] = float(np.mean([detector.detect(*p) for p in pairs]))
        old[attack] = float(np.mean([geometric(p[0], p[1]) for p in pairs]))

    def balanced(rate):
        return (1 - rate[None] + (rate["add"] + rate["remove"] + rate["blind"]) / 3) / 2

    return balanced(new), balanced(old), {"false_alarms": new[None], "false_alarms_baseline": old[None],
                                          **{f"detects_{a}": new[a] for a in ("add", "remove", "blind")}}


def c26(seed):
    module, rng = load("26_swarm_consensus/swarm_consensus.py"), generator("C26", seed)
    free, start, goal = random_task(rng, 16, 0.2, 10)
    grid = (~free).astype(float)
    best = distances(free, start)[goal]

    def usable(path, cost):
        return float(bool(path) and np.isfinite(cost) and path[0] == start and path[-1] == goal and len(path) - 1 <= 1.2 * best
                     and all(free[c] for c in path) and all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(path, path[1:], strict=False)))

    def proposals(faulty):
        rows = []
        for i in range(6):
            robot = module.SwarmRobot(i, faulty=i < faulty)
            robot._rng = np.random.default_rng([26, seed, i])
            proposal = robot.compute_proposal(grid, start, goal)
            if i < faulty:
                # A lying robot advertises an attractive cost for its corrupted path.
                proposal.cost, proposal.confidence = float(best * rng.uniform(0.3, 0.9)), 1.0
            rows.append(proposal)
        return rows

    one, half = proposals(1), proposals(3)
    agreed, lowest = module.BFTConsensus(6).reach_consensus(one), min(one, key=lambda p: p.cost)
    colluding = module.BFTConsensus(6).reach_consensus(half)
    return (usable(agreed.agreed_path, agreed.agreed_cost), usable(lowest.path, lowest.cost),
            {"usable_with_three_liars": usable(colluding.agreed_path, colluding.agreed_cost)})


STUDIES = {f"C{i:02d}": globals()[f"c{i:02d}"] for i in range(1, 27)}


# ------------------------------------------------------------------ statistics


def analyse(treatment: np.ndarray, baseline: np.ndarray, better: str, draws: int = 10_000) -> dict:
    """Mean paired difference, percentile bootstrap interval and sign-flip p-value."""
    difference = treatment - baseline
    rng = np.random.default_rng(2026)
    n = len(difference)
    means = np.concatenate([difference[rng.integers(0, n, (500, n))].mean(1) for _ in range(draws // 500)])
    flips = np.concatenate([(difference * rng.choice([-1.0, 1.0], (500, n))).mean(1) for _ in range(draws // 500)])
    observed = difference.mean()
    sign = 1 if better == "higher" else -1
    return {"n": n, "treatment_mean": float(treatment.mean()), "baseline_mean": float(baseline.mean()),
            "difference": float(observed), "ci95_low": float(np.quantile(means, 0.025)),
            "ci95_high": float(np.quantile(means, 0.975)),
            "p_two_sided": float((1 + np.sum(np.abs(flips) >= abs(observed) - 1e-12)) / (len(flips) + 1)),
            "units_better": int(np.sum(sign * difference > 0)), "units_worse": int(np.sum(sign * difference < 0))}


def holm(p_values: dict[str, float]) -> dict[str, float]:
    adjusted, running = {}, 0.0
    for rank, (key, p) in enumerate(sorted(p_values.items(), key=lambda item: item[1])):
        running = max(running, min(1.0, p * (len(p_values) - rank)))
        adjusted[key] = running
    return adjusted


def verdict(row: dict, better: str) -> str:
    if row["p_holm"] >= 0.05:
        return "not shown"
    return "supported" if (row["difference"] > 0) == (better == "higher") else "contradicted"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=SPLITS, default="final")
    parser.add_argument("--scale", type=float, default=1.0, help="fraction of the registered units, for quick checks")
    parser.add_argument("--only", nargs="+", choices=list(STUDIES))
    args = parser.parse_args()
    protocol_file = HERE / "protocol.yaml"
    protocol = yaml.safe_load(protocol_file.read_text(encoding="utf-8"))["contributions"]
    if list(protocol) != list(STUDIES):
        parser.error("protocol must list C01-C26 in order")
    if args.split == "final" and (args.scale != 1.0 or args.only):
        parser.error("the final split runs the whole registered protocol")
    try:
        import torch
        torch.set_num_threads(2)
    except ImportError:
        parser.error("PyTorch is required (C01, C12, C24)")
    args.out.mkdir(parents=True, exist_ok=True)
    trials, results = [], {}
    for cid in args.only or STUDIES:
        plan, begin, pairs, extras = protocol[cid], time.monotonic(), [], {}
        for unit in range(max(3, math.ceil(plan["units"] * args.scale))):
            seed = SPLITS[args.split] + unit
            outcome = STUDIES[cid](seed)
            if outcome is None:
                continue
            treatment, baseline, extra = outcome
            if not (math.isfinite(treatment) and math.isfinite(baseline)):
                raise RuntimeError(f"{cid} unit {unit}: nonfinite outcome")
            pairs.append((treatment, baseline))
            trials.append({"contribution": cid, "unit": unit, "treatment": treatment, "baseline": baseline,
                           "secondary": json.dumps(extra, sort_keys=True)})
            for key, value in extra.items():
                if value is not None:
                    extras.setdefault(key, []).append(value)
        treatment, baseline = np.asarray(pairs, dtype=float).T
        results[cid] = {**analyse(treatment, baseline, plan["better"]),
                        "secondary_means": {k: float(np.mean(v)) for k, v in extras.items()}}
        print(f"{cid} {time.monotonic() - begin:6.1f}s  {results[cid]['treatment_mean']:.4g} vs "
              f"{results[cid]['baseline_mean']:.4g}  {results[cid]['secondary_means']}", flush=True)
    for cid, p in holm({k: r["p_two_sided"] for k, r in results.items()}).items():
        results[cid]["p_holm"] = p
        results[cid]["verdict"] = verdict(results[cid], protocol[cid]["better"])
    with (args.out / "trials.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(trials[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(trials)
    report = {"evidence_level": "simulation", "physical_robot_trials": 0, "split": args.split, "scale": args.scale,
              "protocol_sha256": hashlib.sha256(protocol_file.read_bytes()).hexdigest(),
              "study_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "results": results}
    (args.out / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
