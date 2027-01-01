from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("robot_id"),
        DeclareLaunchArgument("data_mode"),
        DeclareLaunchArgument("battery_topic", default_value="/battery_state"),
        DeclareLaunchArgument("rssi_topic", default_value="/wifi/rssi_dbm"),
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        Node(package="dynnav_c06_resources", executable="resources", output="screen",
             parameters=[{**{name: ParameterValue(LaunchConfiguration(name), value_type=str)
                             for name in ("robot_id", "data_mode", "battery_topic", "rssi_topic")},
                          "use_sim_time": ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool)}]),
    ])
