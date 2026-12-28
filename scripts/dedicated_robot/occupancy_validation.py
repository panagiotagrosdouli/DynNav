"""ROS-message-free validation rules shared by dedicated runtime probes."""
import math


def validate_grid(grid):
    """Validate a map-frame planar OccupancyGrid-like message."""
    info = grid.info
    width, height = info.width, info.height
    position = info.origin.position
    orientation = info.origin.orientation
    if (
        grid.header.frame_id != "map"
        or width < 1
        or height < 1
        or width * height > 2_000_000
        or len(grid.data) != width * height
        or any(value < -1 or value > 100 for value in grid.data)
        or not math.isfinite(info.resolution)
        or info.resolution <= 0
        or not all(
            math.isfinite(value)
            for value in (
                position.x, position.y, position.z,
                orientation.x, orientation.y, orientation.z, orientation.w,
            )
        )
        or abs(orientation.x) > 1e-6
        or abs(orientation.y) > 1e-6
        or abs(
            orientation.z * orientation.z
            + orientation.w * orientation.w
            - 1
        ) > 1e-5
    ):
        raise ValueError("invalid occupancy grid geometry or frame")
    return math.atan2(
        2 * (orientation.w * orientation.z + orientation.x * orientation.y),
        1 - 2 * (orientation.y * orientation.y + orientation.z * orientation.z),
    )
