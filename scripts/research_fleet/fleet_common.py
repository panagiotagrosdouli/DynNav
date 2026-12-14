"""Registry and isolated Gazebo worlds for C01–C26. No ROS imports needed."""
from __future__ import annotations

import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]


def registry(ids):
    entries = json.loads((ROOT / "configs/contributions/robot_fleet.json").read_text())["robots"]
    by_id = {r["id"]: r for r in entries}
    requested = [s.strip().upper() for s in ids.split(",") if s.strip()]
    if not requested or len(set(requested)) != len(requested) or not set(requested) <= set(by_id):
        raise ValueError(f"Unknown, empty or duplicate robot IDs: {ids}")
    return [by_id[i] for i in requested]


def bridge_config(robots, render=False):
    types = {
        "cmd_vel": ("geometry_msgs/msg/Twist", "gz.msgs.Twist", "ROS_TO_GZ"),
        "odometry": ("nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
        "ground_truth": ("nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
        "imu": ("sensor_msgs/msg/Imu", "gz.msgs.IMU", "GZ_TO_ROS"),
        "scan": ("sensor_msgs/msg/LaserScan", "gz.msgs.LaserScan", "GZ_TO_ROS"),
        "rgb": ("sensor_msgs/msg/Image", "gz.msgs.Image", "GZ_TO_ROS"),
        "depth": ("sensor_msgs/msg/Image", "gz.msgs.Image", "GZ_TO_ROS"),
    }
    out = [{"ros_topic_name": "/clock", "gz_topic_name": "/clock",
            "ros_type_name": "rosgraph_msgs/msg/Clock", "gz_type_name": "gz.msgs.Clock",
            "direction": "GZ_TO_ROS"}]
    for r in robots:
        names = ["cmd_vel", "odometry", "ground_truth", "imu"]
        if render:
            names.extend("scan" if s == "lidar" else s for s in r["sensors"] if s != "imu")
        for topic in names:
            ros, gz, direction = types[topic]
            full = f"/model/{r['namespace']}/{topic}"
            out.append(dict(ros_topic_name=full, gz_topic_name=full, ros_type_name=ros,
                            gz_type_name=gz, direction=direction))
    return out


def world(robots, render=False):
    root = ET.fromstring("""<sdf version="1.9"><world name="fleet">
      <physics name="physics" type="ignored"><max_step_size>0.004</max_step_size><real_time_factor>1</real_time_factor></physics>
      <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
      <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
      <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
      <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
      <gravity>0 0 -9.81</gravity>
      <scene><ambient>0.6 0.6 0.6 1</ambient><background>0.16 0.21 0.30 1</background></scene>
      <light name="sun" type="directional"><pose>0 0 10 0 0 0</pose><diffuse>0.85 0.85 0.85 1</diffuse><direction>-0.4 0.2 -1</direction></light>
      <model name="floor"><static>true</static><link name="floor"><collision name="collision"><geometry><plane><normal>0 0 1</normal><size>200 200</size></plane></geometry></collision><visual name="floor"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry><material><ambient>0.32 0.36 0.42 1</ambient><diffuse>0.32 0.36 0.42 1</diffuse></material></visual></link></model>
    </world></sdf>""")
    w = root.find("world")
    if render:
        w.append(ET.fromstring('<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>'))
    for i, r in enumerate(robots):
        x, y = 6 * (i % 4), 6 * (i // 4)
        model = ET.parse(ROOT / r["directory"] / "robot/model.sdf").getroot().find("model")
        if model is None or model.get("name") != r["namespace"]:
            raise ValueError(f"Model identity mismatch: {r['id']}")
        pose = ET.Element("pose")
        pose.text = f"{x} {y} 0.015 0 0 0"
        model.insert(0, pose)
        w.append(model)
        w.append(ET.fromstring(f"""<model name="marker_{r['namespace']}"><static>true</static>
          <pose>{x + 1.65} {y + 0.8} 0.2 0 0 0</pose><link name="marker">
          <collision name="collision"><geometry><box><size>0.3 0.3 0.4</size></box></geometry></collision>
          <visual name="marker"><geometry><box><size>0.3 0.3 0.4</size></box></geometry>
          <material><ambient>0.85 0.52 0.12 1</ambient><diffuse>0.85 0.52 0.12 1</diffuse></material></visual>
          </link></model>"""))
    ET.indent(root)
    return ET.tostring(root, encoding="unicode")


def profile(robot, t, controller=None):
    """Bounded commissioning profile, not the contribution's research policy."""
    speed = robot["commissioning"]["speed_m_s"]
    yaw = robot["commissioning"]["yaw_rate_rad_s"]
    v, w = (speed, 0.0) if t < 2 else ((speed * 0.8, yaw) if t < 4 else (0.0, 0.0))
    risk = None
    state = None
    if controller is not None:
        risk = 0.1 if t < 1 else (0.8 if t < 2 else (1.0 if t < 3.25 else 0.1))
        output = controller.update(risk)
        state = output.state.value
        v, w = v * output.speed_scale, w * output.speed_scale
    return v, w, risk, state
