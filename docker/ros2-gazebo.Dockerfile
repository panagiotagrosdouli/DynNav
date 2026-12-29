FROM osrf/ros:jazzy-desktop-full

ARG DEBIAN_FRONTEND=noninteractive
ARG ROS_DISTRO=jazzy

LABEL maintainer="panagiotagrosdouli@users.noreply.github.com"
LABEL description="DynNav ROS 2 Jazzy + Nav2 + Gazebo Harmonic development image"

# System dependencies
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
    ros-${ROS_DISTRO}-rviz2 \
    gz-harmonic \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt /tmp/dynnav_requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/dynnav_requirements.txt

# rosdep init (may already be done in base image)
RUN rosdep init 2>/dev/null || true && rosdep update

# Workspace
WORKDIR /dynnav_ws
COPY ros2_ws/src ./src

RUN bash -c "source /opt/ros/${ROS_DISTRO}/setup.bash && \
    rosdep install --from-paths src --ignore-src -y && \
    colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release"

# Copy DynNav Python package
COPY . /dynnav
WORKDIR /dynnav
RUN pip3 install --no-cache-dir -e .

# Entrypoint
COPY docker/ros2-gazebo-entrypoint.sh /ros_entrypoint.sh
RUN chmod +x /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
