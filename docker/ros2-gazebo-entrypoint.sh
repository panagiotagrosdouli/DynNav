#!/bin/bash
set -e

# Source ROS 2 Jazzy
source /opt/ros/jazzy/setup.bash

# Source DynNav workspace if built
if [ -f /dynnav_ws/install/setup.bash ]; then
    source /dynnav_ws/install/setup.bash
fi

# TurtleBot3 model (default to waffle)
export TURTLEBOT3_MODEL=${TURTLEBOT3_MODEL:-waffle}

# Gazebo model path
export GZ_SIM_RESOURCE_PATH="${GZ_SIM_RESOURCE_PATH}:/dynnav_ws/install/share"

exec "$@"
