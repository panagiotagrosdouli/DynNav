"""Official LILocBench offline native model integration; never sends robot commands."""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'contributions/01_learned_astar/experiments',
          ROOT/'contributions/04_irreversibility_returnability/experiments',
          ROOT/'contributions/04_irreversibility_returnability/code'):
    sys.path.insert(0,str(p))
from dynnav.mapping.occupancy_grid import OccupancyGridMetadata
from eval_native_cross_site import Grid, HeuristicNet
from eval_real_office_returnability import geometric_fragility, return_distances
from eval_recorded_scene_returnability import read_poses, reconstruct
from irreversibility_safe_mode import SafeModeConfig, run_irreversibility_with_safe_mode
from lilocbench_common_core import conservative_mask, coverage, spatial_cvar, upper_quantile, windows
from lilocbench_source_gate import verified_files
from neural_uncertainty.online_drift_uncertainty import SimpleDriftUncertaintyNet
from returnability_map import compute_return_cost_grid
from rosbags.highlevel import AnyReader
from scripts.audit_recorded_dingo_header_tf import stamp_ns


def yaw(q):
    x,y,z,w=map(float,q)
    n=math.sqrt(x*x+y*y+z*z+w*w)
    if not math.isfinite(n) or not .99<=n<=1.01:
        raise ValueError('invalid orientation quaternion')
    x,y,z,w=x/n,y/n,z/n,w/n
    return math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))


def pose_rows(path,poses):
    odom=[]
    with AnyReader([path]) as reader:
        con=[c for c in reader.connections if c.topic=='/dingo_velocity_controller/odom' and c.msgtype.endswith('/Odometry')]
        if len(con)!=1: raise ValueError('expected one recorded odometry topic')
        for c,_bag,raw in reader.messages(connections=con):
            m=reader.deserialize(raw,c.msgtype)
            if (m.header.frame_id.lstrip('/'),m.child_frame_id.lstrip('/'))!=('odom','base_link'):
                raise ValueError('unexpected odometry frame')
            ns=stamp_ns(m.header.stamp)
            if ns is None: raise ValueError('invalid odometry stamp')
            p,q=m.pose.pose.position,m.pose.pose.orientation
            odom.append([ns/1e9,p.x,p.y,yaw((q.x,q.y,q.z,q.w))])
    gt=[[t,p[0],p[1],yaw(q)] for t,p,q in poses]
    return windows(odom,gt)


def fit_c02(rows,out):
    if len(rows)<60: raise ValueError('insufficient static windows')
    cut=(rows[0,0]+rows[-1,0])/2
    train,cal=rows[rows[:,0]<cut-1],rows[rows[:,0]>cut+1]
    if min(len(train),len(cal))<20: raise ValueError('insufficient disjoint splits')
    center=train[:,1:4].mean(0); scale=np.maximum(train[:,1:4].std(0),1e-6)
    target_scale=max(float(train[:,4].std()),1e-6)
    def x(a): return torch.tensor((a[:,1:4]-center)/scale,dtype=torch.float32)
    torch.manual_seed(20261211)
    model=SimpleDriftUncertaintyNet(input_dim=3)
    opt=torch.optim.Adam(model.parameters(),lr=.001)
    X,Y=x(train),torch.tensor(train[:,4:5]/target_scale,dtype=torch.float32)
    model.train()
    for _ in range(100):
        for ids in torch.randperm(len(X)).split(64):
            opt.zero_grad()
            loss=(model(X[ids])-Y[ids]).square().mean()
            if not torch.isfinite(loss): raise ValueError('nonfinite C02 loss')
            loss.backward();opt.step()
    def predict(a,seed_offset):
        torch.manual_seed(20261211+seed_offset)
        model.train()  # MC dropout as in the original C02 native experiments; no optimization.
        with torch.no_grad():
            draws=torch.stack([model(x(a)).flatten() for _ in range(32)])
        model.eval()
        mu=np.maximum(0,draws.mean(0).numpy()*target_scale)
        sd=np.maximum(.001,draws.std(0,unbiased=False).numpy()*target_scale)
        if not np.isfinite(mu).all() or not np.isfinite(sd).all():
            raise ValueError('nonfinite MC prediction')
        return mu,sd
    cm,cs=predict(cal,1000)
    fixed=upper_quantile(cal[:,4])
    correction=upper_quantile(cal[:,4]-cm)
    normalized_q=upper_quantile((cal[:,4]-cm)/cs)
    checkpoint=out/'c02_static_model.pt'
    torch.save(model.state_dict(),checkpoint)
    return predict,fixed,correction,normalized_q,{'train':len(train),'calibration':len(cal),'purged':len(rows)-len(train)-len(cal),
        'fixed_m':fixed,'additive_correction_m':correction,'normalized_q':normalized_q,'mc_draws':32,'feature_center':center.tolist(),
        'feature_scale':scale.tolist(),'target_scale_m':target_scale,
        'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()}


def fit_c01(free,goals,out):
    grid=Grid(free.astype(np.uint8));rng=np.random.default_rng(20261211)
    pool=sorted(set(grid.largest)-set(goals))
    if len(pool)<20: raise ValueError('insufficient mapping-only training goals')
    X,Y=[],[]
    for g in rng.choice(pool,20,replace=False):
        d=grid.bfs(int(g));u=rng.choice(sorted(d),min(64,len(d)),replace=False).tolist()
        X.append(grid.features(u,int(g)));Y.extend(d[i] for i in u)
    x=torch.tensor(np.concatenate(X));y=torch.tensor(Y,dtype=torch.float32).reshape(-1,1)
    torch.manual_seed(20261212);model=HeuristicNet(input_dim=11);opt=torch.optim.Adam(model.parameters(),lr=.001)
    for _ in range(20):
        for ids in torch.randperm(len(x)).split(128):
            opt.zero_grad();loss=((model(x[ids])-y[ids])/100).square().mean()
            if not torch.isfinite(loss): raise ValueError('nonfinite C01 loss')
            loss.backward();opt.step()
    model.eval();pred={}
    with torch.no_grad():
        for g in goals:
            arr=np.zeros(grid.n,np.float32)
            arr[grid.free]=model(torch.from_numpy(grid.features(grid.free,g))).numpy().ravel()
            if not np.isfinite(arr).all(): raise ValueError('nonfinite heuristic')
            pred[g]=np.maximum(arr,0).reshape(free.shape)
    checkpoint=out/'c01_mapping_model.pt';torch.save(model.state_dict(),checkpoint)
    return pred,{'train_goals':20,'training_rows':len(x),'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()}


def astar(free,risk,s,g,pred=None,weight=0.):
    if not free[s] or not free[g]: return None
    h,w=free.shape;d={s:0.};parent={};pq=[];expanded=0
    def push(u,c):
        man=abs(u[0]-g[0])+abs(u[1]-g[1])
        heapq.heappush(pq,(c+man,float(pred[u]) if pred is not None else man,u,c))
    push(s,0.)
    while pq:
        _,_,u,c=heapq.heappop(pq)
        if c!=d[u]: continue
        expanded+=1
        if u==g:
            p=[g]
            while p[-1]!=s: p.append(parent[p[-1]])
            return p[::-1],expanded
        y,x=u
        for v in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if not (0<=v[0]<h and 0<=v[1]<w and free[v]): continue
            cost=c+1+weight*float(risk[v])
            if cost<d.get(v,math.inf): d[v]=cost;parent[v]=u;push(v,cost)
    return None


def route(mask,risk,s,g,pred,cap,cv,observed_free,observed_occupied,resolution,reference_I):
    if not mask[s] or not mask[g]: return {'status':'endpoint_blocked'}
    d=return_distances(mask,(s[1],s[0]))
    if d[g]<0: return {'status':'disconnected'}
    raw=compute_return_cost_grid(mask,np.zeros(mask.shape),s)
    if not np.array_equal(raw<5e8,d>=0) or not np.allclose(raw[d>=0],d[d>=0]):
        raise AssertionError('C04 native Dijkstra disagrees with BFS')
    I,reach=geometric_fragility((~mask).astype(np.uint8),d)
    tau=None
    if cap:
        dec=run_irreversibility_with_safe_mode(reach,I,s,g,0.,cfg=SafeModeConfig(max_tau_gap=1.))
        if not dec.success: raise AssertionError('minimax failed on connected graph')
        tau=dec.tau_used
        mask=reach & (I<=tau)
    candidates=[]
    for weight in ([0.,1.,4.,10.] if cv else [0.]):
        q=astar(mask,risk,s,g,pred,weight)
        if q is None: raise AssertionError('lost feasible path')
        candidates.append(q)
    def obj(q): return len(q[0])-1+10*spatial_cvar([risk[u] for u in q[0][1:]])
    p,expanded=min(candidates,key=lambda q:(obj(q) if cv else len(q[0]),len(q[0]),q[0]))
    if not cap and not cv and len(p)-1!=d[g]: raise AssertionError('A* BFS mismatch')
    if len(set(p))!=len(p) or p[0]!=s or p[-1]!=g or not all(mask[u] for u in p):
        raise AssertionError('invalid path')
    if any(abs(a[0]-b[0])+abs(a[1]-b[1])!=1 for a,b in zip(p,p[1:], strict=False)):
        raise AssertionError('invalid step')
    if cap and not math.isclose(max(I[u] for u in p),tau,abs_tol=1e-12):
        raise AssertionError('minimax certificate mismatch')
    return {'status':'planned','steps':len(p)-1,'length_m':(len(p)-1)*resolution,
        'peak_I_method_graph':float(max(I[u] for u in p)),
        'peak_I_reference_graph':float(max(reference_I[u] for u in p)),'tau':tau,
        'spatial_cvar':spatial_cvar([risk[u] for u in p[1:]]),
        'observed_occupied':sum(bool(observed_occupied[u]) for u in p),
        'unknown':sum(not(observed_free[u] or observed_occupied[u]) for u in p),
        'known':sum(bool(observed_free[u] or observed_occupied[u]) for u in p),
        'selected_expansions':expanded,'candidate_expansions':sum(q[1] for q in candidates),
        'path_yx':[[int(y),int(x)] for y,x in p]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--footprint-radius-m',type=float,required=True,help='0 only for point-robot diagnostic; positive measured enclosing radius otherwise')
    args=parser.parse_args()
    if not math.isfinite(args.footprint_radius_m) or args.footprint_radius_m<0: parser.error('invalid footprint radius')
    files=verified_files(args.root,args.manifest)
    args.out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    sessions=['mapping','static_0','dynamics_0','lt_changes_0','lt_changes_dynamics_0']
    poses={s:read_poses(files[s+'_gt']) for s in sessions}
    xy=np.asarray([p[1][:2] for p in poses['mapping']])
    lower=np.floor(xy.min(0)-10);upper=np.ceil(xy.max(0)+10)
    w,h=(int(math.ceil(v/.2)) for v in upper-lower)
    if w*h>500000: raise ValueError('unexpected map extent')
    meta=OccupancyGridMetadata(w,h,.2,float(lower[0]),float(lower[1]),'public_gt')
    prior,pc=reconstruct(files['mapping_bag'],poses['mapping'],meta)
    risk=prior.probability_grid();free=prior.observed_mask & (risk<=.35)
    base_mask=conservative_mask(free,.2,args.footprint_radius_m)
    goals=[]
    for frac in (.1,.3,.5,.7,.9):
        cell=prior.world_to_grid(poses['mapping'][int((len(poses['mapping'])-1)*frac)][1][:2])
        if cell is not None and free[cell[1],cell[0]]:
            n=cell[1]*w+cell[0]
            if n not in goals: goals.append(n)
    if not goals: raise ValueError('no eligible mapping reference goals')
    neural,c01=fit_c01(free,goals,args.out)
    static,static_attempts=pose_rows(files['static_0_bag'],poses['static_0'])
    predict,fixed,correction,normalized_q,c02=fit_c02(static,args.out)
    report={'classification':'oracle-start offline native model-family integration; not physical or absolute pose covariance',
        'source_manifest_sha256':hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        'footprint_radius_m':args.footprint_radius_m,'resolution_m':.2,'mapping_counts':pc,
        'mapping_goal_ids':goals,'c01':c01,'c02':{**c02,'static_attempts':static_attempts},
        'physical_robot_trials':0,'clock_alignment_validated':False,'extrinsics_validated':False,
        'sessions':{}}
    for session_index,session in enumerate(sessions[2:]):
        data,attempted=pose_rows(files[session+'_bag'],poses[session])
        if not len(data):
            report['sessions'][session]={'status':'no_matched_windows','attempted':attempted}
            continue
        mu,sd=predict(data,2000+session_index)
        additive_radius=np.maximum(0,mu+correction)
        radius=np.maximum(0,mu+normalized_q*sd)
        later,counts=reconstruct(files[session+'_bag'],poses[session],meta)
        q=later.probability_grid()
        of=later.observed_mask & (q<=.35);oo=later.observed_mask & (q>=.65)
        result={'attempted_windows':attempted,'matched_windows':len(data),
            'fixed_coverage':coverage(data[:,4],np.full(len(data),fixed)),
            'learned_MC_coverage':coverage(data[:,4],radius),
            'learned_additive_coverage':coverage(data[:,4],additive_radius),
            'MC_empirical_nominal_met':bool(np.mean(data[:,4]<=radius)>=.95),
            'deployment_certified':False,'later_map_counts':counts,
            'prior_free_later_free':int((free&of).sum()),'prior_free_later_occupied':int((free&oo).sum()),
            'prior_free_later_unknown':int((free&~of&~oo).sum()),'trials':[]}
        for j in np.unique(np.linspace(0,len(data)-1,min(12,len(data)),dtype=int)):
            cell=prior.world_to_grid(data[j,5:7])
            for gi in goals:
                g=divmod(gi,w)
                row={'time_s':float(data[j,0]),'oracle_start_xy_m':data[j,5:7].tolist(),
                     'goal_yx':list(g),'drift_radius_m':float(radius[j]),'observed_error_m':float(data[j,4])}
                if cell is None or (cell[1],cell[0])==g:
                    row['status']='outside_map_or_same_cell';result['trials'].append(row);continue
                s=(cell[1],cell[0])
                if not free[s]:
                    row['status']='prior_start_not_free';result['trials'].append(row);continue
                reference_I,_=geometric_fragility((~free).astype(np.uint8),return_distances(free,(s[1],s[0])))
                methods={
                    'manhattan':(base_mask,None,False,False),
                    'C01':(base_mask,neural[gi],False,False),
                    'C03':(base_mask,None,False,True),
                    'C04':(base_mask,None,True,False),
                    'combined_no_C02':(base_mask,neural[gi],True,True),
                    'combined_fixed_C02':(conservative_mask(free,.2,args.footprint_radius_m+fixed),neural[gi],True,True),
                    'combined_additive_C02':(conservative_mask(free,.2,args.footprint_radius_m+float(additive_radius[j])),neural[gi],True,True),
                    'combined_learned_C02':(conservative_mask(free,.2,args.footprint_radius_m+float(radius[j])),neural[gi],True,True),
                    'combined_no_C01':(conservative_mask(free,.2,args.footprint_radius_m+float(radius[j])),None,True,True),
                    'combined_no_C03':(conservative_mask(free,.2,args.footprint_radius_m+float(radius[j])),neural[gi],True,False),
                    'combined_no_C04':(conservative_mask(free,.2,args.footprint_radius_m+float(radius[j])),neural[gi],False,True)}
                row['methods']={k:route(m,risk,s,g,p,c,v,of,oo,.2,reference_I) for k,(m,p,c,v) in methods.items()}
                result['trials'].append(row)
        report['sessions'][session]=result
    (args.out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('Offline evaluation complete; no physical safety claim.')


if __name__=='__main__': main()
