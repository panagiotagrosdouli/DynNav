"""Simulation-only ROS sensor-frame adapter. Wheel odometry is the TF authority."""
import math
import os

import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, Imu, LaserScan
from tf2_ros import TransformBroadcaster


class Adapter(Node):
    def __init__(self):
        super().__init__("dedicated_sim_sensor_adapter")
        self.tf=TransformBroadcaster(self)
        self.odom=self.create_publisher(Odometry,"/odom",10)
        self.subs=[self.create_subscription(Odometry,"/sim/odom",self.on_odom,qos_profile_sensor_data)]
        self.pubs=[]
        for typ,name,frame in ((LaserScan,"scan","scan_link"),(Imu,"imu","imu_link"),
                               (Image,"rgb","rgb_optical_frame"),(Image,"depth","depth_optical_frame")):
            pub=self.create_publisher(typ,"/"+name,qos_profile_sensor_data)
            self.pubs.append(pub)
            def forward(msg,pub=pub,frame=frame):
                msg.header.frame_id=frame
                pub.publish(msg)
            self.subs.append(self.create_subscription(typ,"/sim/"+name,forward,qos_profile_sensor_data))

    def on_odom(self,msg):
        p,q=msg.pose.pose.position,msg.pose.pose.orientation
        if not all(math.isfinite(v) for v in (p.x,p.y,p.z,q.x,q.y,q.z,q.w)):
            return
        if abs(q.x*q.x+q.y*q.y+q.z*q.z+q.w*q.w-1.)>1e-3:
            return
        if msg.header.frame_id!="odom" or msg.child_frame_id!="base_footprint":
            self.get_logger().error("unexpected Gazebo odometry frames")
            return
        self.odom.publish(msg)
        tf=TransformStamped()
        tf.header=msg.header
        tf.child_frame_id=msg.child_frame_id
        tf.transform.translation.x=p.x
        tf.transform.translation.y=p.y
        tf.transform.translation.z=p.z
        tf.transform.rotation=q
        self.tf.sendTransform(tf)


def main():
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        raise RuntimeError("isolated simulation only")
    rclpy.init()
    node=Adapter()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    main()
