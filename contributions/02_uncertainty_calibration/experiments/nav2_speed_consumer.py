"""Experimental Nav2 SpeedLimit publisher. Zero in Nav2 means no limit,
so invalid data also emits a separate stop request; NOT a safety controller."""
import math
import time

import rclpy
from geometry_msgs.msg import Vector3Stamped
from nav2_msgs.msg import SpeedLimit
from rclpy.node import Node
from std_msgs.msg import Bool


class Consumer(Node):
    def __init__(self):
        super().__init__('c02_speed_consumer')
        self.limit=self.create_publisher(SpeedLimit,'c02/speed_limit',10)
        self.stop=self.create_publisher(Bool,'c02/stop_request',10)
        self.create_subscription(Vector3Stamped,'c02/radius_stamped',self.receive,10)
        self.last=None
        self.create_timer(.05,self.tick)
    def receive(self,m):
        age=(self.get_clock().now().nanoseconds-(m.header.stamp.sec*10**9+m.header.stamp.nanosec))/1e9
        r=m.vector.x
        if not math.isfinite(r) or r<0 or m.vector.y!=1 or not 0<=age<=.5:
            self.last=None
        else:self.last=(time.monotonic(),r,m.header.stamp.sec*10**9+m.header.stamp.nanosec)
        self.tick()
    def tick(self):
        cap=0.
        if self.last and time.monotonic()-self.last[0]<=.5 and 0<=self.get_clock().now().nanoseconds-self.last[2]<=500_000_000:
            margin=max(0.,.3-1.5*self.last[1])
            cap=min(.4,2*margin/(.25+math.sqrt(.25**2+2*margin/.6)))
        stop=Bool();stop.data=cap<=0;self.stop.publish(stop)
        # Never publish zero as a stop command: Nav2 interprets zero as unlimited.
        if cap>0:
            msg=SpeedLimit();msg.header.stamp=self.get_clock().now().to_msg();msg.percentage=False;msg.speed_limit=cap;self.limit.publish(msg)
def main():
    rclpy.init();n=Consumer()
    try:rclpy.spin(n)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    except rclpy._rclpy_pybind11.RCLError:
        if rclpy.ok():raise
    finally:n.destroy_node();rclpy.try_shutdown()
if __name__=='__main__':main()
