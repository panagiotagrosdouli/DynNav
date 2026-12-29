"""ROS2 recorded-odometry radius service roundtrip using exported C++ inference."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import rclpy
from eval_mrclam_neural_pilot import windows
from geometry_msgs.msg import TwistStamped
from rclpy.node import Node
from std_msgs.msg import Float64

root=Path(sys.argv[1])
rclpy.init()
node=Node('c02_native_replay')
pub=node.create_publisher(TwistStamped,'c02/odometry_twist',10)
out=node.create_publisher(Float64,'c02/radius',10)
received=[]
node.create_subscription(Float64,'c02/radius',lambda m:received.append(m.data),10)
for h in (1,3):
    exe=Path(f'/tmp/native_h{h}')
    Path(str(exe)+'.ros.cpp').write_text(Path(str(exe)+'.cpp').read_text().replace('<<n<<','<<n<<').replace('<<n<<"\\n"','<<n<<std::endl'))
    subprocess.run(['g++','-O3','-std=c++17',str(exe)+'.ros.cpp','-o',str(exe)],check=True)
    proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def infer(v,w):
        proc.stdin.write(f'{v:.17g} {w:.17g}\n');proc.stdin.flush()
        return float(proc.stdout.readline().split()[0])
    def callback(m):
        out.publish(Float64(data=infer(m.twist.linear.x,m.twist.angular.z)))
    sub=node.create_subscription(TwistStamped,'c02/odometry_twist',callback,10)
    manifest=json.loads((Path(__file__).resolve().parent.parent/'results/c02_external_session_protocol_2026-12-13.json').read_text())
    count=0
    for session in (2,3):
        for robot in range(1,6):
            paths=[x['paths'][0] for x in manifest['sources'] if x['session']==session and x['robot']==robot]
            a=windows(*[np.loadtxt(root/x) for x in paths],h)
            for v,w,_ in a[::max(1,len(a)//32)][:32]:
                expected=infer(v,w);before=len(received)
                m=TwistStamped();m.twist.linear.x=float(v);m.twist.angular.z=float(w)
                pub.publish(m)
                for _ in range(100):
                    rclpy.spin_once(node,timeout_sec=.05)
                    if len(received)>before:break
                assert len(received)==before+1 and abs(received[-1]-expected)<1e-12
                count+=1
    node.destroy_subscription(sub);proc.stdin.close();proc.wait(timeout=10)
    print(json.dumps(dict(horizon=h,roundtrips=count,parity=True)))
node.destroy_node();rclpy.shutdown()
