"""Read-only bounded live inputs for contribution-owned research diagnostics."""
import argparse
import hashlib
import json
import math
import os
import time
from pathlib import Path

import numpy as np


def rgb_array(data,h,w,step,encoding):
    if encoding not in ("rgb8","bgr8") or min(h,w)<2 or step<3*w:
        raise ValueError("unsupported RGB image geometry")
    raw=np.frombuffer(bytes(data),dtype=np.uint8)
    if raw.size!=h*step:
        raise ValueError("RGB byte count mismatch")
    rgb=raw.reshape(h,step)[:,:3*w].reshape(h,w,3)
    return (rgb[:,:,::-1] if encoding=="bgr8" else rgb).copy()


def scan_arrays(rows):
    ranges=np.asarray([r["ranges"] for r in rows],dtype=float)
    if len(rows)<2 or ranges.shape!=(len(rows),1080):
        raise ValueError("need multiple 1080-ray scans")
    first=rows[0]
    keys=("angle_min","angle_increment","range_min","range_max")
    if any(not np.isfinite([r[k] for k in keys]).all() or
           any(abs(r[k]-first[k])>1e-6 for k in keys) for r in rows):
        raise ValueError("inconsistent scan geometry")
    if first["angle_increment"]<=0 or not 0<=first["range_min"]<first["range_max"]:
        raise ValueError("invalid scan geometry")
    if any(b["stamp_ns"]<=a["stamp_ns"] for a,b in zip(rows,rows[1:], strict=False)):
        raise ValueError("non-increasing scan stamps")
    valid=np.isfinite(ranges)&(ranges>=first["range_min"])&(ranges<=first["range_max"])
    if not valid.any(axis=1).all():
        raise ValueError("scan without returns")
    return ranges,valid


def run(rid,kind,evaluate):
    p=argparse.ArgumentParser(description=f"{rid} read-only dedicated simulation diagnostic")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--clearance",type=float,required=True)
    args=p.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        p.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance<=0:
        p.error("positive robot bounding radius required")
    import rclpy
    from nav_msgs.msg import OccupancyGrid
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
    from sensor_msgs.msg import Image, LaserScan

    def stamp(msg):
        return msg.header.stamp.sec*10**9+msg.header.stamp.nanosec

    class Collector(Node):
        def __init__(self):
            super().__init__("local_research_"+rid.lower())
            self.data=[]
            self.error=None
            self.limit=1 if kind in ("rgb","map") else 12
            if kind=="rgb":
                self.create_subscription(Image,"/rgb",self.image,qos_profile_sensor_data)
            elif kind=="scan":
                self.create_subscription(LaserScan,"/scan",self.scan,qos_profile_sensor_data)
            else:
                qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                               durability=DurabilityPolicy.TRANSIENT_LOCAL)
                self.create_subscription(OccupancyGrid,"/map",self.map,qos)

        def eligible(self,msg,frame):
            return len(self.data)<self.limit and stamp(msg)>0 and msg.header.frame_id==frame and (
                not self.data or stamp(msg)>self.data[-1]["stamp_ns"])

        def image(self,msg):
            if self.eligible(msg,"rgb_optical_frame"):
                try:
                    self.data.append(dict(stamp_ns=stamp(msg),rgb=rgb_array(msg.data,msg.height,msg.width,msg.step,msg.encoding),
                                          original_sha256=hashlib.sha256(bytes(msg.data)).hexdigest()))
                except ValueError as exc:
                    self.error=str(exc)

        def scan(self,msg):
            if self.eligible(msg,"scan_link") and len(msg.ranges)==1080:
                self.data.append(dict(stamp_ns=stamp(msg),ranges=np.asarray(msg.ranges,dtype=float),
                                      angle_min=msg.angle_min,angle_increment=msg.angle_increment,
                                      range_min=msg.range_min,range_max=msg.range_max))

        def map(self,msg):
            if self.eligible(msg,"map") and 0<len(msg.data)<=1000000 and len(msg.data)==msg.info.width*msg.info.height and 0 in msg.data:
                o=msg.info.origin
                self.data.append(dict(stamp_ns=stamp(msg),grid=np.array(msg.data,dtype=np.int8).reshape(msg.info.height,msg.info.width),
                                      resolution=msg.info.resolution,origin=[o.position.x,o.position.y,o.position.z,
                                      o.orientation.x,o.orientation.y,o.orientation.z,o.orientation.w]))

    args.out.mkdir(parents=True,exist_ok=True)
    report=dict(id=rid,passed=False,actuation_commanded=False,physical_robot_trials=0)
    rclpy.init()
    node=Collector()
    try:
        until=time.monotonic()+60
        while rclpy.ok() and time.monotonic()<until and len(node.data)<node.limit:
            rclpy.spin_once(node,timeout_sec=.1)
        if len(node.data)!=node.limit:
            raise RuntimeError(node.error or "required live observations not received")
        # Save measured/derived arrays before calling the algorithm.
        arrays={}
        metadata=[]
        for i,row in enumerate(node.data):
            metadata.append({k:v for k,v in row.items() if not isinstance(v,np.ndarray)})
            for k,v in row.items():
                if isinstance(v,np.ndarray):
                    arrays[f"{i}_{k}"]=v
        np.savez_compressed(args.out/"observations.npz",**arrays)
        (args.out/"observation_metadata.json").write_text(json.dumps(metadata,indent=2,allow_nan=False)+"\n")
        report.update(evaluate(node.data,args.clearance))
        # Verify serialization before writing success.
        json.dumps(report,allow_nan=False)
    except Exception as exc:
        report=dict(id=rid,passed=False,actuation_commanded=False,physical_robot_trials=0,
                    failure=f"{type(exc).__name__}: {exc}")
    finally:
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({"id":rid,"passed":report["passed"],"scope":report.get("scope"),"failure":report.get("failure")}),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1
