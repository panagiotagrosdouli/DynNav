"""Read-only live ROS 2 probes for C15, C17 and C18 dedicated robots."""
import argparse
import hashlib
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import rclpy
from live_perception_core import cbf_diagnostic, event_diagnostic, grayscale, topology_diagnostic
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import Image, LaserScan
from tf2_ros import Buffer, TransformException, TransformListener


def stamp(msg):
    return msg.header.stamp.sec*10**9+msg.header.stamp.nanosec


class Collector(Node):
    def __init__(self, rid):
        super().__init__("dedicated_research_"+rid.lower())
        self.rows=[]
        self.map=None
        self.scan=None
        self.tf=None
        if rid=="C15":
            self.create_subscription(Image,"/rgb",self.image,qos_profile_sensor_data)
        elif rid=="C17":
            qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                           durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.create_subscription(OccupancyGrid,"/map",self.on_map,qos)
        else:
            self.buffer=Buffer()
            self.listener=TransformListener(self.buffer,self)
            self.create_subscription(LaserScan,"/scan",self.on_scan,qos_profile_sensor_data)

    def image(self,msg):
        if len(self.rows)>=12 or msg.header.frame_id!="rgb_optical_frame" or stamp(msg)<=0 or (self.rows and stamp(msg)<=self.rows[-1][0]):
            return
        frame=grayscale(msg.data,msg.height,msg.width,msg.step,msg.encoding)
        # Bounded deterministic subsampling, not a sensor calibration.
        frame=frame[::2,::2].copy()
        self.rows.append((stamp(msg),frame,hashlib.sha256(bytes(msg.data)).hexdigest()))

    def on_map(self,msg):
        if msg.header.frame_id=="map" and stamp(msg)>0 and msg.info.width*msg.info.height==len(msg.data) and 0<len(msg.data)<=1000000 and 0 in msg.data:
            self.map=msg

    def on_scan(self,msg):
        if msg.header.frame_id=="scan_link" and stamp(msg)>0 and len(msg.ranges)==1080:
            self.scan=msg

    def ready(self,rid):
        if rid=="C15":
            return len(self.rows)==12
        if rid=="C17":
            return self.map is not None
        if self.scan is None:
            return False
        try:
            self.tf=self.buffer.lookup_transform("base_footprint","scan_link",Time()).transform
            return True
        except TransformException:
            return False


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id",required=True,choices=("C15","C17","C18"))
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--clearance",type=float,default=None)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    if args.id=="C18" and (args.clearance is None or not math.isfinite(args.clearance) or args.clearance<=0):
        parser.error("C18 needs generated robot bounding radius")
    args.out.mkdir(parents=True,exist_ok=True)
    report=dict(id=args.id,passed=False,actuation_commanded=False,physical_robot_trials=0)
    rclpy.init()
    node=Collector(args.id)
    try:
        deadline=time.monotonic()+60
        while rclpy.ok() and time.monotonic()<deadline and not node.ready(args.id):
            rclpy.spin_once(node,timeout_sec=.1)
        if not node.ready(args.id):
            raise RuntimeError("required live sensor observations or TF not received")
        if args.id=="C15":
            stamps,frames,hashes=zip(*node.rows, strict=False)
            np.savez_compressed(args.out/"frames.npz",stamps_ns=stamps,grayscale=np.stack(frames))
            report.update(event_diagnostic(frames,stamps),original_image_sha256=list(hashes))
        elif args.id=="C17":
            m=node.map
            grid=np.array(m.data,dtype=np.int8).reshape(m.info.height,m.info.width)
            np.save(args.out/"occupancy.npy",grid)
            p,q=m.info.origin.position,m.info.origin.orientation
            report.update(topology_diagnostic(grid,m.info.resolution),stamp_ns=stamp(m),
                          grid_origin={"position":[p.x,p.y,p.z],"quaternion":[q.x,q.y,q.z,q.w]})
        else:
            s=node.scan
            t,q=node.tf.translation,node.tf.rotation
            if abs(q.x)>1e-5 or abs(q.y)>1e-5 or abs(q.z*q.z+q.w*q.w-1.)>1e-5:
                raise ValueError("requires planar static scan transform")
            yaw=2*math.atan2(q.z,q.w)
            np.save(args.out/"ranges.npy",np.array(s.ranges))
            report.update(cbf_diagnostic(s.ranges,s.angle_min,s.angle_increment,s.range_min,s.range_max,
                                         [t.x,t.y],yaw,args.clearance),stamp_ns=stamp(s),
                          scan_transform_xy_yaw=[t.x,t.y,yaw],scan_angle_min=s.angle_min,
                          scan_angle_increment=s.angle_increment,scan_range_min=s.range_min,scan_range_max=s.range_max)
    except Exception as exc:
        report["passed"]=False
        report["failure"]=f"{type(exc).__name__}: {exc}"
    finally:
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("graph","queries","trace")},allow_nan=False),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
