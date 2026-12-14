"""Read-only measured scan/map coverage evidence on the isolated simulator."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import time

import rclpy
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


class Audit(Node):
    def __init__(self):
        super().__init__("dedicated_scan_audit")
        self.scans=[]
        self.latest_map=None
        self.create_subscription(LaserScan,"/scan",self.scan,qos_profile_sensor_data)
        self.create_subscription(OccupancyGrid,"/map",self.map,
            QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL,
                       reliability=ReliabilityPolicy.RELIABLE))

    def scan(self,msg):
        if len(self.scans)>=20:
            return
        finite=sum(math.isfinite(x) and msg.range_min<=x<=msg.range_max for x in msg.ranges)
        self.scans.append(dict(count=len(msg.ranges),finite_valid=finite,
            frame=msg.header.frame_id,angle_increment=float(msg.angle_increment),
            stamp=[msg.header.stamp.sec,msg.header.stamp.nanosec]))

    def map(self,msg):
        if len(msg.data)!=msg.info.width*msg.info.height or not msg.data:
            return
        raw=bytes((int(x)+256)%256 for x in msg.data)
        self.latest_map=dict(width=msg.info.width,height=msg.info.height,
            resolution_m=float(msg.info.resolution),free=sum(x==0 for x in msg.data),
            occupied=sum(x>0 for x in msg.data),unknown=sum(x<0 for x in msg.data),
            sha256=hashlib.sha256(raw).hexdigest(),
            stamp=[msg.header.stamp.sec,msg.header.stamp.nanosec])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--expected-samples",type=int,required=True)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    rclpy.init()
    node=Audit()
    started=time.monotonic()
    report={}
    try:
        while rclpy.ok() and time.monotonic()-started<25:
            rclpy.spin_once(node,timeout_sec=.1)
            if len(node.scans)>=20 and node.latest_map is not None:
                break
        stamps={tuple(s["stamp"]) for s in node.scans}
        passed=(len(node.scans)==20 and len(stamps)>=10 and node.latest_map is not None
                and all(s["count"]==args.expected_samples and s["finite_valid"]>0
                        and s["frame"]=="scan_link" and math.isfinite(s["angle_increment"])
                        and s["angle_increment"]>0 for s in node.scans))
        report=dict(scope="measured simulated scan geometry and map coverage only",
                    expected_samples=args.expected_samples,scans=node.scans,
                    map=node.latest_map,passed=passed,physical_robot_trials=0)
        return 0 if passed else 1
    finally:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps(report,allow_nan=False),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    raise SystemExit(main())
