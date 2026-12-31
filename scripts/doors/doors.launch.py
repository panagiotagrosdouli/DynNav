"""Gazebo building with doors, robot C04 and a small Nav2 stack with the door planner."""

import sys
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

SERVERS = (
    ("nav2_map_server", "map_server"),
    ("nav2_amcl", "amcl"),
    ("nav2_controller", "controller_server"),
    ("nav2_planner", "planner_server"),
    ("nav2_behaviors", "behavior_server"),
    ("nav2_bt_navigator", "bt_navigator"),
)


def setup(context):
    scene = Path(LaunchConfiguration("scene").perform(context)).resolve()
    headless = LaunchConfiguration("headless").perform(context).lower() == "true"
    adapter = Path(__file__).resolve().parents[1] / "dedicated_robot/sensor_adapter.py"
    sim = {"use_sim_time": True}
    actions = [
        ExecuteProcess(
            cmd=["gz", "sim", "-r", *(["-s"] if headless else []), str(scene / "world.sdf")], output="screen"
        ),
        Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            parameters=[{"config_file": str(scene / "bridge.yaml")}],
            output="screen",
        ),
        ExecuteProcess(cmd=[sys.executable, str(adapter)], output="screen"),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{"robot_description": (scene / "robot.urdf").read_text(), **sim}],
            output="screen",
        ),
    ]
    for package, name in SERVERS:
        actions.append(
            Node(package=package, executable=name, name=name, parameters=[str(scene / "nav2.yaml")], output="screen")
        )
    actions.append(
        Node(
            package="nav2_lifecycle_manager",
            executable="lifecycle_manager",
            name="lifecycle_manager_doors",
            parameters=[{"autostart": True, "node_names": [name for _, name in SERVERS], "bond_timeout": 0.0, **sim}],
            output="screen",
        )
    )
    return actions


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("scene"),
            DeclareLaunchArgument("headless", default_value="true"),
            OpaqueFunction(function=setup),
        ]
    )
