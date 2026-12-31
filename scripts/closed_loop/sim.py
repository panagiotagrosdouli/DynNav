"""One small Gazebo arena, stepped from Python, with the fleet's own robot models.

Gazebo advances only when ``Arena.step`` is called, so a busy computer cannot
change a result. Robots are the ``model.sdf`` files of the contributions, with
their wheels, contacts, odometry, IMU, lidar and cameras. The simulator's true
pose is used for scoring, and by a mission only where its text says so.
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

os.environ.setdefault("GZ_PARTITION", f"closed_loop_{os.getpid()}")

import numpy as np  # noqa: E402
from gz.math7 import Pose3d, Vector3d  # noqa: E402
from gz.msgs10.image_pb2 import Image  # noqa: E402
from gz.msgs10.imu_pb2 import IMU  # noqa: E402
from gz.msgs10.laserscan_pb2 import LaserScan  # noqa: E402
from gz.msgs10.odometry_pb2 import Odometry  # noqa: E402
from gz.msgs10.twist_pb2 import Twist  # noqa: E402
from gz.sim8 import Link, Model, TestFixture, World, world_entity  # noqa: E402
from gz.transport13 import Node  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FLEET = {r["id"]: r for r in json.loads((ROOT / "configs/contributions/robot_fleet.json").read_text())["robots"]}
TICK, DT = 0.004, 0.1
SPEED, TURN = 0.4, 1.0  # limits of the drive controller in every model
AXLE = 0.08  # the wheels sit this far ahead of the body's centre
MESSAGES = {"scan": LaserScan, "rgb": Image, "depth": Image}


def wrap(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def paint(rgb) -> str:
    colour = " ".join(f"{c:.3f}" for c in rgb)
    return f"<material><ambient>{colour} 1</ambient><diffuse>{colour} 1</diffuse><emissive>{colour} 1</emissive></material>"


class Shape:
    """An upright box or cylinder on the floor. ``size`` is (length, width) or a radius."""

    def __init__(self, x, y, size, *, height=0.6, yaw=0.0, colour=(0.6, 0.6, 0.6), moving=False):
        self.x, self.y, self.size, self.height, self.yaw = float(x), float(y), size, height, yaw
        self.colour, self.moving, self.name = colour, moving, ""

    def sdf(self) -> str:
        if isinstance(self.size, tuple):
            body = f"<box><size>{self.size[0]} {self.size[1]} {self.height}</size></box>"
        else:
            body = f"<cylinder><radius>{self.size}</radius><length>{self.height}</length></cylinder>"
        mass = "<gravity>false</gravity><inertial><mass>5000</mass><inertia><ixx>500</ixx><iyy>500</iyy><izz>500</izz>"
        mass = f"{mass}</inertia></inertial>" if self.moving else ""
        return (
            f"<model name='{self.name}'><static>{str(not self.moving).lower()}</static>"
            f"<pose>{self.x} {self.y} {self.height / 2 + 0.01} 0 0 {self.yaw}</pose><link name='link'>{mass}"
            f"<collision name='c'><geometry>{body}</geometry></collision>"
            f"<visual name='v'><geometry>{body}</geometry>{paint(self.colour)}</visual></link></model>"
        )

    def gap(self, points: np.ndarray) -> float:
        """Smallest distance from any of the points to this shape; 0 inside it."""
        rel = points - (self.x, self.y)
        if not isinstance(self.size, tuple):
            return max(0.0, float(np.hypot(*rel.T).min()) - self.size)
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        local = np.abs(rel @ np.array([[c, -s], [s, c]])) - np.array(self.size) / 2
        return float(np.hypot(*np.maximum(local, 0).T).min())


def wall(x1, y1, x2, y2, thick=0.08, **kwargs) -> Shape:
    length = math.hypot(x2 - x1, y2 - y1) + thick
    return Shape((x1 + x2) / 2, (y1 + y2) / 2, (length, thick), yaw=math.atan2(y2 - y1, x2 - x1), **kwargs)


def _outline() -> np.ndarray:
    """Points every centimetre around the body and the wheels, relative to the middle of the axle."""
    xs, ys = np.linspace(-0.33, 0.17, 51), np.linspace(-0.16, 0.16, 33)
    body = [(x, y) for x in xs for y in (-0.16, 0.16)] + [(x, y) for x in (-0.33, 0.17) for y in ys]
    wheels = [(x, y) for x in np.linspace(-0.095, 0.095, 20) for y in (-0.205, 0.205)]
    return np.array(body + wheels)


OUTLINE = _outline()


class Robot:
    def __init__(self, arena, number, contribution, x, y, yaw, sensors, wheel_scale):
        self.arena, self.sensors = arena, sensors
        self.id = contribution
        source = FLEET[contribution]
        old, self.name = source["namespace"], f"{source['namespace']}r{number}"
        text = (ROOT / source["directory"] / "robot/model.sdf").read_text()
        text = re.sub(rf"\b{old}\b", self.name, text)
        self.model = ET.fromstring(text).find("model")
        start = ET.Element("pose")
        start.text = f"{x - 0.04 * math.cos(yaw)} {y - 0.04 * math.sin(yaw)} 0.002 0 0 {yaw}"
        self.model.insert(0, start)
        for link in self.model.findall("link"):
            for sensor in link.findall("sensor"):
                if sensor.get("name") not in (*sensors, "imu"):
                    link.remove(sensor)
                elif sensor.get("name") in sensors:
                    for path, value in sensors[sensor.get("name")].items():
                        sensor.find(path).text = str(value)
            for side, scale in zip(("left_wheel", "right_wheel"), wheel_scale, strict=True):
                if link.get("name") == side and scale != 1.0:  # a worn wheel; the controller does not know
                    for radius in link.iter("radius"):
                        radius.text = str(float(radius.text) * scale)
        self.true = (x, y, yaw)
        self.odometry = (0.0, 0.0, 0.0)  # as the wheels report it, from its own start
        self.yaw_rate = 0.0
        self.on_image = None
        self.seen: dict[str, tuple[float, object]] = {}
        self.closest = math.inf
        self.distance = 0.0
        self.path = [self.true]
        node = arena.node
        self.wheel = node.advertise(f"/model/{self.name}/cmd_vel", Twist)
        node.subscribe(Odometry, f"/model/{self.name}/odometry", self._on_odometry)
        node.subscribe(IMU, f"/model/{self.name}/imu", self._on_imu)
        for sensor in sensors:
            node.subscribe(MESSAGES[sensor], f"/model/{self.name}/{sensor}", lambda m, s=sensor: self._on_sensor(s, m))

    def _on_odometry(self, message):
        p, q = message.pose.position, message.pose.orientation
        self.odometry = (p.x, p.y, 2 * math.atan2(q.z, q.w))
        self.odometry_time = message.header.stamp.sec + message.header.stamp.nsec * 1e-9

    def _on_imu(self, message):
        self.yaw_rate = message.angular_velocity.z

    def _on_sensor(self, name, message):
        self.seen[name] = (message.header.stamp.sec + message.header.stamp.nsec * 1e-9, message)
        if name == "rgb" and self.on_image:
            self.on_image(message)

    def drive(self, v: float, w: float) -> None:
        message = Twist()
        message.linear.x, message.angular.z = float(np.clip(v, -SPEED, SPEED)), float(np.clip(w, -TURN, TURN))
        self.wheel.publish(message)

    def outline(self) -> np.ndarray:
        x, y, yaw = self.true
        c, s = math.cos(yaw), math.sin(yaw)
        return OUTLINE @ np.array([[c, s], [-s, c]]) + (x, y)

    def _wait(self, name):
        """The newest message; sensors publish from their own thread, just after the step."""
        limit = time.monotonic() + 60
        period = 1.0 / float(self.sensors[name].get("update_rate", 5))
        while name not in self.seen or self.seen[name][0] < self.arena.time - period - 0.02:
            if time.monotonic() > limit:
                raise RuntimeError(f"{self.name}: no {name} from Gazebo")
            time.sleep(0.0005)
        return self.seen[name][1]

    def scan(self) -> np.ndarray:
        """Lidar hits (N, 2) in metres, relative to the axle and the robot's heading."""
        message = self._wait("scan")
        reach = np.array(message.ranges)
        bearing = message.angle_min + np.arange(len(reach)) * message.angle_step
        good = np.isfinite(reach) & (reach > 0.4)  # nearer returns are the robot's own wheels
        good |= np.isfinite(reach) & (reach > 0.1) & (np.abs(bearing) < 0.8)
        return np.column_stack([0.01 + reach * np.cos(bearing), reach * np.sin(bearing)])[good]

    def image(self) -> np.ndarray:
        message = self._wait("rgb")
        return np.frombuffer(message.data, np.uint8).reshape(message.height, message.width, 3) / 255.0

    def depth(self) -> np.ndarray:
        message = self._wait("depth")
        return np.frombuffer(message.data, np.float32).reshape(message.height, message.width)

    def world(self, points: np.ndarray, pose=None) -> np.ndarray:
        x, y, yaw = pose or self.true
        c, s = math.cos(yaw), math.sin(yaw)
        return np.asarray(points)[:, :2] @ np.array([[c, s], [-s, c]]) + (x, y)


class Arena:
    """``robots`` holds (contribution, x, y, yaw) or that plus a dict of options."""

    def __init__(self, robots, shapes=(), *, sensors=None, wheels=((1.0, 1.0),), light=0.6):
        self.node, self.time, self.shapes = Node(), 0.0, list(shapes)
        for i, shape in enumerate(self.shapes):
            shape.name = f"shape{i}"
        sensors = {k: dict(v) for k, v in (sensors or {}).items()}
        wheels = list(wheels) + [(1.0, 1.0)] * (len(robots) - len(wheels))
        self.robots = [
            Robot(self, i, *row, sensors, wear) for i, (row, wear) in enumerate(zip(robots, wheels, strict=True))
        ]
        self._models: dict = {}
        self._links: dict = {}
        with tempfile.NamedTemporaryFile("w", suffix=".sdf", delete=False) as stream:
            stream.write(self._sdf(bool(sensors), light))
        self._file = Path(stream.name)
        self.fixture = TestFixture(stream.name)
        self.fixture.on_pre_update(self._before)
        self.fixture.on_post_update(self._after)
        self.fixture.finalize()
        self.server = self.fixture.server()
        self.server.run(True, 25, False)
        self.time = 0.0

    def _sdf(self, render: bool, light: float) -> str:
        def plugin(file, name, body=""):
            return f'<plugin filename="gz-sim-{file}-system" name="gz::sim::systems::{name}">{body}</plugin>'

        systems = plugin("physics", "Physics") + plugin("imu", "Imu")
        if render:
            systems += plugin("sensors", "Sensors", "<render_engine>ogre2</render_engine>")
        plane = "<geometry><plane><normal>0 0 1</normal><size>80 80</size></plane></geometry>"
        models = "".join(ET.tostring(r.model, encoding="unicode") for r in self.robots)
        return (
            f'<sdf version="1.9"><world name="arena"><physics name="p" type="dart"><max_step_size>{TICK}</max_step_size>'
            f"<real_time_factor>0</real_time_factor></physics>{systems}<gravity>0 0 -9.81</gravity><scene><ambient>"
            f"{light} {light} {light} 1</ambient><background>0.2 0.2 0.2 1</background><shadows>false</shadows></scene>"
            f"<model name='floor'><static>true</static><link name='floor'><collision name='c'>{plane}</collision>"
            f"<visual name='v'>{plane}{paint((0.25, 0.25, 0.25))}</visual></link></model>"
            f"{''.join(s.sdf() for s in self.shapes)}{models}</world></sdf>"
        )

    def _before(self, info, ecm):
        if not self._models:
            world = World(world_entity(ecm))
            for shape in self.shapes:
                if shape.moving:
                    self._models[shape.name] = Model(world.model_by_name(ecm, shape.name))
            for robot in self.robots:
                self._links[robot.name] = Link(
                    Model(world.model_by_name(ecm, robot.name)).link_by_name(ecm, "base_link")
                )
            self._models["ready"] = None
        for shape in self.shapes:
            if shape.moving:
                pose = Pose3d(
                    Vector3d(shape.x, shape.y, shape.height / 2 + 0.01), Pose3d(0, 0, 0, 0, 0, shape.yaw).rot()
                )
                self._models[shape.name].set_world_pose_cmd(ecm, pose)

    def _after(self, info, ecm):
        self.clock = info.sim_time.total_seconds() if hasattr(info.sim_time, "total_seconds") else self.time
        for robot in self.robots:
            pose = self._links[robot.name].world_pose(ecm)
            if pose is not None:
                yaw = pose.rot().yaw()
                robot.true = (pose.pos().x() + AXLE * math.cos(yaw), pose.pos().y() + AXLE * math.sin(yaw), yaw)

    def step(self, move=None) -> None:
        """Advance 0.1 s. ``move(time)`` may shift moving shapes first."""
        if move:
            move(self.time)
        self.server.run(True, round(DT / TICK), False)
        self.time = round(self.time + DT, 6)
        outlines = [r.outline() for r in self.robots]
        for robot, outline in zip(self.robots, outlines, strict=True):
            robot.distance += math.dist(robot.path[-1][:2], robot.true[:2])
            robot.path.append(robot.true)
            gaps = [shape.gap(outline) for shape in self.shapes]
            for other, points in zip(self.robots, outlines, strict=True):
                if other is not robot:
                    gaps.append(float(np.hypot(*(outline[:, None] - points[None]).reshape(-1, 2).T).min()))
            robot.closest = min([robot.closest, *gaps])

    def close(self) -> None:
        self._file.unlink(missing_ok=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


TOUCH = 0.015  # metres; the outline is sampled, so a smaller gap counts as contact


def steer(pose, target, speed=SPEED) -> tuple[float, float]:
    """Turn towards the target and drive; slow down close to it."""
    gap = math.dist(pose[:2], target)
    turn = wrap(math.atan2(target[1] - pose[1], target[0] - pose[0]) - pose[2])
    return min(speed, 1.2 * gap + 0.05) * max(0.0, math.cos(turn)) ** 3, float(np.clip(2.5 * turn, -TURN, TURN))


def follow(arena, robot, route, *, limit=120.0, near=0.08, pose=None, speed=None, move=None, stop=None) -> bool:
    """Drive through the points. ``pose()`` is what the robot believes; ``speed()`` may slow it down."""
    pose = pose or (lambda: robot.true)
    begin = arena.time
    for k, target in enumerate(route):
        reach = near if k == len(route) - 1 else max(near, 0.12)
        while math.dist(pose()[:2], target) > reach:
            if arena.time - begin > limit or (stop and stop()):
                robot.drive(0, 0)
                return False
            v, w = steer(pose(), target)
            robot.drive(min(v, speed()) if speed else v, w)
            arena.step(move)
    robot.drive(0, 0)
    arena.step(move)
    return True
