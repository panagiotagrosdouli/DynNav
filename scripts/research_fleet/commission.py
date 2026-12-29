"""Drive actual Gazebo robots via ROS 2 and retain independent simulated world-pose traces."""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import os
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

import rclpy
from fleet_common import ROOT, profile, registry
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, Imu, LaserScan
from simulation_guard import require_simulation


def controller_c05():
    p = ROOT / "contributions/05_safe_mode_navigation/code/safe_mode_controller.py"
    spec = importlib.util.spec_from_file_location("fleet_c05_controller", p)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.SafeModeController()


def stamp(msg):
    s = msg.header.stamp
    return s.sec + s.nanosec * 1e-9


def pose(msg):
    p, q = msg.pose.pose.position, msg.pose.pose.orientation
    yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
    v = msg.twist.twist.linear
    return [stamp(msg), p.x, p.y, yaw, math.hypot(v.x, v.y)]


def trajectory_svg(robot, data, path):
    """Measured simulated-world and wheel odometry; translate both to their start."""
    series = []
    for name in ("ground_truth", "odometry"):
        a = data[name]
        if a:
            series.append((name, [(p[1] - a[0][1], p[2] - a[0][2]) for p in a]))
    extent = max([0.1] + [abs(v) for _, a in series for p in a for v in p])
    scale = 132 / extent
    def points(a):
        return " ".join(f"{180 + scale*x:.2f},{175 - scale*y:.2f}" for x, y in a)
    curves = "".join(f'<polyline points="{points(a)}" fill="none" stroke="{color}" stroke-width="2.5"/>' for (name, a), color in zip(series, ["#2563eb", "#ea580c"], strict=False))
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="340" viewBox="0 0 460 340"><rect width="460" height="340" fill="#ffffff"/><text x="20" y="24" font-family="sans-serif" font-size="16" fill="#172033">{robot["id"]} {robot["name"]}: simulated trajectory</text><path d="M25 175H335M180 38V310" stroke="#94a3b8"/>{curves}<circle cx="180" cy="175" r="4" fill="#111827"/><text x="345" y="76" font-family="sans-serif" font-size="12" fill="#2563eb">World pose</text><text x="345" y="96" font-family="sans-serif" font-size="12" fill="#ea580c">Wheel odom</text><text x="20" y="327" font-family="sans-serif" font-size="12" fill="#334155">Start at origin; plot scale {extent:.3f} m per 132 px. Not physical robot data.</text></svg>\n')


def png_from_rgb(msg, path):
    # Store actual camera message pixels, never generate substitute imagery.
    channels = {"rgb8": 3, "bgr8": 3, "rgba8": 4, "bgra8": 4, "mono8": 1}.get(msg.encoding.lower())
    if not channels or not msg.width or not msg.height or msg.step < msg.width * channels:
        return False
    data = bytes(msg.data)
    if len(data) < msg.step * msg.height:
        return False
    lines = []
    for y in range(msg.height):
        row = data[y * msg.step:y * msg.step + msg.width * channels]
        if msg.encoding.lower() in ("bgr8", "bgra8"):
            row = b"".join(bytes((row[i+2], row[i+1], row[i])) + row[i+3:i+channels] for i in range(0, len(row), channels))
        lines.append(b"\0" + row)
    def chunk(name, raw):
        return struct.pack(">I", len(raw)) + name + raw + struct.pack(">I", zlib.crc32(name + raw) & 0xffffffff)
    color_type = {1: 0, 3: 2, 4: 6}[channels]
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", msg.width, msg.height, 8, color_type, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(lines))) + chunk(b"IEND", b""))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulation-only", action="store_true", help="explicitly authorize isolated Gazebo simulation only")
    parser.add_argument("--ids", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--require-render-sensors", action="store_true")
    args = parser.parse_args()
    try:
        require_simulation(args.simulation_only, os.environ)
    except ValueError as exc:
        parser.error(str(exc))
    robots = registry(args.ids)
    args.out.mkdir(parents=True, exist_ok=True)
    rclpy.init()
    node = rclpy.create_node("dynnav_fleet_commission")
    data = {r["id"]: {"ground_truth": [], "odometry": [], "imu": 0, "sensor_counts": {}, "commands": []} for r in robots}
    pubs = {}
    subscriptions = []
    controllers = {r["id"]: controller_c05() for r in robots if r["id"] == "C05"}

    def on_pose(msg, rid, topic):
        row = pose(msg)
        if all(math.isfinite(x) for x in row):
            data[rid][topic].append(row)

    def on_imu(msg, rid):
        q = msg.orientation
        if all(math.isfinite(x) for x in (q.w, q.x, q.y, q.z, msg.angular_velocity.z)):
            data[rid]["imu"] += 1

    def on_render(msg, rid, topic):
        if topic == "scan":
            valid = bool(msg.ranges) and math.isfinite(msg.angle_increment)
        else:
            valid = msg.width > 0 and msg.height > 0 and len(msg.data) >= msg.step * msg.height
        if not valid:
            return
        d = data[rid]["sensor_counts"]
        d[topic] = d.get(topic, 0) + 1
        if topic == "rgb" and not (args.out / f"{rid}_camera.png").exists():
            png_from_rgb(msg, args.out / f"{rid}_camera.png")

    for r in robots:
        rid, ns = r["id"], "/model/" + r["namespace"]
        pubs[rid] = node.create_publisher(Twist, ns + "/cmd_vel", 10)
        for topic in ("ground_truth", "odometry"):
            subscriptions.append(node.create_subscription(Odometry, ns + "/" + topic, lambda m, i=rid, t=topic: on_pose(m, i, t), qos_profile_sensor_data))
        subscriptions.append(node.create_subscription(Imu, ns + "/imu", lambda m, i=rid: on_imu(m, i), qos_profile_sensor_data))
        if args.require_render_sensors:
            for sensor in r["sensors"]:
                if sensor == "imu":
                    continue
                topic = "scan" if sensor == "lidar" else sensor
                subscriptions.append(node.create_subscription(LaserScan if topic == "scan" else Image, ns + "/" + topic, lambda m, i=rid, t=topic: on_render(m, i, t), qos_profile_sensor_data))

    def publish(rid, v=0.0, w=0.0):
        m = Twist()
        m.linear.x, m.angular.z = v, w
        pubs[rid].publish(m)

    def ready():
        for r in robots:
            d = data[r["id"]]
            if not (len(d["ground_truth"]) >= 2 and len(d["odometry"]) >= 2 and d["imu"] and pubs[r["id"]].get_subscription_count()):
                return False
            if args.require_render_sensors and any(d["sensor_counts"].get("scan" if s == "lidar" else s, 0) == 0 for s in r["sensors"] if s != "imu"):
                return False
        return True

    failure = None
    start = None
    try:
        deadline = time.monotonic() + 75
        while not ready() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.05)
        if not ready():
            raise RuntimeError("Missing simulator or ROS bridge inputs: " + json.dumps({k: {t: len(v[t]) if isinstance(v[t], list) else v[t] for t in ("ground_truth", "odometry", "imu", "sensor_counts")} for k, v in data.items()}))
        for d in data.values():
            for topic in ("ground_truth", "odometry"):
                d[topic] = d[topic][-1:]
        start = min(d["ground_truth"][-1][0] for d in data.values())
        last = -1.0
        deadline = time.monotonic() + 80
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.02)
            t = min(d["ground_truth"][-1][0] for d in data.values()) - start
            if t >= 5.2:
                break
            if t - last >= 0.095:
                last = t
                for r in robots:
                    rid = r["id"]
                    v, w, risk, state = profile(r, t, controllers.get(rid))
                    publish(rid, v, w)
                    data[rid]["commands"].append([t, v, w, risk, state])
        else:
            raise TimeoutError("Gazebo simulation clock did not complete profile")
    except Exception as exc:
        failure = str(exc)
    finally:
        for _ in range(5):
            for r in robots:
                publish(r["id"])
            rclpy.spin_once(node, timeout_sec=0.05)

    summary = []
    for r in robots:
        rid = r["id"]
        d = data[rid]
        g, o = d["ground_truth"], d["odometry"]
        displacement = math.hypot(g[-1][1] - g[0][1], g[-1][2] - g[0][2]) if len(g) >= 2 else 0.0
        rotation = abs(math.atan2(math.sin(g[-1][3] - g[0][3]), math.cos(g[-1][3] - g[0][3]))) if len(g) >= 2 else 0.0
        states = sorted({c[4] for c in d["commands"] if c[4] is not None})
        critical_commands = [c for c in d["commands"] if c[4] == "EMERGENCY_STOP"]
        stop_speeds = [p[4] for p in g if start is not None and 2.6 <= p[0] - start < 3.15]
        c05_pass = rid != "C05" or (set(states) == {"NORMAL", "SAFE_MODE", "EMERGENCY_STOP"} and bool(critical_commands) and all(c[1] == c[2] == 0 for c in critical_commands) and bool(stop_speeds) and max(stop_speeds) <= .08)
        valid = not failure and len(g) >= 20 and len(o) >= 20 and d["imu"] >= 10 and displacement > .05 and rotation > .04 and c05_pass
        render_pass = not args.require_render_sensors or all(d["sensor_counts"].get("scan" if s == "lidar" else s, 0) > 0 for s in r["sensors"] if s != "imu")
        summary.append(dict(id=rid, name=r["name"], valid=bool(valid and render_pass), world_pose_samples=len(g), wheel_odometry_samples=len(o), imu_samples=d["imu"], sensor_counts=d["sensor_counts"], displacement_m=displacement, yaw_change_rad=rotation, c05_states=states, c05_synthetic_risk_stop_max_speed_m_s=max(stop_speeds) if rid == "C05" and stop_speeds else None, contribution_algorithm_wired=rid == "C05", physical_robot_trials=0))
        for topic in ("ground_truth", "odometry", "commands"):
            with (args.out / f"{rid}_{topic}.csv").open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["sim_time_s", "x_m", "y_m", "yaw_rad", "speed_m_s"] if topic != "commands" else ["relative_sim_time_s", "linear_m_s", "angular_rad_s", "synthetic_risk", "c05_state"])
                w.writerows(d[topic])
        trajectory_svg(r, d, args.out / f"{rid}_trajectory.svg")
    report = dict(evidence="actual ROS 2 commands and Gazebo simulated world pose, wheel odometry and IMU; commissioning, not contribution efficacy", source_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), render_sensors_required=args.require_render_sensors, failure=failure, robots=summary, physical_robot_trials=0)
    (args.out / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print("FLEET_RESULT " + json.dumps(report, allow_nan=False), flush=True)
    for r in robots:
        d = data[r["id"]]
        # Log a bounded downsample of the measured world poses for independent visual provenance.
        points = d["ground_truth"]
        stride = max(1, len(points) // 25)
        subset = points[::stride]
        if points and subset[-1] != points[-1]:
            subset.append(points[-1])
        print("FLEET_TRACE " + json.dumps({"id": r["id"], "world_pose_samples": len(points), "rows": subset}, allow_nan=False), flush=True)
    node.destroy_node()
    rclpy.shutdown()
    if not all(r["valid"] for r in summary):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
