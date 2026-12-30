"""Staged lifecycle startup in isolated Gazebo CI; never sends motion goals."""
import argparse
import json
import os
from pathlib import Path
import time

import rclpy
from lifecycle_msgs.msg import State, Transition
from lifecycle_msgs.srv import ChangeState, GetState
from rcl_interfaces.srv import GetParameters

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

    def managed_nodes(manager):
        """Read the node list from the manager; a repeated read is harmless."""
        for attempt in range(1, 7):
            report["manager_query_attempts"] = attempt
            try:
                request = GetParameters.Request(names=["node_names"])
                values = call(GetParameters, f"/{manager}/get_parameters", request, 15.).values
                break
            except TimeoutError:
                if attempt == 6:
                    raise
        names = list(values[0].string_array_value) if values else []
        if not names:
            raise RuntimeError(f"{manager} reported no managed nodes")
        return names

    def advance(name, transition, source, target):
        """Run one lifecycle transition and verify the state it produced.

        A lost response is resolved by reading the node's state, never assumed.
        The request is sent again only while the node is still in its old state.
        """
        attempts = 0
        while True:
            current = state_retry(name)
            if current == target:
                break
            if current != source or attempts == 3:
                raise RuntimeError(f"{name} in state {current} after {attempts} attempts at {transition}")
            attempts += 1
            try:
                if not call(ChangeState, f"/{name}/change_state",
                            ChangeState.Request(transition=Transition(id=transition)), 30.).success:
                    raise RuntimeError(f"{name} rejected transition {transition}")
            except TimeoutError:
                report["lost_transition_responses"] = report.get("lost_transition_responses", 0) + 1
                settle(name)

    def state_retry(name):
        for attempt in range(4):
            try:
                return call(GetState, f"/{name}/get_state", GetState.Request(), 10.).current_state.id
            except TimeoutError:
                if attempt == 3:
                    raise

    def settle(name):
        """Wait until the node has left any transitional state."""
        deadline = time.monotonic() + 60.
        primary = (State.PRIMARY_STATE_UNCONFIGURED, State.PRIMARY_STATE_INACTIVE, State.PRIMARY_STATE_ACTIVE)
        while state_retry(name) not in primary:
            if time.monotonic() > deadline:
                raise TimeoutError(f"{name} stuck in a transition")
            time.sleep(.5)

    def startup(manager):
        # Nav2's manager waits for ever when one service response is lost, which
        # stalled about one CI run in four. Perform its configure and activate
        # passes here, in its own node order, and verify every resulting state.
        # The manager stays idle, so it does not supervise the nodes afterwards.
        names = managed_nodes(manager)
        report["managed_nodes"] = names
        report["stages"].append("navigation_manager_callback_ready")
        for name in names:
            advance(name, Transition.TRANSITION_CONFIGURE,
                    State.PRIMARY_STATE_UNCONFIGURED, State.PRIMARY_STATE_INACTIVE)
        report["stages"].append("navigation_nodes_configured")
        for name in names:
            advance(name, Transition.TRANSITION_ACTIVATE,
                    State.PRIMARY_STATE_INACTIVE, State.PRIMARY_STATE_ACTIVE)

    def sensors():
        c = node.snapshot()["checks"]
        return all(c[k] for k in ("clock_advanced", "fresh_valid_scan",
                                  "fresh_valid_odom", "tf_odom_base"))

    try:
        # Sensor and odom TF readiness precedes any lifecycle activation.
        wait(sensors, 120.)
        report["stages"].append("clock_scan_odom_tf_ready")
        # SLAM Toolbox may have inherited the false autostart argument.
        if state_retry("slam_toolbox") == State.PRIMARY_STATE_UNCONFIGURED:
            advance("slam_toolbox", Transition.TRANSITION_CONFIGURE,
                    State.PRIMARY_STATE_UNCONFIGURED, State.PRIMARY_STATE_INACTIVE)
        if state_retry("slam_toolbox") == State.PRIMARY_STATE_INACTIVE:
            advance("slam_toolbox", Transition.TRANSITION_ACTIVATE,
                    State.PRIMARY_STATE_INACTIVE, State.PRIMARY_STATE_ACTIVE)
        if state_retry("slam_toolbox") != State.PRIMARY_STATE_ACTIVE:
            raise RuntimeError("slam_toolbox not active")
        wait(lambda: sensors() and all(node.snapshot()["checks"][k]
             for k in ("valid_live_map", "tf_map_odom")), 90.)
        report["stages"].append("slam_and_map_tf_ready")
        # A rejected or failed transition is final here. The caller may start a
        # fresh simulation and keeps each attempt's report.
        # The independent occupancy exporter writes map artifacts directly.
        # Map saver activation is not a prerequisite for live navigation.
        report["map_saver_gate"] = "not required for this direct occupancy-export protocol"
        report["stages"].append("direct_occupancy_export_selected")
        startup("lifecycle_manager_navigation")
        report["stages"].append("navigation_nodes_active")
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
