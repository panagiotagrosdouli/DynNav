"""Read-only planning comparison via ComputePathToPose; never sends motion goals.

Run only with the onsite operator's approval on an idle robot/ROS domain.
Explicit start/goal in the verified global frame. This does not certify physical
origin, map equality between requests, robot safety or controller execution.
"""
import argparse
import json
import math
from pathlib import Path
import time

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start",type=float,nargs=3,required=True,metavar=("X","Y","YAW"))
    parser.add_argument("--goal",type=float,nargs=3,required=True,metavar=("X","Y","YAW"))
    parser.add_argument("--frame",default="map")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--order",choices=("learned-first","baseline-first"),required=True)
    parser.add_argument("--operator-approved-idle",action="store_true",required=True)
    args=parser.parse_args()
    if not args.frame or not all(math.isfinite(x) for x in args.start+args.goal):
        parser.error("finite verified poses and frame required")
    if args.output.exists():
        parser.error("refusing to overwrite existing evidence")
    import rclpy
    from rclpy.node import Node
    from rclpy.action import ActionClient
    from nav2_msgs.action import ComputePathToPose
    from action_msgs.msg import GoalStatus
    rclpy.init()
    node=Node("c01_shadow_planning_only")
    client=ActionClient(node,ComputePathToPose,"/compute_path_to_pose")
    report=dict(scope="shadow planning only; no motion requested",physical_robot_trials=0,
                frame=args.frame,start=args.start,goal=args.goal,order=args.order,
                identical_costmap_verified=False,rows=[],passed=False)
    def wait(future,seconds=20.):
        rclpy.spin_until_future_complete(node,future,timeout_sec=seconds)
        if not future.done():
            raise TimeoutError("planning action timeout")
        return future.result()
    try:
        if not client.wait_for_server(timeout_sec=10.):
            raise RuntimeError("planner action unavailable")
        ids=["C01","C01Manhattan"]
        if args.order=="baseline-first":
            ids.reverse()
        for name in ids:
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
            path=[(p.pose.position.x,p.pose.position.y) for p in wrapped.result.path.poses]
            report["rows"].append(dict(planner_id=name,status=wrapped.status,error_code=wrapped.result.error_code,
                error_msg=wrapped.result.error_msg,wall_ms=(time.monotonic()-t)*1000,
                path_frame=wrapped.result.path.header.frame_id,path=path,
                path_length_m=sum(math.dist(a,b) for a,b in zip(path,path[1:])),
                succeeded=wrapped.status==GoalStatus.STATUS_SUCCEEDED and wrapped.result.error_code==0 and bool(path)))
        report["passed"]=all(r["succeeded"] for r in report["rows"]) and len(report["rows"])==2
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
