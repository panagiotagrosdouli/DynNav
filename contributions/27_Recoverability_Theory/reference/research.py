"""C27 reference: exact model-conditional return connectivity on live SLAM."""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import deque
from itertools import product
from pathlib import Path

import numpy as np
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability

STRUCTURE=np.array([[0,1,0],[1,1,1],[0,1,0]],dtype=int)
PROBABILITIES=(0.,.2,.5,.8,1.)


def evaluate(occupancy):
    a=np.asarray(occupancy)
    if a.ndim!=2 or a.size>100_000 or not np.isin(a,np.arange(-1,101)).all():
        raise ValueError("invalid bounded occupancy grid")
    free=a==0  # unknown and all nonzero costs forbidden
    components,n=label(free,structure=STRUCTURE)
    if not n:
        raise ValueError("no observed-free component")
    sizes=np.bincount(components.ravel())
    sizes[0]=0
    region=components==int(np.argmax(sizes))
    h,w=a.shape
    ys,xs=np.where(region)
    grid=GridMap.from_obstacles(w,h,((int(x),int(y)) for y,x in zip(*np.where(~free), strict=False)))
    safe=(int(xs[0]),int(ys[0]))
    prev={safe:None}
    queue=deque([safe])
    while queue:
        cur=queue.popleft()
        for nxt in sorted(grid.neighbors4(cur)):
            if nxt not in prev:
                prev[nxt]=cur
                queue.append(nxt)
    probe=cur
    path=[]
    while cur is not None:
        path.append(cur)
        cur=prev[cur]
    path.reverse()
    if len(path)<9:
        raise ValueError("observed component too small for frozen reference")
    along=tuple(path[len(path)*i//4] for i in (1,2,3))
    cut=tuple(sorted(grid.neighbors4(probe)))
    if not cut or safe in cut:
        raise ValueError("invalid reference cut")

    def independent(cells,p):
        total=0.
        for flags in product((False,True),repeat=len(cells)):
            realized=free.copy()
            probability=1.
            for (x,y),closed in zip(cells,flags, strict=False):
                probability*=p if closed else 1-p
                if closed:
                    realized[y,x]=False
            if probability:
                ids,_=label(realized,structure=STRUCTURE)
                sx,sy=safe
                px,py=probe
                if ids[sy,sx]!=0 and ids[sy,sx]==ids[py,px]:
                    total+=probability
        return total

    results=[]
    for name,cells in (("path_interior",along),("constructed_local_cut",cut)):
        values=[]
        for p in PROBABILITIES:
            exact=exact_safe_return_probability(grid,probe,{safe},
                TopologyHazardBelief({cell:p for cell in cells}))
            other=independent(cells,p)
            values.append(dict(closure_probability=p,exact=exact,independent=other,
                               absolute_difference=abs(exact-other)))
        results.append(dict(case=name,cells=cells,values=values))
    checks=dict(baseline_connected=all(r["values"][0]["exact"]==1. for r in results),
                oracle_agreement=all(v["absolute_difference"]<=1e-10 for r in results for v in r["values"]),
                monotone=all(all(a["exact"]+1e-10>=b["exact"] for a,b in zip(r["values"],r["values"][1:], strict=False)) for r in results),
                deterministic_local_cut_disconnects=results[1]["values"][-1]["exact"]==0.)
    return dict(passed=all(checks.values()),checks=checks,safe_cell=safe,probe_cell=probe,
                observed_free_cells=int(free.sum()),connected_cells=int(region.sum()),
                path=path,results=results,
                scope="Live observed-free simulated SLAM map; hypothetical point-grid states and declared independent closure probabilities. Constructed local cut is a positive control, not an observed hazard. No motion, actual return attempt, action-triggered closure, footprint clearance or physical safety claim.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    import rclpy
    from geometry_msgs.msg import PoseStamped
    from nav_msgs.msg import OccupancyGrid
    from nav_msgs.msg import Path as RosPath
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

    args.out.mkdir(parents=True,exist_ok=True)
    report=dict(id="C27",reference_platform="C04 Odysseus (reused hardware model only)",
                passed=False,physical_robot_trials=0,actuation_commanded=False)
    rclpy.init()
    node=Node("c27_theory_reference")
    qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
    maps=[]

    def receive(msg):
        n=msg.info.width*msg.info.height
        if (msg.header.frame_id=="map" and 0<n<=100_000 and len(msg.data)==n
                and math.isfinite(msg.info.resolution) and msg.info.resolution>0
                and sum(v==0 for v in msg.data)>=100):
            maps[:]=[msg]
    try:
        node.create_subscription(OccupancyGrid,"/map",receive,qos)
        pub=node.create_publisher(RosPath,"/dynnav/c27_reference_path",10)
        deadline=time.monotonic()+45
        while rclpy.ok() and time.monotonic()<deadline and not maps:
            rclpy.spin_once(node,timeout_sec=.1)
        if not maps:
            raise RuntimeError("no original live SLAM map")
        msg=maps[0]
        occupancy=np.asarray(msg.data,dtype=np.int8).reshape(msg.info.height,msg.info.width)
        np.save(args.out/"original_map.npy",occupancy)
        origin=msg.info.origin
        p,q=origin.position,origin.orientation
        if not all(math.isfinite(v) for v in (p.x,p.y,q.x,q.y,q.z,q.w)) or abs(q.x)>1e-6 or abs(q.y)>1e-6 or abs(q.z*q.z+q.w*q.w-1)>1e-5:
            raise ValueError("unsupported map orientation")
        yaw=2*math.atan2(q.z,q.w)
        report.update(map_sha256=hashlib.sha256(occupancy.tobytes()).hexdigest(),
                      map_stamp_ns=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec,
                      resolution_m=msg.info.resolution,map_shape=list(occupancy.shape),
                      origin_xy=[p.x,p.y],origin_yaw_rad=yaw)
        result=evaluate(occupancy)
        json.dumps(result,allow_nan=False)
        report.update(result)
        # Visualization-only topic, not a Nav2 action or control path.
        vis=RosPath()
        vis.header=msg.header
        for x,y in result["path"]:
            point=PoseStamped()
            point.header=msg.header
            u,v=(x+.5)*msg.info.resolution,(y+.5)*msg.info.resolution
            point.pose.position.x=p.x+math.cos(yaw)*u-math.sin(yaw)*v
            point.pose.position.y=p.y+math.sin(yaw)*u+math.cos(yaw)*v
            point.pose.orientation.w=1.
            vis.poses.append(point)
        for _ in range(20):
            pub.publish(vis)
            rclpy.spin_once(node,timeout_sec=.2)
            time.sleep(.15)
    except Exception as exc:
        report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    finally:
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
