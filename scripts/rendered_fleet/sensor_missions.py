"""Rendered ROS2 feedback, independent scoring. For isolated simulation only."""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from perception import PARAMS, ROOT, Events, Score, occupancy, predictor

sys.path.insert(0,str(ROOT/'scripts/research_fleet'))
sys.path.insert(0,str(ROOT/'contributions/10_human_language_ethics/code'))
from human_risk_policy import HumanRiskPolicy
from user_preferences import parse_human_preference

TOPICS={'C12':'scan','C15':'rgb','C23':'depth','C24':'depth','C10':'scan'}


if os.environ.get('DYNNAV_CLIP_DIR'):
    TOPICS={'C11':'rgb','C20':'rgb'}


def surface(m,p,offset):
    if m.encoding!='32FC1' or (m.height,m.width)!=(120,160):
        raise ValueError('depth format')
    v,u=np.mgrid[4:120:12,4:160:12].reshape(2,-1)
    z=np.frombuffer(bytes(m.data),dtype='<f4').reshape(120,160)[v,u]
    mask=(z>.1)&(z<5)
    if not mask.any():
        raise ValueError('no valid depth')
    f=80/np.tan(1.047/2)
    x,y,a=p
    c,s=np.cos(a),np.sin(a)
    local=np.c_[z[mask]+.215,(79.5-u[mask])*z[mask]/f-.055,(59.5-v[mask])*z[mask]/f+.225]
    return local@np.array([[c,s,0],[-s,c,0],[0,0,1]])+[x+offset,y,0]


def field(raw,seed,points):
    x=(points-raw['center'])/2
    features=[x]
    for k in range(4):
        features.extend([np.sin(2**k*np.pi*x),np.cos(2**k*np.pi*x)])
    h=np.concatenate(features,axis=1)
    for layer in (0,2,5):
        key=f'{seed}net.{layer}.'
        h=h@raw[key+'weight'].T+raw[key+'bias']
        if layer!=5:
            h=np.maximum(h,0)
    return 1/(1+np.exp(-h[:,:3]))


class Measure:
    def __init__(self):
        cfg=json.loads(PARAMS.read_text())
        self.model=predictor()
        self.model.score_net=Score(cfg['diffusion_weights'])
        self.events=Events()
        self.w=np.asarray(cfg['event_weights'])
        self.g=dict(np.load(ROOT/'robots/rgbd/c23.npz'))
        self.fields=dict(np.load(Path(__file__).with_name('fields.npz')))
        self.risk=HumanRiskPolicy().compute_lambda_effective(1.,parse_human_preference('safer'))

    def evaluate(self,rid,msg,p):
        if rid=='C12':
            maps=self.model.predict_risk([occupancy(msg)])
            return float(maps['cvar_95'][8:14,6:11].max())
        if rid=='C15':
            return float(np.clip(self.events.features(msg)@self.w,0,1).max())
        if rid=='C10':
            ranges=np.asarray(msg.ranges)
            good=ranges[np.isfinite(ranges)&(ranges>msg.range_min)]
            return self.risk/(1+float(good.min())) if len(good) else 0.
        if rid=='C23':
            points=surface(msg,p,12)
            d2=((points[:,None]-self.g['mu'])**2).sum(2)
            coverage=(self.g['alpha']*np.exp(-.5*d2/self.g['sigma']**2)).max(1)
            return float(1-coverage.mean())
        if rid=='C24':
            points=surface(msg,p,18)
            disagreement=abs(field(self.fields,2026,points)-field(self.fields,2027,points))
            return float(disagreement.mean()*10)
        raise ValueError(rid)


def main(out):
    import rclpy
    from commission import pose, stamp
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image, LaserScan
    model=Measure()
    if 'C11' in TOPICS:
        from marker import Marker
        marker=Marker(Path(os.environ['DYNNAV_CLIP_DIR']))
        sys.path.insert(0,str(ROOT/'dynnav/researcher'))
        from vlm_goal_validator import GoalDecision, validate_vlm_goal
    rclpy.init()
    node=rclpy.create_node('dynnav_sensor_feedback')
    latest={}
    subs=[]
    pubs={}
    for rid,sensor in TOPICS.items():
        ns='/model/'+rid.lower()+'/'
        pubs[rid]=node.create_publisher(Twist,ns+'cmd_vel',10)
        for key,kind in [('odometry',Odometry),('ground_truth',Odometry),
                         (sensor,LaserScan if sensor=='scan' else Image)]:
            subs.append(node.create_subscription(kind,ns+key,
                lambda m,k=(rid,key):latest.__setitem__(k,m),qos_profile_sensor_data))
    history={i:[] for i in TOPICS}
    first={}
    last={}
    scores={}
    decisions={}
    complete=set()
    deadline=time.monotonic()+180
    try:
        while time.monotonic()<deadline and len(complete)<len(TOPICS):
            rclpy.spin_once(node,timeout_sec=.05)
            if len(latest)!=3*len(TOPICS) or any(not pub.get_subscription_count() for pub in pubs.values()):
                continue
            for rid,sensor in TOPICS.items():
                od=pose(latest[rid,'odometry'])
                if rid in complete or od[0]-last.get(rid,-1)<.09:
                    continue
                last[rid]=od[0]
                msg=latest[rid,sensor]
                ts=stamp(msg)
                if rid not in scores or ts>scores[rid][0]:
                    if rid in ('C11','C20'):
                        decision=marker.estimate(msg,od[4],od[3])
                        prob=decision['probability']
                        if rid=='C11':
                            gate=validate_vlm_goal(description='approach visible orange marker',
                                region_label='open_space',confidence=prob,pixel_hint=None,
                                image_shape=(120,160),metric_waypoint=(.5,0.),robot_xy=tuple(od[1:3]))
                            decision['goal_gate']=gate.decision.value
                        decisions[rid]=decision
                        scores[rid]=(ts,1-prob)
                    else:
                        scores[rid]=(ts,model.evaluate(rid,msg,od[1:4]))
                risk=scores[rid][1]
                truth=pose(latest[rid,'ground_truth'])
                first.setdefault(rid,truth)
                distance=math.hypot(.50-od[1],od[2])
                if not math.isfinite(risk) or risk<0:
                    raise RuntimeError('invalid score')
                cmd=Twist()
                if distance<.04:
                    complete.add(rid)
                elif rid=='C11' and decisions[rid]['goal_gate']!=GoalDecision.ACCEPT.value:
                    pass
                elif abs(ts-od[0])<.9:
                    cmd.linear.x=min(.18,distance)/(1+min(2.,risk))
                    cmd.angular.z=max(-.4,min(.4,math.atan2(-od[2],.50-od[1])-od[3]))
                pubs[rid].publish(cmd)
                history[rid].append(dict(odom=od,world=truth,sensor_time=ts,score=risk,decision=decisions.get(rid),
                                         v=cmd.linear.x,w=cmd.angular.z))
    finally:
        for pub in pubs.values():
            pub.publish(Twist())
        node.destroy_node()
        rclpy.shutdown()
        (out/'traces.json').write_text(json.dumps(history,allow_nan=False))
    result={}
    for rid,rows in history.items():
        end=rows[-1]['world']
        error=math.hypot(end[1]-first[rid][1]-.5,end[2]-first[rid][2])
        frames=len(set(r['sensor_time'] for r in rows))
        changed=sum(0<r['v'] and r['score']>0 for r in rows)
        result[rid]=dict(error_m=error,frames=frames,modulated=changed,
                         valid=rid in complete and error<.15 and frames>=3 and changed>0)
    (out/'report.json').write_text(json.dumps(result,indent=2))
    print(result)
    if not all(r['valid'] for r in result.values()):
        raise RuntimeError('sensor feedback gate failed')


if __name__=='__main__':
    main(Path(sys.argv[1]))
