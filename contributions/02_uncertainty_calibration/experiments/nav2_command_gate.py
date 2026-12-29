"""Experimental command gate; not a certified safety controller."""
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav2_msgs.msg import SpeedLimit
from rclpy.node import Node
from std_msgs.msg import Bool


class Gate(Node):
    def __init__(self):
        super().__init__('c02_command_gate')
        self.out=self.create_publisher(Twist,'c02/cmd_vel_gated',10)
        self.stop=None;self.limit=None;self.cmd=None
        self.create_subscription(Bool,'c02/stop_request',self.on_stop,10)
        self.create_subscription(SpeedLimit,'c02/speed_limit',self.on_limit,10)
        self.create_subscription(Twist,'c02/cmd_vel_raw',self.on_cmd,10)
        self.create_timer(.02,self.tick)
    def on_stop(self,m):
        self.stop=(time.monotonic(),m.data)
        if m.data:self.limit=None
        self.tick()
    def on_limit(self,m):
        self.limit=(time.monotonic(),m.speed_limit) if not m.percentage and math.isfinite(m.speed_limit) and 0<m.speed_limit<=.4 else None
    def on_cmd(self,m):
        self.cmd=(time.monotonic(),m)
    def tick(self):
        now=time.monotonic();out=Twist()
        if all(x is not None and now-x[0]<=.2 for x in (self.stop,self.limit,self.cmd)) and not self.stop[1]:
            v=self.cmd[1].linear.x;w=self.cmd[1].angular.z
            if math.isfinite(v) and math.isfinite(w):
                out.linear.x=max(-self.limit[1],min(self.limit[1],v))
                out.angular.z=w
        self.out.publish(out)
def main():
    rclpy.init();n=Gate()
    try:rclpy.spin(n)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    except rclpy._rclpy_pybind11.RCLError:
        if rclpy.ok():raise
    finally:n.destroy_node();rclpy.try_shutdown()
if __name__=='__main__':main()
