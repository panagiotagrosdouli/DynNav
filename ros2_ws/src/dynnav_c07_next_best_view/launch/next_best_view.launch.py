from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("base_x"),
            DeclareLaunchArgument("base_y"),
            DeclareLaunchArgument("use_sim_time", default_value="false"),
            Node(
                package="dynnav_c07_next_best_view",
                executable="next_best_view.py",
                output="screen",
                parameters=[
                    {
                        "base_x": ParameterValue(LaunchConfiguration("base_x"), value_type=float),
                        "base_y": ParameterValue(LaunchConfiguration("base_y"), value_type=float),
                        "use_sim_time": ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool),
                    }
                ],
            ),
        ]
    )
