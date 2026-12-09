"""Launch the exploratory joint two-event Gazebo pilot."""
import json
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from PIL import Image

from dynnav_nav2_benchmark.analysis import resolve_map_image
from dynnav_nav2_benchmark.joint_history_runtime import compile_model, inject_parameters, load_pilot
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    EmitEvent,
    IncludeLaunchDescription,
    OpaqueFunction,
    RegisterEventHandler,
    TimerAction,
)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def setup(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)
    scenario=Path(arg("scenario_file"))
    p=load_pilot(scenario)
    map_file=Path(arg("map_file"))
    raw=yaml.safe_load(map_file.read_text())
    with Image.open(resolve_map_image(map_file)) as image:
        width,height=image.size
    if raw["origin"][2]!=0:
        raise ValueError("rotated map origin unsupported")
    geometry=(float(raw["origin"][0]),float(raw["origin"][1]),float(raw["resolution"]),width,height)
    events,outcomes,safe=compile_model(p,*geometry)
    params=inject_parameters(yaml.safe_load(Path(arg("base_params_file")).read_text()),
                             events,outcomes,safe,p["recoverability_weight"])
    generated=Path(arg("generated_params_file"))
    generated.parent.mkdir(parents=True,exist_ok=True)
    generated.write_text(yaml.safe_dump(params,sort_keys=False))
    nav2=Path(get_package_share_directory("nav2_bringup"))/"launch"/"tb3_simulation_launch.py"
    simulation=IncludeLaunchDescription(PythonLaunchDescriptionSource(str(nav2)),
        launch_arguments={"params_file":str(generated),"map":str(map_file),
                          "robot_name":p["robot_entity"],"headless":"True","use_rviz":"False",
                          "use_simulator":"True","use_composition":"False",
                          "autostart":"True","use_sim_time":"True"}.items())
    bridge=Node(package="ros_gz_bridge",executable="parameter_bridge",
                name="dynnav_joint_gazebo_bridge",output="screen",
                arguments=[f"/world/{p['world_name']}/create@ros_gz_interfaces/srv/SpawnEntity",
                           f"/world/{p['world_name']}/set_pose@ros_gz_interfaces/srv/SetEntityPose"])
    runner=Node(package="dynnav_nav2_benchmark",executable="joint_history_gazebo_pilot",
                name="dynnav_joint_gazebo_runner",output="screen",
                parameters=[{"use_sim_time":True}],
                arguments=["--scenario",str(scenario),"--blocker-sdf",arg("blocker_sdf"),
                           "--output",arg("output_dir"),"--geometry",json.dumps(geometry)])
    return [simulation,bridge,TimerAction(period=10.,actions=[runner]),
            RegisterEventHandler(OnProcessExit(target_action=runner,on_exit=[
                EmitEvent(event=Shutdown(reason="joint pilot runner exited"))]))]


def generate_launch_description():
    benchmark=Path(get_package_share_directory("dynnav_nav2_benchmark"))
    nav2=Path(get_package_share_directory("nav2_bringup"))
    return LaunchDescription([
        DeclareLaunchArgument("base_params_file",default_value=str(nav2/"params"/"nav2_params.yaml")),
        DeclareLaunchArgument("generated_params_file",default_value="/tmp/dynnav_joint_params.yaml"),
        DeclareLaunchArgument("scenario_file",
                              default_value=str(benchmark/"config"/"sandbox_correlated_two_event_pilot.yaml")),
        DeclareLaunchArgument("map_file",default_value=str(nav2/"maps"/"tb3_sandbox.yaml")),
        DeclareLaunchArgument("blocker_sdf",default_value=str(benchmark/"models"/"dynamic_blocker.sdf")),
        DeclareLaunchArgument("output_dir",default_value="/tmp/dynnav_joint_pilot"),
        OpaqueFunction(function=setup),
    ])
