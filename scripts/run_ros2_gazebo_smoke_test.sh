#!/usr/bin/env bash
# Smoke-test: launch DynNav in Gazebo Harmonic with Nav2 and verify that the
# /cmd_vel topic becomes active within 60 seconds.
# Exits 0 on success, 1 on timeout.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WS="${REPO_ROOT}/ros2_ws"

ROS_SETUP="/opt/ros/jazzy/setup.bash"
WS_SETUP="${WS}/install/setup.bash"

if [ ! -f "${ROS_SETUP}" ]; then
    echo "ERROR: ROS 2 Jazzy not found. Run setup_ros2_gazebo.sh first." >&2
    exit 1
fi
if [ ! -f "${WS_SETUP}" ]; then
    echo "ERROR: Workspace not built. Run build_ros2_workspace.sh first." >&2
    exit 1
fi

source "${ROS_SETUP}"
source "${WS_SETUP}"

export TURTLEBOT3_MODEL=${TURTLEBOT3_MODEL:-waffle}
export GZ_VERSION=harmonic
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}

echo "=== DynNav Gazebo Smoke Test ==="
echo "  TURTLEBOT3_MODEL=${TURTLEBOT3_MODEL}"
echo ""

# Launch in background (headless)
ros2 launch dynnav_bringup dynnav_bringup.launch.py \
    headless:=true \
    use_rviz:=false &
LAUNCH_PID=$!
echo "  Launch PID: ${LAUNCH_PID}"

# Wait up to 60s for /cmd_vel to appear
TIMEOUT=60
STEP=5
ELAPSED=0
SUCCESS=0
echo -n "  Waiting for /cmd_vel"
while [ ${ELAPSED} -lt ${TIMEOUT} ]; do
    sleep ${STEP}
    ELAPSED=$((ELAPSED + STEP))
    echo -n "."
    if ros2 topic list 2>/dev/null | grep -q "^/cmd_vel$"; then
        echo " FOUND (${ELAPSED}s)"
        SUCCESS=1
        break
    fi
done

kill ${LAUNCH_PID} 2>/dev/null || true
wait ${LAUNCH_PID} 2>/dev/null || true

if [ ${SUCCESS} -eq 1 ]; then
    echo ""
    echo "SMOKE TEST PASSED: /cmd_vel appeared within ${ELAPSED}s"
    exit 0
else
    echo " TIMEOUT"
    echo ""
    echo "SMOKE TEST FAILED: /cmd_vel not found within ${TIMEOUT}s"
    exit 1
fi
