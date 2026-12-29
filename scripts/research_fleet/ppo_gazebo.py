"""On-policy relative-goal pilot on two separate Gazebo robots. Simulation only."""
import json
import math
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
from fleet_common import ROOT

sys.path.insert(0,str(ROOT/'contributions/21_ppo_navigation_agent'))
sys.path.insert(0,str(ROOT/'contributions/22_curriculum_rl'))
from curriculum_rl import CurriculumScheduler, CurriculumStrategy, DifficultyLevel
from ppo_nav_agent import PPOAgent, PPOConfig


def observe(state,target):
    _,x,y,yaw,speed=state
    dx,dy=target[0]-x,target[1]-y
    c,s=math.cos(yaw),math.sin(yaw)
    return np.array([c*dx+s*dy,c*dy-s*dx,math.hypot(dx,dy),speed])


def control(action):
    if not np.isfinite(action).all():
        raise ValueError('nonfinite policy output')
    return float(.2*np.tanh(action[0])),float(.6*np.tanh(action[1]))


def main(out):
    import rclpy
    import torch
    from commission import pose
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from rclpy.qos import qos_profile_sensor_data
    torch.set_num_threads(1)
    torch.manual_seed(42)
    ids=['C21','C22']
    cfg=PPOConfig(obs_dim=4,hidden_dim=32,batch_size=16,rollout_len=16,lr_actor=.004)
    agents={i:PPOAgent(cfg) for i in ids}
    curriculum=CurriculumScheduler([DifficultyLevel(str(d),0,4.,0.,0.,(d,d)) for d in (.12,.23,.34)],
                                   strategy=CurriculumStrategy.FIXED,advance_every=3)
    rclpy.init()
    node=rclpy.create_node('dynnav_live_policy')
    state={}
    pubs={}
    subs=[]
    def record(msg,key):
        row=pose(msg)
        if np.isfinite(row).all():
            state[key]=row
    for i in ids:
        prefix='/model/'+i.lower()
        pubs[i]=node.create_publisher(Twist,prefix+'/cmd_vel',10)
        for t in ['odometry','ground_truth']:
            subs.append(node.create_subscription(Odometry,prefix+'/'+t,
                        lambda msg,key=(i,t):record(msg,key),qos_profile_sensor_data))

    def publish(i,v=0.,w=0.):
        cmd=Twist()
        cmd.linear.x,cmd.angular.z=v,w
        pubs[i].publish(cmd)

    def advance(dt):
        start={k:v[0] for k,v in state.items()}
        deadline=time.monotonic()+60
        while time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.05)
            if (len(state)==4 and all(p.get_subscription_count() for p in pubs.values())
                and all(row[0]>=start.get(k,0)+dt for k,row in state.items())):
                return
        raise RuntimeError('missing Gazebo feedback')

    log=[]
    try:
        advance(0)
        origin={i:np.array(state[i,'ground_truth'][1:3]) for i in ids}
        for episode in range(12):
            train=episode<9
            goals={}
            for i,agent in agents.items():
                agent.buffer.clear()
                radius=curriculum.current.goal_dist_range[0] if train and i=='C22' else .34
                angle=[0.,.45,-.45][episode%3]
                goals[i]=radius*np.array([math.cos(angle),math.sin(angle)])
            steps={i:[] for i in ids}
            for k in range(16):
                transitions={}
                for i,agent in agents.items():
                    obs=observe(state[i,'odometry'],goals[i])
                    action,lp,value=agent.select_action(obs) if train else (agent.actor.forward(obs)[0],0.,0.)
                    v,w=control(action)
                    publish(i,v,w)
                    transitions[i]=(obs,action,lp,value,v,w)
                advance(.25)
                for i,agent in agents.items():
                    obs,action,lp,value,v,w=transitions[i]
                    new=observe(state[i,'odometry'],goals[i])
                    reward=float(10*(obs[2]-new[2])-.01*abs(w)+.1*(new[2]<.08))
                    if train:
                        agent.buffer.add(obs,action,lp,reward,value,k==15)
                    steps[i].append(dict(odom=state[i,'odometry'],world=state[i,'ground_truth'],
                                         command=[v,w],reward=reward))
            for i in ids:
                publish(i)
            advance(.3)
            for i,agent in agents.items():
                error=float(np.linalg.norm(np.array(state[i,'ground_truth'][1:3])-origin[i]-goals[i]))
                stats={}
                if train:
                    stats=agent.update(*agent.buffer.compute_gae(0.,cfg.gamma,cfg.gae_lambda))
                    if i=='C22':
                        curriculum.record_episode(bool(new_distance(state[i,'odometry'],goals[i])<.08))
                log.append(dict(robot=i,episode=episode,training=train,target=goals[i].tolist(),
                                world_error_m=error,within_8cm=error<.08,updates=stats,steps=steps[i]))
            (out/'training.json').write_text(json.dumps(dict(seed=42,config=asdict(cfg),records=log),allow_nan=False))
            for i,a in agents.items():
                weights={f'{name}_{layer}_{v}':getattr(getattr(net,layer),v)
                         for name,net in [('actor',a.actor),('critic',a.critic)]
                         for layer in ['l1','l2','out'] for v in ['W','b']}
                np.savez(out/f'{i}.npz',log_std=a.actor.log_std,**weights)
    finally:
        for i in ids:
            publish(i)
        node.destroy_node()
        rclpy.shutdown()


def new_distance(state,goal):
    return observe(state,goal)[2]


if __name__=='__main__':
    main(Path(sys.argv[1]))
