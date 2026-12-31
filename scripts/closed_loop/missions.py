"""Nineteen drives in Gazebo in which a contribution's own code decides what its robot does.

Every function builds one scene from its seed and drives it with the
contribution (``use=True``) or with the plain alternative named in its text.
The scene, the faults and the robot are the same in both. ``done`` says whether
the job was finished; the text of each mission defines the job.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from collections import deque

import numpy as np
from sim import DT, ROOT, SPEED, TOUCH, Arena, Shape, follow, steer, wall, wrap

LIDAR = {"scan": {"update_rate": 10, "lidar/scan/horizontal/samples": 360}}
sys.path.insert(0, str(ROOT))


def load(relative: str):
    path = ROOT / "contributions" / relative
    name = "closed_loop_" + relative.replace("/", "_").removesuffix(".py")
    if name not in sys.modules:
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location(name, path)
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


def untouched(robot) -> bool:
    return robot.closest > TOUCH


def at(robot, point, near=0.25) -> bool:
    return math.dist(robot.true[:2], point) < near


def ahead(points, half_width=0.27) -> float:
    """Distance to the nearest lidar hit in the robot's lane."""
    lane = points[(points[:, 0] > 0.2) & (np.abs(points[:, 1]) < half_width)]
    return float(lane[:, 0].min()) if len(lane) else 9.0


def clusters(points, gap=0.25) -> list[np.ndarray]:
    """Split a scan into runs of neighbouring hits."""
    if not len(points):
        return []
    cut = np.flatnonzero(np.hypot(*np.diff(points, axis=0).T) > gap) + 1
    groups = np.split(points, cut)
    if len(groups) > 1 and math.dist(groups[0][0], groups[-1][-1]) < gap:
        groups[0] = np.vstack([groups.pop(), groups[0]])
    return groups


def random_grid(rng, height, width, density, least, extra=0):
    """Free cells, a start and a goal at least ``least`` steps apart, plus more free cells."""
    while True:
        free = rng.random((height, width)) >= density
        cells = [tuple(int(v) for v in c) for c in np.argwhere(free)]
        start = cells[int(rng.integers(len(cells)))]
        reach = distances(free, start)
        far = [c for c in cells if least <= reach[c] < np.inf]
        near = [c for c in cells if 0 < reach[c] < np.inf]
        if far and len(near) > extra:
            goal = far[int(rng.integers(len(far)))]
            others = [near[i] for i in rng.permutation(len(near)) if near[i] != goal][:extra]
            if len(others) == extra:
                return free, start, goal, others


def distances(free, start):
    reach, queue = np.full(free.shape, np.inf), deque([start])
    reach[start] = 0
    while queue:
        r, c = queue.popleft()
        for near in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= near[0] < free.shape[0] and 0 <= near[1] < free.shape[1] and free[near] and reach[near] == np.inf:
                reach[near] = reach[r, c] + 1
                queue.append(near)
    return reach


def shortest(free, start, goal):
    reach, path = distances(free, start), [goal]
    if not np.isfinite(reach[goal]):
        return []
    while path[-1] != start:
        r, c = path[-1]
        path.append(
            next(
                n
                for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                if 0 <= n[0] < free.shape[0] and 0 <= n[1] < free.shape[1] and reach[n] == reach[r, c] - 1
            )
        )
    return path[::-1]


def blocks(free, cell):
    """The blocked cells of a grid as boxes, and the walls around it."""
    height, width = free.shape
    boxes = [Shape(c * cell, r * cell, (cell * 0.85, cell * 0.85)) for r, c in np.argwhere(~free)]
    x1, y1, x2, y2 = -0.7 * cell, -0.7 * cell, (width - 0.3) * cell, (height - 0.3) * cell
    return boxes + [wall(x1, y1, x2, y1), wall(x2, y1, x2, y2), wall(x2, y2, x1, y2), wall(x1, y2, x1, y1)]


def c05(seed, use):
    """A person crosses the robot's lane. Risk comes from the lidar; the C05 state machine sets the speed.
    Plain: full speed. Job: arrive without touching anybody."""
    rng = np.random.default_rng([5, seed])
    module = load("05_safe_mode_navigation/code/safe_mode_controller.py")
    control, goal = module.SafeModeController(), (5.0, 0.0)
    cross, pace, side = rng.uniform(1.8, 3.4), rng.uniform(0.35, 0.6), rng.choice([-1, 1])
    meet = cross / SPEED + rng.uniform(-0.6, 0.6)  # when both would be at the crossing
    person = Shape(cross, side * 3, 0.2, height=1.2, moving=True)

    def walk(now):
        person.y = float(side * np.clip((meet - now) * pace, -3, 3))

    walk(0.0)
    modes = set()
    with Arena([("C05", 0, 0, 0)], [person], sensors=LIDAR) as arena:
        robot = arena.robots[0]

        def speed():
            if not use:
                return SPEED
            points = robot.scan()
            front = points[(points[:, 0] > 0) & (np.abs(points[:, 1]) < 0.8)]
            gap = float(np.hypot(*front.T).min()) if len(front) else 9.0
            state = control.update(float(np.clip(1.3 - gap / 2, 0, 1)))
            modes.add(state.state.value)
            return SPEED * state.speed_scale

        arrived = follow(arena, robot, [goal], speed=speed, move=walk, limit=60)
        return {
            "done": arrived and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "modes": sorted(modes),
        }


def c06(seed, use):
    """The battery may not last to the goal. C06 plans a route with a charging stop.
    Plain: the shortest route, charging only where it happens to pass a station. Job: reach the goal.
    The battery is a model: one unit for every 0.8 m that the robot really drives."""
    rng, cell = np.random.default_rng([6, seed]), 0.8
    module = load("06_energy_connectivity/code/recharge_planner.py")
    while True:  # scenes in which a route with charging stops exists
        free, start, goal, stations = random_grid(rng, 8, 10, 0.12, 9, extra=2)
        capacity = round(float(rng.uniform(0.5, 1.0) * distances(free, start)[goal]), 1)
        battery = module.BatteryConfig(capacity=capacity * 0.95)  # keep a small reserve for steering
        turned = (~free).astype(int), start[::-1], goal[::-1], [s[::-1] for s in stations]
        plan = module.energy_astar(*turned, battery, "recharge_aware")
        if plan["found"]:
            break
    route = [(int(y), int(x)) for x, y in plan["path"]] if use else shortest(free, start, goal)
    level, spent, charges = capacity, 0.0, 0
    with Arena([("C06", start[1] * cell, start[0] * cell, 0)], blocks(free, cell)) as arena:
        robot = arena.robots[0]

        def used():
            return (robot.distance - spent) / cell

        for r, c in route[1:]:
            if not follow(arena, robot, [(c * cell, r * cell)], stop=lambda: used() > level):
                break
            if (r, c) in stations:
                spent, charges = robot.distance, charges + 1
        return {
            "done": at(robot, (goal[1] * cell, goal[0] * cell)) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "charges": charges,
            "driven_m": robot.distance,
        }


def c08(seed, use):
    """An attacker bends the wheel odometry in a corridor. The C08 CUSUM detector compares wheels with the gyro
    and, after an alarm, steers by the gyro. Plain: trusts the wheels. Job: reach the end without touching a wall."""
    rng = np.random.default_rng([8, seed])
    module = load("08_security_ids/code/cusum_detector.py")
    detector = module.CUSUMDetector(module.CUSUMConfig(k=0.5, h=8.0))
    begin, bias = rng.uniform(2, 6), rng.choice([-1, 1]) * rng.uniform(0.03, 0.1)
    noise, goal = 0.02, (6.0, 0.0)
    walls = [wall(-1, side * 0.85, 7, side * 0.85) for side in (-1, 1)]
    with Arena([("C08", 0, 0, 0)], walls) as arena:
        robot = arena.robots[0]
        wheels, gyro, last, alarm = np.zeros(3), np.zeros(3), robot.odometry, None
        while arena.time < 40:
            believed = gyro if alarm else wheels
            if math.dist(believed[:2], goal) < 0.08:
                break
            robot.drive(*steer(believed, goal))
            arena.step()
            step = math.dist(robot.odometry[:2], last[:2])
            turn = wrap(robot.odometry[2] - last[2]) + (bias * DT if arena.time > begin else 0.0)
            rate = robot.yaw_rate + rng.normal(0, noise)
            last = robot.odometry
            for belief, change in ((wheels, turn), (gyro, rate * DT)):
                belief[2] += change
                belief[:2] += step * np.array([math.cos(belief[2]), math.sin(belief[2])])
            if use and alarm is None and detector.update((turn / DT - rate) / noise):
                alarm = arena.time
        robot.drive(0, 0)
        return {
            "done": at(robot, goal, 0.35) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "off_lane_m": abs(robot.true[1]),
            "alarm_delay_s": alarm - begin if alarm else None,
        }


def c09(seed, use):
    """Four robots cross the same room. C09 lets every robot plan alone and yield by priority.
    Plain: every robot follows its own shortest route. Job: all four arrive and nothing touches."""
    rng, cell, size = np.random.default_rng([9, seed]), 0.8, 7
    module = load("09_multi_robot/code/decentralized_nav.py")
    while True:
        free = rng.random((size, size)) >= 0.1
        rows, columns = rng.choice(np.arange(1, size - 1), (2, 2), replace=True)
        starts = [(int(rows[0]), 0), (int(rows[1]), size - 1), (0, int(columns[0])), (size - 1, int(columns[1]))]
        goals = [(int(rows[0]), size - 1), (int(rows[1]), 0), (size - 1, int(columns[0])), (0, int(columns[1]))]
        if not all(free[c] for c in starts + goals) or len({*starts, *goals}) < 8:
            continue
        agents = [module.RobotAgent(i, s[::-1], g[::-1]) for i, (s, g) in enumerate(zip(starts, goals, strict=True))]
        trace: list = []
        if module.run_decentralized((~free).astype(int), agents, max_steps=80, trace=trace).all_reached:
            break
    if use:
        plan = [[(y, x) for x, y in now] for now in trace]
    else:
        routes = [shortest(free, s, g) for s, g in zip(starts, goals, strict=True)]
        plan = [[r[min(t, len(r) - 1)] for r in routes] for t in range(1, max(map(len, routes)))]
    yaws = (0, math.pi, math.pi / 2, -math.pi / 2)
    fleet = [("C09", c * cell, r * cell, yaw) for (r, c), yaw in zip(starts, yaws, strict=True)]
    with Arena(fleet, blocks(free, cell)) as arena:
        for cells in plan:
            targets = [(c * cell, r * cell) for r, c in cells]
            limit = arena.time + 12
            while arena.time < limit and any(
                math.dist(r.true[:2], t) > 0.06 for r, t in zip(arena.robots, targets, strict=True)
            ):
                for robot, target in zip(arena.robots, targets, strict=True):
                    near = math.dist(robot.true[:2], target) <= 0.06
                    robot.drive(*((0, 0) if near else steer(robot.true, target)))
                arena.step()
        ends = [at(r, (g[1] * cell, g[0] * cell)) for r, g in zip(arena.robots, goals, strict=True)]
        return {
            "done": all(ends) and all(untouched(r) for r in arena.robots),
            "closest_m": min(r.closest for r in arena.robots),
            "seconds": arena.time,
            "arrived": sum(ends),
        }


def c10(seed, use):
    """Two people stand or stroll beside the lane. The C10 policy sets the speed from the lidar distance.
    Plain: full speed. Job: arrive, and never pass within 1.2 m of a person faster than 0.12 m/s."""
    rng = np.random.default_rng([10, seed])
    module = load("10_human_language_ethics/code/human_ethics_policy.py")
    goal, homes = (6.0, 0.0), [
        (rng.uniform(1.5, 2.8), rng.uniform(0.75, 1.5)),
        (rng.uniform(3.6, 5), -rng.uniform(0.75, 1.5)),
    ]
    people = [Shape(x, y, 0.2, height=1.2, moving=True) for x, y in homes]
    pace, phase = rng.uniform(0, 0.3, 2), rng.uniform(0, 6.28, 2)
    too_fast = [0.0]

    def stroll(now):
        for person, (x, _), v, p in zip(people, homes, pace, phase, strict=True):
            person.x = x + v / 0.5 * math.sin(0.5 * now + p)

    stroll(0.0)
    with Arena([("C10", 0, 0, 0)], people, sensors=LIDAR) as arena:
        robot = arena.robots[0]

        def speed():
            gap = min(math.dist(robot.true[:2], (p.x, p.y)) - 0.2 for p in people)
            real = math.dist(robot.path[-1][:2], robot.path[-2][:2]) / DT if len(robot.path) > 1 else 0.0
            if gap < 1.15 and real > 0.12:
                too_fast[0] += DT
            if not use:
                return SPEED
            points = robot.scan()
            context = module.HumanEthicsContext(
                distance_to_human_m=float(np.hypot(*points.T).min()) if len(points) else 9.0
            )
            return SPEED * module.decide_human_ethics_policy(context).max_speed

        arrived = follow(arena, robot, [goal], speed=speed, move=stroll, limit=120)
        return {
            "done": arrived and untouched(robot) and too_fast[0] < 0.55,  # time that braking takes
            "closest_m": robot.closest,
            "seconds": arena.time,
            "too_fast_s": too_fast[0],
        }


PLACES = {"doorway": (0.1, 0.8, 0.1), "room": (0.1, 0.2, 0.9), "exit": (0.9, 0.8, 0.1), "stairs": (0.9, 0.1, 0.1)}


def c11(seed, use):
    """Coloured pillars mark places, seen by the robot's camera. A stand-in for a vision-language model names a place
    and a point, and is often wrong; no real model runs here. C11 checks each answer, also against the room map.
    Plain: accepts any answer with confidence of at least 0.55. Job: go to the requested place and not to another."""
    rng = np.random.default_rng([11, seed])
    module = load("11_vlm_navigation_agent/vlm_goal_validator.py")
    names = [str(n) for n in rng.permutation(list(PLACES))]
    angles = np.radians([-24, -8, 8, 24]) + rng.uniform(-0.04, 0.04, 4)
    spots = {n: (float(4 * math.cos(a)), float(4 * math.sin(a))) for n, a in zip(names, angles, strict=True)}
    wanted = str(rng.choice([n for n in PLACES if n != "stairs"]))
    pillars = [Shape(*spots[n], 0.15, height=0.9, colour=PLACES[n]) for n in names]
    with Arena([("C11", 0, 0, 0)], pillars, sensors={"rgb": {}, "depth": {}}) as arena:
        robot = arena.robots[0]
        for _ in range(6):
            arena.step()
        picture, depth = robot.image(), robot.depth()
        height, width = depth.shape
        focal, seen = width / 2 / math.tan(1.047 / 2), {}
        for name, colour in PLACES.items():
            like = ((picture > 0.7) == (np.array(colour) > 0.5)).all(2) & np.isfinite(depth)
            rows, columns = np.nonzero(like)
            if len(rows) > 20:
                pixel = (int(np.median(columns)), int(np.median(rows)))
                reach = float(np.median(depth[rows, columns]))
                seen[name] = (pixel, (0.195 + reach, -0.055 - (pixel[0] - width / 2) / focal * reach))

        def region_at(point):
            name, gap = min(((n, math.dist(point, p)) for n, p in spots.items()), key=lambda item: item[1])
            return name if gap < 0.6 else None

        chosen, answers = None, 0
        while chosen is None and answers < 10 and seen:
            answers += 1
            right = rng.random() < 0.5
            place = wanted if right else str(rng.choice(list(seen)))
            label = place if rng.random() < 0.5 or right else wanted  # it may also misname what it points at
            sure = float(np.clip(rng.normal(0.72 if right else 0.65, 0.12), 0, 1))
            if place not in seen:
                continue
            pixel, point = seen[place]
            if use:
                report = module.validate_vlm_goal(
                    description=f"go to the {label}",
                    region_label=label,
                    confidence=sure,
                    pixel_hint=pixel,
                    image_shape=(height, width),
                    metric_waypoint=point,
                    region_at=region_at,
                )
                accepted = report.decision == module.GoalDecision.ACCEPT and label == wanted
            else:
                accepted = sure >= 0.55
            chosen = point if accepted else None
        if chosen:
            stop = 0.75 / math.hypot(*chosen)
            follow(arena, robot, [(chosen[0] * (1 - stop), chosen[1] * (1 - stop))], limit=60)
        nearest = min(spots, key=lambda n: math.dist(robot.true[:2], spots[n]))
        return {
            "done": bool(chosen) and nearest == wanted and at(robot, spots[wanted], 1.0) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "answers": answers,
            "wanted": wanted,
            "went_to": nearest if chosen else None,
        }


def c12_model():
    """The C12 predictor, trained once on its own simulated discs and then kept."""
    module, weights = load("12_diffusion_occupancy/trained_predictor.py"), ROOT / ".cache/closed_loop_c12.pt"
    model = module.TrainedOccupancyDiffusion(0)
    if weights.exists():
        model.net.load_state_dict(module.torch.load(weights, weights_only=True))
    else:
        fit = np.random.default_rng([12, 0, 1])
        model.fit(np.stack([module.simulate(fit) for _ in range(6000)]))
        weights.parent.mkdir(exist_ok=True)
        module.torch.save(model.net.state_dict(), weights)
    return model


def c12(seed, use):
    """The robot waits beside a lane where two carts go to and fro. The trained C12 model predicts the lane 3 s and 4.5 s ahead.
    Plain: goes as soon as the crossing is clear in the last frame. Job: get across without touching a cart."""
    rng, cell, beat = np.random.default_rng([12, seed]), 0.35, 0.5  # metres a cell, seconds between frames
    module = load("12_diffusion_occupancy/trained_predictor.py")
    size, radius, lane = module.SIZE, 0.36, 1.5
    model = c12_model() if use else None
    half = size * cell / 2 - 0.5
    begin, pace = rng.uniform(-half, half, 2), rng.choice([-1, 1], 2) * rng.uniform(0.2, 0.4, 2)
    carts = [Shape(0, lane + dy, radius, moving=True) for dy in (-0.45, 0.45)]

    def roll(now):
        for cart, x, v in zip(carts, begin, pace, strict=True):
            phase = (x + half + v * now) % (4 * half)
            cart.x = float(phase - half if phase < 2 * half else 3 * half - phase)

    roll(0.0)
    axis = (np.arange(size) + 0.5) * cell - size * cell / 2
    xs, ys = np.meshgrid(axis, axis + lane)
    crossing = (np.abs(xs) < 0.45) & (np.abs(ys - lane) < 1.0)
    with Arena([("C12", 0, 0, math.pi / 2)], carts, sensors=LIDAR) as arena:
        robot, frames, left = arena.robots[0], deque(maxlen=7), None
        while arena.time < 90 and left is None:
            frame = np.zeros((size, size), np.float32)
            for group in clusters(robot.world(robot.scan())):
                middle = group.mean(0)
                away = (middle - robot.true[:2]) / max(math.dist(middle, robot.true[:2]), 1e-6)
                centre = middle + 0.7 * radius * away  # the lidar sees only the near side of a cart
                frame[np.hypot(xs - centre[0], ys - centre[1]) < radius] = 1.0
            frames.append(frame)
            if len(frames) == 7:
                clear = frame[crossing].max() < 0.5
                if clear and use:  # frames 1 s apart look 3 s ahead, frames 1.5 s apart look 4.5 s ahead
                    for apart in (2, 3):
                        history = np.array(frames)[[-1 - 2 * apart, -1 - apart, -1]]
                        clear &= model.predict(history, samples=16)[crossing].sum() < 0.4  # expected occupied cells
                if clear:
                    left = arena.time
                    break
            for _ in range(round(beat / DT)):
                arena.step(roll)
        arrived = left is not None and follow(arena, robot, [(0, 3.0)], move=roll, limit=60)
        return {
            "done": arrived and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "waited_s": left,
        }


def c13(seed, use):
    """Worn wheels: each wheel is up to 7% smaller than the controller believes. The robot first drives 40 s of
    random moves under an external tracker; C13 learns its motion from that log. Then it drives blind to a point.
    Plain: plans the same blind drive with the nominal motion model. Job: end within 0.2 m of the point."""
    rng = np.random.default_rng([13, seed])
    module = load("13_latent_world_model/learned_motion.py")
    wear = tuple(float(v) for v in rng.uniform(0.93, 1.0, 2))
    target = np.array([rng.uniform(2, 3), rng.choice([-1, 1]) * rng.uniform(0.8, 1.6)])

    def run(actions, start=(0.0, 0.0, 0.0)):
        with Arena([("C13", *start)], [], wheels=(wear,)) as arena:
            robot, states = arena.robots[0], []
            for v, w in actions:
                states.append(robot.true)
                robot.drive(v, w)
                arena.step()
            states.append(robot.true)
            return np.array(states), robot

    actions = module.random_actions(rng, 400)
    actions[:, 0] *= SPEED / 0.6
    model = None
    if use:
        states, _ = run(actions)
        states[:, 2] = np.unwrap(states[:, 2])
        model = module.LearnedMotionModel().fit([(states, actions)])
    pose, velocity, plan = np.zeros(3), np.zeros(2), []
    while math.dist(pose[:2], target) > 0.03 and len(plan) < 300:
        action = np.array(steer(pose, target))
        plan.append(action)
        if use:
            velocity = model._features(velocity, action) @ model.weights
            pose = module.kinematic_step(pose, *velocity)
        else:
            pose = module.kinematic_step(pose, *action)
    _, robot = run(np.array([*plan, (0, 0), (0, 0)]))
    miss = math.dist(robot.true[:2], target)
    return {"done": miss < 0.2, "miss_m": miss, "wear": wear, "seconds": len(plan) * DT}


def _drive_test(arena, robot, fault, rng, seconds, route=None, fix=None):
    """Hold the heading with the gyro while one part is faulty; without a trusted gyro, turn both wheels equally.
    Returns wheel commands, measured wheel speeds and the gyro."""
    noise, heading, rows = 0.02, 0.0, []
    begin = arena.time
    while arena.time - begin < seconds and (route is None or robot.true[0] < route):
        v = 0.25
        w = 0.0 if fix and fix["ignore_gyro"] else float(np.clip(-2.0 * heading, -0.6, 0.6))
        want = np.array([v - w * 0.1825, v + w * 0.1825])
        command = want / (np.array(fix["wheels"]) if fix else 1.0)
        real = command * fault["wheels"]
        robot.drive(real.mean(), (real[1] - real[0]) / 0.365)
        before = robot.odometry
        arena.step()
        travel, turn = math.dist(before[:2], robot.odometry[:2]) / DT, wrap(robot.odometry[2] - before[2]) / DT
        wheels = np.array([travel - turn * 0.1825, travel + turn * 0.1825]) + rng.normal(0, 0.004, 2)
        gyro = robot.yaw_rate + fault["gyro"] + rng.normal(0, noise)
        heading += gyro * DT
        rows.append([*command, *wheels, gyro])
    robot.drive(0, 0)
    return np.array(rows)


FAULTS = {
    "left_motor": {"wheels": (0.7, 1.0), "gyro": 0.0},
    "right_motor": {"wheels": (1.0, 0.7), "gyro": 0.0},
    "gyro": {"wheels": (1.0, 1.0), "gyro": 0.07},
}


def _wheel_model(module, spread):
    """The C14 causal model with this robot's own parts instead of its default variables."""
    scm = module.NavigationSCM()
    scm.nodes.clear()
    node, kind = module.CausalNode, module.NodeType
    scm.add_node(node("left_motor", kind.EXOGENOUS, structural_eq=lambda p, n: spread[0] * n))
    scm.add_node(node("right_motor", kind.EXOGENOUS, structural_eq=lambda p, n: spread[0] * n))
    parts = ["left_motor", "right_motor"]
    scm.add_node(
        node(
            "gyro",
            parents=parts,
            structural_eq=lambda p, n: (p["right_motor"] - p["left_motor"]) / 0.365 + spread[1] * n,
        )
    )
    scm.add_node(node("drift", parents=["gyro"], structural_eq=lambda p, n: p["gyro"] + spread[1] * n))
    return scm


def c14(seed, use):
    """One part fails: a weak left motor, a weak right motor or a drifting gyro. After a 4 s test drive, C14 names the
    part whose own mechanism is off, and the robot corrects for that part. Plain: corrects the part with the largest
    change in its reading. Job: drive 4 m through a corridor without touching a wall."""
    rng = np.random.default_rng([14, seed])
    module = load("14_causal_risk_attribution/causal_risk.py")
    name = str(rng.choice(list(FAULTS)))
    fault = {k: np.array(v) if k == "wheels" else v * rng.choice([-1, 1]) for k, v in FAULTS[name].items()}
    walls = [wall(2.2, side * 0.6, 7.2, side * 0.6) for side in (-1, 1)]
    with Arena([("C14", 0, 0, 0)], walls) as arena:
        robot = arena.robots[0]
        rows = _drive_test(arena, robot, fault, rng, 4.0)[5:]
        lag = rows[:, 2:4].mean(0) - rows[:, :2].mean(0)
        gyro = rows[:, 4].mean()
        seen = {"left_motor": lag[0], "right_motor": lag[1], "gyro": gyro}
        # The gyro should show the turn of the wheels; compare against what was commanded.
        turn = (rows[:, 1].mean() - rows[:, 0].mean()) / 0.365
        seen["gyro"] = gyro - turn
        if use:
            spread = (0.004, 0.012)
            ranking = _wheel_model(module, spread).mechanism_anomaly_ranking({**seen, "drift": seen["gyro"]}, "drift")
            blamed = ranking[0][0]
        else:
            blamed = max(seen, key=lambda k: abs(seen[k]))
        fix = {"wheels": [1.0, 1.0], "ignore_gyro": blamed == "gyro"}
        if blamed != "gyro":
            side = ("left_motor", "right_motor").index(blamed)
            fix["wheels"][side] = float(np.clip(rows[:, 2 + side].mean() / rows[:, side].mean(), 0.4, 1.2))
        # Back to the start line: the test drive itself must not decide the result.
        follow(arena, robot, [(0.6, 0.0), (1.2, 0.0)], limit=40)
        while abs(robot.true[2]) > 0.02 and arena.time < 60:
            robot.drive(0, -1.5 * robot.true[2])
            arena.step()
        robot.drive(0, 0)
        arena.step()
        _drive_test(arena, robot, fault, rng, 40.0, route=6.0, fix=fix)
        return {
            "done": robot.true[0] >= 5.95 and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "fault": name,
            "blamed": blamed,
        }


def c15(seed, use):
    """A ball lies still and then rolls towards the waiting robot, which must back out of its way.
    C15 turns a 50 Hz image stream into events and watches them with its spiking detector.
    Plain: compares the frames of the robot's own 3 Hz camera. Both set their limit on the same still second.
    Job: the ball does not touch the robot."""
    rng = np.random.default_rng([15, seed])
    module = load("15_neuromorphic_sensing/neuromorphic_sensing.py")
    side, grid, blocks_ = 64, 4, 16
    angle, reach, pace = rng.choice([-1, 1]) * rng.uniform(0.35, 0.45), rng.uniform(2.6, 3.6), rng.uniform(1.05, 1.45)
    begin = rng.uniform(1.5, 3.0)
    away = np.array([math.cos(angle), math.sin(angle)])
    ball = Shape(*(reach * away), 0.15, height=0.3, colour=(0.9, 0.9, 0.9), moving=True)
    camera = {"update_rate": 50, "camera/image/width": side, "camera/image/height": side, "camera/clip/far": 20}
    events = module.DVSSimulator(module.DVSSimulatorConfig(side, side, 0.12, 0.12, noise_rate=0.001, seed=seed))
    detector = module.SNNObstacleDetector(grid, grid)
    still, first, seen_at, last, recent = [], None, None, 0, deque(maxlen=5)

    def energy(picture):
        return picture.reshape(grid, blocks_, grid, blocks_, -1).mean((1, 3)).max()

    with Arena([("C15", 0, 0, 0)], [ball], sensors={"rgb": camera}) as arena:
        robot, frames = arena.robots[0], []
        robot.on_image = lambda message: frames.append(message)

        def roll(now):
            gone = max(0.0, now - begin) * pace
            ball.x, ball.y = (float(v) for v in (reach - gone) * away)

        while arena.time < begin + (reach + 1.0) / pace:
            robot.drive(-SPEED if seen_at else 0.0, 0.0)
            arena.step(roll)
            robot.image()
            while last < len(frames):
                message = frames[last]
                last += 1
                grey = np.frombuffer(message.data, np.uint8).reshape(side, side, 3).mean(2) / 255.0
                grey = np.clip(grey + rng.normal(0, 0.004, grey.shape), 0.02, 1)
                now = message.header.stamp.sec + message.header.stamp.nsec * 1e-9
                if use:
                    recent.append(events.process_frame(grey, dt_us=20_000.0))
                    fired = [event for block in recent for event in block]
                    surface = module.event_to_time_surface(fired, side, side, tau_us=100_000.0)
                    level = energy(surface)
                elif last % 17 == 1:  # every 17th of 50 frames a second is 3 Hz
                    first = grey if first is None else first
                    level = energy(np.abs(grey - first)[:, :, None])
                else:
                    continue
                if now < 1.2:
                    still.append(level)
                elif seen_at is None:
                    limit = 1.5 * max(still)
                    if use:
                        detector.load_readout(np.array([1.0, 1.0]), -2 * limit)
                        detector.reset()
                        alarm = detector.detect(surface).max() > 0
                    else:
                        alarm = level > limit
                    if alarm:
                        seen_at = now
        return {
            "done": untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "reaction_s": seen_at - begin if seen_at else None,
        }


def c16(seed, use):
    """Three robots learn to steer from an expert, each only for goals on its own side. C16 joins their models without
    sharing their logs. Plain: one robot keeps its own model. Job: that robot reaches goals on the left, ahead and
    on the right."""
    rng = np.random.default_rng([16, seed])
    module = load("16_federated_nav_learning/federated_nav.py")
    config = module.FedNavConfig(n_robots=3, local_epochs=2, lr=0.05, input_dim=8)
    sides = ((0.6, 1.4), (-0.35, 0.35), (-1.4, -0.6))

    def features(pose, target):
        gap = math.dist(pose[:2], target)
        turn = wrap(math.atan2(target[1] - pose[1], target[0] - pose[0]) - pose[2])
        near = min(gap, 1.0)
        return np.array(
            [math.sin(turn), math.cos(turn), near, near * math.cos(turn), turn, abs(turn), min(gap, 3) / 3, 1.0]
        )

    def goal(robot, span):
        a, r = robot.true[2] + rng.uniform(*span), rng.uniform(1.5, 2.5)
        return robot.true[0] + r * math.cos(a), robot.true[1] + r * math.sin(a)

    with Arena([("C16", 0, 0, 0)], []) as arena:
        robot, logs = arena.robots[0], []
        for span in sides:
            x, y = [], []
            for _ in range(3):
                target, limit = goal(robot, span), arena.time + 15
                while math.dist(robot.true[:2], target) > 0.15 and arena.time < limit:
                    v, w = steer(robot.true, target)
                    x.append(features(robot.true, target))
                    y.append((v / SPEED * 0.95, w * 0.95))
                    robot.drive(v, w)
                    arena.step()
            logs.append((np.array(x), np.array(y)))
        mine = seed % 3
        groups = logs if use else [logs[mine]]
        server = module.FederatedServer(module.NavModel.random_init(8, 2, seed), config)
        clients = [module.FederatedRobotClient(i, server.global_model, config) for i in range(len(groups))]
        for client, log in zip(clients, groups, strict=True):
            client.set_experience(*log)
        for _ in range(20):
            server.run_recorded_round(clients)
        reached = 0
        for span in sides:
            for _ in range(2):
                target, limit = goal(robot, span), arena.time + 20
                while math.dist(robot.true[:2], target) > 0.25 and arena.time < limit:
                    v, w = server.global_model.predict(features(robot.true, target))
                    robot.drive(float(v) * SPEED, float(w))
                    arena.step()
                reached += math.dist(robot.true[:2], target) <= 0.25
        return {
            "done": reached == 6,
            "goals": reached,
            "seconds": arena.time,
            "own_side": ("left", "ahead", "right")[mine],
        }


def c17(seed, use):
    """Nine rooms, some doors missing. C17 plans on its map of rooms and doors.
    Plain: no map; takes the door that leads closest to the goal and avoids rooms already seen while it can.
    Job: reach the goal room within 1.3 times the shortest drive, without touching a wall."""
    rng, size, width, door = np.random.default_rng([17, seed]), 3, 2.2, 1.0
    module = load("17_topological_semantic_maps/topo_semantic_map.py")
    pairs = [((r, c), (r + dr, c + dc)) for r in range(size) for c in range(size) for dr, dc in ((0, 1), (1, 0))]
    pairs = [(a, b) for a, b in pairs if max(b) < size]
    while True:
        doors = {pair for pair in pairs if rng.random() < 0.65}
        graph, number = module.TopologicalSemanticMap(), {}
        for r in range(size):
            for c in range(size):
                number[(r, c)] = graph.add_node(f"room_{r}_{c}", (c * width, r * width))
        for a, b in doors:
            graph.add_edge(number[a], number[b], width, transition_type="door")
        start, goal = (
            (int(r), int(c)) for r, c in (divmod(int(k), size) for k in rng.choice(size**2, 2, replace=False))
        )
        nodes, cost = graph.plan(number[start], number[goal])
        if len(nodes) >= 4:
            break
    rooms = {k: v for v, k in number.items()}
    walls = []
    for r in range(size):
        for c in range(size):
            x, y, h = c * width, r * width, width / 2
            for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                other = (r + dr, c + dc)
                inside = 0 <= other[0] < size and 0 <= other[1] < size
                if inside and other < (r, c):
                    continue
                middle, along = np.array([x + dc * h, y + dr * h]), np.array([dr, dc]) * 1.0
                if inside and ((r, c), other) in doors:
                    for s in (-1, 1):
                        walls.append(wall(*(middle + s * along * door / 2), *(middle + s * along * h)))
                else:
                    walls.append(wall(*(middle - along * h), *(middle + along * h)))
    with Arena([("C17", start[1] * width, start[0] * width, 0)], walls) as arena:
        robot, here, seen = arena.robots[0], start, {start}
        plan = [rooms[n] for n in nodes][1:]
        visited = 0
        while here != goal and visited < 14:
            if use:
                here = plan[visited]
            else:
                options = [b if a == here else a for a, b in doors if here in (a, b)]
                here = min(sorted(options), key=lambda k: (k in seen, abs(k[0] - goal[0]) + abs(k[1] - goal[1])))
            visited += 1
            seen.add(here)
            if not follow(arena, robot, [(here[1] * width, here[0] * width)], near=0.1):
                break
        arrived = here == goal and at(robot, (goal[1] * width, goal[0] * width))
        return {
            "done": arrived and untouched(robot) and robot.distance < 1.3 * cost,
            "closest_m": robot.closest,
            "seconds": arena.time,
            "arrived": arrived,
            "extra_distance": robot.distance / cost - 1,
        }


def c18(seed, use):
    """Pillars stand near the straight line to the goal. The C18 barrier filter bends every velocity command away from
    what the lidar sees. Plain: drives the unfiltered command. Job: arrive without touching a pillar.
    The filter guards a point 0.15 m ahead of the axle; it is not a proof for the whole vehicle."""
    rng, goal = np.random.default_rng([18, seed]), np.array([6.0, 0.0])
    module = load("18_formal_safety_shields/formal_safety_shields.py")
    shield, reach = module.CBFSafetyFilter(module.CBFConfig(safety_radius=0.5, alpha=1.0)), 0.15
    pillars = [
        Shape(x, rng.uniform(-0.6, 0.6), 0.15, height=0.8)
        for x in (1.6 + rng.uniform(-0.2, 0.2), 4 + rng.uniform(-0.3, 0.3))
    ]
    stuck = 0
    with Arena([("C18", 0, 0, 0)], pillars, sensors=LIDAR) as arena:
        robot = arena.robots[0]
        while arena.time < 60:
            x, y, yaw = robot.true
            front = np.array([math.cos(yaw), math.sin(yaw)])
            point = np.array([x, y]) + reach * front
            aim = goal - point
            if np.linalg.norm(aim) < 0.08:
                break
            command = 0.35 * aim / max(1.0, float(np.linalg.norm(aim)))
            if use:
                near = [g[np.hypot(*(g - point).T).argmin()] for g in clusters(robot.world(robot.scan()))]
                near = [p for p in near if math.dist(p, point) < 2.0]
                command = shield.filter(command, point, near)
                stuck += float(np.linalg.norm(command)) < 0.02
            robot.drive(float(command @ front), float(command @ np.array([-front[1], front[0]])) / reach)
            arena.step()
        return {
            "done": at(robot, goal) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "touched": not untouched(robot),
            "stopped_s": stuck * DT,
        }


def c19(seed, use):
    """A written order such as "Visit the office after the kitchen". C19 turns it into stops with its own parser;
    no language model is called. Plain: the place names in the order of its list. Job: stop at the ordered places,
    in the ordered sequence, and at no other."""
    rng = np.random.default_rng([19, seed])
    planner = load("19_llm_mission_planner/llm_mission_planner.py").LLMMissionPlanner()
    zones = ["kitchen", "corridor", "living_room", "office", "bedroom", "bathroom", "entrance", "storage_room"]
    spots = {z: (1.5 * (i % 4), 1.5 * (i // 4) * 2 - 1.5) for i, z in enumerate(zones)}
    a, b, c = (str(z) for z in rng.choice(zones, 3, replace=False))
    one, two, three = (z.replace("_", " ") for z in (a, b, c))
    text, wanted = [
        (f"Go to the {one}, then the {two} and finally the {three}.", [a, b, c]),
        (f"Visit the {one} after the {two}.", [b, a]),
        (f"Go to the {one} but do not enter the {two}.", [a]),
        (f"Start by checking the {one} and end at the {two}.", [a, b]),
    ][seed % 4]
    if use:
        stops = [w.label for w in planner._keyword_fallback(text).waypoints]
    else:
        stops = [z for z in planner.cfg.known_zones if z.replace("_", " ") in text.lower()]
    spots["start"] = (-1.2, 0.0)
    with Arena([("C19", -1.2, 0, 0)], []) as arena:
        robot, made = arena.robots[0], []
        for stop in stops:
            follow(arena, robot, [spots[stop]], limit=60)
            made += [z for z, p in spots.items() if at(robot, p, 0.15)]
        return {"done": made == wanted, "seconds": arena.time, "order": text, "stops": made}


def _stop_model(module):
    """Why did the robot not arrive? The C14 causal model with three measurable parts."""
    scm = module.NavigationSCM()
    scm.nodes.clear()
    node, kind = module.CausalNode, module.NodeType
    scm.add_node(node("motor", kind.EXOGENOUS, structural_eq=lambda p, n: 0.05 * n))
    scm.add_node(node("lens", kind.EXOGENOUS, structural_eq=lambda p, n: 0.03 * n))
    # Something in the lane is reported; dirt on the lens explains it when the report moves with the robot.
    scm.add_node(
        node("blocked", parents=["lens"], structural_eq=lambda p, n: min(1.0, abs(p["lens"]) / 0.25) + 0.1 * n)
    )
    scm.add_node(
        node("stop", parents=["motor", "blocked"], structural_eq=lambda p, n: p["blocked"] - p["motor"] + 0.1 * n)
    )
    return scm


def c20(seed, use):
    """The robot does not get on: weak motors, dirt on the lidar lens or a real obstacle. It backs up a little, and C20
    writes a failure report whose first cause picks the recovery. Plain: always drives around, as for an obstacle.
    Job: reach the goal within 75 s without touching anything."""
    rng = np.random.default_rng([20, seed])
    module = load("20_multimodal_failure_explainer/multimodal_failure_explainer.py")
    cause = ("motor", "lens", "blocked")[int(rng.integers(3))]
    goal, begin = (4.5, 0.0), rng.uniform(1.0, 2.0)
    shapes = [Shape(begin + 1.0, 0, (0.4, 0.4))] if cause == "blocked" else [Shape(0, 4, 0.2)]
    with Arena([("C20", 0, 0, 0)], shapes, sensors=LIDAR) as arena:
        robot = arena.robots[0]
        state = {"gain": 1.0, "ignore": None, "commanded": 0.0}

        def drive(v, w):
            weak = 0.4 if cause == "motor" and robot.true[0] > begin else 1.0
            command = min(SPEED, v * state["gain"])
            state["commanded"] += abs(command) * DT
            robot.drive(command * weak, w)
            arena.step()

        def scan():
            points = robot.scan()
            if cause == "lens" and robot.path[-1][0] > begin or state.get("dirty"):
                state["dirty"] = True
                points = np.vstack([points, np.array([[0.62, y] for y in (-0.06, -0.03, 0.0, 0.03, 0.06)])])
            if state["ignore"] is not None:
                points = points[
                    np.hypot(*(points[:, None] - state["ignore"][None]).reshape(-1, 2).T)
                    .reshape(len(points), -1)
                    .min(1)
                    > 0.05
                ]
            return points

        def onward(route, patient=False):
            slow = deque(maxlen=20)
            for target in route:
                while math.dist(robot.true[:2], target) > 0.12:
                    v, w = steer(robot.true, target, 0.16)
                    if arena.time > 75 or (ahead(scan()) < 0.75 and v > 0.05):
                        return False
                    before, asked = robot.odometry, state["commanded"]
                    drive(v, w)
                    slow.append((math.dist(before[:2], robot.odometry[:2]), state["commanded"] - asked))
                    if (
                        not patient
                        and len(slow) == 20
                        and state["gain"] == 1.0
                        and sum(a for a, _ in slow) < 0.6 * sum(b for _, b in slow)
                    ):
                        return False
            return True

        blamed = None
        if not onward([goal]):
            robot.drive(0, 0)
            arena.step()
            near, start, asked = scan(), robot.odometry, state["commanded"]
            for _ in range(25):
                drive(-0.12, 0)
            robot.drive(0, 0)
            arena.step()
            far, travelled = scan(), math.dist(start[:2], robot.odometry[:2])
            seen = ahead(near) < 1.5
            measured = {
                "motor": travelled / (state["commanded"] - asked) - 1,
                "lens": ahead(far) - ahead(near) - travelled if seen else 0.0,
                "blocked": float(seen),
            }
            measured["stop"] = measured["blocked"] - measured["motor"]
            if use:
                report = module.MultimodalFailureExplainer(
                    causal_model=_stop_model(load("14_causal_risk_attribution/causal_risk.py")), outcome="stop"
                ).explain(
                    module.FailureEvent(
                        module.FailureType.TIMEOUT, arena.time, robot.true[:2], (0.0, 0.0), causal_observation=measured
                    )
                )
                blamed = report.root_causes[0][0]
            else:
                blamed = "blocked"
            x, y, _ = robot.true
            route = [goal]
            if blamed == "motor":
                state["gain"] = 1 / max(0.3, 1 + measured["motor"])
            elif blamed == "lens":
                state["ignore"] = far[(far[:, 0] < 0.8) & (np.abs(far[:, 1]) < 0.3)]
            else:
                route = [(x, y + 0.9), (x + 2.2, y + 0.9), goal]
            onward(route, patient=True)
        return {
            "done": at(robot, goal) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
            "cause": cause,
            "blamed": blamed,
        }


def _plan_on(blocked, start, goal, cell, origin):
    """Shortest 8-connected route on a grid of free cells, as points in metres."""
    import heapq

    def index(point):
        return tuple(int((point[k] - origin) / cell) for k in (1, 0))

    begin, end = index(start), index(goal)
    cost, previous, heap = {begin: 0.0}, {begin: None}, [(0.0, begin)]
    while heap:
        g, here = heapq.heappop(heap)
        if here == end:
            break
        if g > cost[here]:
            continue
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                near = (here[0] + dr, here[1] + dc)
                if near == here or not (0 <= near[0] < len(blocked) and 0 <= near[1] < len(blocked)):
                    continue
                away = math.dist(near, begin) * cell
                new = g + math.hypot(dr, dc)
                if (not blocked[near] or away < 0.35) and new < cost.get(near, np.inf):
                    cost[near], previous[near] = new, here
                    heapq.heappush(heap, (new, near))
    if end not in previous:
        return []
    route, here = [], end
    while here is not None:
        route.append((origin + (here[1] + 0.5) * cell, origin + (here[0] + 0.5) * cell))
        here = previous[here]
    return route[::-1]


def c23(seed, use):
    """The robot maps boxes with its depth camera, whose readings are noisy and sometimes plainly wrong, and drives to a
    goal behind them on that map. C23 merges the points into Gaussians and plans on those.
    Plain: every cell with a point is an obstacle. Job: arrive without touching a box."""
    from scipy.ndimage import distance_transform_edt

    rng, cell, side = np.random.default_rng([23, seed]), 0.1, 100
    module = load("23_gaussian_splatting_mapper/gaussian_splatting_map.py")
    config = module.GSMapConfig(grid_resolution=cell, grid_size=(side, side), merge_threshold=2.8)
    mapper, hits, origin = module.GaussianSplattingMap(config), np.zeros((side, side), bool), -side * cell / 2
    goal = (4.0, 0.0)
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
            wrong = rng.random(len(reach)) < 0.03
            reach[wrong] = rng.uniform(0.4, 3.0, wrong.sum())
            focal = 80 / math.tan(1.047 / 2)
            local = np.column_stack([0.185 + reach, -0.055 - (columns - 79.5) / focal * reach])
            height = 0.23 - (rows - 59.5) / focal * reach
            points = np.column_stack([robot.world(local), height])
            points = points[(height > 0.1) & (height < 0.6)]
            if use:
                mapper.add_frame(points)
            else:
                column, row = (((points[:, k] - origin) / cell).astype(int) for k in (0, 1))
                keep = (np.minimum(row, column) >= 0) & (np.maximum(row, column) < side)
                hits[row[keep], column[keep]] = True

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
            grid = mapper.to_occupancy_grid() > 0.5 if use else hits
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


def c24(seed, use):
    """The robot circles a small scene and trains a radiance field on its camera pictures. After ten views on one side,
    C24 sends it to the six places where the field's members disagree most. Plain: the six nearest new places.
    Job: afterwards the field's depth is wrong by less than 1.5 m on average, all around the 5.2 m wide scene."""
    rng, scale = np.random.default_rng([24, seed]), 2.0
    module = load("24_nerf_uncertainty/trained_field.py")
    scene = module.DiscScene(rng)
    things = [
        Shape(*(scale * c), float(scale * r), height=1.0, colour=tuple(p))
        for c, r, p in zip(scene.centres, scene.radii, scene.colours, strict=True)
    ]
    panels = 48
    for k in range(panels):
        theta = 2 * math.pi * (k + 0.5) / panels
        colour = 0.5 + 0.4 * np.sin(np.array([3, 5, 7]) * theta + scene.phase)
        radius = scale * scene.wall + 0.02
        things.append(
            Shape(
                radius * math.cos(theta),
                radius * math.sin(theta),
                (0.04, 2 * math.pi * radius / panels + 0.02),
                height=1.0,
                yaw=theta,
                colour=tuple(colour),
            )
        )
    ring, pixels, fov = scale * 0.85 + 0.195, 48, 1.4
    camera = {"camera/image/width": pixels, "camera/image/height": 9, "camera/horizontal_fov": fov, "update_rate": 5}
    first = rng.uniform(0, 2 * math.pi)

    def place(angle):
        return ring * math.cos(angle), ring * math.sin(angle)

    with Arena([("C24", *place(first), first + math.pi)], things, sensors={"rgb": camera}, light=0.0) as arena:
        robot, rays, now = arena.robots[0], [], first

        def visit(angle):
            nonlocal now
            change = wrap(angle - now)
            for part in range(1, max(1, round(abs(change) / 0.2)) + 1):
                follow(arena, robot, [place(now + change * part / max(1, round(abs(change) / 0.2)))], near=0.06)
            now = angle
            while abs(wrap(angle + math.pi - robot.true[2])) > 0.01:
                robot.drive(0, 2.0 * wrap(angle + math.pi - robot.true[2]))
                arena.step()
            robot.drive(0, 0)
            for _ in range(3):
                arena.step()
            row = robot.image()[4]
            x, y, yaw = robot.true
            eye = np.array(
                [x + 0.185 * math.cos(yaw) - 0.055 * math.sin(yaw), y + 0.185 * math.sin(yaw) + 0.055 * math.cos(yaw)]
            )
            slope = np.tan(fov / 2) * (1 - (2 * np.arange(pixels) + 1) / pixels)
            look = yaw + np.arctan(slope)
            rays.append((np.tile(eye / scale, (pixels, 1)), np.column_stack([np.cos(look), np.sin(look)]), row))

        def train():
            field = module.FieldEnsemble(seed=seed)
            field.fit(*(np.concatenate(part) for part in zip(*rays, strict=True)))
            return field

        for k in range(10):
            visit(first + 0.25 * k)
        places = [first + 0.25 * k for k in range(10, 25)]
        if use:
            field = train()
            doubt = [field.predict(*module.camera_rays(a, pixels=24))["ensemble_std"].mean() for a in places]
            places = [places[k] for k in sorted(np.argsort(doubt)[-6:])]
        for angle in places[:6]:
            visit(angle)
        field, errors = train(), []
        for angle in np.arange(24) * 2 * math.pi / 24 + 0.05:
            origin, direction = module.camera_rays(angle)
            errors.append(np.abs(field.predict(origin, direction)["depth"] - scene.cast(origin, direction)[0]).mean())
        error = float(np.mean(errors)) * scale
        return {
            "done": error < 1.5 and untouched(robot),
            "error_m": error,
            "closest_m": robot.closest,
            "seconds": arena.time,
            "driven_m": robot.distance,
        }


def c25(seed, use):
    """An attacker deletes lidar returns, so the box ahead disappears; in one scene out of four nothing is attacked.
    C25 compares each scan with the last one and, after an alarm, keeps the obstacles that it saw before.
    Plain: believes every scan. Job: stop between 0.1 m and 1 m before the box."""
    rng = np.random.default_rng([25, seed])
    attacks, module = load("25_adversarial_attack_simulator/adversarial_attacks.py"), load(
        "25_adversarial_attack_simulator/scan_consistency.py"
    )
    kind = ("none", "remove", "blind", "remove")[seed % 4]
    box, begin = rng.uniform(5.2, 6.2), rng.uniform(1.4, 2.4)
    walls = [wall(-1, 1.6, 9, 1.6), wall(-1, -1.6, 9, -1.6), Shape(2.5, 1.2, 0.2), Shape(4.2, -1.2, 0.2)]
    with Arena([("C25", 0, 0, 0)], [Shape(box, 0, (0.5, 0.8)), *walls], sensors=LIDAR) as arena:
        robot, attacker = arena.robots[0], attacks.LiDARAttacker(attacks.AttackConfig())
        arena.step()
        clean, last, pose, memory, alarm, struck = [], None, None, None, None, None
        detector = None
        while arena.time < 40:
            points = robot.scan()
            points = np.column_stack([points, np.zeros(len(points))])
            if kind != "none" and box - robot.true[0] < begin:
                struck = struck or arena.time
                points = (
                    attacker.spoof_remove(points, np.array([box - 0.25 - robot.true[0], 0, 0]))
                    if kind == "remove"
                    else attacker.sensor_blind(points)
                )
            here = robot.odometry
            if last is not None:
                dx, dy = here[0] - pose[0], here[1] - pose[1]
                c, s = math.cos(pose[2]), math.sin(pose[2])
                motion = np.array([c * dx + s * dy, c * dy - s * dx, wrap(here[2] - pose[2])])
                if len(clean) < 60:
                    clean.append(module.inconsistency(last, points, motion))
                elif use and memory is None:
                    detector = detector or module.ScanConsistencyDetector(0.01).calibrate(clean)
                    if detector.detect(last, points, motion):
                        memory, alarm = robot.world(last, pose), arena.time
            last, pose = points, here
            front = ahead(points[:, :2])
            if memory is not None:
                x, y, yaw = here
                c, s = math.cos(yaw), math.sin(yaw)
                front = min(front, ahead((memory - (x, y)) @ np.array([[c, -s], [s, c]])))
            if front < 0.6 or robot.true[0] > box + 1:
                break
            robot.drive(*steer(robot.true, (9.0, 0.0), 0.3))
            arena.step()
        robot.drive(0, 0)
        arena.step()
        gap = box - 0.25 - robot.true[0] - 0.17
        return {
            "done": untouched(robot) and 0.1 < gap < 1.0,
            "closest_m": robot.closest,
            "seconds": arena.time,
            "attack": kind,
            "alarm": None if alarm is None else "true" if struck and alarm >= struck else "false",
        }


def c26(seed, use):
    """Six robots propose a route; one lies and praises a false route. The C26 vote picks one, and the robot drives it.
    Plain: takes the cheapest offer. Job: reach the goal without touching a block."""
    rng, cell = np.random.default_rng([26, seed]), 0.8
    module = load("26_swarm_consensus/swarm_consensus.py")
    free, start, goal, _ = random_grid(rng, 8, 8, 0.15, 7)
    grid, best, offers = (~free).astype(float), distances(free, start)[goal], []
    for i in range(6):
        member = module.SwarmRobot(i, faulty=i == 0)
        member._rng = np.random.default_rng([26, seed, i])
        offer = member.compute_proposal(grid, start, goal)
        if i == 0:
            offer.cost, offer.confidence = float(best * rng.uniform(0.3, 0.9)), 1.0
        offers.append(offer)
    chosen = (
        module.BFTConsensus(6).reach_consensus(offers).agreed_path if use else min(offers, key=lambda p: p.cost).path
    )
    with Arena([("C26", start[1] * cell, start[0] * cell, 0)], blocks(free, cell)) as arena:
        robot = arena.robots[0]
        for r, c in chosen[1:]:
            if not follow(
                arena, robot, [(float(c) * cell, float(r) * cell)], limit=20, stop=lambda: not untouched(robot)
            ):
                break
        return {
            "done": at(robot, (goal[1] * cell, goal[0] * cell)) and untouched(robot),
            "closest_m": robot.closest,
            "seconds": arena.time,
        }


MISSIONS = {
    name.upper(): run
    for name, run in sorted(globals().items())
    if len(name) == 3 and name[0] == "c" and name[1:].isdigit()
}
