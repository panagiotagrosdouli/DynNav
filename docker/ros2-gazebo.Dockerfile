FROM osrf/ros:jazzy-desktop-full

ARG DEBIAN_FRONTEND=noninteractive
ARG ROS_DISTRO=jazzy

LABEL maintainer="panagiotagrosdouli@users.noreply.github.com"
LABEL description="DynNav ROS 2 Jazzy + Nav2 + Gazebo Harmonic development image"

# System dependencies (gz-harmonic is included via ros-jazzy vendor packages in the base image)
RUN apt-get update -y && apt-get install -y --no-install-recommends \
    python3-pip \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-vcstool \
    python3-argcomplete \
    ros-${ROS_DISTRO}-nav2-bringup \
    ros-${ROS_DISTRO}-nav2-minimal-tb3-sim \
    ros-${ROS_DISTRO}-slam-toolbox \
    ros-${ROS_DISTRO}-robot-state-publisher \
    && rm -rf /var/lib/apt/lists/*

# rosdep init (may already be done in base image)
RUN rosdep init 2>/dev/null || true && rosdep update

# Copy full project first (needed by c07 CMakeLists which references contributions/)
COPY . /dynnav
WORKDIR /dynnav

# Build ROS 2 workspace (c07 references contributions/ directory)
RUN bash -c "source /opt/ros/${ROS_DISTRO}/setup.bash && \
    (rosdep install --from-paths ros2_ws/src --ignore-src -r -y || true) && \
    colcon --log-base /dynnav_ws/log build --base-paths ros2_ws/src \
      --build-base /dynnav_ws/build --install-base /dynnav_ws/install --symlink-install \
      --cmake-args -DCMAKE_BUILD_TYPE=Release"

# Install Python package with all extras
RUN pip3 install --no-cache-dir --break-system-packages --ignore-installed -e ".[dashboard,researcher]"

# Entrypoint
COPY docker/ros2-gazebo-entrypoint.sh /ros_entrypoint.sh
RUN chmod +x /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
