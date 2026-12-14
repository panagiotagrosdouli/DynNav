"""Simulation-only short goal commissioning; not a planner efficacy benchmark."""
import argparse
import json
import math
import os
from pathlib import Path
import time


def choose_goal(data, width, height, resolution, origin, start,
                clearance=0.25, distances=(0.8, 0.6, 0.5, 0.45, 0.4)):
    """Select a straight observed-free swept disk in map coordinates.

    Unknown cells and space outside the map are forbidden. Sampling inflates
    the radius by half the sample spacing, covering every point of the segment.
    This is a geometric commissioning gate, not a dynamic safety guarantee.
    """
    if (width <= 0 or height <= 0 or len(data) != width * height
            or not math.isfinite(resolution) or resolution <= 0
            or not all(math.isfinite(v) for v in (*origin, *start, clearance))
            or clearance < 0):
        raise ValueError("invalid map geometry")
    ox, oy, yaw = origin
    c, s = math.cos(yaw), math.sin(yaw)

    def free(x, y, radius):
        dx, dy = x - ox, y - oy
        u, v = c * dx + s * dy, -s * dx + c * dy
        if (u-radius <= 0 or v-radius <= 0 or
                u+radius >= width*resolution or v+radius >= height*resolution):
            return False
        for j in range(max(0, math.floor((v-radius)/resolution)-1),
                       min(height-1, math.floor((v+radius)/resolution))+1):
            for i in range(max(0, math.floor((u-radius)/resolution)-1),
                           min(width-1, math.floor((u+radius)/resolution))+1):
                if data[j*width+i] == 0:
                    continue
                du = max(i*resolution-u, 0, u-(i+1)*resolution)
                dv = max(j*resolution-v, 0, v-(j+1)*resolution)
                if du*du + dv*dv <= radius*radius:
                    return False
        return True

    for distance in distances:
        if not math.isfinite(distance) or distance <= 0:
            raise ValueError("invalid candidate distance")
        steps = max(1, math.ceil(distance / (resolution / 2)))
        radius = clearance + distance/(2*steps)
        for k in range(8):
            angle = k * math.pi / 4
            dx, dy = distance * math.cos(angle), distance * math.sin(angle)
            if all(free(start[0]+dx*t/steps, start[1]+dy*t/steps, radius)
                   for t in range(steps+1)):
                return start[0]+dx, start[1]+dy, angle
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--simulation-only", action="store_true", required=True)
    parser.add_argument("--timeout", type=float, default=90)
    args = parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID") != "76":
        parser.error("requires isolated commissioning ROS_DOMAIN_ID=76")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be positive and finite")

    import rclpy
    from action_msgs.msg import GoalStatus
    from nav2_msgs.action import NavigateToPose
    from rclpy.time import Time
    from probe_live_slam import Probe

    class NavigationProbe(Probe):
        def __init__(self):
            super().__init__()
            self.grid = None
            self.odom_xy = None

        def on_map(self, msg):
            self.map_info = None
            super().on_map(msg)
            self.grid = msg if self.map_info is not None else None

        def on_odom(self, msg):
            self.odom_time = None
            super().on_odom(msg)
            if self.odom_time is not None:
                p = msg.pose.pose.position
                self.odom_xy = (p.x, p.y)

        def pose(self):
            if not self.tf.can_transform("map", "base_link", Time()):
                return None
            tf = self.tf.lookup_transform("map", "base_link", Time())
            stamp = tf.header.stamp.sec * 10**9 + tf.header.stamp.nanosec
            if self.last_clock is None or not 0 <= self.last_clock-stamp <= 2*10**9:
                return None
            p = tf.transform.translation
            return (p.x, p.y) if math.isfinite(p.x) and math.isfinite(p.y) else None

    rclpy.init()
    node = NavigationProbe()
    report = {"passed": False, "scope": "simulation-only short goal; no safety or comparative claim"}
    handle = None
    goal_future = None
    result_future = None
    def wait_until(predicate, seconds):
        deadline = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            if predicate():
                return True
        return False

    def ready():
        return (all(node.snapshot()["checks"].values()) and node.grid is not None
                and node.pose() is not None and node.odom_xy is not None)

    try:
        if not wait_until(ready, 30):
            raise RuntimeError("live SLAM not ready for goal")
        start = node.pose()
        odom_start = node.odom_xy
        grid = node.grid
        info = grid.info
        p, q = info.origin.position, info.origin.orientation
        yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
        candidate = choose_goal(grid.data, info.width, info.height,
                                info.resolution, (p.x,p.y,yaw), start)
        report.update(start_map_xy=start, start_odom_xy=odom_start,
                      goal_map_xy=candidate[:2] if candidate else None)
        if candidate is None:
            raise RuntimeError("no eligible observed-free corridor")
        x, y, angle = candidate
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.header.stamp.sec, goal.pose.header.stamp.nanosec = divmod(node.last_clock, 10**9)
        goal.pose.pose.position.x, goal.pose.pose.position.y = x, y
        goal.pose.pose.orientation.z = math.sin(angle/2)
        goal.pose.pose.orientation.w = math.cos(angle/2)
        started = time.monotonic()
        start_clock = node.last_clock
        goal_future = node.action.send_goal_async(goal)
        if not wait_until(goal_future.done, 10):
            raise RuntimeError("goal response timeout")
        handle = goal_future.result()
        if handle is None or not handle.accepted:
            raise RuntimeError("goal rejected")
        result_future = handle.get_result_async()
        if not wait_until(result_future.done, args.timeout):
            raise RuntimeError("goal execution timeout")
        wrapped = result_future.result()
        report.update(action_status=int(wrapped.status),
                      error_code=int(wrapped.result.error_code),
                      error_msg=str(wrapped.result.error_msg),
                      elapsed_wall_s=time.monotonic()-started)
        if not wait_until(lambda: node.last_clock > start_clock and node.pose() is not None and node.odom_time is not None
                          and time.monotonic()-node.odom_time < 2, 5):
            raise RuntimeError("fresh final localization unavailable")
        final = node.pose()
        report.update(final_map_xy=final, final_odom_xy=node.odom_xy,
                      final_error_m=math.dist(final, (x,y)),
                      sim_elapsed_s=(node.last_clock-start_clock)/1e9,
                      odom_displacement_m=math.dist(node.odom_xy, odom_start))
        report["passed"] = (wrapped.status == GoalStatus.STATUS_SUCCEEDED
                            and report["error_code"] == 0
                            and report["final_error_m"] <= 0.25
                            and report["odom_displacement_m"] >= 0.3)
    except Exception as exc:
        report["failure"] = str(exc)
    finally:
        try:
            if handle is None and goal_future is not None:
                if wait_until(goal_future.done, 5):
                    handle = goal_future.result()
            if handle is not None and handle.accepted and (result_future is None or not result_future.done()):
                cancel = handle.cancel_goal_async()
                if wait_until(cancel.done, 5):
                    response = cancel.result()
                    report["cancel_acknowledged"] = bool(response.goals_canceling)
                    if result_future is None:
                        result_future = handle.get_result_async()
                    if wait_until(result_future.done, 5):
                        report["cancel_terminal_status"] = int(result_future.result().status)
                else:
                    report["cancel_acknowledged"] = False
        except Exception as exc:
            report["cancel_error"] = str(exc)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        print(json.dumps(report, indent=2))
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
