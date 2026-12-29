"""ROS2 recorded-odometry radius service roundtrip using exported C++ inference."""
import json
import subprocess
import sys
import time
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
    native=subprocess.Popen(['/tmp/c02build/native_radius_node','--ros-args','-p',f'horizon:={h}'])
    deadline=time.monotonic()+15
    while pub.get_subscription_count()==0 or node.count_publishers('c02/radius')==0:
        assert native.poll() is None and time.monotonic()<deadline
        rclpy.spin_once(node,timeout_sec=.1)
    timings=[]
    manifest=json.loads((Path(__file__).resolve().parent.parent/'results/c02_external_session_protocol_2026-12-13.json').read_text())
    count=0
    for session in (2,3):
        for robot in range(1,6):
            paths=[x['paths'][0] for x in manifest['sources'] if x['session']==session and x['robot']==robot]
            a=windows(*[np.loadtxt(root/x) for x in paths],h)
            for v,w,_ in a[::max(1,len(a)//32)][:32]:
                expected=infer(v,w);before=len(received)
                m=TwistStamped();m.twist.linear.x=float(v);m.twist.angular.z=float(w)
                t=time.perf_counter_ns();pub.publish(m)
                for _ in range(100):
                    rclpy.spin_once(node,timeout_sec=.05)
                    if len(received)>before:break
                assert len(received)==before+1 and abs(received[-1]-expected)<1e-12
                timings.append(time.perf_counter_ns()-t);count+=1
    native.terminate();native.wait(timeout=10);proc.stdin.close();proc.wait(timeout=10)
    print(json.dumps(dict(horizon=h,roundtrips=count,parity=True,median_ns=float(np.median(timings)),p95_ns=float(np.quantile(timings,.95)))))
node.destroy_node();rclpy.shutdown()
