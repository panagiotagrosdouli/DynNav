"""Reconstruct pinned recorded LiDAR windows and optionally replay via native ROS."""

import sys
from pathlib import Path

# Folders of the repository modules imported below.
sys.path.extend(str(Path(__file__).resolve().parents[3] / folder) for folder in (
    "ros2_ws/src/dynnav_c07_next_best_view",
    "contributions/07_next_best_view/code",
))

import argparse
import hashlib
import json
import math
import time
from urllib.request import urlopen

import numpy as np
from frontier_core import evaluate

SOURCES = (
    ("Intel", "DataSet/intel.json", 3738613, "3017aff0d227860e611cff1370e3d43d3d2488be"),
    ("MIT", "DataSet/csail.json", 3293303, "70e4652a40b1f28e9f2f221b98655bdeafefc587"),
)
SOURCE_REVISION = "5a09426d33afbf64db3a18c85d98af24d18ae11c"
EXPECTED = {("Intel",455):"3c3047e", ("Intel",682):"ed261453", ("Intel",909):"11dc4a6a",
            ("MIT",203):"5e583180", ("MIT",304):"9095ab00", ("MIT",405):"1dcdd185"}


def ray(x,y,X,Y):
    dx,dy=abs(X-x),-abs(Y-y)
    sx,sy=(1 if x<X else -1),(1 if y<Y else -1)
    e=dx+dy
    while True:
        yield x,y
        if (x,y)==(X,Y):
            return
        z=2*e
        if z>=dy:
            e+=dy
            x+=sx
        if z<=dx:
            e+=dx
            y+=sy


def cell(x,y):
    return math.floor(x/.25),math.floor(y/.25)


def fnv(grid):
    h=2166136261
    for v in grid.ravel():
        code={-1:0,0:1,100:2}[int(v)]
        h=((h^code)*16777619)&0xffffffff
    return f"{h:x}"


def snapshots(raw,site,size,blob):
    if len(raw)!=size or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=blob:
        raise ValueError("pinned source mismatch")
    scans=sorted((float(t),s) for t,s in json.loads(raw)["map"].items())
    if not scans or any(not all(map(math.isfinite,(t,s["x"],s["y"],s["theta"],*s["range"])))
                        or len(s["range"])<2 or (i>0 and t<=scans[i-1][0])
                        for i,(t,s) in enumerate(scans)):
        raise ValueError("invalid recorded scan schema")
    indices={len(scans)//2,3*len(scans)//4,len(scans)-1}
    grid={}
    for i,(t,s) in enumerate(scans):
        x,y,yaw=s["x"],s["y"],s["theta"]
        origin=cell(x,y)
        measured={}
        ranges=s["range"]
        for k in range(60):
            j=math.floor(k*(len(ranges)-1)/59+.5)
            a=yaw-math.pi/2+math.pi*j/(len(ranges)-1)
            v=ranges[j]
            if v<.05:
                continue
            d=min(v,8)
            points=list(ray(*origin,*cell(x+d*math.cos(a),y+d*math.sin(a))))
            for l,p in enumerate(points):
                hit=100 if l==len(points)-1 and v<8 else 0
                measured[p]=max(measured.get(p,0),hit)
        grid.update(measured)
        if i in indices:
            cx,cy=origin
            window=np.array([[grid.get((xx,yy),-1)
                              for xx in range(cx-20,cx+21)]
                             for yy in range(cy-20,cy+21)],dtype=np.int16)
            digest=fnv(window)
            if digest!=EXPECTED[(site,i)]:
                raise ValueError("window differs from initial connector extraction")
            yield dict(site=site,index=i,recorded_time=t,source_blob=blob,
                       source_sha256=hashlib.sha256(raw).hexdigest(),grid_fnv1a=digest),window


def summarize(meta,grid):
    result=evaluate(grid,(20,20),(20,20),.25,max_return_m=2)
    return dict(meta,free=int((grid==0).sum()),occupied=int((grid==100).sum()),
                unknown=int((grid==-1).sum()),status=result["status"],
                reason=result["reason"],pool=len(result["candidates"]),
                classic=result.get("classic"),safe=result.get("safe"))


def replay(windows):
    # Re-stamp independent local windows for middleware verification only.
    # This is not a chronological SLAM or sensor playback experiment.
    import rclpy
    from geometry_msgs.msg import PoseStamped
    from nav_msgs.msg import OccupancyGrid
    from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
    from std_msgs.msg import String
    rclpy.init()
    node=rclpy.create_node("c07_recorded_frontier_replay")
    mp=node.create_publisher(OccupancyGrid,"/map",
                             QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    pp=node.create_publisher(PoseStamped,"/dynnav/c07/robot_pose",qos_profile_sensor_data)
    diagnostics=[]
    sub=node.create_subscription(String,"/dynnav/c07/view_goal",
                                 lambda m:diagnostics.append(json.loads(m.data)),10)
    def wait(predicate,seconds=8):
        end=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<end:
            rclpy.spin_once(node,timeout_sec=.05)
            value=predicate()
            if value is not None:
                return value
        raise RuntimeError("C07 middleware timeout")
    try:
        wait(lambda: True if mp.get_subscription_count()>0 and
             pp.get_subscription_count()>0 and sub.get_publisher_count()>0 else None)
        trace=[]
        for meta,grid in windows:
            msg=OccupancyGrid()
            pose=PoseStamped()
            stamp=node.get_clock().now().to_msg()
            msg.header.stamp=pose.header.stamp=stamp
            msg.header.frame_id=pose.header.frame_id="map"
            msg.info.width=msg.info.height=41
            msg.info.resolution=.25
            msg.info.origin.position.x=msg.info.origin.position.y=-20.5*.25
            msg.info.origin.orientation.w=1.
            msg.data=grid.ravel().tolist()
            pose.pose.orientation.w=1.
            start=len(diagnostics)
            mp.publish(msg)
            pp.publish(pose)
            t=stamp.sec+stamp.nanosec/1e9
            actual=wait(lambda:next((d for d in diagnostics[start:]
                        if d.get("source_stamps_s")==[t,t]),None))
            expected=summarize(meta,grid)
            assert actual["status"]==expected["status"] and actual["reason"]==expected["reason"]
            assert actual.get("safe")==expected["safe"]
            assert actual.get("classic")==expected["classic"]
            assert actual["actuation_commanded"] is False
            trace.append(dict(site=meta["site"],index=meta["index"],diagnostic=actual))
        return trace
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--download",action="store_true")
    parser.add_argument("--ros",action="store_true")
    args=parser.parse_args()
    windows=[]
    for site,path,size,blob in SOURCES:
        local=args.data_dir/Path(path).name
        if args.download and not local.exists():
            url=f"https://raw.githubusercontent.com/YoloPopo/SLAM-Scan-Matching/{SOURCE_REVISION}/{path}"
            with urlopen(url,timeout=120) as f:
                raw=f.read(size+1)
            # Verify before writing, including reconstruction consistency.
            decoded=list(snapshots(raw,site,size,blob))
            local.parent.mkdir(parents=True,exist_ok=True)
            local.write_bytes(raw)
        else:
            decoded=list(snapshots(local.read_bytes(),site,size,blob))
        windows.extend(decoded)
    report={"scope":"recorded-derived local grid decision study, not online exploration",
            "rows":[summarize(meta,g) for meta,g in windows]}
    if args.ros:
        report["ros"]={"source_timing_preserved":False,"trace":replay(windows)}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
