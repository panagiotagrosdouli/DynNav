#!/usr/bin/env bash
# Build the DynNav ROS 2 workspace with colcon.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WS="${REPO_ROOT}/ros2_ws"

echo "=== DynNav ROS 2 Workspace Build ==="
echo "  Workspace: ${WS}"
echo ""

# Source ROS 2
ROS_SETUP="/opt/ros/jazzy/setup.bash"
if [ ! -f "${ROS_SETUP}" ]; then
    echo "ERROR: ROS 2 Jazzy not found at ${ROS_SETUP}"
    echo "       Run scripts/setup_ros2_gazebo.sh first."
    exit 1
fi
# shellcheck source=/dev/null
source "${ROS_SETUP}"

# Resolve dependencies
echo "  Resolving rosdep dependencies..."
rosdep install --from-paths "${WS}/src" --ignore-src -y -q

# Build
echo "  Building workspace..."
cd "${WS}"
colcon build \
    --symlink-install \
    --cmake-args -DCMAKE_BUILD_TYPE=Release \
    --event-handlers console_cohesion+

echo ""
echo "Build complete. Source the workspace with:"
echo "  source ${WS}/install/setup.bash"
