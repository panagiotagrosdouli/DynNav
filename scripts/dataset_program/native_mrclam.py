"""Native C18 and C26 offline diagnostic on original measured MR.CLAM poses."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'contributions/18_formal_safety_shields'))
sys.path.insert(0,str(ROOT/'contributions/26_swarm_consensus'))
from formal_safety_shields import CBFConfig, CBFSafetyFilter
from swarm_consensus import BFTConsensus, NavProposal


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    src=json.loads((ROOT/'evidence/dataset_program_c19_c26_c27_2026-12-14.json').read_text())['sources']
    tables=[]
    for s in src:
        if s['group']!='mrclam': continue
        with urlopen(f"https://raw.githubusercontent.com/{s['repository']}/{s['revision']}/{s['path']}",timeout=120) as f:
            raw=f.read(s['bytes']+1)
        if len(raw)!=s['bytes'] or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=s['git_blob']:
            raise ValueError('source mismatch '+s['path'])
        t=np.loadtxt(raw.decode().splitlines())
        if t.ndim!=2 or t.shape[1]!=4 or not np.isfinite(t).all() or not (np.diff(t[:,0])>0).all():
            raise ValueError('invalid MR.CLAM poses')
        tables.append(t)
    if len(tables)!=5: raise ValueError('incomplete robot set')
    start=math.ceil(max(t[0,0] for t in tables))
    end=math.floor(min(t[-1,0] for t in tables))
    ts=np.arange(start,end+1)
    poses=[]
    for t in tables:
        ix=np.searchsorted(t[:,0],ts,side='left')
        if not (ix<len(t)).all(): raise ValueError('missing interpolation bracket')
        exact=t[ix,0]==ts
        if not (exact|(ix>0)).all(): raise ValueError('missing interpolation bracket')
        previous=np.maximum(ix-1,0)
        good=exact|(t[ix,0]-t[previous,0]<=.25)
        xy=np.stack([np.interp(ts,t[:,0],t[:,j]) for j in (1,2)],axis=1)
        xy[~good]=np.nan
        poses.append(xy)
    poses=np.stack(poses,axis=1)
    c18=[]
    for rad in (.3,.6,1.0):
        shield=CBFSafetyFilter(CBFConfig(safety_radius=rad,alpha=1.5))
        n=feasible=corrected=negative=0
        margins=[]
        for i in range(1,len(ts)):
            if not np.isfinite(poses[i-1:i+1]).all(): continue
            for j in range(5):
                x=poses[i,j];u=x-poses[i-1,j]
                others=[poses[i,k] for k in range(5) if k!=j]
                v,info=shield.filter_verified(u,x,others)
                n+=1
                negative+=int(any(np.linalg.norm(x-o)<rad for o in others))
                feasible+=int(info['constraint_feasible'])
                if info['constraint_feasible']:
                    margin=info['minimum_cbf_margin']
                    if margin is None or margin< -1.01e-8: raise ValueError('invalid CBF certificate')
                    margins.append(margin)
                    corrected+=int(np.linalg.norm(v-u)>1e-8)
        c18.append(dict(radius_m=rad,snapshots=n,feasible=feasible,negative_initial_center_margin=negative,corrected=corrected,minimum_margin=min(margins) if margins else None))
    errors={'mean':[],'median':[],'native_bft_scalar':[]}
    detected=0
    for i in range(1,len(ts)-1):
        if ts[i]<=math.floor((start+end)/2) or not np.isfinite(poses[i-1:i+2]).all(): continue
        speed=np.linalg.norm(poses[i]-poses[i-1],axis=1)
        target=float(np.linalg.norm(poses[i+1]-poses[i],axis=1).mean())
        # Scalar diagnostic only: no route proposal, network, or injected fault.
        proposals=[NavProposal(robot_id=j,path=[],cost=float(s),confidence=1.,timestamp=float(ts[i])) for j,s in enumerate(speed)]
        r=BFTConsensus(5).reach_consensus(proposals)
        if not math.isfinite(r.agreed_cost):
            raise ValueError('No valid scalar consensus on recorded pose snapshot')
        detected+=r.n_byzantine_detected
        for key,pred in [('mean',speed.mean()),('median',np.median(speed)),('native_bft_scalar',r.agreed_cost)]:
            errors[key].append(float(pred)-target)
    if not errors['mean']: raise ValueError('empty test split')
    c26={k:dict(n=len(v),mae_m_s=float(np.mean(np.abs(v))),rmse_m_s=float(np.sqrt(np.mean(np.square(v))))) for k,v in errors.items()}
    out=dict(physical_robot_trials=0,source_files=[s for s in src if s['group']=='mrclam'],C18=dict(scope='Original filter_verified on recorded backward finite-difference velocity proxy; other robots treated as stationary point obstacles; no actuation or future safety guarantee.',results=c18),C26=dict(scope='Original BFTConsensus applied only to actual scalar speed votes; no path proposals, fault labels or communication.',test_outlier_votes=detected,metrics=c26))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(json.dumps(out,allow_nan=False))
if __name__=='__main__': main()
