"""Individual ROS 2 launch with bundle provenance validation."""
import os
from pathlib import Path

from stack_config import verify_bundle

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

HERE=Path(__file__).resolve().parent


def make_launch(robot_id, robot_dir):
    def setup(context):
        b=verify_bundle(robot_id,robot_dir,LaunchConfiguration("bundle").perform(context))
        return [IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(HERE/"dedicated.launch.py")),
            launch_arguments={"bundle":str(b),"rviz":LaunchConfiguration("rviz"),
                              # Recordings use a copy of this file without panels.
                              "rviz_config":os.environ.get("DYNNAV_RVIZ_CONFIG") or str(robot_dir/"robot.rviz")}.items())]
    return LaunchDescription([
        DeclareLaunchArgument("bundle",default_value=str(robot_dir/"generated/research")),
        DeclareLaunchArgument("rviz",default_value="True"),OpaqueFunction(function=setup)])
