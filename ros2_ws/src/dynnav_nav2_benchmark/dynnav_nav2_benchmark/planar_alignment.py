"""ROS-independent SE(2) alignment for controlled odometry experiments."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlanarPose:
    x: float
    y: float
    yaw: float


def map_to_odom_alignment(
    *,
    desired_map_base: PlanarPose,
    current_odom_base: PlanarPose,
) -> PlanarPose:
    """Return map->odom transform making current odom/base equal desired map/base."""

    yaw = desired_map_base.yaw - current_odom_base.yaw
    cosine = math.cos(yaw)
    sine = math.sin(yaw)
    rotated_x = cosine * current_odom_base.x - sine * current_odom_base.y
    rotated_y = sine * current_odom_base.x + cosine * current_odom_base.y
    return PlanarPose(
        desired_map_base.x - rotated_x,
        desired_map_base.y - rotated_y,
        yaw,
    )


def apply_planar_transform(transform: PlanarPose, pose: PlanarPose) -> PlanarPose:
    """Compose a planar parent->child transform with a child-frame pose."""

    cosine = math.cos(transform.yaw)
    sine = math.sin(transform.yaw)
    return PlanarPose(
        transform.x + cosine * pose.x - sine * pose.y,
        transform.y + sine * pose.x + cosine * pose.y,
        transform.yaw + pose.yaw,
    )
