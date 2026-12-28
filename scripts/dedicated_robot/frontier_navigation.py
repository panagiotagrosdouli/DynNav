"""ROS-independent geometry helpers for conservative frontier exploration."""
from math import atan2, cos, floor, isfinite, sin


def grid_to_world(cell, resolution, origin_x, origin_y, origin_yaw):
    """Return the centre of a map cell in the occupancy-grid frame."""
    x, y = cell
    if not isfinite(resolution) or resolution <= 0:
        raise ValueError("resolution must be positive and finite")
    if not all(isfinite(v) for v in (origin_x, origin_y, origin_yaw)):
        raise ValueError("map origin must be finite")
    local_x = (x + 0.5) * resolution
    local_y = (y + 0.5) * resolution
    c, s = cos(origin_yaw), sin(origin_yaw)
    return origin_x + c * local_x - s * local_y, origin_y + s * local_x + c * local_y


def world_to_grid(position, resolution, origin_x, origin_y, origin_yaw):
    """Return the containing cell for a world-frame point."""
    world_x, world_y = position
    if not isfinite(resolution) or resolution <= 0:
        raise ValueError("resolution must be positive and finite")
    if not all(isfinite(v) for v in (world_x, world_y, origin_x, origin_y, origin_yaw)):
        raise ValueError("position and map origin must be finite")
    dx, dy = world_x - origin_x, world_y - origin_y
    c, s = cos(origin_yaw), sin(origin_yaw)
    local_x = c * dx + s * dy
    local_y = -s * dx + c * dy
    return floor(local_x / resolution), floor(local_y / resolution)


def nearest_free_cell(grid, start):
    """Find the nearest 4-connected free cell, or return None."""
    height = len(grid)
    width = len(grid[0]) if height else 0
    if not width or any(len(row) != width for row in grid):
        raise ValueError("grid must be nonempty and rectangular")
    sx, sy = start
    if 0 <= sx < width and 0 <= sy < height and grid[sy][sx] == 0:
        return sx, sy
    frontier = [(sx, sy)]
    seen = {(sx, sy)}
    while frontier:
        x, y = frontier.pop(0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if (nx, ny) in seen:
                continue
            seen.add((nx, ny))
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            if grid[ny][nx] == 0:
                return nx, ny
            frontier.append((nx, ny))
    return None


def heading_to(start_xy, goal_xy):
    """Return the planar heading from start to goal."""
    return atan2(goal_xy[1] - start_xy[1], goal_xy[0] - start_xy[0])
