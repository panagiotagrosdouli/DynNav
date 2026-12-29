"""Native Nav2 action tests with a fixed synthetic grid. No motion controller."""
import argparse
import json
import math
import os
import signal
import subprocess
from collections import deque
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import TransformStamped
from lifecycle_msgs.msg import State, Transition
from lifecycle_msgs.srv import ChangeState, GetState
from nav2_msgs.action import ComputePathToPose
from nav_msgs.msg import OccupancyGrid
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster

W, H = 5, 3
GRID = [0]*5 + [0,100,-1,100,0] + [0]*5
PLANNERS = ("C01", "C01Manhattan")

def bfs(start, goal):
    def free(c):
        x,y = c
        return 0 <= x < W and 0 <= y < H and GRID[y*W+x] == 0
    if not free(start) or not free(goal):
        return None
    q = deque([(start,0)])
    seen = {start}
    while q:
        c,d=q.popleft()
        if c==goal:
            return d
        x,y=c
        for n in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if n not in seen and free(n):
                seen.add(n)
                q.append((n,d+1))
    return None

class Probe(Node):
    def __init__(self):
        super().__init__("c01_native_action_probe")
        qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL,
                       reliability=ReliabilityPolicy.RELIABLE)
        self.pub=self.create_publisher(OccupancyGrid,"/map",qos)
        self.tf=StaticTransformBroadcaster(self)
        t=TransformStamped()
        t.header.frame_id="map"
        t.header.stamp=self.get_clock().now().to_msg()
        t.child_frame_id="base_link"
        t.transform.translation.x=t.transform.translation.y=.5
        t.transform.rotation.w=1.
        self.tf.sendTransform(t)
        grid=OccupancyGrid()
        grid.header=t.header
        grid.info.width=W
        grid.info.height=H
        grid.info.resolution=1.
        grid.info.origin.orientation.w=1.
        grid.data=GRID
        self.pub.publish(grid)
        self.change=self.create_client(ChangeState,"/planner_server/change_state")
        self.state=self.create_client(GetState,"/planner_server/get_state")
        self.action=ActionClient(self,ComputePathToPose,"/compute_path_to_pose")

    def wait(self,future,timeout=40.):
        rclpy.spin_until_future_complete(self,future,timeout_sec=timeout)
        if not future.done():
            raise TimeoutError("ROS future timeout")
        return future.result()

    def lifecycle(self,transition,expected):
        if not self.change.wait_for_service(timeout_sec=40.):
            raise TimeoutError("lifecycle unavailable")
        req=ChangeState.Request()
        req.transition.id=transition
        if not self.wait(self.change.call_async(req),60.).success:
            raise RuntimeError("lifecycle transition rejected")
        if self.wait(self.state.call_async(GetState.Request())).current_state.id!=expected:
            raise RuntimeError("unexpected lifecycle state")

    def request(self,planner,start,goal):
        req=ComputePathToPose.Goal()
        for pose,cell in ((req.start,start),(req.goal,goal)):
            pose.header.frame_id="map"
            pose.pose.position.x=cell[0]+.5
            pose.pose.position.y=cell[1]+.5
            pose.pose.orientation.w=1.
        req.use_start=True
        req.planner_id=planner
        handle=self.wait(self.action.send_goal_async(req))
        if not handle.accepted:
            raise RuntimeError("action rejected")
        wrapped=self.wait(handle.get_result_async())
        path=[(math.floor(p.pose.position.x),math.floor(p.pose.position.y))
              for p in wrapped.result.path.poses]
        expected=bfs(start,goal)
        ok=(wrapped.status==GoalStatus.STATUS_SUCCEEDED and wrapped.result.error_code==0
            and expected is not None and len(path)==expected+1
            and path[0]==start and path[-1]==goal
            and wrapped.result.path.header.frame_id=="map"
            and all(0<=x<W and 0<=y<H and GRID[y*W+x]==0 for x,y in path)
            and all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(path,path[1:], strict=False)))
        if expected is None:
            ok=(wrapped.status==GoalStatus.STATUS_ABORTED and not path and
                wrapped.result.error_code in (ComputePathToPose.Result.NO_VALID_PATH,
                    ComputePathToPose.Result.GOAL_OCCUPIED,ComputePathToPose.Result.START_OCCUPIED))
        return dict(planner=planner,start=start,goal=goal,bfs_cost=expected,path=path,
                    status=wrapped.status,error_code=wrapped.result.error_code,
                    error_msg=wrapped.result.error_msg,passed=ok)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--params",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="47" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("requires isolated local simulation ROS domain")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).resolve().parents[1]
    revision=subprocess.check_output(["git","-c",f"safe.directory={root}","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    report=dict(source_commit=revision,scope="native ROS2 synthetic costmap action tests",
                physical_robot_trials=0,closed_loop_motion=False,rows=[],passed=False)
    rclpy.init()
    probe=Probe()
    log_path=args.output.parent/"planner_server.log"
    with log_path.open("w") as log:
        proc=subprocess.Popen(["ros2","run","nav2_planner","planner_server","--ros-args",
            "--params-file",str(args.params.resolve())],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            probe.lifecycle(Transition.TRANSITION_CONFIGURE,State.PRIMARY_STATE_INACTIVE)
            probe.lifecycle(Transition.TRANSITION_ACTIVATE,State.PRIMARY_STATE_ACTIVE)
            if not probe.action.wait_for_server(timeout_sec=30.):
                raise TimeoutError("action unavailable")
            for planner in PLANNERS:
                for start,goal in (((0,0),(4,2)),((4,2),(0,0)),((0,0),(0,0)),((0,0),(2,1)),((0,0),(1,1))):
                    report["rows"].append(probe.request(planner,start,goal))
                    args.output.write_text(json.dumps(report,indent=2)+"\n")
            # Exercise the actual onsite planning-only client in this isolated,
            # fixed-grid ROS graph, with no controller or hardware.
            shadow_output=args.output.parent/"shadow.json"
            shadow=subprocess.run([
                "python3",str(root/"contributions/01_learned_astar/experiments/c01_shadow_probe.py"),
                "--start","0.5","0.5","0","--goal","4.5","2.5","0",
                "--order","learned-first","--operator-approved-idle",
                "--output",str(shadow_output)],timeout=120,check=False)
            report["shadow_probe_returncode"]=shadow.returncode
            shadow_report=json.loads(shadow_output.read_text())
            report["shadow_readback_passed"]=(shadow.returncode==0
                and shadow_report["passed"] is True
                and shadow_report["identical_external_readbacks"] is True
                and shadow_report["identical_costmap_verified"] is False
                and len(shadow_report["rows"])==2
                and all(r["observed_grid_check"]["bfs_cost"]==6
                        for r in shadow_report["rows"]))
            probe.lifecycle(Transition.TRANSITION_DEACTIVATE,State.PRIMARY_STATE_INACTIVE)
            probe.lifecycle(Transition.TRANSITION_CLEANUP,State.PRIMARY_STATE_UNCONFIGURED)
            text=log_path.read_text()
            report["learned_trace_present"]="C01 planner=C01 learned=1" in text
            report["baseline_trace_present"]="C01 planner=C01Manhattan learned=0" in text
            report["passed"]=(len(report["rows"])==10 and all(r["passed"] for r in report["rows"])
                and report["learned_trace_present"] and report["baseline_trace_present"]
                and report["shadow_readback_passed"])
        except Exception as exc:
            report["failure"]=str(exc)
        finally:
            args.output.write_text(json.dumps(report,indent=2)+"\n")
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGINT)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL)
                    proc.wait(timeout=5)
            probe.destroy_node()
            rclpy.try_shutdown()
    print(json.dumps(report,indent=2))
    return 0 if report["passed"] else 1

if __name__=="__main__":
    raise SystemExit(main())
