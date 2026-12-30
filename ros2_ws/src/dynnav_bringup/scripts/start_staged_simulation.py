"""Staged lifecycle startup in isolated Gazebo CI; never sends motion goals."""
import argparse
import json
import os
from pathlib import Path
import time

import rclpy
from lifecycle_msgs.msg import State, Transition
from lifecycle_msgs.srv import ChangeState, GetState
from nav2_msgs.srv import ManageLifecycleNodes
from std_srvs.srv import Trigger

from probe_live_slam import Probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulation-only", action="store_true", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (os.environ.get("ROS_DOMAIN_ID") != "76" or
            os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST"):
        parser.error("requires isolated local simulation ROS graph")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    report = {"scope": "simulation lifecycle only; no motion goals",
              "physical_robot_trials": 0, "stages": [], "passed": False}
    rclpy.init()
    node = Probe()

    def wait(predicate, seconds):
        deadline = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
            if predicate():
                return
        raise TimeoutError("stage timed out")

    def call(service_type, name, request, seconds=30.):
        client = node.create_client(service_type, name)
        try:
            if not client.wait_for_service(timeout_sec=15.):
                raise TimeoutError(f"unavailable service {name}")
            future = client.call_async(request)
            try:
                wait(future.done, seconds)
            except TimeoutError as exc:
                raise TimeoutError(f"response timeout: {name}") from exc
            return future.result()
        finally:
            node.destroy_client(client)

    def state(name):
        return call(GetState, f"/{name}/get_state", GetState.Request()).current_state.id

    def change(name, transition):
        req = ChangeState.Request()
        req.transition.id = transition
        if not call(ChangeState, f"/{name}/change_state", req).success:
            raise RuntimeError(f"{name} rejected transition {transition}")

    def startup(manager):
        # The lifecycle manager advertises services before its internal
        # service-client initialization and executor are ready.
        # Require a read-only callback response, not discovery alone.
        # A response can be lost while DDS endpoints are still matching. The query
        # is read-only, so repeat it with a new client and record every attempt.
        for attempt in range(1, 7):
            report["manager_query_attempts"] = attempt
            try:
                status=call(Trigger,f"/{manager}/is_active",Trigger.Request(),15.)
                break
            except TimeoutError:
                if attempt == 6:
                    raise
        report["manager_initially_active"]=bool(status.success)
        if status.success:
            raise RuntimeError(f"{manager} unexpectedly active before startup")
        report["stages"].append("navigation_manager_callback_ready")
        req = ManageLifecycleNodes.Request()
        req.command = ManageLifecycleNodes.Request.STARTUP
        if not call(ManageLifecycleNodes, f"/{manager}/manage_nodes", req, 75.).success:
            raise RuntimeError(f"{manager} startup rejected")

    def sensors():
        c = node.snapshot()["checks"]
        return all(c[k] for k in ("clock_advanced", "fresh_valid_scan",
                                  "fresh_valid_odom", "tf_odom_base"))

    try:
        # Sensor and odom TF readiness precedes any lifecycle activation.
        wait(sensors, 120.)
        report["stages"].append("clock_scan_odom_tf_ready")
        # SLAM Toolbox may have inherited the false autostart argument.
        if state("slam_toolbox") == State.PRIMARY_STATE_UNCONFIGURED:
            change("slam_toolbox", Transition.TRANSITION_CONFIGURE)
        if state("slam_toolbox") == State.PRIMARY_STATE_INACTIVE:
            change("slam_toolbox", Transition.TRANSITION_ACTIVATE)
        if state("slam_toolbox") != State.PRIMARY_STATE_ACTIVE:
            raise RuntimeError("slam_toolbox not active")
        wait(lambda: sensors() and all(node.snapshot()["checks"][k]
             for k in ("valid_live_map", "tf_map_odom")), 90.)
        report["stages"].append("slam_and_map_tf_ready")
        # Do not retry or bypass state changes here; retain the actual outcome.
        # The caller may start a fresh simulation and keeps each attempt's report.
        # The independent occupancy exporter writes map artifacts directly.
        # Map saver activation is not a prerequisite for live navigation.
        report["map_saver_gate"] = "not required for this direct occupancy-export protocol"
        report["stages"].append("direct_occupancy_export_selected")
        startup("lifecycle_manager_navigation")
        report["stages"].append("navigation_manager_started")
        wait(lambda: all(node.snapshot()["checks"].values()), 30.)
        report["passed"] = True
    except Exception as exc:
        report["failure"] = str(exc)
    finally:
        report["readiness"] = node.snapshot()
        args.out.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2), flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
