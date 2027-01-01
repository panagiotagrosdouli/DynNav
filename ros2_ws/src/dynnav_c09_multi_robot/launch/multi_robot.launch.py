from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("robot_count",default_value="5"),
        DeclareLaunchArgument("use_sim_time",default_value="false"),
        Node(package="dynnav_c09_multi_robot",executable="multi_robot.py",output="screen",
             parameters=[{"robot_count":ParameterValue(LaunchConfiguration("robot_count"),value_type=int),
                          "use_sim_time":ParameterValue(LaunchConfiguration("use_sim_time"),value_type=bool)}]),
    ])
