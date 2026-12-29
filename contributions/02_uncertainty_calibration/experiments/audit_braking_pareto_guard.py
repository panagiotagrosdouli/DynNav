"""Offline Nav2 speed-limit policy audit on real MR.CLAM observations.
This is a counterfactual command calculation, not closed-loop navigation.
"""
import json
import sys
from pathlib import Path

import numpy as np
from eval_mrclam_neural_pilot import windows

root=Path(sys.argv[1])
m=json.loads((Path(__file__).resolve().parent.parent/'results/c02_external_session_protocol_2026-12-13.json').read_text())
def radius(a,model):
    x=(a[:,:2]-model['mean'])/model['std']
    for i,l in enumerate(model['layers']):
        x=x@np.array(l['weight']).T+l['bias']
        if i<2:x=np.maximum(x,0)
    return np.exp(np.clip(x[:,0],-7,5))*model['target_scale']*model['conformal_quantile']
rows=[]
for h in (1,3):
    model=json.loads(Path(f'/tmp/native_h{h}.json').read_text())
    for session in (2,3):
        for robot in range(1,6):
            paths=[x['paths'][0] for x in m['sources'] if x['session']==session and x['robot']==robot]
            a=windows(*[np.loadtxt(root/x) for x in paths],h)
            r=radius(a,model)
            assert np.isfinite(r).all() and (r>=0).all()
            for budget in (.1,.2,.3,.5):
                for nominal in (.4,):
                    # Policy: reserve a radius margin; limit nominal travel over horizon.
                    for decel in (.6,):
                        for reaction in (.25,):
                            for factor in (1.,1.1,1.25,1.5,2.):
                                rr=r*factor
                                margin=np.maximum(budget-rr,0)
                                cap=np.minimum(nominal,2*margin/(reaction+np.sqrt(reaction**2+2*margin/decel)))
                                assert (cap>=0).all() and (cap<=nominal).all()
                                assert np.all(cap*reaction+cap**2/(2*decel)<=margin+1e-12)
                                infeasible=rr>budget
                                residual=budget-rr-cap*reaction-cap**2/(2*decel)
                                assert np.all(residual[~infeasible]>=-1e-12)
                                assert np.all(cap[infeasible]==0)
                                row=dict(factor=factor,infeasible_fraction=float(infeasible.mean()),observed_margin_violation=float(np.mean(a[:,2]+cap*reaction+cap**2/(2*decel)>budget)),observed_violation_when_moving=float(np.mean((a[:,2]+cap*reaction+cap**2/(2*decel)>budget)&(cap>0))),moving_fraction=float(np.mean(cap>0)),decel=decel,reaction=reaction,h=h,session=session,robot=robot,budget=budget,nominal=nominal,n=len(a),mean_cap=float(cap.mean()),stop_fraction=float(np.mean(cap==0)),limited_fraction=float(np.mean(cap<nominal)),coverage=float(np.mean(a[:,2]<=rr)))
                                rows.append(row);print(json.dumps(row))
Path('/tmp/braking_pareto_guard.json').write_text(json.dumps(rows,allow_nan=False))

# Select on one recording, evaluate unchanged on the other.
# Robot-level worst observed violation constraint, not a population guarantee.
out=[]
for train,test in ((2,3),(3,2)):
    for h in (1,3):
        for budget in (.1,.2,.3,.5):
            for threshold in (.005,.01,.05):
                for reserve in (0.,.25,.5):
                    candidates=[]
                    for factor in (1.,1.1,1.25,1.5,2.):
                        z=[x for x in rows if x['session']==train and x['h']==h and x['budget']==budget and x['factor']==factor]
                        assert len(z)==5
                        worst=max(x['observed_margin_violation'] for x in z)
                        speed=sum(x['n']*x['mean_cap'] for x in z)/sum(x['n'] for x in z)
                        if worst<=threshold*(1-reserve):candidates.append((speed,-factor,worst))
                    if not candidates:
                        row=dict(reserve=reserve,train=train,test=test,h=h,budget=budget,threshold=threshold,feasible=False)
                    else:
                        speed,neg,worst=max(candidates)
                        z=[x for x in rows if x['session']==test and x['h']==h and x['budget']==budget and x['factor']==-neg]
                        assert len(z)==5
                        row=dict(reserve=reserve,train=train,test=test,h=h,budget=budget,threshold=threshold,feasible=True,factor=-neg,train_speed=speed,train_worst=worst,test_worst=max(x['observed_margin_violation'] for x in z),test_speed=sum(x['n']*x['mean_cap'] for x in z)/sum(x['n'] for x in z))
                        row['transfer_pass']=row['test_worst']<=threshold
                    out.append(row);print(json.dumps(row))
Path('/tmp/braking_pareto_guard_transfer.json').write_text(json.dumps(out,allow_nan=False))
