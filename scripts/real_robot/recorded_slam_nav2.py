"""Planning-only native Nav2 action benchmark on the verified recorded Dingo SLAM map."""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from scipy.ndimage import distance_transform_edt, label

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"experiments"))
sys.path.insert(0,str(ROOT/"contributions/01_learned_astar/experiments"))
sys.path.insert(0,str(ROOT/"scripts/dedicated_robot"))
MAP_SHA="a731723f2d5ce8cfd68824725067dab946789da279c20098283ce760b28602f1"
GRID_SHA="0fc2d09610529481c19dd34f4b8a86c3da87d2ea39d4ab4a1c6e39efa220923b"


def prepare(path):
    with path.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    if sha!=MAP_SHA:raise ValueError("unexpected retained original SLAM artifact")
    with np.load(path,allow_pickle=False) as m:
        raw=m["occupancy"];res=float(m["resolution_m"]);origin=m["origin_xyz_m"];q=m["origin_quaternion_xyzw"]
    if raw.shape!=(554,412) or hashlib.sha256(raw.astype("<i2").tobytes()).hexdigest()!=GRID_SHA:
        raise ValueError("map geometry/hash mismatch")
    if not math.isclose(res,.05,abs_tol=1e-8) or not np.allclose(q,[0.,0.,0.,1.]) or not np.isfinite(origin).all():
        raise ValueError("unsupported map metadata")
    # Derived conservative mask: unknown and nonzero occupancy blocked, with
    # declared hypothetical disk clearance plus adjacent-cell extent.
    clearance=.25
    free=distance_transform_edt(np.pad(raw==0,1,constant_values=False))[1:-1,1:-1]*res > clearance+math.sqrt(2)*res
    groups,n=label(free)
    counts=np.bincount(groups.ravel());counts[0]=0
    cells=np.argwhere(groups==counts.argmax())
    if len(cells)<100:raise ValueError("no sufficiently large observed-free component")
    # Fixed quantile locations in row-major order, not tuned to planner results.
    pairs=[]
    for a,b in ((.05,.95),(.15,.80),(.25,.65),(.35,.90),(.45,.10),(.55,.85),(.70,.20),(.95,.05)):
        start=tuple(int(x) for x in cells[int(a*(len(cells)-1))][::-1])
        goal=tuple(int(x) for x in cells[int(b*(len(cells)-1))][::-1])
        if start==goal:raise ValueError("degenerate fixed query")
        pairs.append((start,goal))
    return raw,res,origin,free,pairs,dict(clearance_m=clearance,free_cells=int(free.sum()),components=int(n),
        largest_component_cells=len(cells),derived_grid_sha256=hashlib.sha256(np.where(free,0,100).astype("i1").tobytes()).hexdigest())


def run(path,out,report):
    import base64

    import rclpy
    from action_msgs.msg import GoalStatus
    from c01_shadow_probe import check_path, snapshot_record
    from geometry_msgs.msg import TransformStamped
    from lifecycle_msgs.msg import State, Transition
    from lifecycle_msgs.srv import ChangeState, GetState
    from nav2_msgs.action import ComputePathToPose
    from nav2_msgs.srv import GetCostmap
    from nav_msgs.msg import OccupancyGrid
    from rclpy.action import ActionClient
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
    from record_mission import stop_process
    from ros2_c01_nav2_action_probe import Probe
    from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster

    raw,res,origin,free,pairs,meta=prepare(path);report.update(meta)
    h,w=free.shape
    def point(c):return [float(origin[0]+(c[0]+.5)*res),float(origin[1]+(c[1]+.5)*res)]
    params=yaml.safe_load((ROOT/"experiments/config/c01_nav2_action_probe.yaml").read_text())
    c=params["global_costmap"]["global_costmap"]["ros__parameters"]
    c.update(width=int(math.ceil(w*res)),height=int(math.ceil(h*res)),resolution=res,origin_x=float(origin[0]),origin_y=float(origin[1]))
    p=out/"planner.yaml";p.write_text(yaml.safe_dump(params))
    rclpy.init()
    # Reuse tested lifecycle and wait helpers, but never initialize the
    # synthetic-map Probe constructor. Explicit virtual TF is planning-only.
    class RecordedProbe(Probe):
        def __init__(self):
            Node.__init__(self,"recorded_map_planning_probe")
            qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL,reliability=ReliabilityPolicy.RELIABLE)
            self.pub=self.create_publisher(OccupancyGrid,"/map",qos)
            self.tf=StaticTransformBroadcaster(self)
            t=TransformStamped();t.header.frame_id="map";t.header.stamp=self.get_clock().now().to_msg()
            t.child_frame_id="base_link";t.transform.translation.x,t.transform.translation.y=point(pairs[0][0]);t.transform.rotation.w=1.
            self.tf.sendTransform(t)
            grid=OccupancyGrid();grid.header=t.header
            grid.info.width=w;grid.info.height=h;grid.info.resolution=res
            grid.info.origin.position.x=float(origin[0]);grid.info.origin.position.y=float(origin[1]);grid.info.origin.orientation.w=1.
            grid.data=np.where(free,0,100).astype("i1").ravel().tolist();self.pub.publish(grid)
            self.change=self.create_client(ChangeState,"/planner_server/change_state")
            self.state=self.create_client(GetState,"/planner_server/get_state")
            self.action=ActionClient(self,ComputePathToPose,"/compute_path_to_pose")
            self.costmap=self.create_client(GetCostmap,"/global_costmap/get_costmap")

    probe=RecordedProbe();proc=None
    try:
        with (out/"planner.log").open("w") as log:
            proc=subprocess.Popen(["ros2","run","nav2_planner","planner_server","--ros-args","--params-file",str(p.resolve())],
                                  stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            probe.lifecycle(Transition.TRANSITION_CONFIGURE,State.PRIMARY_STATE_INACTIVE)
            probe.lifecycle(Transition.TRANSITION_ACTIVATE,State.PRIMARY_STATE_ACTIVE)
            if not probe.action.wait_for_server(timeout_sec=30.) or not probe.costmap.wait_for_service(timeout_sec=20.):
                raise RuntimeError("native action or costmap unavailable")
            def capture():
                snap=snapshot_record(probe.wait(probe.costmap.call_async(GetCostmap.Request()),10.).map,"map")
                g=snap["geometry"]
                if (g["width"],g["height"])!=(w,h) or not math.isclose(g["resolution"],res,abs_tol=1e-8) or not np.allclose(g["origin"][:2],origin[:2],atol=1e-6,rtol=0.):
                    raise ValueError("actual master geometry differs from verified map")
                observed=np.frombuffer(base64.b64decode(snap["raw_base64"]),dtype=np.uint8).reshape(h,w)
                if not np.array_equal(observed==0,free):
                    raise ValueError("actual master free cells differ from conservative source")
                return snap
            snap=capture();(out/"external_master_snapshot.json").write_text(json.dumps(snap,indent=2)+"\n")
            for i,(start,goal) in enumerate(pairs):
                a,b=point(start),point(goal)
                for planner in (("C01","C01Manhattan") if i%2==0 else ("C01Manhattan","C01")):
                    before=capture();req=ComputePathToPose.Goal();req.use_start=True;req.planner_id=planner
                    for pose,xy in ((req.start,a),(req.goal,b)):
                        pose.header.frame_id="map";pose.header.stamp=probe.get_clock().now().to_msg()
                        pose.pose.position.x,pose.pose.position.y=xy;pose.pose.orientation.w=1.
                    t=time.monotonic();handle=probe.wait(probe.action.send_goal_async(req))
                    if not handle.accepted:raise RuntimeError("native planning action rejected")
                    wrapped=probe.wait(handle.get_result_async());elapsed=(time.monotonic()-t)*1000
                    after=capture()
                    path_xy=[(x.pose.position.x,x.pose.position.y) for x in wrapped.result.path.poses]
                    check=check_path(before,path_xy,a,b)
                    passed=(before["sha256"]==after["sha256"]==snap["sha256"] and wrapped.status==GoalStatus.STATUS_SUCCEEDED
                            and wrapped.result.error_code==0 and wrapped.result.path.header.frame_id=="map" and check["matches_observed_grid"])
                    report["rows"].append(dict(query=i,planner=planner,start_cell=start,goal_cell=goal,
                        status=wrapped.status,error_code=wrapped.result.error_code,passed=passed,wall_ms=elapsed,
                        external_readback_sha256=before["sha256"],check=check,path_xy=path_xy))
                    (out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
            probe.lifecycle(Transition.TRANSITION_DEACTIVATE,State.PRIMARY_STATE_INACTIVE)
            probe.lifecycle(Transition.TRANSITION_CLEANUP,State.PRIMARY_STATE_UNCONFIGURED)
        report["passed"]=len(report["rows"])==16 and all(r["passed"] for r in report["rows"])
    finally:
        if proc is not None:report["planner_stop"]=stop_process(proc)
        probe.destroy_node();rclpy.try_shutdown()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--map",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="181" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        p.error("isolated local planning-only domain required")
    a.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,rows=[],source_run=49659260905,source_artifact=16937209327,map_sha256=MAP_SHA,
        original_occupancy_sha256=GRID_SHA,physical_dynnav_trials=0,actuation_commanded=False,closed_loop_motion=False,
        scope="actual C++ Nav2 ComputePathToPose on conservative grid derived from real Dingo SLAM map; virtual query poses, external costmap readback and independent BFS; no measured path execution or calibrated footprint/ground-truth map claim")
    try:run(a.map,a.out,report)
    except Exception as exc:report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
