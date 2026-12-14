#!/usr/bin/env python3
"""C09 passive pairwise forecast from upstream aligned PoseArray frames."""
import json
import math
import time
from itertools import combinations

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from geometry_msgs.msg import PoseArray
from std_msgs.msg import String

from proximity_core import forecast


class ProximityNode(Node):
    def __init__(self):
        super().__init__("multi_robot",namespace="/dynnav/c09")
        self.declare_parameter("robot_count",5)
        self.declare_parameter("frame_id","map")
        self.declare_parameter("max_age_s",2.0)
        self.count=self.get_parameter("robot_count").value
        self.frame=self.get_parameter("frame_id").value
        self.age=self.get_parameter("max_age_s").value
        if not 2<=self.count<=16 or not self.frame.strip() or not math.isfinite(self.age) or self.age<=0:
            raise ValueError("invalid C09 node configuration")
        self.previous=None
        self.high_water=None
        self.last_receipt=None
        self.last_report=None
        self.pub=self.create_publisher(String,"coordination",10)
        self.sub=self.create_subscription(PoseArray,"aligned_poses",self.receive,10)
        self.timer=self.create_timer(.25,self.poll,clock=Clock(clock_type=ClockType.STEADY_TIME))

    def publish(self,row):
        msg=String()
        msg.data=json.dumps(dict(row,actuation_commanded=False,
                                 physical_clearance_established=False),allow_nan=False)
        self.pub.publish(msg)

    def hold(self,reason):
        self.last_report=None
        self.publish(dict(status="HOLD",reason=reason))

    def receive(self,msg):
        stamp=msg.header.stamp.sec+msg.header.stamp.nanosec/1e9
        now=self.get_clock().now().nanoseconds/1e9
        points=[(p.position.x,p.position.y) for p in msg.poses]
        if (msg.header.frame_id!=self.frame or len(points)!=self.count
                or not all(math.isfinite(v) for p in points for v in p)
                or stamp<=0 or not 0<=now-stamp<self.age):
            self.previous=None
            self.hold("invalid_or_stale_aligned_frame")
            return
        if self.high_water is not None and stamp<=self.high_water:
            self.previous=None
            self.hold("nonadvancing_frame")
            return
        self.high_water=stamp
        previous=self.previous
        self.previous=(stamp,points)
        self.last_receipt=time.monotonic()
        if previous is None or abs(stamp-previous[0]-.5)>1e-4:
            self.hold("need_two_consecutive_half_second_epochs")
            return
        try:
            rows=[dict(robot_a=a+1,robot_b=b+1,
                       **forecast(previous[1][a],previous[1][b],points[a],points[b]))
                  for a,b in combinations(range(self.count),2)]
        except ValueError as exc:
            self.previous=None
            self.hold(str(exc))
            return
        self.last_report=dict(status="FORECAST",epoch_s=stamp,frame_id=self.frame,
                              robot_count=self.count,pairs=rows,
                              alignment_assumed_from_upstream=True)
        self.publish(self.last_report)

    def poll(self):
        if (self.previous is None or self.last_receipt is None
                or time.monotonic()-self.last_receipt>=self.age
                or not 0<=self.get_clock().now().nanoseconds/1e9-self.previous[0]<self.age):
            self.previous=None
            self.hold("missing_or_expired_frame")
        elif self.last_report is not None:
            self.publish(self.last_report)


def main():
    rclpy.init()
    node=None
    try:
        node=ProximityNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    main()
