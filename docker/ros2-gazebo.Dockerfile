FROM osrf/ros:jazzy-desktop-full

ARG DEBIAN_FRONTEND=noninteractive
ARG ROS_DISTRO=jazzy

LABEL maintainer="panagiotagrosdouli@users.noreply.github.com"
LABEL description="DynNav ROS 2 Jazzy + Nav2 + Gazebo Harmonic development image"

# Fix packages.ros.org: switch HTTP→HTTPS in both .list and deb822 .sources files,
# then trust the proxy's re-signed cert (packages.ros.org presents CN=*.osuosl.org)
RUN find /etc/apt/sources.list.d/ \( -name "*.list" -o -name "*.sources" \) \
      -exec grep -l "packages.ros.org" {} \; \
      | xargs -r sed -i 's|URIs: http://packages.ros.org|URIs: https://packages.ros.org|g; s|deb http://packages.ros.org|deb https://packages.ros.org|g' && \
    printf 'Acquire::https::packages.ros.org::Verify-Peer "false";\nAcquire::https::packages.ros.org::Verify-Host "false";\n' \
      > /etc/apt/apt.conf.d/99ros-tls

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
    colcon build --base-paths ros2_ws/src --symlink-install \
      --cmake-args -DCMAKE_BUILD_TYPE=Release"

# Install Python package with all extras
RUN pip3 install --no-cache-dir --break-system-packages --ignore-installed -e ".[dashboard,researcher]"

# Entrypoint
COPY docker/ros2-gazebo-entrypoint.sh /ros_entrypoint.sh
RUN chmod +x /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
