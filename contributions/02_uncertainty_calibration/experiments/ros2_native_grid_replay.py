"""ROS2 transport test of native maps from pinned real Freiburg scans."""
import hashlib
import json
import math
import pathlib
import subprocess
import sys
import time

import numpy as np
import rclpy
from nav_msgs.msg import OccupancyGrid

b=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()=='623a2c6ded99c1fb4c0b1ef7697547bec08cf32d'
rows=[]
for line in b.decode().splitlines():
    t=line.split()
    if t and t[0]=='FLASER':
        n=int(t[1]);assert n==360
        rows.append((np.asarray(t[2+n:5+n],float),np.asarray(t[2:2+n],float)))
exe='/tmp/native_scan_fusion'
subprocess.run(['g++','-O3','-std=c++17',str(pathlib.Path(__file__).with_name('native_scan_fusion.cpp')),'-o',exe],check=True)
proc=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
rclpy.init()
pubnode=rclpy.create_node('c02_map_replay')
subnode=rclpy.create_node('c02_map_check')
pub=pubnode.create_publisher(OccupancyGrid,'c02/local_grid',10)
received=[]
sub=subnode.create_subscription(OccupancyGrid,'c02/local_grid',received.append,10)
try:
    end=time.monotonic()+10
    while pub.get_subscription_count()==0 and time.monotonic()<end:rclpy.spin_once(subnode,timeout_sec=.1)
    assert pub.get_subscription_count()>0
    for k in range(40,len(rows),160):
        px,py,pa=rows[k][0];payload=[]
        for pose,r in rows[k-19:k+1]:
            qx,qy,qa=pose
            ox=(qx-px)*math.cos(pa)+(qy-py)*math.sin(pa)
            oy=-(qx-px)*math.sin(pa)+(qy-py)*math.cos(pa)
            payload.append(' '.join(map(str,[ox,oy,qa-pa,*r])))
        proc.stdin.write('20\n'+'\n'.join(payload)+'\n');proc.stdin.flush()
        data=list(map(int,proc.stdout.readline().split()))
        assert len(data)==6561 and set(data)<= {-1,0,100}
        msg=OccupancyGrid();msg.header.frame_id='c02_laser';msg.header.stamp=pubnode.get_clock().now().to_msg()
        msg.info.resolution=.1;msg.info.width=81;msg.info.height=81
        msg.info.origin.position.x=-4.;msg.info.origin.position.y=-4.;msg.info.origin.orientation.w=1.
        msg.data=data
        n=len(received);pub.publish(msg);end=time.monotonic()+5
        while len(received)==n and time.monotonic()<end:rclpy.spin_once(subnode,timeout_sec=.1)
        assert len(received)==n+1
        got=received[-1]
        assert list(got.data)==data, 'occupancy payload mismatch'
        assert got.header==msg.header, 'header mismatch'
        assert got.info.width==msg.info.width and got.info.height==msg.info.height
        assert got.info.origin==msg.info.origin and got.info.map_load_time==msg.info.map_load_time
        assert got.info.resolution==float(np.float32(msg.info.resolution)), (got.info.resolution,msg.info.resolution)
    print(json.dumps(dict(maps=len(received),cells=len(received)*6561,transport_parity=True)))
finally:
    proc.terminate();proc.wait();pubnode.destroy_node();subnode.destroy_node();rclpy.try_shutdown()
