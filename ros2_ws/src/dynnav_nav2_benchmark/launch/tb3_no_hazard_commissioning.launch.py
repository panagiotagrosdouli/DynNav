"""Launch the same sandbox and stock controller without hazard injection."""
from __future__ import annotations

from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from dynnav_nav2_benchmark.configuration import planner_parameter_overrides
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
    p=yaml.safe_load(scenario.read_text())
    params=yaml.safe_load(Path(arg("base_params_file")).read_text())
    # The acceptance check uses an independent final pose. Stop slightly inside its
    # 0.25 m limit instead of exactly on it.
    params["controller_server"]["ros__parameters"]["general_goal_checker"]["xy_goal_tolerance"]=.20
    planner=params["planner_server"]["ros__parameters"]
    planner.pop("GridBased",None)
    planner["planner_plugins"]=p["planners"]
    overrides=planner_parameter_overrides()
    for name in p["planners"]:
        planner[name]={**overrides[name],"allow_unknown":False}
    generated=Path(arg("generated_params_file"))
    generated.parent.mkdir(parents=True,exist_ok=True)
    generated.write_text(yaml.safe_dump(params,sort_keys=False))
    nav2=Path(get_package_share_directory("nav2_bringup"))/"launch"/"tb3_simulation_launch.py"
    sim=IncludeLaunchDescription(PythonLaunchDescriptionSource(str(nav2)),
        launch_arguments={"params_file":str(generated),"map":arg("map_file"),
                          "robot_name":p["robot_entity"],"headless":"True","use_rviz":"False",
                          "use_simulator":"True","use_composition":"False",
                          "autostart":"True","use_sim_time":"True"}.items())
    bridge=Node(package="ros_gz_bridge",executable="parameter_bridge",
                name="dynnav_commissioning_bridge",output="screen",
                arguments=[f"/world/{p['world_name']}/set_pose@ros_gz_interfaces/srv/SetEntityPose"])
    runner=Node(package="dynnav_nav2_benchmark",executable="no_hazard_commissioning",
                name="dynnav_no_hazard_commissioning",output="screen",parameters=[{"use_sim_time":True}],
                arguments=["--scenario",str(scenario),"--output",arg("output_dir")])
    return [sim,bridge,TimerAction(period=10.,actions=[runner]),
            RegisterEventHandler(OnProcessExit(target_action=runner,on_exit=[
                EmitEvent(event=Shutdown(reason="commissioning runner exited"))]))]


def generate_launch_description():
    benchmark=Path(get_package_share_directory("dynnav_nav2_benchmark"))
    nav2=Path(get_package_share_directory("nav2_bringup"))
    return LaunchDescription([
        DeclareLaunchArgument("base_params_file",default_value=str(nav2/"params"/"nav2_params.yaml")),
        DeclareLaunchArgument("generated_params_file",default_value="/tmp/dynnav_commissioning_params.yaml"),
        DeclareLaunchArgument("scenario_file",
                              default_value=str(benchmark/"config"/"sandbox_no_hazard_commissioning.yaml")),
        DeclareLaunchArgument("map_file",default_value=str(nav2/"maps"/"tb3_sandbox.yaml")),
        DeclareLaunchArgument("output_dir",default_value="/tmp/dynnav_commissioning"),
        OpaqueFunction(function=setup),
    ])
