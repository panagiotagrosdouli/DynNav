#!/usr/bin/env bash
# Setup ROS 2 Jazzy + Nav2 + Gazebo Harmonic on Ubuntu 24.04 (Noble).
# Run once after a fresh clone to prepare the development environment.
# Not needed inside the Docker image (Dockerfile handles this).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== DynNav ROS 2 Setup ==="
echo "  Ubuntu: $(. /etc/os-release && echo $VERSION)"
echo "  Repo:   ${REPO_ROOT}"
echo ""

# 1. Locale
sudo apt-get update -qq
sudo apt-get install -y -qq locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8
echo "  [1/6] Locale: OK"

# 2. ROS 2 apt repository
sudo apt-get install -y -qq software-properties-common curl
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
  http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | \
  sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
sudo apt-get update -qq
echo "  [2/6] ROS 2 apt repository: OK"

# 3. ROS 2 Jazzy + colcon
sudo apt-get install -y -qq \
  ros-jazzy-ros-base \
  ros-jazzy-rviz2 \
  python3-colcon-common-extensions \
  python3-rosdep \
  python3-vcstool
echo "  [3/6] ROS 2 Jazzy: OK"

# 4. Nav2 + Gazebo Harmonic
sudo apt-get install -y -qq \
  ros-jazzy-nav2-bringup \
  ros-jazzy-nav2-minimal-tb3-sim \
  ros-jazzy-slam-toolbox \
  ros-jazzy-robot-state-publisher \
  gz-harmonic
echo "  [4/6] Nav2 + Gazebo Harmonic: OK"

# 5. Python dependencies
pip3 install --quiet -r "${REPO_ROOT}/requirements.txt"
echo "  [5/6] Python dependencies: OK"

# 6. rosdep
sudo rosdep init 2>/dev/null || true
rosdep update
echo "  [6/6] rosdep: OK"

echo ""
echo "Setup complete. Build the workspace with:"
echo "  bash scripts/build_ros2_workspace.sh"
