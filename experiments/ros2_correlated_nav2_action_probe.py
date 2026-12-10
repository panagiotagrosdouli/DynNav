"""Live ROS 2 ComputePathToPose requests on a deterministic synthetic costmap.

No robot/controller is launched. The executed-transition messages are explicit
test stimuli, not measurements of physical motion.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped, TransformStamped
from lifecycle_msgs.msg import State, Transition
from lifecycle_msgs.srv import ChangeState, GetState
from nav2_msgs.action import ComputePathToPose
from nav_msgs.msg import OccupancyGrid
from rclpy.action import ActionClient
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String
from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster


class Probe(Node):
    def __init__(self):
        super().__init__("dynnav_live_correlated_probe")
        self.map_pub = self.create_publisher(OccupancyGrid, "/map", QoSProfile(
            depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
            reliability=ReliabilityPolicy.RELIABLE))
        self.transitions = self.create_publisher(String, "/dynnav/executed_transition", 50)
        self.reset = self.create_publisher(String, "/dynnav/reset_history", 10)
        self.change = self.create_client(ChangeState, "/planner_server/change_state")
        self.state = self.create_client(GetState, "/planner_server/get_state")
        self.action = ActionClient(self, ComputePathToPose, "/compute_path_to_pose")
        self.tf = StaticTransformBroadcaster(self)
        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = "map"
        transform.child_frame_id = "base_link"
        transform.transform.translation.x = .5
        transform.transform.translation.y = .5
        transform.transform.rotation.w = 1.
        self.tf.sendTransform(transform)
        grid = OccupancyGrid()
        grid.header.frame_id = "map"
        grid.header.stamp = self.get_clock().now().to_msg()
        grid.info.width = 5
        grid.info.height = 3
        grid.info.resolution = 1.
        grid.info.origin.orientation.w = 1.
        grid.data = [0]*5 + [0,100,100,100,0] + [0]*5
        self.map_pub.publish(grid)

    def await_future(self, future, timeout=30.):
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout)
        if not future.done():
            raise TimeoutError("ROS future did not complete")
        return future.result()

    def lifecycle(self, transition, expected):
        if not self.change.wait_for_service(timeout_sec=40.):
            raise TimeoutError("planner lifecycle service unavailable")
        req = ChangeState.Request()
        req.transition.id = transition
        response = self.await_future(self.change.call_async(req), 60.)
        if not response.success:
            raise RuntimeError(f"planner lifecycle transition {transition} rejected")
        current = self.await_future(self.state.call_async(GetState.Request()))
        if current.current_state.id != expected:
            raise RuntimeError(f"unexpected lifecycle state {current.current_state.label}")

    def stimulus(self, publisher, message):
        deadline = time.monotonic() + 10.
        while publisher.get_subscription_count() < 3 and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=.1)
        if publisher.get_subscription_count() < 3:
            raise RuntimeError("expected three history plugin subscriptions")
        publisher.publish(String(data=message))
        if not publisher.wait_for_all_acked(Duration(seconds=3.)):
            raise TimeoutError("history stimulus DDS acknowledgement missing")
        # A DDS acknowledgement alone is not a callback acknowledgement.
        # Allow callbacks to run, then verify their effect through the action.
        deadline = time.monotonic() + .5
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=.05)

    def pose(self, cell):
        pose = PoseStamped()
        pose.header.frame_id = "map"
        pose.pose.position.x = cell[0]+.5
        pose.pose.position.y = cell[1]+.5
        pose.pose.orientation.w = 1.
        return pose

    def request(self, name, planner, start, goal, expected_steps):
        req = ComputePathToPose.Goal()
        req.start = self.pose(start)
        req.goal = self.pose(goal)
        req.use_start = True
        req.planner_id = planner
        handle = self.await_future(self.action.send_goal_async(req))
        if not handle.accepted:
            raise RuntimeError(f"{name}: action rejected")
        response = self.await_future(handle.get_result_async())
        result = response.result
        path = [(math.floor(p.pose.position.x),math.floor(p.pose.position.y))
                for p in result.path.poses]
        row = {"case":name,"planner":planner,"start":start,"goal":goal,
               "expected_steps":expected_steps,"action_status":response.status,
               "error_code":result.error_code,"error_msg":result.error_msg,
               "path":path,"steps":len(path)-1 if path else None}
        print("LIVE_NAV2_ROW "+json.dumps(row,sort_keys=True),flush=True)
        if expected_steps is None:
            assert response.status == GoalStatus.STATUS_ABORTED, row
            assert result.error_code == ComputePathToPose.Result.NO_VALID_PATH, row
            assert not path,row
        else:
            assert response.status == GoalStatus.STATUS_SUCCEEDED and result.error_code == 0,row
            assert result.path.header.frame_id == "map",row
            assert all(p.header.frame_id == "map" for p in result.path.poses),row
            assert path[0] == start and path[-1] == goal and len(path)-1 == expected_steps,row
            assert all(0<=x<5 and 0<=y<3 and (x,y) not in {(1,1),(2,1),(3,1)}
                       for x,y in path),row
            assert all(abs(a[0]-b[0])+abs(a[1]-b[1])==1
                       for a,b in zip(path,path[1:],strict=False)),row
        return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--params",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    # Check provenance before launching any ROS process. Trust only this explicit
    # checkout path for Git inside the root-owned CI container, not all repos.
    root = Path(__file__).resolve().parents[1]
    revision = subprocess.check_output(
        ["git", "-c", f"safe.directory={root}", "-C", str(root), "rev-parse", "HEAD"],
        text=True,
    ).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("invalid checkout revision")
    expected = os.environ.get("DYNNAV_EXPECTED_REVISION")
    if expected and revision != expected:
        raise ValueError(f"checkout revision mismatch: {revision} != {expected}")
    rclpy.init()
    probe=Probe()
    rows=[]
    log_path=args.output.parent/"planner_server.log"
    with log_path.open("w") as log:
        proc=subprocess.Popen(["ros2","run","nav2_planner","planner_server","--ros-args",
                               "--params-file",str(args.params.resolve())],
                              stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            probe.lifecycle(Transition.TRANSITION_CONFIGURE,State.PRIMARY_STATE_INACTIVE)
            probe.lifecycle(Transition.TRANSITION_ACTIVATE,State.PRIMARY_STATE_ACTIVE)
            if not probe.action.wait_for_server(timeout_sec=30.):
                raise TimeoutError("ComputePathToPose unavailable")
            def request(*args):
                rows.append(probe.request(*args))
            request("positive_soft_detour","PositiveSoft",(0,0),(4,1),7)
            request("positive_hard_detour","PositiveHard",(0,0),(4,1),7)
            request("negative_hard_direct","NegativeHard",(0,0),(4,1),5)
            request("planned_trigger_only","PositiveHard",(0,0),(2,0),2)
            request("planned_path_does_not_activate","PositiveHard",(2,0),(4,1),3)
            probe.stimulus(probe.transitions,"2:0>1:0")
            request("reverse_does_not_activate","PositiveHard",(2,0),(4,1),3)
            probe.stimulus(probe.transitions,"1:0>2:0")
            request("first_observed_trigger_detour","PositiveHard",(2,0),(4,1),9)
            probe.stimulus(probe.transitions,"2:0>3:0")
            request("positive_history_rejects","PositiveHard",(3,0),(4,1),None)
            request("positive_history_still_rejects","PositiveHard",(3,0),(4,1),None)
            request("negative_history_accepts","NegativeHard",(3,0),(4,1),2)
            probe.stimulus(probe.reset,"controlled test reset")
            request("explicit_reset_restores_feasibility","PositiveHard",(3,0),(4,1),2)
            probe.lifecycle(Transition.TRANSITION_DEACTIVATE,State.PRIMARY_STATE_INACTIVE)
            probe.lifecycle(Transition.TRANSITION_CLEANUP,State.PRIMARY_STATE_UNCONFIGURED)
            report={"evidence_class":"live_ros2_nav2_action_fixed_synthetic_costmap",
                    "requests":len(rows),"succeeded":sum(r["error_code"]==0 for r in rows),
                    "expected_no_valid_path":sum(r["expected_steps"] is None for r in rows),
                    "physical_robot_trials":0,"closed_loop_motion":False,
                    "transition_stimuli":"synthetic ROS String messages",
                    "source_commit":revision,
                    "rows":rows}
            args.output.write_text(json.dumps(report,indent=2)+"\n")
            print("LIVE_NAV2_META "+json.dumps({k:v for k,v in report.items() if k!="rows"},sort_keys=True),flush=True)
        finally:
            import signal
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGINT)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL)
                    proc.wait(timeout=5)
            probe.destroy_node()
            rclpy.try_shutdown()
            print(log_path.read_text()[-16000:],flush=True)


if __name__=="__main__":
    main()
