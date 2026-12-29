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
from lifecycle_msgs.msg import Transition
from lifecycle_msgs.srv import ChangeState
from nav2_msgs.srv import GetCostmap
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import DurabilityPolicy, QoSProfile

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
qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
pub=pubnode.create_publisher(OccupancyGrid,'c02/local_grid',qos)
costmaps=[]
costsub=subnode.create_subscription(OccupancyGrid,'/global_costmap/costmap',costmaps.append,qos)
rawclient=None
client=pubnode.create_client(ChangeState,'/global_costmap/change_state')
assert client.wait_for_service(timeout_sec=20)
def transition(t):
    req=ChangeState.Request();req.transition.id=t
    f=client.call_async(req);rclpy.spin_until_future_complete(pubnode,f,timeout_sec=20)
    assert f.done() and f.result().success
transition(Transition.TRANSITION_CONFIGURE)
transition(Transition.TRANSITION_ACTIVATE)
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
        if rawclient is None:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                services=pubnode.get_service_names_and_types()
                candidates=[name for name,types in services if 'nav2_msgs/srv/GetCostmap' in types]
                masters=[name for name in candidates if name.rsplit('/',1)[-1]=='get_costmap']
                if len(masters)==1:
                    rawclient=pubnode.create_client(GetCostmap,masters[0])
                    print('Discovered master costmap service:',masters[0],flush=True)
                    break
                time.sleep(.2)
            assert rawclient is not None, services
        assert rawclient.wait_for_service(timeout_sec=10)
        expected=np.asarray([255 if v==-1 else 254 if v==100 else 0 for v in data])
        end=time.monotonic()+8
        matched=False
        while time.monotonic()<end:
            f=rawclient.call_async(GetCostmap.Request())
            rclpy.spin_until_future_complete(pubnode,f,timeout_sec=2)
            assert f.done()
            raw=f.result().map
            actual=np.asarray(raw.data)
            if actual.shape==expected.shape and np.array_equal(actual,expected):
                matched=True;break
            time.sleep(.1)
        if not matched:
            print(json.dumps(dict(expected_counts=dict(zip(*[a.tolist() for a in np.unique(expected,return_counts=True)], strict=False)),actual_counts=dict(zip(*[a.tolist() for a in np.unique(actual,return_counts=True)], strict=False)),shape=list(actual.shape),mismatch=int(np.sum(actual!=expected)) if actual.shape==expected.shape else None)),flush=True)
        assert matched,'Nav2 raw costmap semantic mismatch'
        assert raw.metadata.size_x==81 and raw.metadata.size_y==81
    print(json.dumps(dict(maps=len(received),cells=len(received)*6561,transport_parity=True,nav2_static_costmap_parity=True)))
finally:
    proc.terminate();proc.wait();pubnode.destroy_node();subnode.destroy_node();rclpy.try_shutdown()
