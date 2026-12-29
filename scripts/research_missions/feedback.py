"""Sensor-dependent command modifiers for the simulation-only shared planner."""
import json
import math
from pathlib import Path

import numpy as np

METHODS={
    'C08':'CUSUM wheel/IMU disagreement and mitigation latch',
    'C13':'learned deterministic RSSM transition, one-step speed control',
    'C14':'NavigationSCM sensitivity to measured heading discrepancy proxy',
    'C16':'offline simulated-client FedAvg yaw residual feedback',
    'C25':'defensive odometry cross-check against IMU-fused displacement',
}


class Feedback:
    def __init__(self,load):
        self.detector=load('contributions/08_security_ids/code/cusum_detector.py','mission_cusum').CUSUMDetector()
        self.latch=load('contributions/08_security_ids/code/ids_mitigation_policy.py','mission_latch').IDSMitigationPolicy()
        self.scm=load('contributions/14_causal_risk_attribution/causal_risk.py','mission_scm').NavigationSCM()
        self.guard=load('contributions/25_adversarial_attack_simulator/attack_impact_evaluator.py','mission_guard')
        fed=load('contributions/16_federated_nav_learning/federated_nav.py','mission_fed')
        params=json.loads(Path(__file__).with_name('fed.json').read_text())
        self.model=fed.NavModel(np.array(params['W']),np.array(params['b']))
        rssm=load('contributions/13_latent_world_model/latent_world_model.py','mission_rssm')
        self.transition=rssm.RSSM(rssm.RSSMConfig(obs_dim=1,latent_dim=1,hidden_dim=8))
        trained=json.loads(Path(__file__).with_name('transition.json').read_text())
        self.transition.W_trans=np.array(trained['W'])
        self.decoder=np.array(trained['D'])
        self.h=np.zeros(8)

    def apply(self,rid,v,w,speed,wheel,yaw,displacement_error,details):
        residual=math.atan2(math.sin(wheel-yaw),math.cos(wheel-yaw))
        if rid=='C08':
            decision=self.latch.step(self.detector.update(residual/.05))
            weight=decision['lambda_add']
        elif rid=='C14':
            observed={'sensor_noise':abs(residual)}
            risk=self.scm.observational_query(observed)['path_risk']
            alternative=self.scm.counterfactual_query(observed,{'sensor_noise':0.})['path_risk']
            weight=abs(risk-alternative)
        elif rid=='C16':
            estimate=self.model.predict(np.array([math.sin(wheel),math.cos(wheel),speed]))[0]
            weight=abs(float(estimate))
        elif rid=='C13':
            candidates=[]
            for factor in (1.,.75,.5):
                action=np.array([v*factor,w])
                h=self.transition.recurrent_step(self.h,np.array([speed]),action)
                candidates.append((abs(float(h@self.decoder)-min(v,.13)),factor,h))
            _,factor,self.h=min(candidates,key=lambda x:x[0])
            weight=1/factor-1
        elif rid=='C25':
            alarm=self.guard.simple_attack_detector(geometry_delta=0.,odom_error=displacement_error,loss_increase=0.)
            mode=self.guard.mitigation_from_severity(displacement_error)
            weight=float(alarm or mode!='continue_with_watch')*.5
        else:
            raise ValueError(rid)
        if not math.isfinite(weight):
            raise ValueError('invalid controller weight')
        details['samples']=details.get('samples',0)+1
        details['max_weight']=max(details.get('max_weight',0.),weight)
        details['modified']=details.get('modified',0)+int(weight>0 and v>0)
        return float(v/(1+weight))
