"""Unified Jazzy / Gazebo Harmonic / Nav2 bringup with optional live SLAM."""
from pathlib import Path
from tempfile import mkdtemp

import yaml
from ament_index_python.packages import get_package_share_directory
from dynnav_bringup.planner_config import configure_planner, configure_stationary_mapping

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    LogInfo,
    OpaqueFunction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def _setup(context):
    nav2 = Path(get_package_share_directory("nav2_bringup"))
    own = Path(get_package_share_directory("dynnav_bringup"))

    def value(name):
        return LaunchConfiguration(name).perform(context)

    def flag(name):
        return str(value(name).lower() == "true")

    base = yaml.safe_load(
        Path(value("base_params_file")).read_text(encoding="utf-8")
    )
    overlay = yaml.safe_load(
        (own / "config" / "dynnav_nav2_params.yaml").read_text(encoding="utf-8")
    )
    params = configure_planner(base, overlay, value("planner"))
    if flag("slam") == "True" and "slam_toolbox" not in params:
        slam = Path(get_package_share_directory("slam_toolbox"))
        params.update(configure_stationary_mapping(yaml.safe_load(
            (slam / "config" / "mapper_params_online_sync.yaml").read_text(encoding="utf-8")
        )))
    # Unique file per run, retained for reproducibility.
    generated = Path(mkdtemp(prefix="dynnav_sim_")) / "nav2_params.yaml"
    generated.write_text(yaml.safe_dump(params, sort_keys=False), encoding="utf-8")
    return [
        LogInfo(msg=f"DynNav generated parameters: {generated}"),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                str(nav2 / "launch" / "tb3_simulation_launch.py")
            ),
            launch_arguments={
                "params_file": str(generated),
                "map": value("map"),
                "slam": flag("slam"),
                "headless": flag("headless"),
                "use_rviz": flag("use_rviz"),
                "use_simulator": "True",
                "use_composition": "False",
                "autostart": flag("autostart"),
                "use_sim_time": "True",
                "x_pose": value("x_pose"),
                "y_pose": value("y_pose"),
                "z_pose": value("z_pose"),
                "yaw": value("yaw"),
            }.items(),
        ),
    ]


def generate_launch_description():
    nav2 = Path(get_package_share_directory("nav2_bringup"))
    bool_choices = ["True", "False", "true", "false"]
    return LaunchDescription([
        DeclareLaunchArgument("autostart", default_value="True", choices=bool_choices),
        DeclareLaunchArgument("slam", default_value="True", choices=bool_choices),
        DeclareLaunchArgument("planner", default_value="baseline",
                              choices=["dynnav", "baseline", "c01_ergo", "c01_manhattan", "c01_shadow"]),
        DeclareLaunchArgument("headless", default_value="False", choices=bool_choices),
        DeclareLaunchArgument("use_rviz", default_value="True", choices=bool_choices),
        DeclareLaunchArgument("map", default_value=str(nav2 / "maps" / "tb3_sandbox.yaml")),
        DeclareLaunchArgument("base_params_file",
                              default_value=str(nav2 / "params" / "nav2_params.yaml")),
        DeclareLaunchArgument("x_pose", default_value="-2.00"),
        DeclareLaunchArgument("y_pose", default_value="-0.50"),
        DeclareLaunchArgument("z_pose", default_value="0.01"),
        DeclareLaunchArgument("yaw", default_value="0.00"),
        OpaqueFunction(function=_setup),
    ])
