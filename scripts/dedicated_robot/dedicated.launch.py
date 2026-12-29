"""Launch the generated contribution-specific robot, never TurtleBot3."""
import os
import sys
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def setup(context):
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        raise RuntimeError("isolated simulation only")
    b=Path(LaunchConfiguration("bundle").perform(context)).resolve()
    nav2=Path(get_package_share_directory("nav2_bringup"))
    rviz_config=LaunchConfiguration("rviz_config").perform(context)
    return [
        ExecuteProcess(cmd=["gz","sim","-r","-s",str(b/"world.sdf")],output="screen"),
        Node(package="ros_gz_bridge",executable="parameter_bridge",parameters=[{"config_file":str(b/"bridge.yaml")}],output="screen"),
        ExecuteProcess(cmd=[sys.executable,str(Path(__file__).with_name("sensor_adapter.py"))],output="screen"),
        Node(package="robot_state_publisher",executable="robot_state_publisher",
             parameters=[{"robot_description":(b/"robot.urdf").read_text(),"use_sim_time":True}],output="screen"),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(nav2/"launch/bringup_launch.py")),
            launch_arguments={"slam":"True","use_sim_time":"True","autostart":"False",
                              "use_composition":"False","params_file":str(b/"nav2.yaml"),"map":""}.items()),
        Node(package="rviz2",executable="rviz2",arguments=["-d",rviz_config],
             parameters=[{"use_sim_time":True}],condition=IfCondition(LaunchConfiguration("rviz")),output="screen"),
    ]


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument("bundle"),DeclareLaunchArgument("rviz",default_value="False"),
                              DeclareLaunchArgument("rviz_config",default_value=str(Path(__file__).with_name("robot.rviz"))),
                              OpaqueFunction(function=setup)])
