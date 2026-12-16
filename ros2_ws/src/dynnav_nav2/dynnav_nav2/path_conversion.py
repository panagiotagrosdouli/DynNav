"""Helpers for converting DynNav grid paths to ROS path messages."""

from __future__ import annotations

import math


def grid_cell_to_world(
    cell: tuple[int, int], resolution_m: float, *, origin_xy: tuple[float, float] = (0.0, 0.0), yaw: float = 0.0
) -> tuple[float, float]:
    """Convert a grid cell center to a map-frame world coordinate."""
    if not math.isfinite(resolution_m) or resolution_m <= 0.0:
        raise ValueError("resolution_m must be positive")
    if not all(math.isfinite(v) for v in (*origin_xy, yaw)):
        raise ValueError("origin and yaw must be finite")
    x, y = ((v + 0.5) * resolution_m for v in cell)
    c, s = math.cos(yaw), math.sin(yaw)
    return origin_xy[0] + c * x - s * y, origin_xy[1] + s * x + c * y


def grid_path_to_world(
    path: list[tuple[int, int]], resolution_m: float, *, origin_xy: tuple[float, float] = (0.0, 0.0), yaw: float = 0.0
) -> list[tuple[float, float]]:
    """Convert a grid-cell path to world coordinates."""
    return [grid_cell_to_world(cell, resolution_m, origin_xy=origin_xy, yaw=yaw) for cell in path]


def build_nav_path_message(path, frame_id: str, resolution_m: float, stamp=None, *, origin_xy=(0.0, 0.0), yaw=0.0):
    """Build a nav_msgs/Path message from grid cells.

    ROS message imports are local so this helper can be imported in non-ROS test
    environments for the pure coordinate-conversion functions.
    """
    from geometry_msgs.msg import PoseStamped
    from nav_msgs.msg import Path

    msg = Path()
    msg.header.frame_id = frame_id
    if stamp is not None:
        msg.header.stamp = stamp

    for cell in path:
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        if stamp is not None:
            pose.header.stamp = stamp
        x, y = grid_cell_to_world(cell, resolution_m, origin_xy=origin_xy, yaw=yaw)
        pose.pose.position.x = x
        pose.pose.position.y = y
        pose.pose.position.z = 0.0
        pose.pose.orientation.w = 1.0
        msg.poses.append(pose)
    return msg
