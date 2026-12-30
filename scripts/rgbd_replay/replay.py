"""Rebase a verified captured Gazebo stream to ROS wall time. Simulation only."""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np


def align(z,f):
    # The RGB center is 0.11 m left of the depth center. Z-buffer collisions.
    v,u=np.nonzero(np.isfinite(z)&(z>.08)&(z<8.))
    depth=z[v,u]
    x=np.rint(u+.11*f/depth).astype(int)
    ok=(x>=0)&(x<z.shape[1])
    out=np.full(z.shape,np.inf,dtype=np.float32)
    np.minimum.at(out,(v[ok],x[ok]),depth[ok])
    out[~np.isfinite(out)]=0.
    return out


def main(root,out,new_run=None):
    """Replay the retained recording, or a newer one named by its workflow run."""
    import hashlib

    import rclpy
    import rosbag2_py
    from geometry_msgs.msg import TransformStamped
    from nav_msgs.msg import Odometry
    from rclpy.serialization import deserialize_message
    from rclpy.time import Time
    from rtabmap_msgs.msg import Info
    from sensor_msgs.msg import CameraInfo, Image, Imu
    from tf2_ros import StaticTransformBroadcaster
    meta=json.loads(next(Path('contributions').glob('23_*/robot/rendered.json')).read_text())
    bag=root/'bag/bag_0.mcap'
    digest=hashlib.sha256(bag.read_bytes()).hexdigest()
    retained=digest==meta['mcap_sha256']
    if not retained and not new_run:
        raise ValueError('unexpected MCAP')
    reader=rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(bag),storage_id='mcap'),rosbag2_py.ConverterOptions('',''))
    types={'odometry':Odometry,'imu':Imu,'rgb':Image,'depth':Image}
    records=[]
    while reader.has_next():
        topic,data,_=reader.read_next()
        name=topic.split('/')[-1]
        if topic.startswith('/model/c23/') and name in types:
            m=deserialize_message(data,types[name])
            t=m.header.stamp.sec*10**9+m.header.stamp.nanosec
            records.append((t,name,m))
    records.sort(key=lambda r:r[0])
    rclpy.init()
    node=rclpy.create_node('recorded_c23_replay')
    pubs={n:node.create_publisher(types[n],topic,20) for n,topic in
          dict(odometry='/wheel',imu='/inertial',rgb='/rgb/image',depth='/depth/image').items()}
    camera=node.create_publisher(CameraInfo,'/rgb/camera_info',10)
    ekf=[]
    graph=[]
    def filtered(m):
        p=m.pose.pose.position
        if math.isfinite(p.x) and math.isfinite(p.y):
            ekf.append([m.header.stamp.sec+m.header.stamp.nanosec*1e-9,p.x,p.y])
    [node.create_subscription(Odometry,'/odometry/filtered',filtered,100),
          node.create_subscription(Info,'/rtabmap/info',lambda m:graph.append(m.ref_id),100),
          node.create_subscription(Info,'/info',lambda m:graph.append(m.ref_id),100)]
    tf=StaticTransformBroadcaster(node)
    optical=TransformStamped()
    optical.header.frame_id='base_link'
    optical.child_frame_id='optical'
    optical.header.stamp=node.get_clock().now().to_msg()
    t=optical.transform.translation
    t.x,t.y,t.z=.215,.055,.225
    q=optical.transform.rotation
    q.x,q.y,q.z,q.w=-.5,.5,-.5,.5
    tf.sendTransform(optical)
    deadline=time.monotonic()+50
    while not all(pub.get_subscription_count() for pub in [*pubs.values(),camera]):
        if time.monotonic()>deadline:
            raise RuntimeError({k:p.get_subscription_count() for k,p in pubs.items()})
        rclpy.spin_once(node,timeout_sec=.1)
    f=80./math.tan(1.047/2)
    start=node.get_clock().now().nanoseconds+500000000
    for ns,name,m in records:
        when=start+ns-records[0][0]
        while node.get_clock().now().nanoseconds<when:
            rclpy.spin_once(node,timeout_sec=.002)
        m.header.stamp=Time(nanoseconds=when).to_msg()
        if name=='odometry':
            m.header.frame_id='odom'
            m.child_frame_id='base_link'
            for i in [0,7,35]:
                m.twist.covariance[i]=.0025
        elif name=='imu':
            m.header.frame_id='base_link'
            m.orientation_covariance[8]=.0004
            m.angular_velocity_covariance[8]=.001
        else:
            m.header.frame_id='optical'
            if name=='depth':
                if m.encoding!='32FC1' or m.width!=160 or m.height!=120:
                    raise ValueError('unexpected depth format')
                z=np.frombuffer(bytes(m.data),dtype='<f4').reshape(120,160)
                m.data=align(z,f).tobytes()
            else:
                ci=CameraInfo()
                ci.header=m.header
                ci.height,ci.width=120,160
                ci.distortion_model='plumb_bob'
                ci.d=[0.]*5
                ci.k=[f,0.,79.5,0.,f,59.5,0.,0.,1.]
                ci.r=[1.,0.,0.,0.,1.,0.,0.,0.,1.]
                ci.p=[f,0.,79.5,0.,0.,f,59.5,0.,0.,0.,1.,0.]
                camera.publish(ci)
        pubs[name].publish(m)
    end=time.monotonic()+6
    while time.monotonic()<end:
        rclpy.spin_once(node,timeout_sec=.05)
    report=dict(source=meta['artifact'] if retained else f'actions run {new_run}',
                mcap_sha256=digest,is_retained_recording=retained,messages=len(records),filtered=ekf,rtabmap_ids=graph)
    (out/'replay.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    node.destroy_node()
    rclpy.shutdown()
    if len(ekf)<10 or len(set(i for i in graph if i>0))<2:
        raise RuntimeError('insufficient filter or mapping evidence')


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:4])
