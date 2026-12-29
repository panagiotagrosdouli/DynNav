"""Exercise native radius validity with real odometry and transport fault injection."""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import rclpy
from eval_mrclam_neural_pilot import windows
from geometry_msgs.msg import Twist, TwistStamped, Vector3Stamped
from nav2_msgs.msg import SpeedLimit
from rclpy.duration import Duration
from std_msgs.msg import Bool, Float64

root=Path(sys.argv[1])
m=json.loads((Path(__file__).resolve().parent.parent/'results/c02_external_session_protocol_2026-12-13.json').read_text())
paths=[x['paths'][0] for x in m['sources'] if x['session']==2 and x['robot']==1]
a=windows(*[np.loadtxt(root/x) for x in paths],1)
rclpy.init();node=rclpy.create_node('watchdog_test')
pub=node.create_publisher(TwistStamped,'c02/odometry_twist',10)
valid=[];radius=[];atomic=[];limits=[];stops=[]
node.create_subscription(SpeedLimit,'c02/speed_limit',lambda x:limits.append(x.speed_limit),10)
node.create_subscription(Bool,'c02/stop_request',lambda x:stops.append(x.data),10)
gated=[]
node.create_subscription(Twist,'c02/cmd_vel_gated',lambda x:gated.append(x),10)
cmd=node.create_publisher(Twist,'c02/cmd_vel_raw',10)
gate=subprocess.Popen([sys.executable,str(Path(__file__).with_name('nav2_command_gate.py'))])
consumer=subprocess.Popen([sys.executable,str(Path(__file__).with_name('nav2_speed_consumer.py'))])
node.create_subscription(Vector3Stamped,'c02/radius_stamped',lambda x:atomic.append(x),10)
node.create_subscription(Bool,'c02/radius_valid',lambda x:valid.append(x.data),10)
node.create_subscription(Float64,'c02/radius',lambda x:radius.append(x.data),10)
proc=subprocess.Popen(['/tmp/c02build/native_radius_node','--ros-args','-p','timeout_sec:=0.5'])
def wait(pred,sec=5):
    end=time.monotonic()+sec
    while not pred():
        assert time.monotonic()<end and proc.poll() is None
        rclpy.spin_once(node,timeout_sec=.02)
def send(v,w,offset=0,stamp=None):
    msg=TwistStamped();msg.header.stamp=stamp if stamp is not None else (node.get_clock().now()+Duration(seconds=offset)).to_msg();msg.twist.linear.x=float(v);msg.twist.angular.z=float(w);pub.publish(msg)
try:
    wait(lambda:pub.get_subscription_count()>0 and valid and valid[-1] is False)
    for v,w,_ in a[:32]:
        n=len(radius);send(v,w);wait(lambda:len(radius)>n and valid[-1] is True)
    wait(lambda:valid[-1] is False)
    n=len(radius);send(*a[32,:2]);wait(lambda:len(radius)>n and valid[-1] is True)
    n=len(radius);send(float('nan'),0);wait(lambda:valid[-1] is False)
    assert len(radius)==n
    send(*a[33,:2]);wait(lambda:len(radius)>n and valid[-1] is True)
    for offset in (-2,2):
        n=len(radius);send(*a[34,:2],offset=offset);wait(lambda:valid[-1] is False);assert len(radius)==n
        send(*a[35,:2]);wait(lambda:len(radius)>n and valid[-1] is True)
    stamp=node.get_clock().now().to_msg()
    n=len(radius);send(*a[36,:2],stamp=stamp);wait(lambda:len(radius)>n and valid[-1] is True)
    n=len(radius);send(*a[36,:2],stamp=stamp);wait(lambda:valid[-1] is False);assert len(radius)==n
    wait(lambda:atomic and atomic[-1].vector.x==-1)
    n=len(atomic);send(*a[37,:2]);wait(lambda:len(atomic)>n and atomic[-1].vector.x>=0)
    assert atomic[-1].vector.y==1 and 0<=atomic[-1].vector.z<=.5
    wait(lambda:atomic[-1].vector.x==-1)
    wait(lambda:stops and stops[-1] is True)
    n=len(limits);send(*a[38,:2]);wait(lambda:len(limits)>n and stops[-1] is False)
    assert 0<limits[-1]<=.4
    wait(lambda:stops[-1] is True)
    assert all(0<x<=.4 for x in limits)
    wait(lambda:gated and gated[-1].linear.x==0 and cmd.get_subscription_count()>0)
    send(*a[39,:2]);wait(lambda:stops[-1] is False)
    raw=Twist();raw.linear.x=.6;cmd.publish(raw)
    wait(lambda:gated[-1].linear.x>0)
    assert gated[-1].linear.x<=.4
    wait(lambda:gated[-1].linear.x==0)
    print(json.dumps(dict(real_inputs=40,gate_limit=True,gate_timeout=True,nav2_limit=True,stop_request=True,atomic_invalidation=True,atomic_recovery=True,stale_rejected=True,future_rejected=True,duplicate_rejected=True,startup_invalid=True,timeout_invalid=True,nan_invalid=True,recovery=True)))
finally:
    gate.terminate();gate.wait(timeout=10);consumer.terminate();consumer.wait(timeout=10);proc.terminate();proc.wait(timeout=10);node.destroy_node();rclpy.shutdown()
