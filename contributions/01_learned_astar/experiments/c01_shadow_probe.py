"""Read-only planning comparison via ComputePathToPose; never sends motion goals.

Run only with the onsite operator's approval on an idle robot/ROS domain.
Explicit start/goal in the verified global frame. This does not certify physical
origin, map equality between requests, robot safety or controller execution.
"""
import argparse
import base64
import hashlib
import json
import math
import time
from collections import deque
from pathlib import Path


def snapshot_record(msg, frame):
    """Preserve raw uint8 cost values and geometry; timestamps are not hashed."""
    m = msg.metadata
    p, q = m.origin.position, m.origin.orientation
    geometry = dict(frame=msg.header.frame_id, width=int(m.size_x), height=int(m.size_y),
                    resolution=float(m.resolution), origin=[p.x,p.y,p.z,q.x,q.y,q.z,q.w])
    raw = bytes(msg.data)
    if (geometry["frame"] != frame or m.layer != "master" or m.size_x <= 0 or m.size_y <= 0
            or m.size_x*m.size_y > 2_000_000 or len(raw) != m.size_x*m.size_y
            or not math.isfinite(m.resolution) or m.resolution <= 0
            or not all(math.isfinite(v) for v in geometry["origin"])
            or any(abs(v) > 1e-9 for v in (q.x,q.y,q.z))
            or abs(abs(q.w)-1.) > 1e-9):
        raise ValueError("invalid or unsupported master costmap geometry")
    encoded = json.dumps(geometry, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return dict(geometry=geometry, sha256=hashlib.sha256(encoded+b"\n"+raw).hexdigest(),
                raw_base64=base64.b64encode(raw).decode("ascii"),
                stamp=[msg.header.stamp.sec,msg.header.stamp.nanosec])


def check_path(snapshot, path, start, goal):
    """Independent BFS and four-neighbor validation on the observed readback."""
    g = snapshot["geometry"]
    w,h,res = g["width"],g["height"],g["resolution"]
    ox,oy = g["origin"][:2]
    raw = base64.b64decode(snapshot["raw_base64"], validate=True)
    def cell(point):
        if not all(math.isfinite(v) for v in point[:2]):
            raise ValueError("nonfinite path")
        x,y = math.floor((point[0]-ox)/res),math.floor((point[1]-oy)/res)
        return y*w+x if 0<=x<w and 0<=y<h else -1
    s,t = cell(start),cell(goal)
    def free(c):
        return 0<=c<len(raw) and raw[c]==0
    cells=[]
    for point in path:
        c=cell(point)
        if not cells or c!=cells[-1]:
            cells.append(c)
    expected=None
    if free(s) and free(t):
        queue=deque([(s,0)])
        seen={s}
        while queue:
            p,d=queue.popleft()
            if p==t:
                expected=d
                break
            x,y=p%w,p//w
            for n in (p+1 if x+1<w else -1,p-1 if x>0 else -1,
                      p+w if y+1<h else -1,p-w if y>0 else -1):
                if free(n) and n not in seen:
                    seen.add(n)
                    queue.append((n,d+1))
    valid=(expected is not None and bool(cells) and cells[0]==s and cells[-1]==t
           and all(free(c) for c in cells)
           and all(abs(a%w-b%w)+abs(a//w-b//w)==1 for a,b in zip(cells,cells[1:], strict=False))
           and len(cells)-1==expected and math.dist(path[0],start[:2])<=1e-6
           and math.dist(path[-1],goal[:2])<=1e-6)
    return dict(bfs_cost=expected, observed_path_cost=len(cells)-1 if cells else None,
                matches_observed_grid=bool(valid))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start",type=float,nargs=3,required=True,metavar=("X","Y","YAW"))
    parser.add_argument("--goal",type=float,nargs=3,required=True,metavar=("X","Y","YAW"))
    parser.add_argument("--frame",default="map")
    parser.add_argument("--costmap-service",default="/global_costmap/get_costmap")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--order",choices=("learned-first","baseline-first"),required=True)
    parser.add_argument("--operator-approved-idle",action="store_true",required=True)
    args=parser.parse_args()
    if not args.frame or not all(math.isfinite(x) for x in args.start+args.goal):
        parser.error("finite verified poses and frame required")
    if args.output.exists():
        parser.error("refusing to overwrite existing evidence")
    import rclpy
    from action_msgs.msg import GoalStatus
    from nav2_msgs.action import ComputePathToPose
    from nav2_msgs.srv import GetCostmap
    from rclpy.action import ActionClient
    from rclpy.node import Node
    rclpy.init()
    node=Node("c01_shadow_planning_only")
    client=ActionClient(node,ComputePathToPose,"/compute_path_to_pose")
    costmap=node.create_client(GetCostmap,args.costmap_service)
    report=dict(scope="shadow planning only; no motion requested",physical_robot_trials=0,
                frame=args.frame,start=args.start,goal=args.goal,order=args.order,
                identical_costmap_verified=False, identical_external_readbacks=False,
                costmap_service=args.costmap_service, snapshots=[], rows=[],passed=False)
    def wait(future,seconds=20.):
        rclpy.spin_until_future_complete(node,future,timeout_sec=seconds)
        if not future.done():
            raise TimeoutError("planning action timeout")
        return future.result()
    try:
        if not client.wait_for_server(timeout_sec=10.):
            raise RuntimeError("planner action unavailable")
        if not costmap.wait_for_service(timeout_sec=10.):
            raise RuntimeError("raw master costmap service unavailable")
        def capture(label):
            row=snapshot_record(wait(costmap.call_async(GetCostmap.Request()),10.).map,args.frame)
            row["label"]=label
            report["snapshots"].append(row)
            return row
        ids=["C01","C01Manhattan"]
        if args.order=="baseline-first":
            ids.reverse()
        for name in ids:
            before=capture(name+"_before")
            req=ComputePathToPose.Goal()
            req.planner_id=name
            req.use_start=True
            for pose,values in ((req.start,args.start),(req.goal,args.goal)):
                pose.header.frame_id=args.frame
                pose.header.stamp=node.get_clock().now().to_msg()
                x,y,yaw=values
                pose.pose.position.x=x
                pose.pose.position.y=y
                pose.pose.orientation.z=math.sin(yaw/2)
                pose.pose.orientation.w=math.cos(yaw/2)
            t=time.monotonic()
            handle=wait(client.send_goal_async(req))
            if not handle.accepted:
                raise RuntimeError(f"{name} rejected")
            future=handle.get_result_async()
            try:
                wrapped=wait(future)
            except TimeoutError:
                wait(handle.cancel_goal_async(),5.)
                raise
            elapsed_ms=(time.monotonic()-t)*1000
            after=capture(name+"_after")
            path=[(p.pose.position.x,p.pose.position.y) for p in wrapped.result.path.poses]
            check=check_path(before,path,args.start,args.goal)
            report["rows"].append(dict(planner_id=name,status=wrapped.status,error_code=wrapped.result.error_code,
                error_msg=wrapped.result.error_msg,wall_ms=elapsed_ms, before_sha256=before["sha256"], after_sha256=after["sha256"],
                observed_grid_check=check,
                path_frame=wrapped.result.path.header.frame_id,path=path,
                path_length_m=sum(math.dist(a,b) for a,b in zip(path,path[1:], strict=False)),
                succeeded=wrapped.status==GoalStatus.STATUS_SUCCEEDED and wrapped.result.error_code==0
                and wrapped.result.path.header.frame_id==args.frame and bool(path)))
        report["identical_external_readbacks"]=(len(report["snapshots"])==4
            and len({s["sha256"] for s in report["snapshots"]})==1)
        report["passed"]=(len(report["rows"])==2 and report["identical_external_readbacks"]
            and all(r["succeeded"] and r["observed_grid_check"]["matches_observed_grid"]
                    for r in report["rows"]))
    except Exception as exc:
        report["failure"]=str(exc)
    finally:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open("x") as stream:
            json.dump(report,stream,indent=2,allow_nan=False)
            stream.write("\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1

if __name__=="__main__":
    raise SystemExit(main())
